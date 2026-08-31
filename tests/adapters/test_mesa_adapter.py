"""Tests for the generic MesaBattlefield three-phase adapter."""

from __future__ import annotations

import random

from evoploy.adapters.mesa_adapter import MesaBattlefield
from evoploy.core.allocator import FixedAllocator
from evoploy.core.player import Player
from evoploy.core.strategy import Strategy
from evoploy.records.recorder import MetaRecorder
from evoploy.scenarios.epidemic import EpidemicScenario


class ConstantClaim(Strategy):
    requires_perception = False

    def __init__(self, amount: float):
        self.amount = amount
        self.perceived = 0

    def estimate_utility(self, perception, traits, history):
        return 0.0

    def decide(self, perception, traits, history):
        return self.amount


class PerceivingClaim(ConstantClaim):
    requires_perception = True

    def decide(self, perception, traits, history):
        if perception:
            self.perceived += 1
        return self.amount


class EstimateNotImplemented(ConstantClaim):
    def estimate_utility(self, perception, traits, history):
        raise NotImplementedError


def _players(strategies):
    return [Player(player_id=f"p{i}", strategy=s) for i, s in enumerate(strategies)]


def _scenario():
    return EpidemicScenario(
        config={
            "population": 40,
            "initial_infected": 2,
            "initial_resources": 6.0,
            "beta": 0.2,
            "gamma": 0.4,
        }
    )


def test_runs_and_writes_outcome_contract():
    rec = MetaRecorder()
    players = _players([ConstantClaim(random.Random(i).uniform(0.5, 2.0)) for i in range(6)])
    bf = MesaBattlefield(scenario=_scenario(), seed=3)
    bf.deploy(
        players, capacity=6, allocator=FixedAllocator(1), steps=8, realisations=2, recorder=rec
    )

    gv = rec.generation_view()
    assert len(gv.all_player_records()) == 12
    assert len(gv.all_realisation_logs()) == 2
    for log in gv.all_realisation_logs():
        assert "compartments" in log.environment_stats


def test_lazy_perception_skipped_when_not_required():
    non_perceiving = ConstantClaim(1.0)
    perceiving = PerceivingClaim(1.0)
    players = _players([non_perceiving, perceiving, ConstantClaim(1.0)])

    bf = MesaBattlefield(scenario=_scenario(), seed=1)
    bf.deploy(players, capacity=3, allocator=FixedAllocator(1), steps=5, realisations=1)

    # the perceiving strategy saw a non-empty perception at least once...
    assert perceiving.perceived > 0
    # ...and the non-perceiving one carries no perception bookkeeping attribute use
    assert non_perceiving.perceived == 0


def test_estimate_utility_notimplemented_is_swallowed():
    players = _players([EstimateNotImplemented(1.0), ConstantClaim(1.0), ConstantClaim(1.0)])
    bf = MesaBattlefield(scenario=_scenario(), seed=2)
    rec = MetaRecorder()
    bf.deploy(
        players, capacity=3, allocator=FixedAllocator(1), steps=4, realisations=1, recorder=rec
    )
    assert len(rec.generation_view().all_player_records()) == 3


def test_run_exhausts_step_budget_when_not_terminal():
    # a hot epidemic that will still be running after just 2 steps
    scenario = EpidemicScenario(
        config={
            "population": 60,
            "initial_infected": 10,
            "initial_resources": 0.0,
            "beta": 0.6,
            "gamma": 0.01,
        }
    )
    players = _players([ConstantClaim(0.0) for _ in range(4)])
    rec = MetaRecorder()
    MesaBattlefield(scenario=scenario, seed=1).deploy(
        players, capacity=4, allocator=FixedAllocator(1), steps=2, realisations=1, recorder=rec
    )
    (log,) = rec.generation_view().all_realisation_logs()
    assert log.environment_stats["compartments"]["I"] > 0  # did not terminate early


def test_deterministic_under_same_seed():
    def run():
        players = _players([ConstantClaim(1.0) for _ in range(5)])
        rec = MetaRecorder()
        bf = MesaBattlefield(scenario=_scenario(), seed=7)
        bf.deploy(
            players, capacity=5, allocator=FixedAllocator(1), steps=6, realisations=2, recorder=rec
        )
        return [
            log.environment_stats["compartments"]
            for log in rec.generation_view().all_realisation_logs()
        ]

    assert run() == run()
