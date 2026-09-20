"""Coverage for the SIR example: game, strategies, scenario, and battlefield."""

from __future__ import annotations

import random

from evoploy.core.allocator import FixedAllocator
from evoploy.core.player import Player
from evoploy.examples import sir
from evoploy.examples.sir import (
    COST_VACCINATION,
    Action,
    AntiVax,
    FreeRider,
    Health,
    LogitVaccinator,
    RationalVaccinator,
    RegularVaccinator,
    SIRBattlefield,
    SIRLatticeScenario,
)
from evoploy.records.recorder import MetaRecorder

RNG = random.Random(0)


# --------------------------------------------------------------------- game
def test_realized_cost_combinations():
    assert sir.realized_cost(Action.NO_VACCINATE, False) == 0.0
    assert sir.realized_cost(Action.VACCINATE, False) == -COST_VACCINATION
    assert sir.realized_cost(Action.NO_VACCINATE, True) == -sir.COST_INFECTION
    assert sir.realized_cost(Action.VACCINATE, True) == -(COST_VACCINATION + sir.COST_INFECTION)


def test_expected_cost_bounds():
    assert sir.expected_cost(Action.VACCINATE, 0.3) == COST_VACCINATION
    # fully-vaccinated neighborhood -> no expected infection cost
    assert sir.expected_cost(Action.NO_VACCINATE, 1.0) == 0.0
    # unprotected neighborhood -> positive expected cost, still clamped
    assert 0.0 < sir.expected_cost(Action.NO_VACCINATE, 0.0) <= sir.COST_INFECTION


def test_health_enum_has_four_states():
    assert {h.value for h in Health} == {"S", "I", "R", "V"}


# --------------------------------------------------------------- strategies
def test_regular_and_antivax():
    assert RegularVaccinator().decide({}, {}, []) is Action.VACCINATE
    assert AntiVax().decide({}, {}, []) is Action.NO_VACCINATE
    assert RegularVaccinator().estimate_utility({}, {}, []) == 0.0
    assert AntiVax().estimate_utility({}, {}, []) == 0.0


def test_free_rider_threshold_logic_and_mutation():
    fr = FreeRider(threshold=0.5)
    assert fr.decide({"neighbor_vax_rate": 0.1}, {}, []) is Action.VACCINATE
    assert fr.decide({"neighbor_vax_rate": 0.9}, {}, []) is Action.NO_VACCINATE
    assert fr.decide({}, {}, []) in (Action.VACCINATE, Action.NO_VACCINATE)  # no perception
    assert fr.estimate_utility({}, {}, []) == 0.0

    for _ in range(200):
        fr.mutate(RNG)
        assert 0.0 <= fr.threshold <= 1.0


def test_rational_vaccinator_prefers_vaccine_when_coverage_low():
    rv = RationalVaccinator()
    assert rv.decide({"neighbor_vax_rate": 0.0}, {}, []) is Action.VACCINATE
    assert rv.decide({"neighbor_vax_rate": 1.0}, {}, []) is Action.NO_VACCINATE
    assert rv.estimate_utility({"neighbor_vax_rate": 0.5}, {}, []) <= 0.0


def test_rational_vaccinator_tie_break(monkeypatch):
    monkeypatch.setattr(sir, "expected_cost", lambda action, rate: 1.0)
    outcomes = {RationalVaccinator().decide({"neighbor_vax_rate": 0.5}, {}, []) for _ in range(50)}
    assert outcomes <= {Action.VACCINATE, Action.NO_VACCINATE}


def test_logit_vaccinator_default_and_explicit_beta():
    assert LogitVaccinator().beta == LogitVaccinator.DEFAULT_BETA
    custom = LogitVaccinator(beta={"cost": -2.0, "infection_risk": -0.5})
    assert custom.beta == {"cost": -2.0, "infection_risk": -0.5}


