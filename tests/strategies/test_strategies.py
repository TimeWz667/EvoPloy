"""Exhaustive coverage of every shipped Strategy: estimate_utility, decide, mutate."""
from __future__ import annotations

import random

import pytest

from evoploy.games.hawk_dove_game import Action as HD
from evoploy.games.sir_game import Action as SIR
from evoploy.strategies import vaccination_strategies as vs
from evoploy.strategies.hawk_dove_strategies import (
    AlwaysDove,
    AlwaysHawk,
    RandomChoice,
    Rational,
)
from evoploy.strategies.vaccination_strategies import (
    AntiVax,
    FreeRider,
    RationalVaccinator,
    RegularVaccinator,
)

RNG = random.Random(0)


# ------------------------------------------------------------------ Hawk-Dove
def test_always_hawk_and_dove():
    assert AlwaysHawk().decide({}, {}, []) is HD.HAWK
    assert AlwaysDove().decide({}, {}, []) is HD.DOVE
    assert AlwaysHawk().estimate_utility({}, {}, []) == 0.0
    assert AlwaysDove().estimate_utility({}, {}, []) == 0.0


def test_random_choice_bounds_and_mutation():
    assert RandomChoice(p=1.0).decide({}, {}, []) is HD.HAWK
    assert RandomChoice(p=0.0).decide({}, {}, []) is HD.DOVE
    assert RandomChoice(p=0.5).estimate_utility({}, {}, []) == 0.0

    s = RandomChoice(p=0.5)
    for _ in range(200):
        s.mutate(RNG)
        assert 0.0 <= s.p <= 1.0


def test_rational_best_responds_and_falls_back():
    r = Rational()
    assert r.decide({"neighbor_hawk_rate": 0.0}, {}, []) is HD.HAWK   # dove-heavy -> hawk
    assert r.decide({"neighbor_hawk_rate": 1.0}, {}, []) is HD.DOVE   # hawk-heavy -> dove
    assert r.decide({}, {}, []) in (HD.HAWK, HD.DOVE)                 # no perception -> coin flip
    assert r.estimate_utility({"neighbor_hawk_rate": 0.5}, {}, []) > 0.0


def test_rational_tie_break_at_half():
    # expected payoffs of Hawk and Dove are equal exactly at hawk_rate == 0.5
    outcomes = {Rational().decide({"neighbor_hawk_rate": 0.5}, {}, []) for _ in range(50)}
    assert outcomes <= {HD.HAWK, HD.DOVE}


# ------------------------------------------------------------------ Vaccination
def test_regular_and_antivax():
    assert RegularVaccinator().decide({}, {}, []) is SIR.VACCINATE
    assert AntiVax().decide({}, {}, []) is SIR.NO_VACCINATE
    assert RegularVaccinator().estimate_utility({}, {}, []) == 0.0
    assert AntiVax().estimate_utility({}, {}, []) == 0.0


def test_free_rider_threshold_logic_and_mutation():
    fr = FreeRider(threshold=0.5)
    assert fr.decide({"neighbor_vax_rate": 0.1}, {}, []) is SIR.VACCINATE
    assert fr.decide({"neighbor_vax_rate": 0.9}, {}, []) is SIR.NO_VACCINATE
    assert fr.decide({}, {}, []) in (SIR.VACCINATE, SIR.NO_VACCINATE)   # no perception
    assert fr.estimate_utility({}, {}, []) == 0.0

    for _ in range(200):
        fr.mutate(RNG)
        assert 0.0 <= fr.threshold <= 1.0


def test_rational_vaccinator_prefers_vaccine_when_coverage_low():
    rv = RationalVaccinator()
    assert rv.decide({"neighbor_vax_rate": 0.0}, {}, []) is SIR.VACCINATE
    assert rv.decide({"neighbor_vax_rate": 1.0}, {}, []) is SIR.NO_VACCINATE
    assert rv.estimate_utility({"neighbor_vax_rate": 0.5}, {}, []) <= 0.0


def test_rational_vaccinator_tie_break(monkeypatch):
    monkeypatch.setattr(vs, "expected_cost", lambda action, rate: 1.0)
    outcomes = {RationalVaccinator().decide({"neighbor_vax_rate": 0.5}, {}, []) for _ in range(50)}
    assert outcomes <= {SIR.VACCINATE, SIR.NO_VACCINATE}
