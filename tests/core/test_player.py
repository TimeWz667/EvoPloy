"""Tests for evoploy.core.player."""

from __future__ import annotations

from evoploy.core.player import Player
from evoploy.games.hawk_dove_game import Action
from evoploy.strategies.hawk_dove_strategies import AlwaysHawk


def _player(**kw) -> Player:
    return Player(strategy=AlwaysHawk(), **kw)


def test_utility_fn_and_data_offset_compose():
    p = _player(
        traits={"tier": "gold"},
        utility_fn=lambda raw, traits: raw * 2,
        data_offset=lambda traits: 1.0 if traits["tier"] == "gold" else 0.0,
    )
    assert p.calculate_utility(3.0) == 7.0  # 3*2 + 1


def test_default_utility_is_identity():
    p = _player()
    assert p.calculate_utility(2.5) == 2.5


def test_generation_zero_has_no_visible_history():
    p = _player()
    p.keep_record(Action.HAWK, 5.0, "r1", ["alice"])
    assert p.visible_history() == []
    assert p.mean_payoff() == 0.0


def test_advance_generation_rolls_current_into_last():
    p = _player()
    p.keep_record(Action.HAWK, 4.0, "r1", ["a"])
    p.keep_record(Action.HAWK, 2.0, "r2", ["a"])
    p.advance_generation()

    assert p.generation == 1
    assert len(p.visible_history()) == 2
    assert p.payoff_history() == [4.0, 2.0]
    assert p.action_history() == [Action.HAWK, Action.HAWK]
    assert p.mean_payoff() == 3.0
    assert p.variance_payoff() == 1.0

    # a fresh generation's records are not visible until the next advance
    p.keep_record(Action.HAWK, 9.0, "r3", ["a"])
    assert p.mean_payoff() == 3.0


def test_single_record_variance_is_zero():
    p = _player()
    p.keep_record(Action.HAWK, 4.0, "r1", ["a"])
    p.advance_generation()
    assert p.variance_payoff() == 0.0


def test_strategy_survives_advance_generation():
    strat = AlwaysHawk()
    p = Player(strategy=strat)
    p.advance_generation()
    assert p.strategy is strat
