# EvoPloy

[![CI](https://github.com/TimeWz667/EvoPloy/actions/workflows/ci.yml/badge.svg)](https://github.com/TimeWz667/EvoPloy/actions/workflows/ci.yml)
[![Docker](https://github.com/TimeWz667/EvoPloy/actions/workflows/docker.yml/badge.svg)](https://github.com/TimeWz667/EvoPloy/actions/workflows/docker.yml)
[![Coverage](https://img.shields.io/badge/coverage-100%25-brightgreen.svg)](https://github.com/TimeWz667/EvoPloy/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue.svg)](https://www.python.org/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![License](https://img.shields.io/github/license/TimeWz667/EvoPloy)](LICENSE)

<!-- The coverage job also publishes a live badge and an HTML report to the
     `python-coverage-comment-action-data` branch after the first run on main:
     https://raw.githubusercontent.com/TimeWz667/EvoPloy/python-coverage-comment-action-data/badge.svg -->

---

## Introduction

**EvoPloy** is a Python framework for **evolutionary game-theory simulations**.
A *population* of *players*, each carrying a heritable *strategy*, repeatedly
competes in a game that is played out on an agent-based *battlefield*. Players
accumulate payoffs, the payoffs drive selection and mutation, and the population
evolves generation by generation.

What shapes the design:

- **Incomplete information.** A strategy only ever sees the *last completed*
  generation's outcomes — never the round it is currently playing.
- **Backend-agnostic game rules.** A `Scenario` / `Environment` / `Arbiter`
  never imports Mesa. Run it on `MesaBattlefield` (Mesa) or the lighter
  `NetworkXBattlefield` (no ABM framework at all), or subclass `Battlefield`
  directly when a game doesn't fit the "submit a claim, resolve it" pattern.
- **Reproducible by default.** Every `Battlefield` is seeded from
  `evoploy.DEFAULT_SEED` (`11667`) unless told otherwise; that value is also
  what Mesa feeds to `numpy.random`.
- **Pluggable storage.** Results stream to an in-memory store by default,
  SQLite for persistence, and are queryable over HTTP through a small FastAPI
  app.

### Project layout

The framework and the worked examples are kept apart — nothing under `evoploy/`
outside `examples/` imports from `evoploy.examples`.

| Package | Contents |
|---|---|
| `evoploy.core` | `Player`, `Strategy`, `Scenario`/`Environment`/`Arbiter`, `Battlefield`, allocators, `Population` |
| `evoploy.adapters` | generic execution backends: `MesaBattlefield`, `NetworkXBattlefield` |
| `evoploy.records` | `MetaRecorder`, access-scoped views, storage backends, serializers |
| `evoploy.api` | FastAPI transport over `GenerationView` |
| `evoploy.simulation` | the `Simulation` driver |
| `evoploy.examples` | one self-contained module per worked example: `hawk_dove`, `sir`, `epidemic` |

---

## How to install

```bash
pip install evoploy                       # once published to PyPI
```

Directly from GitHub (no clone needed):

```bash
pip install "git+https://github.com/TimeWz667/EvoPloy.git"
# pin to a branch, tag, or commit:
pip install "git+https://github.com/TimeWz667/EvoPloy.git@v0.1.0"
# with extras:
pip install "evoploy[dev] @ git+https://github.com/TimeWz667/EvoPloy.git"
```

From a local clone (editable, for development):

```bash
git clone https://github.com/TimeWz667/EvoPloy
cd EvoPloy
pip install -e .
```

### Requirements

| | |
|---|---|
| **Python** | 3.11, 3.12, or 3.13 |
| **Core dependencies** (installed automatically) | `mesa>=3.0`, `networkx>=3.0`, `fastapi`, `pydantic>=2` (`numpy` arrives transitively with Mesa) |

Optional extras:

```bash
pip install "evoploy[dev]"         # pytest, pytest-cov, ruff, jupyter, pandas, matplotlib
pip install "evoploy[sqlalchemy]"  # interface only in this release
pip install "evoploy[mongodb]"     # interface only in this release
pip install "evoploy[agentpy]"     # alternate ABM backend slot
```

A Docker image (Python 3.13, Jupyter for the demo) is described in
[`docker/README.md`](docker/README.md) — `docker compose up` for the notebooks,
`docker compose run --rm test` for the suite.

---

## Key classes to define before use

You assemble a run from the pieces below. Only **`Strategy`** (always) and one
of **`Scenario` / a custom `Battlefield`** (per game) need a subclass of your
own; everything else you just instantiate.

### 1. `Strategy` — one subclass per behaviour *(required)*

```python
from evoploy.core.strategy import Strategy

class MyStrategy(Strategy):
    requires_perception = True          # set False and Environment.perceive() is skipped

    def estimate_utility(self, perception, traits, history) -> float:
        return 0.0                       # ex-ante estimate, for the agent's own reasoning only

    def decide(self, perception, traits, history):
        ...                              # return an action (any type your Arbiter understands)

    def mutate(self, rng) -> None:       # optional: jitter parameters for the built-in operator
        ...
```

`history` is `player.visible_history()` — a list of last generation's records,
never deeper.

### 2. The game rules — a `Scenario`, or a bespoke `Battlefield` *(required)*

For games shaped as "everyone submits a claim, an arbiter resolves it":

```python
from evoploy.core.scenario import Scenario, Environment, Arbiter

class MyEnvironment(Environment):
    def advance(self, aggregated_actions): ...
    # optional overrides: is_terminal(), perceive(placement), stats()

class MyArbiter(Arbiter):
    def submit_claim(self, player_id, action): ...
    def resolve(self, environment): ...                     # -> aggregated info for Environment.advance
    def payoff_for(self, player_id, environment) -> float: ...

class MyScenario(Scenario):
    def build_deployment(self, player_agent_specs, capacity, seed): ...   # once per generation
    def build_environment(self, deployment, rng) -> Environment: ...      # once per realisation
    def build_arbiter(self) -> Arbiter: ...
```

When the game doesn't fit — e.g. a decision made once, up front, followed by
many stochastic steps — subclass `Battlefield` and implement
`build_deployment` / `build_model` / `run` instead. `Battlefield.deploy()`
reuses the seeding, allocator, and recorder-writing plumbing either way. See
`evoploy/examples/sir.py` for a worked bespoke battlefield.

### 3. Objects you instantiate

| Class | Role |
|---|---|
| `Player(strategy, traits=…, utility_fn=…, data_offset=…)` | one evolving entity |
| `FixedAllocator` · `UniformRandomAllocator` · `PayoffWeightedAllocator` | how many agent-instances each player fields on the battlefield |
| `NetworkXBattlefield(scenario, seed=…)` · `MesaBattlefield(scenario, seed=…)` | executes a scenario for the population |
| `MetaRecorder(backend=…)` | stores every result; `InMemoryBackend` by default, `SQLiteBackend("run.db")` to persist |
| `Population(players, recorder, strategy_registry=…)` | owns the cohort and the selection/mutation step |
| `Simulation(population, battlefield, allocator, recorder, capacity, …)` | drives the generation loop |

Minimal wiring:

```python
import random, networkx as nx
from evoploy.core.player import Player
from evoploy.core.population import Population
from evoploy.core.allocator import FixedAllocator
from evoploy.records.recorder import MetaRecorder
from evoploy.simulation import Simulation
from evoploy.adapters.networkx_adapter import NetworkXBattlefield
from evoploy.examples.hawk_dove import AlwaysHawk, AlwaysDove, Rational, HawkDoveScenario

random.seed(0)
registry = [AlwaysHawk, AlwaysDove, Rational]
players  = [Player(player_id=f"p{i}", strategy=registry[i % 3]()) for i in range(12)]
recorder = MetaRecorder()
scenario = HawkDoveScenario(graph_factory=lambda s: nx.watts_strogatz_graph(12, 4, 0.1, seed=s))

sim = Simulation(
    population  = Population(players, recorder, strategy_registry=registry),
    battlefield = NetworkXBattlefield(scenario=scenario),   # seed defaults to 11667
    allocator   = FixedAllocator(instances_per_player=1),
    recorder    = recorder,
    capacity    = 12,
    realisations_per_generation = 5,
)
sim.run(generations=20)
```

---

## Control parameters

| Parameter | Where | Default | Effect |
|---|---|---|---|
| `seed` | `Battlefield(scenario, seed=…)` | `evoploy.DEFAULT_SEED` = `11667` | seeds layout, environment init, scheduling order, per-realisation dynamics, and `numpy.random` (via Mesa). `None` → OS entropy |
| `capacity` | `Simulation(…)` / `deploy(…)` | — | total agent-instances on the battlefield; must be ≥ number of players |
| `realisations_per_generation` | `Simulation(…)` / `deploy(realisations=…)` | `1` | independent re-runs of one generation's fixed layout, each with its own dynamics seed |
| `steps_per_generation` | `Simulation(…)` / `deploy(steps=…)` | `1` | backend steps per realisation (a bespoke `Battlefield` may ignore it) |
| `instances_per_player` | `FixedAllocator(…)` | `1` | agent-instances per player |
| `temperature` | `PayoffWeightedAllocator(…)` | `1.0` | how sharply extra instances favour high-payoff players |
| `strategy_registry` | `Population(…)` | `None` | zero-arg strategy factories; enables the built-in fitness-proportionate operator (omit → `Population` stays a passive container and you evolve it yourself) |
| `base_mutation_rate` | `Population(…)` | `0.02` | per-slot mutation probability, scaled up on a declining / volatile payoff trend |
| `traits` / `utility_fn` / `data_offset` | `Player(…)` | `{}` / identity / none | per-player state, raw-payoff→utility transform, external-dataset offset |
| `backend` | `MetaRecorder(backend=…)` | `InMemoryBackend()` | `SQLiteBackend("run.db")` to persist across runs |
| `EVOPLOY_BACKEND` / `EVOPLOY_DB_PATH` | environment, for the API | `memory` | backend for `uvicorn evoploy.api.app:app` |

Strategy-internal coin flips use the stdlib `random` module — call
`random.seed(n)` once at the top of your script for an end-to-end deterministic
run.

---

## Output example

Read results back through `recorder.generation_view()`:

```python
gv = recorder.generation_view()
gv.all_player_records()       # every PlayerRecord: player_id, generation, action, raw_payoff, utility, …
gv.all_realisation_logs()     # one RealisationLog per realisation: seeds + environment_stats
gv.generation_records(5)      # just generation 5
gv.player_records("p3")       # just player p3
```

`tutorials/tutorial_01_hawk_dove.py` — 100 players × 2 agent-instances on a
Watts-Strogatz network, 5 realisations/generation, 20 generations, evolved by
the built-in `Population` operator — prints:

```
gen | mean payoff | mean variance | strategy mix
------------------------------------------------------------------------------------------
  0 |      2.4400 |        2.6430 | AlwaysDove=19, AlwaysHawk=33, RandomChoice=41, Rational=7
  1 |      1.2800 |        2.6872 | AlwaysDove=23, AlwaysHawk=23, RandomChoice=38, Rational=16
  2 |      1.8160 |        2.8544 | AlwaysDove=27, AlwaysHawk=16, RandomChoice=43, Rational=14
  3 |      2.2160 |        3.0116 | AlwaysDove=32, AlwaysHawk=13, RandomChoice=43, Rational=12
  …
 19 |      2.7360 |        2.9120 | AlwaysDove=27, AlwaysHawk=10, RandomChoice=42, Rational=21
------------------------------------------------------------------------------------------
Analytical ESS hawk probability (V/C): 0.5000

Total player records archived: 20000
Total realisation logs archived: 100
```

`AlwaysHawk` (25 % of the population at the start) is driven down as it becomes
costly when common, and the population drifts toward the mixed-strategy ESS
(`V/C = 0.5`). The [tutorials](tutorials/README.md) carry the full runs with
plots, plus an SIR-vaccination example; the
[Getting Started guide](docs/GETTING_STARTED.md) walks through every concept.

Serve results over HTTP:

```bash
EVOPLOY_BACKEND=sqlite EVOPLOY_DB_PATH=run.db uvicorn evoploy.api.app:app
#   GET /records  ·  /realisations  ·  /players/{id}/records  ·  /generations/{n}/records
```

---

## Development

Every push and pull request runs [`.github/workflows/`](.github/workflows/):
`ruff check` + `ruff format --check`, `pytest` on Python 3.11 / 3.12 / 3.13 with
`--cov-fail-under=100` (line **and** branch), and a Docker build that runs the
suite inside the image. Current: **132 tests, 100 % coverage**.

```bash
pip install -e ".[dev]"
pytest --cov
ruff check . && ruff format --check .
```

---

## License

Apache-2.0 — see [LICENSE](LICENSE) and [NOTICE](NOTICE). Copyright © 2026
Chu-Chang Ku.

## Author

**Chu-Chang Ku** — [@TimeWz667](https://github.com/TimeWz667) ·
<timewz667@gmail.com>
