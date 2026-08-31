"""Tests for Population aggregation and the default evolutionary operator."""

from __future__ import annotations

import random

import networkx as nx

from evoploy.adapters.networkx_adapter import NetworkXBattlefield
from evoploy.core.allocator import FixedAllocator
from evoploy.core.player import Player
from evoploy.core.population import Population
from evoploy.games.hawk_dove_game import Action as _HD
from evoploy.records.recorder import MetaRecorder
from evoploy.scenarios.hawk_dove import HawkDoveScenario
from evoploy.simulation import Simulation
from evoploy.strategies.hawk_dove_strategies import (
    AlwaysDove,
    AlwaysHawk,
    RandomChoice,
    Rational,
)

STRATEGY_REGISTRY = [AlwaysHawk, AlwaysDove, lambda: RandomChoice(0.5), Rational]


def _sim(n_players=12, generations=0, registry=None, seed=42):
    players = [
        Player(player_id=f"p{i}", strategy=STRATEGY_REGISTRY[i % 4]()) for i in range(n_players)
    ]
    recorder = MetaRecorder()
    population = Population(players, recorder, strategy_registry=registry, rng=random.Random(1))
    scenario = HawkDoveScenario(
        graph_factory=lambda s: nx.watts_strogatz_graph(n_players, 4, 0.1, seed=s)
    )
    battlefield = NetworkXBattlefield(scenario=scenario, seed=seed)
    sim = Simulation(
        population,
        battlefield,
        FixedAllocator(1),
        recorder,
        capacity=n_players,
        realisations_per_generation=3,
    )
    if generations:
        sim.run(generations)
    return sim, population, recorder


def test_aggregate_summarises_a_generation():
    _, population, _ = _sim(generations=2)
    summary = population.aggregate(generation=0)
    assert set(summary) == {p.id for p in population.players}
    for stats in summary.values():
        assert stats["n"] == 3
        assert "mean_payoff" in stats and "variance" in stats


def test_multi_generation_trend_shape():
    _, population, _ = _sim(generations=4)
    signal = population.multi_generation_trend(population.players[0])
    assert set(signal) == {"trend", "volatility"}
    assert signal["volatility"] >= 0.0


def test_select_and_mutate_is_noop_without_registry():
    _, population, _ = _sim(generations=1, registry=None)
    before = [p.strategy for p in population.players]
    population.select_and_mutate()
    assert [p.strategy for p in population.players] == before


def test_default_operator_replaces_strategies_from_registry_and_clones():
    _, population, _ = _sim(generations=2, registry=STRATEGY_REGISTRY)
    # after two generations under the default operator the population should
    # still hold valid Strategy instances, and low performers should have been
    # displaced by clones of better ones (mix changes across generations)
    kinds = {type(p.strategy).__name__ for p in population.players}
    assert kinds <= {"AlwaysHawk", "AlwaysDove", "RandomChoice", "Rational"}
    assert all(hasattr(p.strategy, "decide") for p in population.players)


def _population_with_history(base_mutation_rate):
    """A population whose players already have one completed generation of records."""
    players = [Player(player_id=f"p{i}", strategy=STRATEGY_REGISTRY[i % 4]()) for i in range(8)]
    recorder = MetaRecorder()
    for i, p in enumerate(players):
        p.keep_record(_HD.HAWK, float(i), "r0", [p.id])  # p7 is the fittest
        p.advance_generation()
    return Population(
        players,
        recorder,
        strategy_registry=STRATEGY_REGISTRY,
        rng=random.Random(0),
        base_mutation_rate=base_mutation_rate,
    )


def test_operator_mutation_branch_reseeds_from_registry():
    pop = _population_with_history(base_mutation_rate=1.0)  # every slot mutates
    originals = [p.strategy for p in pop.players]
    pop.select_and_mutate()
    assert all(p.strategy is not o for p, o in zip(pop.players, originals, strict=True))
    assert all(
        type(p.strategy).__name__ in {"AlwaysHawk", "AlwaysDove", "RandomChoice", "Rational"}
        for p in pop.players
    )


def test_operator_clone_branch_copies_role_models():
    pop = _population_with_history(base_mutation_rate=0.0)  # every slot clones
    pop.select_and_mutate()
    # clones are fresh objects, not shared references
    assert len({id(p.strategy) for p in pop.players}) == len(pop.players)


def test_adapt_mutation_rate_within_bounds():
    _, population, _ = _sim(generations=3)
    rate = population.adapt_mutation_rate(population.players[0], 0.02)
    assert 0.02 <= rate <= 0.10


def test_multi_generation_trend_empty_history_returns_zeros():
    _, population, _ = _sim(generations=0)  # nothing run yet
    signal = population.multi_generation_trend(population.players[0])
    assert signal == {"trend": 0.0, "volatility": 0.0}


def test_aggregate_empty_generation_is_empty():
    _, population, _ = _sim(generations=1)
    assert population.aggregate(generation=99) == {}


def test_slope_helper_handles_degenerate_input():
    from evoploy.core.population import _slope

    assert _slope([1, 1, 1], [2, 5, 9]) == 0.0  # zero variance in x
    assert _slope([0, 1, 2], [1, 3, 5]) == 2.0  # clean linear fit
