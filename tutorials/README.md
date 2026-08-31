# Tutorials

Two worked examples showing how to use the `evoploy` package. Each is a
plain Python script and a pre-executed Jupyter notebook (with a bonus
pandas/matplotlib plotting cell at the end).

Run from the project root (so `evoploy` is importable):

```
pip install -e .[dev]
python tutorials/tutorial_01_hawk_dove.py
python tutorials/tutorial_02_sir_vaccination.py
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

Both tutorials use `Simulation` + `Battlefield.deploy()` (shared seeding /
allocator / recorder-writing orchestration) and `MetaRecorder` +
`InMemoryBackend`, queried afterward via `GenerationView`.
