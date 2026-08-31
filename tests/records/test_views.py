"""Tests for the access-scoped record views."""

from __future__ import annotations

import pytest

from evoploy.records.backends.memory import InMemoryBackend
from evoploy.records.schema import PlayerRecord, RealisationLog
from evoploy.records.views import BattlefieldView, GenerationView, PlayerView


def _pr(player_id, generation, realisation_id, utility=1.0) -> PlayerRecord:
    return PlayerRecord(
        player_id=player_id,
        generation=generation,
        realisation_id=realisation_id,
        action="X",
        raw_payoff=utility,
        utility=utility,
        agent_ids=[player_id],
        context={},
    )


@pytest.fixture
def backend() -> InMemoryBackend:
    b = InMemoryBackend()
    b.insert_player_record(_pr("alice", 0, "r0"))
    b.insert_player_record(_pr("alice", 1, "r1"))
    b.insert_player_record(_pr("bob", 1, "r1"))
    b.insert_realisation_log(RealisationLog("r1", 1, 10, 11, ["alice", "bob"], {"hawk_rate": 0.5}))
    return b


def test_generation_view_filters(backend):
    gv = GenerationView(backend)
    assert len(gv.all_player_records()) == 3
    assert {r.player_id for r in gv.generation_records(1)} == {"alice", "bob"}
    assert [r.generation for r in gv.player_records("alice")] == [0, 1]
    assert len(gv.player_records("alice", generation=0)) == 1


def test_generation_view_realisation_logs(backend):
    gv = GenerationView(backend)
    assert len(gv.realisation_logs()) == 1
    assert len(gv.realisation_logs(generation=1)) == 1
    assert len(gv.realisation_logs(generation=0)) == 0


def test_battlefield_view_scopes_writes(backend):
    bv = BattlefieldView(backend, realisation_id="r2")
    bv.write_player_record(_pr("carol", 2, "r2"))
    assert len(bv.current_realisation_records()) == 1

    with pytest.raises(PermissionError):
        bv.write_player_record(_pr("carol", 2, "rX"))
    with pytest.raises(PermissionError):
        bv.write_realisation_log(RealisationLog("rX", 2, 1, 1, [], {}))


def test_player_view_is_scoped(backend):
    pv = PlayerView(backend, "alice")
    recs = pv.own_records()
    assert len(recs) == 2
    assert all(r.player_id == "alice" for r in recs)
