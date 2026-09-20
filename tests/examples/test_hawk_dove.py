"""Coverage for the Hawk-Dove example: game, strategies, and scenario."""

from __future__ import annotations

import random

import networkx as nx
import pytest

from evoploy.adapters.networkx_adapter import NetworkXBattlefield
from evoploy.core.allocator import FixedAllocator
from evoploy.core.deployment import AgentPlacement
from evoploy.core.player import Player
from evoploy.examples import hawk_dove as hd
from evoploy.examples.hawk_dove import (
    Action,
    AlwaysDove,
    AlwaysHawk,
    HawkDoveArbiter,
    HawkDoveEnvironment,
    HawkDoveScenario,
    RandomChoice,
    Rational,
    V,
)
from evoploy.records.recorder import MetaRecorder

RNG = random.Random(0)


# --------------------------------------------------------------------- game
def test_payoff_table_symmetry_and_values():
    assert hd.hawk_dove_payoff(Action.HAWK, Action.DOVE) == (hd.V, 0.0)
    assert hd.hawk_dove_payoff(Action.DOVE, Action.HAWK) == (0.0, hd.V)
    assert hd.hawk_dove_payoff(Action.DOVE, Action.DOVE) == (hd.V / 2, hd.V / 2)
    assert hd.hawk_dove_payoff(Action.HAWK, Action.HAWK) == ((hd.V - hd.C) / 2, (hd.V - hd.C) / 2)


@pytest.mark.parametrize("rate", [0.0, 0.5, 1.0])
def test_expected_payoff_matches_manual_mix(rate):
    manual = (
        rate * hd.hawk_dove_payoff(Action.HAWK, Action.HAWK)[0]
        + (1 - rate) * hd.hawk_dove_payoff(Action.HAWK, Action.DOVE)[0]
    )
    assert hd.expected_payoff(Action.HAWK, rate) == pytest.approx(manual)


# --------------------------------------------------------------- strategies
def test_always_hawk_and_dove():
    assert AlwaysHawk().decide({}, {}, []) is Action.HAWK
    assert AlwaysDove().decide({}, {}, []) is Action.DOVE
    assert AlwaysHawk().estimate_utility({}, {}, []) == 0.0
    assert AlwaysDove().estimate_utility({}, {}, []) == 0.0


def test_random_choice_bounds_and_mutation():
    assert RandomChoice(p=1.0).decide({}, {}, []) is Action.HAWK
    assert RandomChoice(p=0.0).decide({}, {}, []) is Action.DOVE
    assert RandomChoice(p=0.5).estimate_utility({}, {}, []) == 0.0

    s = RandomChoice(p=0.5)
    for _ in range(200):
        s.mutate(RNG)
        assert 0.0 <= s.p <= 1.0


def test_rational_best_responds_and_falls_back():
    r = Rational()
    assert r.decide({"neighbor_hawk_rate": 0.0}, {}, []) is Action.HAWK  # dove-heavy -> hawk
    assert r.decide({"neighbor_hawk_rate": 1.0}, {}, []) is Action.DOVE  # hawk-heavy -> dove
    assert r.decide({}, {}, []) in (Action.HAWK, Action.DOVE)  # no perception -> coin flip
    assert r.estimate_utility({"neighbor_hawk_rate": 0.5}, {}, []) > 0.0


def test_rational_tie_break_at_half():
    # Hawk and Dove have equal expected payoff exactly at hawk_rate == 0.5
    outcomes = {Rational().decide({"neighbor_hawk_rate": 0.5}, {}, []) for _ in range(50)}
    assert outcomes <= {Action.HAWK, Action.DOVE}


# ----------------------------------------------------------- environment/arbiter
def test_environment_stats_empty_before_any_round():
    env = HawkDoveEnvironment(last_action_ref={})
    assert env.stats() == {}
    assert env.perceive(AgentPlacement("a", 0, 0, neighbor_ids=[1, 2])) == {}


def test_environment_perceive_and_stats_after_advance():
    env = HawkDoveEnvironment(last_action_ref={})
    env.advance({0: Action.HAWK, 1: Action.DOVE, 2: Action.HAWK})
    assert env.stats()["hawk_rate"] == pytest.approx(2 / 3)
    assert env.perceive(AgentPlacement("a", 0, 99, neighbor_ids=[0, 1])) == {
        "neighbor_hawk_rate": 0.5
    }


def test_arbiter_skips_edges_with_a_missing_claim():
    graph = nx.path_graph(4)  # nodes 0-1-2-3
    arbiter = HawkDoveArbiter(graph)
    arbiter.submit_claim(0, Action.HAWK)
    arbiter.submit_claim(1, Action.DOVE)
    # nodes 2 and 3 never submit -> edges (1,2) and (2,3) are skipped
    arbiter.resolve(environment=None)
    assert arbiter.payoff_for(0, None) == V  # from the one resolved edge (0,1)
    assert arbiter.payoff_for(3, None) == 0.0  # unclaimed node earns nothing


# ------------------------------------------------------------- integration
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
