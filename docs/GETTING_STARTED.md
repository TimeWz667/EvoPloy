# Getting Started with EvoPloy

`evoploy` is a Python package for evolutionary game theory simulations:
populations of players, each with a strategy, repeatedly compete in a game
played out on an agent-based "battlefield," accumulate payoffs, and evolve
across generations.

This guide gets you from zero to a running simulation, then points you at
the two full tutorials for real-world-shaped examples.

---

## Installation

```bash
pip install evoploy
```

Or from source:

```bash
git clone <repo-url>
cd evoploy
pip install -e .
```

Optional extras:

```bash
pip install evoploy[agentpy]     # alternate ABM backend slot
pip install evoploy[sqlalchemy]  # (interface only in this release)
pip install evoploy[mongodb]     # (interface only in this release)
pip install evoploy[dev]         # pytest, jupyter, pandas, matplotlib
```

The core install includes `mesa` (the default agent-based modeling
backend), `networkx` (used by every network-topology scenario, including
both tutorials), `fastapi`, and `pydantic`.

The framework lives under `evoploy.core` / `evoploy.adapters` /
`evoploy.records`. The worked examples used below and in the tutorials —
Hawk-Dove, SIR vaccination, and a toy epidemic — are isolated under
[`evoploy.examples`](../evoploy/examples), one self-contained module each,
and nothing in the framework depends on them.

---

## The five things you need to know

| Concept | What it is |
|---|---|
| **`Player`** | One evolving entity. Holds a `Strategy` (persists across generations) and short-term memory (only the *last completed generation* is visible to its own decision-making — this is the incomplete-information design). |
| **`Strategy`** | Decides an action given perception, traits, and the player's own recent history. You write one `Strategy` subclass per behavior you want to model. Optionally implement `mutate(rng)` so the built-in evolutionary operator can jitter its parameters. |
| **`Scenario`** | Defines the rules of the game: how the world (`Environment`) evolves and how actions get resolved into payoffs (`Arbiter`). |
| **`Battlefield`** | Executes a `Scenario` for a population. `MesaBattlefield` (uses Mesa) is the default; `NetworkXBattlefield` is a lighter Mesa-free alternative. `Battlefield.deploy()` is the one call that runs a full generation. |
| **`MetaRecorder`** | Stores every result. Defaults to an in-memory backend; swap in `SQLiteBackend` to persist. Read results back with `recorder.generation_view()`. |

A generation, end to end:

```
Battlefield.deploy(players, capacity, allocator, steps, realisations, recorder)
  │
  ├─ allocator: capacity -> {player_id: n_agent_instances}
  ├─ builds ONE DeploymentSpec (fixed layout/neighbors for this generation)
  │
  └─ for each realisation (shared generation_seed, fresh dynamics_seed):
       ├─ each agent perceives (lazily) + decides an action
       ├─ the Arbiter resolves all actions into payoffs
       └─ each Player.keep_record()s its action + utility, and the
          recorder stores a full PlayerRecord + one RealisationLog
```

Then `Population.advance_generation()` rolls every player's memory forward
and runs selection/mutation.

---

## Minimal example

A tiny 4-player Hawk-Dove game for 3 generations on the Mesa-free
`NetworkXBattlefield` backend:

```python
import random
import networkx as nx
from evoploy.core.player import Player
from evoploy.core.allocator import FixedAllocator
from evoploy.records.recorder import MetaRecorder
from evoploy.examples.hawk_dove import AlwaysHawk, AlwaysDove, Rational, HawkDoveScenario
from evoploy.adapters.networkx_adapter import NetworkXBattlefield

random.seed(0)   # strategy coin-flips use the stdlib random module (see below)

# 1. A graph_factory builds the fixed network each generation
def small_ring(seed):
    return nx.watts_strogatz_graph(n=4, k=2, p=0.0, seed=seed)

# 2. Players, each with a Strategy
players = [
    Player(player_id="alice", strategy=AlwaysHawk()),
    Player(player_id="bob", strategy=AlwaysDove()),
    Player(player_id="carol", strategy=Rational()),
    Player(player_id="dave", strategy=Rational()),
]

# 3. Recorder, Scenario, Battlefield, Allocator
recorder = MetaRecorder()                                    # in-memory by default
scenario = HawkDoveScenario(graph_factory=small_ring)
battlefield = NetworkXBattlefield(scenario=scenario, seed=1)
allocator = FixedAllocator(instances_per_player=1)           # 1 agent per player

# 4. Run generations
for generation in range(3):
    battlefield.deploy(
        players=players,
        capacity=4,
        allocator=allocator,
        steps=1,
        realisations=2,
        recorder=recorder,
    )
    for p in players:
        print(generation, p.id, p.mean_payoff())
    for p in players:
        p.advance_generation()

# 5. Read back the full archive
gv = recorder.generation_view()
print("total records:", len(gv.all_player_records()))
```

