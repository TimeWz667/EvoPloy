"""Coverage for api.dependencies backend selection and view wiring."""
from __future__ import annotations

import pytest

from evoploy.api.dependencies import (
    build_backend_from_env,
    get_generation_view,
    get_recorder,
)
from evoploy.records.backends.memory import InMemoryBackend
from evoploy.records.backends.sqlite_backend import SQLiteBackend
from evoploy.records.recorder import MetaRecorder
from evoploy.records.views import GenerationView


def test_defaults_to_memory_backend(monkeypatch):
    monkeypatch.delenv("EVOPLOY_BACKEND", raising=False)
    assert isinstance(build_backend_from_env(), InMemoryBackend)


def test_memory_backend_explicit(monkeypatch):
    monkeypatch.setenv("EVOPLOY_BACKEND", "MEMORY")
    assert isinstance(build_backend_from_env(), InMemoryBackend)


def test_sqlite_backend_from_env(monkeypatch, tmp_path):
    monkeypatch.setenv("EVOPLOY_BACKEND", "sqlite")
    monkeypatch.setenv("EVOPLOY_DB_PATH", str(tmp_path / "api.db"))
    backend = build_backend_from_env()
    assert isinstance(backend, SQLiteBackend)
    backend.close()


def test_unknown_backend_raises(monkeypatch):
    monkeypatch.setenv("EVOPLOY_BACKEND", "cassandra")
    with pytest.raises(ValueError):
        build_backend_from_env()


def test_get_recorder_and_generation_view():
    recorder = MetaRecorder()

    class _App:
        class state:  # noqa: N801 - mimic Starlette app.state
            pass

    class _Request:
        app = _App()

    _Request.app.state.recorder = recorder
    assert get_recorder(_Request()) is recorder
    assert isinstance(get_generation_view(recorder), GenerationView)
