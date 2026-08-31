"""
Hawk-Dove strategies, implementing evoploy.core.strategy.Strategy.

AlwaysHawk / AlwaysDove / RandomChoice ignore the environment entirely
(requires_perception = False), so adapters skip Environment.perceive() for
them. Rational needs perception -- it best-responds to the observed
neighbor hawk-rate.
"""

from __future__ import annotations

import random

from evoploy.core.strategy import Strategy
from evoploy.games.hawk_dove_game import Action, expected_payoff


class AlwaysHawk(Strategy):
    requires_perception = False

    def estimate_utility(self, perception, traits, history) -> float:
        return 0.0

    def decide(self, perception, traits, history) -> Action:
        return Action.HAWK


class AlwaysDove(Strategy):
    requires_perception = False

    def estimate_utility(self, perception, traits, history) -> float:
        return 0.0

    def decide(self, perception, traits, history) -> Action:
        return Action.DOVE


class RandomChoice(Strategy):
    """Plays Hawk with fixed probability p, regardless of the environment."""

    requires_perception = False

    def __init__(self, p: float = 0.5):
        self.p = p

    def estimate_utility(self, perception, traits, history) -> float:
        return 0.0

    def decide(self, perception, traits, history) -> Action:
        return Action.HAWK if random.random() < self.p else Action.DOVE

    def mutate(self, rng: random.Random) -> None:
        self.p = min(1.0, max(0.0, self.p + rng.gauss(0, 0.03)))


class Rational(Strategy):
    """
    Best-responds to the estimated hawk-rate among its neighbors (perceived
    from the prior realisation this generation). Falls back to a coin flip
    when perception is unavailable (e.g. the very first realisation).
    """

    requires_perception = True

    def estimate_utility(self, perception, traits, history) -> float:
        hawk_rate = perception.get("neighbor_hawk_rate", 0.5)
        return max(
            expected_payoff(Action.HAWK, hawk_rate),
            expected_payoff(Action.DOVE, hawk_rate),
        )

    def decide(self, perception, traits, history) -> Action:
        hawk_rate = perception.get("neighbor_hawk_rate")
        if hawk_rate is None:
            return Action.HAWK if random.random() < 0.5 else Action.DOVE
        hawk_ev = expected_payoff(Action.HAWK, hawk_rate)
        dove_ev = expected_payoff(Action.DOVE, hawk_rate)
        if hawk_ev > dove_ev:
            return Action.HAWK
        if dove_ev > hawk_ev:
            return Action.DOVE
        return Action.HAWK if random.random() < 0.5 else Action.DOVE
