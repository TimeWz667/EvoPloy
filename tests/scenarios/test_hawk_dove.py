"""Integration test for HawkDoveScenario on NetworkXBattlefield."""

from __future__ import annotations

import networkx as nx

from evoploy.adapters.networkx_adapter import NetworkXBattlefield
from evoploy.core.allocator import FixedAllocator
from evoploy.core.deployment import AgentPlacement
from evoploy.core.player import Player
from evoploy.games.hawk_dove_game import Action
from evoploy.records.recorder import MetaRecorder
from evoploy.scenarios.hawk_dove import HawkDoveArbiter, HawkDoveEnvironment, HawkDoveScenario
from evoploy.strategies.hawk_dove_strategies import AlwaysDove, AlwaysHawk, Rational


def _scenario(n):
    return HawkDoveScenario(
        graph_factory=lambda seed: nx.watts_strogatz_graph(n, 4, 0.1, seed=seed)
    )


def test_run_records_expected_counts():
    players = [
        Player(player_id=f"p{i}", strategy=[AlwaysHawk, AlwaysDove, Rational][i % 3]())
        for i in range(12)
    ]
    rec = MetaRecorder()
    bf = NetworkXBattlefield(scenario=_scenario(12), seed=42)
    alloc = FixedAllocator(instances_per_player=1)

    for _ in range(3):
        bf.deploy(players, capacity=12, allocator=alloc, steps=1, realisations=4, recorder=rec)
        for p in players:
            p.advance_generation()

    gv = rec.generation_view()
    assert len(gv.all_player_records()) == 12 * 4 * 3
    assert len(gv.all_realisation_logs()) == 12


def test_always_hawk_beats_always_dove_head_to_head():
    players = [
        Player(player_id="hawk", strategy=AlwaysHawk()),
        Player(player_id="dove", strategy=AlwaysDove()),
    ]
    rec = MetaRecorder()
    bf = NetworkXBattlefield(
        scenario=HawkDoveScenario(graph_factory=lambda seed: nx.path_graph(2)), seed=1
    )
    bf.deploy(
        players, capacity=2, allocator=FixedAllocator(1), steps=1, realisations=3, recorder=rec
    )
    for p in players:
        p.advance_generation()

    assert players[0].mean_payoff() > players[1].mean_payoff()


def test_environment_stats_empty_before_any_round():
    env = HawkDoveEnvironment(last_action_ref={})
    assert env.stats() == {}
    assert env.perceive(AgentPlacement("a", 0, 0, neighbor_ids=[1, 2])) == {}


def test_environment_perceive_and_stats_after_advance():
    import pytest

    env = HawkDoveEnvironment(last_action_ref={})
    env.advance({0: Action.HAWK, 1: Action.DOVE, 2: Action.HAWK})
    assert env.stats()["hawk_rate"] == pytest.approx(2 / 3)
    perceived = env.perceive(AgentPlacement("a", 0, 99, neighbor_ids=[0, 1]))
    assert perceived == {"neighbor_hawk_rate": 0.5}


def test_arbiter_skips_edges_with_a_missing_claim():
    from evoploy.games.hawk_dove_game import V

    graph = nx.path_graph(4)  # nodes 0-1-2-3
    arbiter = HawkDoveArbiter(graph)
    arbiter.submit_claim(0, Action.HAWK)
    arbiter.submit_claim(1, Action.DOVE)
    # nodes 2 and 3 never submit -> edges (1,2) and (2,3) are skipped
    arbiter.resolve(environment=None)
    assert arbiter.payoff_for(0, None) == V  # from the one resolved edge (0,1)
    assert arbiter.payoff_for(3, None) == 0.0  # unclaimed node earns nothing


def test_rational_falls_back_without_perception():
    # first realisation of the first generation: no prior actions to perceive
    scenario = HawkDoveScenario(graph_factory=lambda seed: nx.path_graph(3))
    players = [Player(player_id=f"p{i}", strategy=Rational()) for i in range(3)]
    rec = MetaRecorder()
    bf = NetworkXBattlefield(scenario=scenario, seed=5)
    bf.deploy(
        players, capacity=3, allocator=FixedAllocator(1), steps=1, realisations=1, recorder=rec
    )

    actions = {
        r.action[0] if isinstance(r.action, list) else r.action
        for r in rec.generation_view().all_player_records()
    }
    assert actions <= {Action.HAWK, Action.DOVE}