def test_logit_vaccinator_favors_cheaper_action_reliably():
    lv = LogitVaccinator()
    n = 3000
    # low neighbor coverage -> infection risk is expensive -> vaccinating is cheaper
    picks_vax = sum(
        1 for _ in range(n) if lv.decide({"neighbor_vax_rate": 0.0}, {}, []) is Action.VACCINATE
    )
    assert picks_vax / n > 0.65
    # full neighbor coverage -> infection risk is ~0 -> not vaccinating is cheaper
    picks_novax = sum(
        1 for _ in range(n) if lv.decide({"neighbor_vax_rate": 1.0}, {}, []) is Action.NO_VACCINATE
    )
    assert picks_novax / n > 0.65


def test_logit_vaccinator_without_perception():
    lv = LogitVaccinator()
    assert lv.decide({}, {}, []) in (Action.VACCINATE, Action.NO_VACCINATE)
    assert lv.estimate_utility({}, {}, []) <= 0.0


# ------------------------------------------------------ scenario + battlefield
def _mixed_players(n):
    facs = [RegularVaccinator, AntiVax, lambda: FreeRider(0.5), RationalVaccinator, LogitVaccinator]
    return [Player(player_id=f"p{i:03d}", strategy=facs[i % 5]()) for i in range(n)]


def test_two_generation_run_records_everything():
    players = _mixed_players(16)
    rec = MetaRecorder()
    bf = SIRBattlefield(scenario=SIRLatticeScenario(rows=4, cols=4), seed=7)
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


def test_logit_vaccinator_runs_end_to_end():
    players = [Player(player_id=f"p{i}", strategy=LogitVaccinator()) for i in range(16)]
    rec = MetaRecorder()
    bf = SIRBattlefield(scenario=SIRLatticeScenario(rows=4, cols=4), seed=5)
    alloc = FixedAllocator(instances_per_player=1)

    for _ in range(2):
        bf.deploy(players, capacity=16, allocator=alloc, realisations=3, recorder=rec)
        for p in players:
            p.advance_generation()

    gv = rec.generation_view()
    assert len(gv.all_player_records()) == 16 * 3 * 2
    for record in gv.all_player_records():
        assert record.action in (Action.VACCINATE, Action.NO_VACCINATE)


def test_run_exhausts_epidemic_step_budget(monkeypatch):
    # cap the epidemic at a single step so an active outbreak exits the loop
    # by exhausting the step budget rather than by burning out
    monkeypatch.setattr(sir, "MAX_EPIDEMIC_STEPS", 1)
    players = [Player(player_id=f"p{i}", strategy=AntiVax()) for i in range(16)]
    rec = MetaRecorder()
    bf = SIRBattlefield(scenario=SIRLatticeScenario(4, 4), seed=3)
    bf.deploy(players, capacity=16, allocator=FixedAllocator(1), realisations=1, recorder=rec)
    assert len(rec.generation_view().all_player_records()) == 16


def test_default_seed_makes_the_epidemic_reproducible():
    # No explicit seed -> Battlefield.DEFAULT_SEED (11667) flows into Mesa's
    # numpy.random Generator, so two independent runs match exactly.
    def infection_rates():
        players = [Player(player_id=f"p{i}", strategy=AntiVax()) for i in range(16)]
        rec = MetaRecorder()
        SIRBattlefield(scenario=SIRLatticeScenario(4, 4)).deploy(
            players, capacity=16, allocator=FixedAllocator(1), realisations=4, recorder=rec
        )
        return [
            log.environment_stats["infection_rate"]
            for log in rec.generation_view().all_realisation_logs()
        ]

    first = infection_rates()
    assert first == infection_rates()
    assert len(set(first)) > 1  # realisations still differ from one another


def test_regular_vaccinator_always_pays_at_least_vaccination_cost():
    players = [Player(player_id=f"p{i}", strategy=RegularVaccinator()) for i in range(9)]
    rec = MetaRecorder()
    bf = SIRBattlefield(scenario=SIRLatticeScenario(3, 3), seed=1)
    bf.deploy(players, capacity=9, allocator=FixedAllocator(1), realisations=2, recorder=rec)

    for r in rec.generation_view().all_player_records():
        assert r.action is Action.VACCINATE
        assert r.utility <= -COST_VACCINATION + 1e-9
