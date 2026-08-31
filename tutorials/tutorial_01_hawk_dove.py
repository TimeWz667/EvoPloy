"""
TUTORIAL 1 -- Hawk-Dove on a Watts-Strogatz network, WITHOUT Mesa
=================================================================

End-to-end use of the ``evoploy`` package:

  1. Actions/payoffs + strategies (games + strategies subpackages)
  2. A Scenario that builds a fixed network deployment each generation
  3. A Battlefield backend -- here NetworkXBattlefield (no ABM framework)
  4. Players + a MetaRecorder, run via Battlefield.deploy()
  5. The built-in Population operator to evolve the cohort, and
     GenerationView to read results back

Setup: 100 players x 2 agent-instances = 200 agents on a Watts-Strogatz
small-world network (k=4, p=0.05). 5 realisations per generation against
the same fixed network.

Run:  python tutorials/tutorial_01_hawk_dove.py
"""
from __future__ import annotations

import random

import networkx as nx

from evoploy.core.allocator import FixedAllocator
from evoploy.core.player import Player
from evoploy.core.population import Population
from evoploy.records.recorder import MetaRecorder
from evoploy.simulation import Simulation

from evoploy.adapters.networkx_adapter import NetworkXBattlefield
from evoploy.games.hawk_dove_game import C, V
from evoploy.scenarios.hawk_dove import HawkDoveScenario
from evoploy.strategies.hawk_dove_strategies import (
    AlwaysDove,
    AlwaysHawk,
    RandomChoice,
    Rational,
)

N_PLAYERS = 100
AGENTS_PER_PLAYER = 2
N_AGENTS = N_PLAYERS * AGENTS_PER_PLAYER      # 200 -- battlefield capacity
WS_DEGREE = 4
WS_REWIRE_P = 0.05
REALISATIONS_PER_GENERATION = 5
N_GENERATIONS = 20

# Zero-arg factories: used both to seed the population and, by the default
# Population operator, to re-seed a slot on mutation.
STRATEGY_REGISTRY = [AlwaysHawk, AlwaysDove, lambda: RandomChoice(p=0.5), Rational]


def watts_strogatz_factory(seed: int) -> nx.Graph:
    return nx.watts_strogatz_graph(n=N_AGENTS, k=WS_DEGREE, p=WS_REWIRE_P, seed=seed)


def strategy_label(strategy) -> str:
    return type(strategy).__name__


def main() -> None:
    # Strategy-level coin-flips (RandomChoice, Rational tie-breaks) use the
    # stdlib `random` module; seed it for a fully reproducible run. The
    # Battlefield's own seed=42 already fixes layout / scheduling / dynamics.
    random.seed(2024)

    players = [
        Player(player_id=f"player_{i:03d}", strategy=STRATEGY_REGISTRY[i % 4]())
        for i in range(N_PLAYERS)
    ]

    recorder = MetaRecorder()                 # in-memory; pass backend=SQLiteBackend(...) to persist
    population = Population(
        players,
        recorder,
        strategy_registry=STRATEGY_REGISTRY,  # enables the default Moran-style operator
        rng=random.Random(123),
        base_mutation_rate=0.02,
    )
    scenario = HawkDoveScenario(graph_factory=watts_strogatz_factory)
    battlefield = NetworkXBattlefield(scenario=scenario, seed=42)

    sim = Simulation(
        population=population,
        battlefield=battlefield,
        allocator=FixedAllocator(instances_per_player=AGENTS_PER_PLAYER),
        recorder=recorder,
        capacity=N_AGENTS,
        steps_per_generation=1,
        realisations_per_generation=REALISATIONS_PER_GENERATION,
    )

    print(f"{'gen':>3} | {'mean payoff':>11} | {'mean variance':>13} | strategy mix")
    print("-" * 90)
    for generation in range(N_GENERATIONS):
        # deploy() builds one DeploymentSpec, runs 5 realisations against it,
        # writes every PlayerRecord + RealisationLog; then advance_generation()
        # rolls memory forward and runs selection/mutation.
        sim.run_generation()

        mean_payoff = sum(p.mean_payoff() for p in players) / N_PLAYERS
        mean_variance = sum(p.variance_payoff() for p in players) / N_PLAYERS
        mix: dict[str, int] = {}
        for p in players:
            mix[strategy_label(p.strategy)] = mix.get(strategy_label(p.strategy), 0) + 1
        mix_str = ", ".join(f"{k}={v}" for k, v in sorted(mix.items()))
        print(f"{generation:>3} | {mean_payoff:>11.4f} | {mean_variance:>13.4f} | {mix_str}")

    print("-" * 90)
    print(f"Analytical ESS hawk probability (V/C): {V / C:.4f}")

    gv = recorder.generation_view()
    print(f"\nTotal player records archived: {len(gv.all_player_records())}")
    print(f"Total realisation logs archived: {len(gv.all_realisation_logs())}")


if __name__ == "__main__":
    main()
