# Running EvoPloy in Docker

A single image (`evoploy:dev`, Python 3.13) serves both jobs: running the
test suite and hosting the tutorial notebooks for a demo.

## Prerequisites

- Docker Engine 24+ with the Compose plugin (`docker compose version`)
- From the repository root (where `Dockerfile` and `docker-compose.yml` live)

## Demo — Jupyter notebook server

```bash
docker compose up --build
```

Then open <http://localhost:8888/>. Token authentication is disabled for
local use. The two pre-executed tutorials are under `tutorials/`:

- `tutorial_01_hawk_dove.ipynb`
- `tutorial_02_sir_vaccination.ipynb`

`evoploy/`, `tutorials/`, `tests/` and `docs/` are bind-mounted, so edits on
the host show up live in the container (the package is installed
`-e`/editable) and notebook changes persist back to the host.

Stop it with `Ctrl+C`, or `docker compose down`.

## Tests

```bash
docker compose run --rm test
```

Runs `pytest -q --cov` inside the container (128 tests, 100% line + branch
coverage). Pass extra pytest args after the service name:

```bash
docker compose run --rm test pytest -q tests/core/test_population.py -k operator
```

## Without Compose

```bash
docker build -t evoploy:dev .

# tests
docker run --rm evoploy:dev pytest -q --cov

# demo
docker run --rm -p 8888:8888 evoploy:dev

# a one-off tutorial run (no Jupyter)
docker run --rm evoploy:dev python tutorials/tutorial_01_hawk_dove.py

# the REST API (uvicorn), backed by in-memory storage
docker run --rm -p 8000:8000 evoploy:dev \
  python -m uvicorn evoploy.api.app:app --host 0.0.0.0 --port 8000
```

## Notes

- The image installs the `[dev]` extra (pytest, pytest-cov, jupyter,
  nbconvert, pandas, matplotlib). Optional storage backends
  (`sqlalchemy`, `mongodb`) and `agentpy` are **not** included — add them
  to the `pip install` line in the `Dockerfile` if you need them.
- The scientific dependencies install from prebuilt wheels; the image needs
  no compiler. If a future dependency has to build from source, uncomment
  the `build-essential` hint in the `Dockerfile`.
- Runs as a non-root user (`appuser`, uid 1000).
