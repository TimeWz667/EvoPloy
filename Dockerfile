# syntax=docker/dockerfile:1
#
# EvoPloy test + demo image.
#   Build : docker build -t evoploy:dev .
#   Tests : docker run --rm evoploy:dev pytest -q --cov
#   Demo  : docker run --rm -p 8888:8888 evoploy:dev
# See docker/README.md for the docker-compose workflow.

FROM python:3.13-slim-bookworm

# curl is only needed for the compose healthcheck. The scientific stack
# (numpy / scipy / pandas / matplotlib) installs from manylinux wheels, so
# no compiler is required; add build-essential + gfortran here if a
# transitive dependency ever has to build from source.
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    JUPYTER_PLATFORM_DIRS=1

WORKDIR /app

# --- Python dependencies -------------------------------------------------
# Copied first so this layer is cached until pyproject.toml or the package
# source changes (edits to tests/tutorials/docs do not trigger a reinstall).
COPY pyproject.toml README.md LICENSE NOTICE ./
COPY evoploy ./evoploy
RUN pip install --upgrade pip \
    && pip install -e ".[dev]"

# --- Project files -----------------------------------------------------
COPY tests ./tests
COPY tutorials ./tutorials
COPY docs ./docs

# --- Non-root runtime user -------------------------------------------
RUN useradd --create-home --uid 1000 appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8888

# Default command runs the Jupyter demo server. Override with `pytest ...`
# (see docker-compose.yml `test` service) to run the suite instead.
CMD ["jupyter", "notebook", \
     "--ip=0.0.0.0", "--port=8888", "--no-browser", \
     "--IdentityProvider.token=", \
     "--ServerApp.password=", \
     "--ServerApp.root_dir=/app"]
