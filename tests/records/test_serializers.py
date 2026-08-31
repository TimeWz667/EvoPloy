"""Coverage for the Serializer interface and the concrete serializers."""
from __future__ import annotations

import pytest

from evoploy.records.schema import PlayerRecord, RealisationLog
from evoploy.records.serializers.base import Serializer
from evoploy.records.serializers.json_serializer import JSONSerializer
from evoploy.records.serializers.pickle_serializer import PickleSerializer

from evoploy.games.hawk_dove_game import Action


def _payload():
    return {
        "player_records": [
            PlayerRecord("alice", 0, "r0", Action.HAWK, 2.0, 4.0, ["alice", "bob"], {"steps": 1})
        ],
        "realisation_logs": [RealisationLog("r0", 0, 1, 2, ["alice", "bob"], {"hawk_rate": 0.5})],
    }


def test_json_serializer_round_trip_and_enum_encoding(tmp_path):
    path = str(tmp_path / "a.json")
    JSONSerializer().dump(_payload(), path)
    loaded = JSONSerializer().load(path)
    assert loaded["player_records"][0]["action"] == "Hawk"
    assert loaded["realisation_logs"][0]["environment_stats"] == {"hawk_rate": 0.5}


def test_pickle_serializer_preserves_types(tmp_path):
    path = str(tmp_path / "a.pkl")
    PickleSerializer().dump(_payload(), path)
    loaded = PickleSerializer().load(path)
    assert loaded["player_records"][0].action is Action.HAWK


def test_serializer_is_abstract():
    class Bare(Serializer):
        def dump(self, data, path):
            return super().dump(data, path)

        def load(self, path):
            return super().load(path)

    b = Bare()
    with pytest.raises(NotImplementedError):
        b.dump({}, "x")
    with pytest.raises(NotImplementedError):
        b.load("x")
    with pytest.raises(TypeError):
        Serializer()
