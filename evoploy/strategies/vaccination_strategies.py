"""
Vaccination strategies, implementing evoploy.core.strategy.Strategy.

These decide ONCE per generation (a "flu season" commitment), so decide()
here is called from SIRLatticeScenario.build_deployment() rather than from
an adapter's per-realisation perceive_and_decide phase.
"""

from __future__ import annotations

import random

from evoploy.core.strategy import Strategy
from evoploy.games.sir_game import Action, expected_cost


class RegularVaccinator(Strategy):
    requires_perception = False

    def estimate_utility(self, perception, traits, history) -> float:
        return 0.0

    def decide(self, perception, traits, history) -> Action:
        return Action.VACCINATE


class AntiVax(Strategy):
    requires_perception = False

    def estimate_utility(self, perception, traits, history) -> float:
        return 0.0

    def decide(self, perception, traits, history) -> Action:
        return Action.NO_VACCINATE


class FreeRider(Strategy):
    """Vaccinates only when neighbor vaccination coverage looks LOW."""

    requires_perception = True

    def __init__(self, threshold: float = 0.5):
        self.threshold = threshold

    def estimate_utility(self, perception, traits, history) -> float:
        return 0.0

    def decide(self, perception, traits, history) -> Action:
        neighbor_vax_rate = perception.get("neighbor_vax_rate")
        if neighbor_vax_rate is None:
            return Action.NO_VACCINATE if random.random() < 0.5 else Action.VACCINATE
        return Action.VACCINATE if neighbor_vax_rate < self.threshold else Action.NO_VACCINATE

    def mutate(self, rng: random.Random) -> None:
        self.threshold = min(1.0, max(0.0, self.threshold + rng.gauss(0, 0.03)))


class RationalVaccinator(Strategy):
    """
    Best-responds to perceived neighbor vaccination coverage by comparing
    the expected cost of vaccinating vs. not.
    """

    requires_perception = True

    def estimate_utility(self, perception, traits, history) -> float:
        neighbor_vax_rate = perception.get("neighbor_vax_rate", 0.5)
        return -min(
            expected_cost(Action.VACCINATE, neighbor_vax_rate),
            expected_cost(Action.NO_VACCINATE, neighbor_vax_rate),
        )

    def decide(self, perception, traits, history) -> Action:
        neighbor_vax_rate = perception.get("neighbor_vax_rate", 0.5)
        cost_vax = expected_cost(Action.VACCINATE, neighbor_vax_rate)
        cost_novax = expected_cost(Action.NO_VACCINATE, neighbor_vax_rate)
        if cost_vax < cost_novax:
            return Action.VACCINATE
        if cost_novax < cost_vax:
            return Action.NO_VACCINATE
        return Action.VACCINATE if random.random() < 0.5 else Action.NO_VACCINATE
