"""
Strategy: the decision-making unit attached to a Player. Persists across
all generations -- evolution mutates/selects Strategy instances, but the
object's lineage is what's heritable, not per-generation state.
"""

from __future__ import annotations

import math
import random
from abc import ABC, abstractmethod
from typing import Any


class Strategy(ABC):
    # Strategies opt OUT if they never read environment state -- keeps
    # perception lazy (adapters skip calling Environment.perceive()).
    requires_perception: bool = True

    @abstractmethod
    def estimate_utility(self, perception: dict, traits: dict, history: list) -> float:
        """
        Ex-ante utility estimate, used only for the agent's own reasoning
        (never the scored payoff). May be a no-op returning 0.0.
        """
        raise NotImplementedError

    @abstractmethod
    def decide(self, perception: dict, traits: dict, history: list) -> Any:
        """
        Choose an action given (possibly empty) perception, traits, and
        history restricted to player.visible_history() -- last generation only.
        """
        raise NotImplementedError

    def mutate(self, rng: random.Random) -> None:
        """
        Optional in-place mutation hook used by the default evolutionary
        operator (Population.select_and_mutate). Base implementation is a
        no-op; parametrised strategies override it to jitter their params.
        """
        return


class DiscreteChoiceStrategy(Strategy):
    """
    Multinomial-logit strategy: a discrete-choice / random-utility model.

    Subclasses supply, per decision, the finite set of feasible alternatives
    and a named feature vector for each via ``alternative_features``.
    Utility is linear in evolvable coefficients: V_i = sum_k beta[k] *
    features_i[k]. The choice is drawn from the softmax distribution over
    V_i (utility maximisation with i.i.d. type-I extreme value noise)
    instead of deterministic argmax, so a lower-utility alternative can
    still be picked, with probability shrinking as the utility gap widens.

    ``beta``'s key set is fixed at construction (subclasses must supply a
    complete default covering every feature name they ever produce);
    ``mutate`` only jitters existing coefficients, it never adds new ones.
    """

    def __init__(self, beta: dict[str, float], mutation_sigma: float = 0.1):
        self.beta = dict(beta)
        self.mutation_sigma = mutation_sigma

    @abstractmethod
    def alternative_features(
        self, perception: dict, traits: dict, history: list
    ) -> dict[Any, dict[str, float]]:
        """Map each feasible alternative this decision to its named feature values."""
        raise NotImplementedError

    def _utility(self, features: dict[str, float]) -> float:
        return sum(self.beta.get(name, 0.0) * value for name, value in features.items())

    def estimate_utility(self, perception: dict, traits: dict, history: list) -> float:
        utilities = [
            self._utility(f)
            for f in self.alternative_features(perception, traits, history).values()
        ]
        top = max(utilities)
        # log-sum-exp "inclusive value": expected utility of the logit choice
        return top + math.log(sum(math.exp(u - top) for u in utilities))

    def decide(self, perception: dict, traits: dict, history: list) -> Any:
        features_by_alt = self.alternative_features(perception, traits, history)
        alternatives = list(features_by_alt.keys())
        utilities = [self._utility(features_by_alt[a]) for a in alternatives]
        top = max(utilities)
        weights = [math.exp(u - top) for u in utilities]
        return random.choices(alternatives, weights=weights, k=1)[0]

    def mutate(self, rng: random.Random) -> None:
        for name in self.beta:
            self.beta[name] += rng.gauss(0, self.mutation_sigma)
