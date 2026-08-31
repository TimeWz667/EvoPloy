"""Shared test fixtures."""

from __future__ import annotations

import random

import networkx as nx
import pytest

from evoploy.core.allocator import FixedAllocator
from evoploy.core.player import Player
from evoploy.records.recorder import MetaRecorder
from evoploy.scenarios.hawk_dove import HawkDoveScenario
from evoploy.strategies.hawk_dove_strategies import AlwaysDove, AlwaysHawk, Rational


@pytest.fixture
def recorder() -> MetaRecorder:
    return MetaRecorder()


@pytest.fixture
def rng() -> random.Random:
    return random.Random(1234)


@pytest.fixture
def hawk_dove_players() -> list[Player]:
    return [
        Player(player_id="alice", strategy=AlwaysHawk()),
        Player(player_id="bob", strategy=AlwaysDove()),
        Player(player_id="carol", strategy=Rational()),
        Player(player_id="dave", strategy=Rational()),
    ]


@pytest.fixture
def ring_scenario() -> HawkDoveScenario:
    def factory(seed):
        return nx.watts_strogatz_graph(n=4, k=2, p=0.0, seed=seed)

    return HawkDoveScenario(graph_factory=factory)


@pytest.fixture
def fixed_allocator() -> FixedAllocator:
    return FixedAllocator(instances_per_player=1)
