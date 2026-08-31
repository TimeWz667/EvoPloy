"""Tests for evoploy.core.allocator."""

from __future__ import annotations

import random

import pytest

from evoploy.core.allocator import (
    FixedAllocator,
    InstanceAllocator,
    PayoffWeightedAllocator,
    UniformRandomAllocator,
)
from evoploy.core.player import Player
from evoploy.strategies.hawk_dove_strategies import AlwaysHawk


def _players(n: int) -> list[Player]:
    return [Player(player_id=f"p{i}", strategy=AlwaysHawk()) for i in range(n)]


def test_fixed_allocator_uniform_counts():
    players = _players(4)
    alloc = FixedAllocator(instances_per_player=2).allocate(players, capacity=8)
    assert alloc == {p.id: 2 for p in players}


def test_fixed_allocator_rejects_over_capacity():
    with pytest.raises(ValueError):
        FixedAllocator(instances_per_player=3).allocate(_players(4), capacity=8)


def test_uniform_random_respects_capacity_and_minimum():
    players = _players(5)
    alloc = UniformRandomAllocator(rng=random.Random(0)).allocate(players, capacity=12)
    assert sum(alloc.values()) == 12
    assert all(v >= 1 for v in alloc.values())


def test_uniform_random_rejects_capacity_below_headcount():
    with pytest.raises(ValueError):
        UniformRandomAllocator().allocate(_players(5), capacity=4)


def test_uniform_random_is_deterministic_under_seed():
    a = UniformRandomAllocator(rng=random.Random(42)).allocate(_players(4), capacity=10)
    b = UniformRandomAllocator(rng=random.Random(42)).allocate(_players(4), capacity=10)
    assert a == b


def test_payoff_weighted_rejects_capacity_below_headcount():
    with pytest.raises(ValueError):
        PayoffWeightedAllocator().allocate(_players(5), capacity=3)


def test_payoff_weighted_no_history_uses_uniform_weights():
    players = _players(3)
    alloc = PayoffWeightedAllocator(rng=random.Random(0)).allocate(players, capacity=9)
    assert sum(alloc.values()) == 9
    assert all(v >= 1 for v in alloc.values())


def test_instance_allocator_is_abstract():
    class Bare(InstanceAllocator):
        def allocate(self, players, capacity):
            return super().allocate(players, capacity)

    with pytest.raises(NotImplementedError):
        Bare().allocate([], 0)
    with pytest.raises(TypeError):
        InstanceAllocator()


def test_payoff_weighted_skews_toward_high_payoff():
    players = _players(3)
    # give p2 a strong last-generation payoff history
    for _ in range(3):
        players[2].keep_record(AlwaysHawk().decide({}, {}, []), 10.0, "r", ["x"])
    for p in players[:2]:
        p.keep_record(AlwaysHawk().decide({}, {}, []), 0.0, "r", ["x"])
    for p in players:
        p.advance_generation()

    alloc = PayoffWeightedAllocator(rng=random.Random(1)).allocate(players, capacity=300)
    assert sum(alloc.values()) == 300
    assert alloc[players[2].id] > alloc[players[0].id]
    assert alloc[players[2].id] > alloc[players[1].id]
