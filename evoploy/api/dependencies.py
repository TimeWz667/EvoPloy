"""
Dependency wiring for the FastAPI app. The backend is selected from the
environment so the same app object works against in-memory or SQLite
storage without code changes:

    EVOPLOY_BACKEND = memory | sqlite      (default: memory)
    EVOPLOY_DB_PATH = path to the sqlite file   (default: simulation.db)
"""

from __future__ import annotations

import os

from fastapi import Depends, Request

from evoploy.records.backends.base import StorageBackend
from evoploy.records.backends.memory import InMemoryBackend
from evoploy.records.recorder import MetaRecorder
from evoploy.records.views import GenerationView


def build_backend_from_env() -> StorageBackend:
    kind = os.environ.get("EVOPLOY_BACKEND", "memory").lower()
    if kind == "memory":
        return InMemoryBackend()
    if kind == "sqlite":
        from evoploy.records.backends.sqlite_backend import SQLiteBackend

        return SQLiteBackend(os.environ.get("EVOPLOY_DB_PATH", "simulation.db"))
    raise ValueError(f"Unknown EVOPLOY_BACKEND: {kind!r} (use 'memory' or 'sqlite')")


def get_recorder(request: Request) -> MetaRecorder:
    return request.app.state.recorder


def get_generation_view(recorder: MetaRecorder = Depends(get_recorder)) -> GenerationView:
    return recorder.generation_view()
