"""
TUTORIAL 3 -- Managing information flow in the SIR vaccination game
=====================================================================

Extends Tutorial 2 (SIR vaccination) by (a) adding `LogitVaccinator` -- the
multinomial-logit discrete-choice strategy from `evoploy.core.strategy` --
to the strategy mix, and (b) making explicit the three separate tiers of
information that exist in every EvoPloy simulation, and who is allowed to
see what:

  PERSONAL   -- a single player's own traits + its own visible_history().
                Strategy.decide(perception, traits, history) receives this
                directly. No other player, and no aggregate reporting code,
                sees it. In this example `traits` is unused (every SIR
                strategy is passed an empty dict) -- it exists in the
                Strategy contract for games that DO need per-player static
                attributes (e.g. risk aversion, income), just not this one.

  NEIGHBOUR  -- the `perception` dict handed to Strategy.decide(). For SIR
                it is built once per generation by
                SIRLatticeScenario.build_deployment() (evoploy/examples/
                sir.py) as `neighbor_vax_rate`: the fraction of a player's
                immediate lattice neighbors who vaccinated LAST generation.
                It is local (only graph neighbors, never the whole
                population) and lagged by exactly one generation --
                symmetric with `history`, which is also last-generation-only.

                Note a SIR-specific wrinkle: the generic per-realisation
                Environment/Arbiter path (used by Tutorial 1's
                NetworkXBattlefield) skips computing perception entirely
                when `Strategy.requires_perception` is False ("lazy
                perception"). SIRLatticeScenario is a bespoke, once-per-
                generation helper -- it always computes the neighbour
                perception dict unconditionally, because it's cheap here,
                and simply relies on `perception.get(...)` in strategies
                that don't need it (RegularVaccinator/AntiVax never read
                it at all).

  BATTLEFIELD -- population-wide aggregates: infection rate, mean payoff,
                variance, strategy mix. These are only ever visible OUTSIDE
                the Strategy layer -- to this tutorial's own reporting
                loop, or to anyone querying MetaRecorder.generation_view()
                after the fact. No `Strategy.decide()` call anywhere in the
                framework ever receives a population-wide statistic; each
                player only ever sees its own history plus its immediate
                neighbours' recent behaviour. That boundary is deliberate:
                it keeps agents boundedly/locally rational instead of
                omniscient.

To make the NEIGHBOUR and PERSONAL tiers visible at runtime (they normally
disappear inside Strategy.decide()), this tutorial wraps one player's
strategy in `ObservingStrategy`, a thin decorator that records exactly the
(perception, traits, history) it was called with -- without touching the
framework or the SIR example at all.

Run:  python tutorials/tutorial_03_sir_information_flow.py
"""
from __future__ import annotations

import random

from evoploy.core.allocator import FixedAllocator
from evoploy.core.player import Player
from evoploy.core.population import Population
from evoploy.core.strategy import Strategy
from evoploy.examples.sir import (
    COST_INFECTION,
    AntiVax,
    FreeRider,
    LogitVaccinator,
    RationalVaccinator,
    RegularVaccinator,
    SIRBattlefield,
    SIRLatticeScenario,
)
from evoploy.records.recorder import MetaRecorder
from evoploy.simulation import Simulation

LATTICE_ROWS = 12
LATTICE_COLS = 12
N_PLAYERS = LATTICE_ROWS * LATTICE_COLS       # 144, 1 agent per player
REALISATIONS_PER_GENERATION = 5
N_GENERATIONS = 20
OBSERVED_PLAYER_ID = "player_000"

STRATEGY_REGISTRY = [
    RegularVaccinator,
    AntiVax,
    lambda: FreeRider(threshold=0.5),
    RationalVaccinator,
    LogitVaccinator,   # probabilistic (softmax) counterpart to RationalVaccinator
]


