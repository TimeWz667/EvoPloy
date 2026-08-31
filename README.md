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


An evolutionary game theory simulation package in Python.

- Battlefield adapter over agent-based modeling backends (Mesa default)
- Players with strategies, ex-ante/ex-post utility, incomplete information
- Pluggable instance allocators, scenarios, and storage backends
- FastAPI wrapper for querying simulation results

**New here?** Start with the [Getting Started guide](docs/GETTING_STARTED.md),
then check out the [tutorials](tutorials/README.md) for two full worked
examples (Hawk-Dove and SIR vaccination).

## Package layout

The framework and the worked examples are kept separate — nothing under
`evoploy/` (outside `examples/`) imports from `evoploy.examples`.

| | |
|---|---|
| `evoploy.core` | `Player`, `Strategy`, `Scenario`/`Environment`/`Arbiter`, `Battlefield`, `InstanceAllocator`, `Population` |
| `evoploy.adapters` | generic execution backends: `MesaBattlefield`, `NetworkXBattlefield` |
| `evoploy.records` | `MetaRecorder`, scoped views, storage backends, serializers |
| `evoploy.api` | FastAPI transport over `GenerationView` |
| `evoploy.simulation` | the `Simulation` driver |
| **`evoploy.examples`** | one self-contained module per worked example: `hawk_dove`, `sir` (game + strategies + scenario + bespoke `SIRBattlefield`), `epidemic` |

## Code quality

Every push and pull request runs the checks in
[`.github/workflows/`](.github/workflows/):

| Check | Workflow | Gate |
|---|---|---|
| **Tests** | [`ci.yml`](.github/workflows/ci.yml) &rarr; `test` | `pytest` on Python 3.11 / 3.12 / 3.13 |
| **Coverage** | [`ci.yml`](.github/workflows/ci.yml) &rarr; `test` + `coverage` | `--cov-fail-under=100` (line **and** branch); the `coverage` job posts a report comment on every PR |
| **Lint / format** | [`ci.yml`](.github/workflows/ci.yml) &rarr; `lint` | `ruff check` + `ruff format --check` |
| **Container** | [`docker.yml`](.github/workflows/docker.yml) | build image, run the suite inside it |

Snapshot (`main`):

| | |
|---|---:|
| Tests | 129 passing |
| Coverage | 100% (1128 statements, 160 branches) |
| Framework code | ~1.7k LOC |
| Examples | ~0.7k LOC |
| Test code | ~1.8k LOC |

Run the same checks locally:

```bash
pip install -e ".[dev]" ruff
pytest --cov            # tests + coverage
ruff check . && ruff format --check .
```

Licensed under Apache-2.0. See LICENSE and NOTICE.
