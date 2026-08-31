"""Integration smoke test for the bespoke SIRBattlefield."""

from __future__ import annotations

from evoploy.adapters.sir_mesa_adapter import SIRBattlefield
from evoploy.core.allocator import FixedAllocator
from evoploy.core.player import Player
from evoploy.games.sir_game import COST_VACCINATION, Action
from evoploy.records.recorder import MetaRecorder
from evoploy.scenarios.sir_lattice import SIRLatticeScenario
from evoploy.strategies.vaccination_strategies import (
    AntiVax,
    FreeRider,
    RationalVaccinator,
    RegularVaccinator,
)


def _players(n):
    facs = [RegularVaccinator, AntiVax, lambda: FreeRider(0.5), RationalVaccinator]
    return [Player(player_id=f"p{i:03d}", strategy=facs[i % 4]()) for i in range(n)]


def test_two_generation_run_records_everything():
    players = _players(16)
    rec = MetaRecorder()
    scenario = SIRLatticeScenario(rows=4, cols=4)
    bf = SIRBattlefield(scenario=scenario, seed=7)
    alloc = FixedAllocator(instances_per_player=1)

    for _ in range(2):
        bf.deploy(players, capacity=16, allocator=alloc, realisations=3, recorder=rec)
        for p in players:
            p.advance_generation()

    gv = rec.generation_view()
    assert len(gv.all_player_records()) == 16 * 3 * 2
    assert len(gv.all_realisation_logs()) == 6
    for log in gv.all_realisation_logs():
        assert 0.0 <= log.environment_stats["infection_rate"] <= 1.0


def test_run_exhausts_epidemic_step_budget(monkeypatch):
    # cap the epidemic at a single step so an active outbreak exits the loop
    # by exhausting the step budget rather than by burning out
    monkeypatch.setattr("evoploy.adapters.sir_mesa_adapter.MAX_EPIDEMIC_STEPS", 1)
    players = [Player(player_id=f"p{i}", strategy=AntiVax()) for i in range(16)]
    rec = MetaRecorder()
    bf = SIRBattlefield(scenario=SIRLatticeScenario(4, 4), seed=3)
    bf.deploy(players, capacity=16, allocator=FixedAllocator(1), realisations=1, recorder=rec)
    assert len(rec.generation_view().all_player_records()) == 16


def test_regular_vaccinator_always_pays_at_least_vaccination_cost():
    players = [Player(player_id=f"p{i}", strategy=RegularVaccinator()) for i in range(9)]
    rec = MetaRecorder()
    bf = SIRBattlefield(scenario=SIRLatticeScenario(3, 3), seed=1)
    bf.deploy(players, capacity=9, allocator=FixedAllocator(1), realisations=2, recorder=rec)

    for r in rec.generation_view().all_player_records():
        assert r.action is Action.VACCINATE
        assert r.utility <= -COST_VACCINATION + 1e-9