```
0 alice 0.0
0 bob 0.0
0 carol 0.0
0 dave 0.0
1 alice 2.5
1 bob 0.5
1 carol 1.5
1 dave -0.5
2 alice 1.0
2 bob 1.0
2 carol 1.0
2 dave 1.0
total records: 24
```

> **Reproducibility.** A `Battlefield`'s `seed` defaults to
> `evoploy.DEFAULT_SEED` (**11667**), so out of the box it fixes everything
> infrastructure-level — the deployment layout, environment initial state,
> Mesa/NetworkX scheduling order, and per-realisation dynamics — and it is
> the value Mesa feeds to `numpy.random`. Pass `seed=None` for OS entropy,
> or any other int. Strategy internals that flip a coin (`RandomChoice`,
> `Rational` tie-breaks) use the stdlib `random` module — call
> `random.seed(n)` once at the top of your script for a fully deterministic
> run.

Generation 0 prints `0.0` for everyone — that's expected. A player's
`mean_payoff()` reads from `visible_history()`, which is only populated
once a generation has *completed* (`advance_generation()` has run). This is
the incomplete-information rule working as intended: a strategy can never
see the outcome of the round it's currently playing.

---

## Writing your own Strategy

Every strategy implements two methods:

```python
from evoploy.core.strategy import Strategy

class MyStrategy(Strategy):
    requires_perception = True   # set False if you never read `perception`

    def estimate_utility(self, perception, traits, history) -> float:
        # ex-ante estimate, used for the agent's own reasoning (can return 0.0)
        ...

    def decide(self, perception, traits, history) -> "YourActionType":
        # the actual action choice
        ...

    def mutate(self, rng) -> None:            # optional
        # in-place jitter of parameters, called by the default operator
        ...
```

- `perception` comes from `Environment.perceive()` — only computed if
  `requires_perception = True` (lazy perception: strategies that ignore the
  environment never pay to read it).
- `history` is `player.visible_history()` — a list of last generation's
  `PlayerRecord`s. Never more than one generation deep.

---

## Writing your own Scenario

For games that fit the "everyone submits a claim, an arbiter resolves them"
pattern, implement `Scenario` (`build_deployment`, `build_environment`,
`build_arbiter`) and use it with `MesaBattlefield` or `NetworkXBattlefield`.
See `evoploy/examples/hawk_dove.py` and `evoploy/examples/epidemic.py`.

For games that don't fit — e.g. a multi-step epidemic where the interesting
decision (vaccinate or not) happens once, up front, before many steps of
stochastic spread — write a bespoke `Battlefield` subclass instead.
`Battlefield.deploy()`'s seeding, allocator, and recorder-writing logic is
reused either way; only `build_deployment`/`build_model`/`run` are
scenario-specific. See the `SIRBattlefield` in `evoploy/examples/sir.py`.

---

## Evolving the population

`Population` provides a built-in fitness-proportionate ("Moran-style")
operator. Pass a `strategy_registry` (a list of zero-arg factories) to
enable it:

```python
from evoploy.core.population import Population
from evoploy.simulation import Simulation

population = Population(players, recorder,
                       strategy_registry=[AlwaysHawk, AlwaysDove, Rational])
sim = Simulation(population, battlefield, allocator, recorder,
                 capacity=4, realisations_per_generation=5)
sim.run(generations=20)
```

Each `advance_generation()` clones higher-payoff players' strategies into
lower-payoff slots (calling `mutate`), with a per-player mutation rate that
adapts to a declining/volatile payoff trend. Leave `strategy_registry`
unset to keep `Population` passive and evolve the cohort yourself.

---

## Where to go next

| Tutorial | Battlefield backend | What it demonstrates |
|---|---|---|
| **[Tutorial 1 — Hawk-Dove](../tutorials/tutorial_01_hawk_dove.py)** | `NetworkXBattlefield` (no Mesa) | Standard `Scenario`/`Environment`/`Arbiter` pattern; a network-topology game with per-realisation decisions |
| **[Tutorial 2 — SIR Vaccination](../tutorials/tutorial_02_sir_vaccination.py)** | `SIRBattlefield` (Mesa) | A bespoke `Battlefield`; once-per-generation commitments; genuine multi-step Mesa simulation |

Each tutorial is available as a runnable `.py` script, a pre-executed
Jupyter notebook (`.ipynb`) with a bonus plotting cell, and a static HTML
export under `docs/`.

For querying results over HTTP once a simulation has run, see `api/app.py`
— it wraps `GenerationView` directly, so anything you can read via
`recorder.generation_view()` is also available as a REST endpoint
(`uvicorn evoploy.api.app:app`, backend chosen by `EVOPLOY_BACKEND`).
