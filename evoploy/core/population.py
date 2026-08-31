"""
Population: owns the full cohort of Players and the MetaRecorder for the
run. Performs cross-generation bookkeeping (aggregation, adaptive mutation
rate) via the record views -- never exposed to Strategy.decide() -- and
runs the evolutionary step in advance_generation().

The default select_and_mutate() is fitness-proportionate ("Moran-style")
imitation with mutation. It only fires when a strategy_registry is
supplied; otherwise Population is a passive container and the caller
evolves the population however it likes.
"""

from __future__ import annotations

import copy
import random
import statistics
from collections.abc import Callable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from evoploy.core.player import Player
    from evoploy.core.strategy import Strategy
    from evoploy.records.recorder import MetaRecorder

_EPS = 1e-6


class Population:
    def __init__(
        self,
        players: list[Player],
        recorder: MetaRecorder,
        strategy_registry: list[Callable[[], Strategy]] | None = None,
        rng: random.Random | None = None,
        base_mutation_rate: float = 0.02,
    ):
        self.players = players
        self.recorder = recorder
        self.strategy_registry = strategy_registry
        self.rng = rng or random.Random()
        self.base_mutation_rate = base_mutation_rate

    # ------------------------------------------------------------- aggregation
    def aggregate(self, generation: int) -> dict:
        """
        {player_id: {"mean_payoff", "variance", "n"}} for the given generation,
        computed from the full archive via GenerationView.
        """
        gv = self.recorder.generation_view()
        by_player: dict[str, list[float]] = {}
        for rec in gv.generation_records(generation):
            by_player.setdefault(rec.player_id, []).append(rec.utility)

        summary = {}
        for player_id, payoffs in by_player.items():
            summary[player_id] = {
                "mean_payoff": sum(payoffs) / len(payoffs),
                "variance": statistics.pvariance(payoffs) if len(payoffs) > 1 else 0.0,
                "n": len(payoffs),
            }
        return summary

    def multi_generation_trend(self, player: Player, window: int = 5) -> dict:
        """
        Least-squares slope ("trend") and stdev ("volatility") of the
        player's per-generation mean payoff over the last ``window``
        completed generations.
        """
        pv = self.recorder.player_view(player.id)
        per_gen: dict[int, list[float]] = {}
        for rec in pv.own_records():
            per_gen.setdefault(rec.generation, []).append(rec.utility)

        if not per_gen:
            return {"trend": 0.0, "volatility": 0.0}

        gens = sorted(per_gen)[-window:]
        means = [sum(per_gen[g]) / len(per_gen[g]) for g in gens]
        volatility = statistics.pstdev(means) if len(means) > 1 else 0.0
        trend = _slope(list(range(len(means))), means) if len(means) > 1 else 0.0
        return {"trend": trend, "volatility": volatility}

    def adapt_mutation_rate(self, player: Player, base_rate: float) -> float:
        """Raise the mutation rate for players on a declining / volatile streak."""
        signal = self.multi_generation_trend(player)
        factor = 1.0 + max(0.0, -signal["trend"]) + signal["volatility"]
        return min(base_rate * factor, 5.0 * base_rate)

    # ------------------------------------------------------------- evolution
    def select_and_mutate(self) -> None:
        """
        Default operator: fitness-proportionate imitation with mutation.
        No-op when no strategy_registry was supplied.
        """
        if not self.strategy_registry:
            return

        payoffs = [p.mean_payoff() for p in self.players]
        min_payoff = min(payoffs)
        weights = [(pf - min_payoff) + _EPS for pf in payoffs]

        new_strategies: list[Strategy] = []
        for player in self.players:
            rate = self.adapt_mutation_rate(player, self.base_mutation_rate)
            if self.rng.random() < rate:
                new_strategies.append(self.rng.choice(self.strategy_registry)())
            else:
                role_model = self.rng.choices(self.players, weights=weights, k=1)[0]
                clone = copy.deepcopy(role_model.strategy)
                clone.mutate(self.rng)
                new_strategies.append(clone)

        for player, strategy in zip(self.players, new_strategies, strict=True):
            player.strategy = strategy

    def advance_generation(self) -> None:
        """Roll every player's short-term memory forward, then run selection."""
        for player in self.players:
            player.advance_generation()
        self.select_and_mutate()


def _slope(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    denom = sum((x - mean_x) ** 2 for x in xs)
    if denom == 0:
        return 0.0
    return sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys, strict=True)) / denom
