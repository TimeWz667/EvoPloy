# Tutorials

Worked examples showing how to use the `evoploy` package. Tutorials 1 and 2
are each a plain Python script plus a pre-executed Jupyter notebook (with a
bonus pandas/matplotlib plotting cell at the end); Tutorial 3 is a
script-only extension of Tutorial 2 (no notebook).

Run from the project root (so `evoploy` is importable):

```
pip install -e .[dev]
python tutorials/tutorial_01_hawk_dove.py
python tutorials/tutorial_02_sir_vaccination.py
python tutorials/tutorial_03_sir_information_flow.py
```

Or open the notebooks directly:

```
jupyter notebook tutorials/tutorial_01_hawk_dove.ipynb
jupyter notebook tutorials/tutorial_02_sir_vaccination.ipynb
```

(the notebooks add `sys.path.insert(0, "..")` in their first cell, so they
run correctly from inside the `tutorials/` folder without extra setup)

## Tutorial 1 — Hawk-Dove (no Mesa)

100 players × 2 agents each, Watts-Strogatz network (k=4, p=0.05), 5
realisations/generation, 20 generations. Uses `NetworkXBattlefield` — shows
the package works without any ABM framework, via the generic
`Scenario`/`Environment`/`Arbiter` contract. Evolution is driven by the
built-in `Population` operator.

## Tutorial 2 — SIR vaccination (with Mesa)

144 players (1 agent each), periodic 12×12 lattice, 5 realisations/
generation, 20 generations. Vaccination is a once-per-generation
commitment; the epidemic itself is a genuine multi-step Mesa simulation.
Uses a bespoke `SIRBattlefield` — shows how to extend the package when a
scenario doesn't fit the generic `Arbiter`/`Environment` pattern.

Tutorials 1 and 2 use `Simulation` + `Battlefield.deploy()` (shared seeding /
allocator / recorder-writing orchestration) and `MetaRecorder` +
`InMemoryBackend`, queried afterward via `GenerationView`.

## Tutorial 3 — Information flow in SIR (personal / neighbour / battlefield)

Same setup as Tutorial 2, plus `LogitVaccinator` (the multinomial-logit
discrete-choice strategy from `evoploy.core.strategy.DiscreteChoiceStrategy`)
added to the strategy mix. Makes explicit the three information scopes that
exist in every EvoPloy simulation and who can see what:

- **Personal** — a player's own `traits` + `visible_history()`. Only that
  player's `Strategy.decide()` call ever sees it.
- **Neighbour** — the `perception` dict handed to `decide()` (for SIR:
  `neighbor_vax_rate`, the vaccination rate among a player's immediate
  lattice neighbours last generation). Local and one generation lagged.
- **Battlefield** — population-wide aggregates (infection rate, mean
  payoff). Visible only to the reporting/recorder layer, never passed into
  any `Strategy.decide()` call.

It wraps one player's strategy in a small `ObservingStrategy` decorator
(defined in the tutorial itself, not the framework) to print exactly what
personal/neighbour information reached that player's decision each
generation, alongside the usual battlefield-wide stats.
