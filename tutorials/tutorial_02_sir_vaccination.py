"""
TUTORIAL 2 -- SIR vaccination game on a lattice network, WITH Mesa
=================================================================

A case the generic Environment/Arbiter contract doesn't fit: vaccination
is a ONE-TIME commitment per generation (decided before the epidemic
runs), and the epidemic itself is a genuine multi-step Mesa simulation
(infection spread + recovery over many ticks), not a single round of
simultaneous claims.

Lesson: write a bespoke Battlefield subclass (SIRBattlefield) instead of
forcing the scenario through Environment/Arbiter. Battlefield.deploy() --
the generation/realisation seeding, allocator, and recorder-writing
orchestration -- is reused unchanged; only build_deployment/build_model/run
are scenario-specific.

Setup: 144 players (1 agent each) on a 12x12 periodic lattice (von Neumann
neighborhood, degree 4). 5 stochastic epidemic realisations per generation,
all against the SAME vaccination commitments for that generation.

Run:  python tutorials/tutorial_02_sir_vaccination.py
"""
from __future__ import annotations

import random

from evoploy.core.allocator import FixedAllocator
from evoploy.core.player import Player
from evoploy.core.population import Population
from evoploy.records.recorder import MetaRecorder
from evoploy.simulation import Simulation

from evoploy.adapters.sir_mesa_adapter import SIRBattlefield
from evoploy.games.sir_game import COST_INFECTION
from evoploy.scenarios.sir_lattice import SIRLatticeScenario
from evoploy.strategies.vaccination_strategies import (
    AntiVax,
    FreeRider,
    RationalVaccinator,
    RegularVaccinator,
)

LATTICE_ROWS = 12
LATTICE_COLS = 12
N_PLAYERS = LATTICE_ROWS * LATTICE_COLS       # 144, 1 agent per player
REALISATIONS_PER_GENERATION = 5
N_GENERATIONS = 20

STRATEGY_REGISTRY = [
    RegularVaccinator,
    AntiVax,
    lambda: FreeRider(threshold=0.5),
    RationalVaccinator,
]


def strategy_label(strategy) -> str:
    return type(strategy).__name__


def main() -> None:
    # Strategy-level coin-flips (FreeRider / RationalVaccinator tie-breaks)
    # use the stdlib `random` module; seed it for a fully reproducible run.
    # The Battlefield's own seed=7 already fixes the epidemic dynamics.
    random.seed(2024)

    players = [
        Player(player_id=f"player_{i:03d}", strategy=STRATEGY_REGISTRY[i % 4]())
        for i in range(N_PLAYERS)
    ]

    recorder = MetaRecorder()
    population = Population(
        players,
        recorder,
        strategy_registry=STRATEGY_REGISTRY,
        rng=random.Random(99),
        base_mutation_rate=0.02,
    )
    scenario = SIRLatticeScenario(rows=LATTICE_ROWS, cols=LATTICE_COLS)
    battlefield = SIRBattlefield(scenario=scenario, seed=7)

    sim = Simulation(
        population=population,
        battlefield=battlefield,
        allocator=FixedAllocator(instances_per_player=1),
        recorder=recorder,
        capacity=N_PLAYERS,
        steps_per_generation=1,               # ignored by SIRBattlefield -- epidemic runs to completion
        realisations_per_generation=REALISATIONS_PER_GENERATION,
    )

    print(f"{'gen':>3} | {'mean payoff':>11} | {'mean variance':>13} | {'infection rate':>14} | strategy mix")
    print("-" * 100)
    for generation in range(N_GENERATIONS):
        sim.run_generation()

        mean_payoff = sum(p.mean_payoff() for p in players) / N_PLAYERS
        mean_variance = sum(p.variance_payoff() for p in players) / N_PLAYERS
        infected_count = sum(
            1 for p in players for r in p.visible_history() if r.payoff <= -COST_INFECTION
        )
        total_records = sum(len(p.visible_history()) for p in players)
        infection_rate = infected_count / total_records if total_records else 0.0

        mix: dict[str, int] = {}
        for p in players:
            mix[strategy_label(p.strategy)] = mix.get(strategy_label(p.strategy), 0) + 1
        mix_str = ", ".join(f"{k}={v}" for k, v in sorted(mix.items()))
        print(f"{generation:>3} | {mean_payoff:>11.4f} | {mean_variance:>13.4f} | "
              f"{infection_rate:>13.2%} | {mix_str}")

    print("-" * 100)
    gv = recorder.generation_view()
    print(f"\nTotal player records archived: {len(gv.all_player_records())}")
    print(f"Total realisation logs archived: {len(gv.all_realisation_logs())}")


if __name__ == "__main__":
    main()
