"""
Strategy: the decision-making unit attached to a Player. Persists across
all generations -- evolution mutates/selects Strategy instances, but the
object's lineage is what's heritable, not per-generation state.
"""
from __future__ import annotations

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
        return None
