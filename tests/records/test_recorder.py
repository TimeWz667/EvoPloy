"""Tests for MetaRecorder, the storage backends, and the serializers."""

from __future__ import annotations

import pytest

from evoploy.games.hawk_dove_game import Action
from evoploy.records.backends.memory import InMemoryBackend
from evoploy.records.backends.sqlite_backend import SQLiteBackend
from evoploy.records.recorder import MetaRecorder
from evoploy.records.schema import PlayerRecord, RealisationLog
from evoploy.records.serializers.json_serializer import JSONSerializer
from evoploy.records.serializers.pickle_serializer import PickleSerializer


def _pr(player_id="alice", generation=0, realisation_id="r0", action=Action.HAWK) -> PlayerRecord:
    return PlayerRecord(
        player_id=player_id,
        generation=generation,
        realisation_id=realisation_id,
        action=action,
        raw_payoff=2.0,
        utility=4.0,
        agent_ids=["alice", "bob"],
        context={"steps": 1},
    )


def _log(realisation_id="r0", generation=0) -> RealisationLog:
    return RealisationLog(realisation_id, generation, 1, 2, ["alice", "bob"], {"hawk_rate": 0.5})


@pytest.fixture(params=["memory", "sqlite"])
def backend(request, tmp_path):
    if request.param == "memory":
        return InMemoryBackend()
    return SQLiteBackend(str(tmp_path / "sim.db"))


def test_insert_and_query_round_trip(backend):
    backend.insert_player_record(_pr(generation=0, realisation_id="r0"))
    backend.insert_player_record(_pr(generation=1, realisation_id="r1"))
    backend.insert_realisation_log(_log("r0", 0))

    assert len(backend.all_player_records()) == 2
    assert len(backend.query_player_records(generation=1)) == 1
    assert len(backend.query_player_records(player_id="alice", generation=0)) == 1
    assert len(backend.query_realisation_logs(realisation_id="r0")) == 1


def test_sqlite_encodes_enum_action_as_value(tmp_path):
    backend = SQLiteBackend(str(tmp_path / "sim.db"))
    backend.insert_player_record(_pr(action=Action.DOVE))
    (rec,) = backend.all_player_records()
    assert rec.action == "Dove"  # enum stored as its .value
    assert rec.agent_ids == ["alice", "bob"]
    assert rec.context == {"steps": 1}


@pytest.mark.parametrize("serializer", [JSONSerializer(), PickleSerializer()])
def test_archive_and_restore(serializer, tmp_path):
    rec = MetaRecorder()
    rec.backend.insert_player_record(_pr())
    rec.backend.insert_realisation_log(_log())

    path = str(
        tmp_path / ("archive" + (".json" if isinstance(serializer, JSONSerializer) else ".pkl"))
    )
    rec.archive(path, serializer)
    restored = rec.restore(path, serializer)

    assert len(restored["player_records"]) == 1
    assert len(restored["realisation_logs"]) == 1


def test_unimplemented_backends_raise_clearly():
    from evoploy.records.backends.mongo_backend import MongoBackend
    from evoploy.records.backends.sqlalchemy_backend import SQLAlchemyBackend

    with pytest.raises(NotImplementedError):
        SQLAlchemyBackend("postgresql://x")
    with pytest.raises(NotImplementedError):
        MongoBackend()