class ObservingStrategy(Strategy):
    """
    Wraps another Strategy and records the exact (perception, traits,
    history) it was last called with -- i.e. the PERSONAL (traits, history)
    and NEIGHBOUR (perception) information that flowed into one decision.

    This is a pure decorator: it delegates every call to `inner` unchanged
    and never affects the simulation's outcome. It's a pattern you can drop
    onto any Strategy to inspect what it actually sees, without modifying
    the framework or the strategy itself.
    """

    def __init__(self, inner: Strategy):
        self.inner = inner
        self.requires_perception = inner.requires_perception
        self.last_perception: dict | None = None
        self.last_traits: dict | None = None
        self.last_history_len: int = 0

    def estimate_utility(self, perception, traits, history) -> float:
        return self.inner.estimate_utility(perception, traits, history)

    def decide(self, perception, traits, history):
        self.last_perception = dict(perception)
        self.last_traits = dict(traits)
        self.last_history_len = len(history)
        return self.inner.decide(perception, traits, history)

    def mutate(self, rng: random.Random) -> None:
        self.inner.mutate(rng)


def strategy_label(strategy) -> str:
    inner = getattr(strategy, "inner", strategy)
    return type(inner).__name__


def main() -> None:
    # Strategy-level coin-flips (FreeRider / RationalVaccinator tie-breaks,
    # LogitVaccinator's softmax draw) use the stdlib `random` module; seed it
    # for a fully reproducible run. The Battlefield's own seed=7 already
    # fixes the epidemic dynamics.
    random.seed(2024)

    players = [
        Player(player_id=f"player_{i:03d}", strategy=STRATEGY_REGISTRY[i % 5]())
        for i in range(N_PLAYERS)
    ]
    observed_player = next(p for p in players if p.id == OBSERVED_PLAYER_ID)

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

    print(f"Observing {OBSERVED_PLAYER_ID} "
          f"(starts as {type(observed_player.strategy).__name__})\n")
    header = (
        f"{'gen':>3} | {'BATTLEFIELD infect%':>19} | {'BATTLEFIELD mean payoff':>23} | "
        f"{'NEIGHBOUR vax-rate':>18} | {'PERSONAL history len':>21} | {'PERSONAL strategy':>18}"
    )
    print(header)
    print("-" * len(header))
    for generation in range(N_GENERATIONS):
        # Evolution (Population.select_and_mutate, run at the end of the
        # previous run_generation()) reassigns EVERY player's `.strategy`
        # attribute to a brand-new object each generation -- so any wrapper
        # placed on it is discarded. Re-wrap the observed player's CURRENT
        # strategy fresh, every generation, right before it's used to decide.
        current = observed_player.strategy
        current = getattr(current, "inner", current)  # unwrap, in case this
        # generation's strategy is itself a clone of a previously-observed
        # (already-wrapped) role model -- keeps wrapping depth at exactly 1.
        observer = ObservingStrategy(current)
        observed_player.strategy = observer

        sim.run_generation()

        # --- BATTLEFIELD tier: population-wide aggregates. No strategy ever
        # sees these numbers; only this reporting loop / the recorder does.
        mean_payoff = sum(p.mean_payoff() for p in players) / N_PLAYERS
        infected_count = sum(
            1 for p in players for r in p.visible_history() if r.payoff <= -COST_INFECTION
        )
        total_records = sum(len(p.visible_history()) for p in players)
        infection_rate = infected_count / total_records if total_records else 0.0

        # --- NEIGHBOUR tier: the perception dict our observed player's
        # decide() was actually called with this generation (one generation
        # lagged, local to its lattice neighbours only).
        neighbour_info = observer.last_perception or {}
        neighbour_str = f"{neighbour_info.get('neighbor_vax_rate', float('nan')):.2f}"

        # --- PERSONAL tier: the observed player's own traits + history.
        # Never shared with any other player or with the battlefield stats.
        personal_len = observer.last_history_len

        print(
            f"{generation:>3} | {infection_rate:>18.2%} | {mean_payoff:>23.4f} | "
            f"{neighbour_str:>18} | {personal_len:>21} | {strategy_label(observer):>18}"
        )

    print("-" * len(header))
    gv = recorder.generation_view()
    print(f"\nTotal player records archived: {len(gv.all_player_records())}")
    print(f"Total realisation logs archived: {len(gv.all_realisation_logs())}")
    print(
        f"\n{OBSERVED_PLAYER_ID} ended as {strategy_label(observer)} "
        f"(mean payoff {observed_player.mean_payoff():.4f})"
    )


if __name__ == "__main__":
    main()
