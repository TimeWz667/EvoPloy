"""Coverage for the game-mechanics modules."""

from __future__ import annotations

import pytest

from evoploy.games import hawk_dove_game as hd
from evoploy.games import sir_game as sir


# ------------------------------------------------------------------ Hawk-Dove
def test_payoff_table_symmetry_and_values():
    assert hd.hawk_dove_payoff(hd.Action.HAWK, hd.Action.DOVE) == (hd.V, 0.0)
    assert hd.hawk_dove_payoff(hd.Action.DOVE, hd.Action.HAWK) == (0.0, hd.V)
    assert hd.hawk_dove_payoff(hd.Action.DOVE, hd.Action.DOVE) == (hd.V / 2, hd.V / 2)
    hh = hd.hawk_dove_payoff(hd.Action.HAWK, hd.Action.HAWK)
    assert hh == ((hd.V - hd.C) / 2, (hd.V - hd.C) / 2)


@pytest.mark.parametrize("rate", [0.0, 0.5, 1.0])
def test_expected_payoff_matches_manual_mix(rate):
    manual = (
        rate * hd.hawk_dove_payoff(hd.Action.HAWK, hd.Action.HAWK)[0]
        + (1 - rate) * hd.hawk_dove_payoff(hd.Action.HAWK, hd.Action.DOVE)[0]
    )
    assert hd.expected_payoff(hd.Action.HAWK, rate) == pytest.approx(manual)


# ------------------------------------------------------------------ SIR
def test_realized_cost_combinations():
    assert sir.realized_cost(sir.Action.NO_VACCINATE, False) == 0.0
    assert sir.realized_cost(sir.Action.VACCINATE, False) == -sir.COST_VACCINATION
    assert sir.realized_cost(sir.Action.NO_VACCINATE, True) == -sir.COST_INFECTION
    assert sir.realized_cost(sir.Action.VACCINATE, True) == -(
        sir.COST_VACCINATION + sir.COST_INFECTION
    )


def test_expected_cost_bounds():
    assert sir.expected_cost(sir.Action.VACCINATE, 0.3) == sir.COST_VACCINATION
    # fully-vaccinated neighborhood -> no expected infection cost
    assert sir.expected_cost(sir.Action.NO_VACCINATE, 1.0) == 0.0
    # unprotected neighborhood -> positive expected cost, still clamped
    assert 0.0 < sir.expected_cost(sir.Action.NO_VACCINATE, 0.0) <= sir.COST_INFECTION


def test_health_enum_has_four_states():
    assert {h.value for h in sir.Health} == {"S", "I", "R", "V"}
