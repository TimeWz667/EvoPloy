"""Coverage for the Simulation orchestrator."""

from __future__ import annotations

import networkx as nx

from evoploy.adapters.networkx_adapter import NetworkXBattlefield
from evoploy.core.allocator import FixedAllocator
from evoploy.core.player import Player
from evoploy.core.population import Population
from evoploy.records.recorder import MetaRecorder
from evoploy.scenarios.hawk_dove import HawkDoveScenario
from evoploy.simulation import Simulation
from evoploy.strategies.hawk_dove_strategies import AlwaysDove, AlwaysHawk


def _sim():
    players = [
        Player(player_id=f"p{i}", strategy=(AlwaysHawk if i % 2 else AlwaysDove)())
        for i in range(6)
    ]
    recorder = MetaRecorder()
    population = Population(players, recorder)
    scenario = HawkDoveScenario(graph_factory=lambda s: nx.path_graph(6))
    battlefield = NetworkXBattlefield(scenario=scenario, seed=1)
    sim = Simulation(
        population,
        battlefield,
        FixedAllocator(1),
        recorder,
        capacity=6,
        steps_per_generation=1,
        realisations_per_generation=2,
    )
    return sim, players, recorder


def test_run_generation_advances_players_once():
    sim, players, _ = _sim()
    sim.run_generation()
    assert all(p.generation == 1 for p in players)


def test_run_drives_multiple_generations():
    sim, players, recorder = _sim()
    sim.run(generations=3)
    assert all(p.generation == 3 for p in players)
    # 6 players x 2 realisations x 3 generations
    assert len(recorder.generation_view().all_player_records()) == 36
    assert len(recorder.generation_view().all_realisation_logs()) == 6
