"""Coverage for the storage-backend interface and its edge branches."""

from __future__ import annotations

import pytest

from evoploy.records.backends.base import StorageBackend
from evoploy.records.backends.memory import InMemoryBackend
from evoploy.records.backends.mongo_backend import MongoBackend
from evoploy.records.backends.sqlalchemy_backend import SQLAlchemyBackend
from evoploy.records.backends.sqlite_backend import SQLiteBackend
from evoploy.records.schema import PlayerRecord, RealisationLog


def _pr(player_id="alice", generation=0, realisation_id="r0"):
    return PlayerRecord(player_id, generation, realisation_id, "Hawk", 1.0, 2.0, ["alice"], {})


def _log(realisation_id="r0", generation=0):
    return RealisationLog(realisation_id, generation, 1, 2, ["alice"], {"k": 1})


@pytest.fixture(params=["memory", "sqlite"])
def backend(request, tmp_path):
    return InMemoryBackend() if request.param == "memory" else SQLiteBackend(str(tmp_path / "b.db"))


def test_realisation_id_filter_on_player_records(backend):
    backend.insert_player_record(_pr(realisation_id="r0"))
    backend.insert_player_record(_pr(realisation_id="r1"))
    assert len(backend.query_player_records(realisation_id="r1")) == 1


def test_realisation_log_filters(backend):
    backend.insert_realisation_log(_log("r0", 0))
    backend.insert_realisation_log(_log("r1", 1))
    assert len(backend.query_realisation_logs(generation=1)) == 1
    assert len(backend.query_realisation_logs(realisation_id="r0")) == 1
    assert len(backend.all_realisation_logs()) == 2


def test_sqlite_close_and_reopen_persists(tmp_path):
    path = str(tmp_path / "persist.db")
    b1 = SQLiteBackend(path)
    b1.insert_player_record(_pr())
    b1.close()

    b2 = SQLiteBackend(path)
    assert len(b2.all_player_records()) == 1
    b2.close()


def test_storage_backend_is_abstract():
    class Bare(StorageBackend):
        def insert_player_record(self, record):
            return super().insert_player_record(record)

        def insert_realisation_log(self, log):
            return super().insert_realisation_log(log)

        def query_player_records(self, player_id=None, generation=None, realisation_id=None):
            return super().query_player_records(player_id, generation, realisation_id)

        def query_realisation_logs(self, generation=None, realisation_id=None):
            return super().query_realisation_logs(generation, realisation_id)

        def all_player_records(self):
            return super().all_player_records()

        def all_realisation_logs(self):
            return super().all_realisation_logs()

    b = Bare()
    for call in (
        lambda: b.insert_player_record(_pr()),
        lambda: b.insert_realisation_log(_log()),
        lambda: b.query_player_records(),
        lambda: b.query_realisation_logs(),
        lambda: b.all_player_records(),
        lambda: b.all_realisation_logs(),
    ):
        with pytest.raises(NotImplementedError):
            call()

    with pytest.raises(TypeError):
        StorageBackend()


@pytest.mark.parametrize(
    "factory",
    [
        lambda: SQLAlchemyBackend("postgresql://x"),
        lambda: MongoBackend(),
    ],
)
def test_optional_backends_not_implemented(factory):
    with pytest.raises(NotImplementedError):
        factory()


def test_optional_backend_methods_also_raise():
    # bypass __init__ so the individual method stubs are exercised too
    sa = SQLAlchemyBackend.__new__(SQLAlchemyBackend)
    mo = MongoBackend.__new__(MongoBackend)
    for be in (sa, mo):
        with pytest.raises(NotImplementedError):
            be.insert_player_record(_pr())
        with pytest.raises(NotImplementedError):
            be.insert_realisation_log(_log())
        with pytest.raises(NotImplementedError):
            be.query_player_records()
        with pytest.raises(NotImplementedError):
            be.query_realisation_logs()
        with pytest.raises(NotImplementedError):
            be.all_player_records()
        with pytest.raises(NotImplementedError):
            be.all_realisation_logs()
