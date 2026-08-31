"""
InstanceAllocator: decides how many independent agent-instances each
player gets in one deployment, given battlefield capacity >= number of
players. Three strategies: deterministic fixed count, uniform random
(min 1), and payoff-weighted random (min 1, weighted by the previous
generation's mean payoff).
"""
from __future__ import annotations

import random
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from evoploy.core.player import Player


class InstanceAllocator(ABC):
    @abstractmethod
    def allocate(self, players: list["Player"], capacity: int) -> dict:
        """Return {player_id: n_instances}. Implementations keep sum <= capacity."""
        raise NotImplementedError


class FixedAllocator(InstanceAllocator):
    """Deterministic: every player gets the same fixed count."""

    def __init__(self, instances_per_player: int = 1):
        self.instances_per_player = instances_per_player

    def allocate(self, players, capacity):
        n = self.instances_per_player
        if n * len(players) > capacity:
            raise ValueError(
                f"Fixed allocation ({n} x {len(players)} players) exceeds capacity ({capacity})"
            )
        return {p.id: n for p in players}


class UniformRandomAllocator(InstanceAllocator):
    """Random count per player, minimum 1, respecting total capacity."""

    def __init__(self, rng: random.Random | None = None):
        self.rng = rng or random.Random()

    def allocate(self, players, capacity):
        n_players = len(players)
        if capacity < n_players:
            raise ValueError(f"Capacity ({capacity}) below minimum 1-per-player ({n_players})")
        allocation = {p.id: 1 for p in players}
        ids = [p.id for p in players]
        for _ in range(capacity - n_players):
            allocation[self.rng.choice(ids)] += 1
        return allocation


class PayoffWeightedAllocator(InstanceAllocator):
    """
    Random count per player, minimum 1, with the probability of extra slots
    weighted by the previous generation's mean payoff.
    """

    def __init__(self, rng: random.Random | None = None, temperature: float = 1.0):
        self.rng = rng or random.Random()
        self.temperature = temperature

    def allocate(self, players, capacity):
        n_players = len(players)
        if capacity < n_players:
            raise ValueError(f"Capacity ({capacity}) below minimum 1-per-player ({n_players})")
        allocation = {p.id: 1 for p in players}
        ids = [p.id for p in players]
        weights = self._weights_from_last_generation(players)
        for _ in range(capacity - n_players):
            chosen = self.rng.choices(ids, weights=weights, k=1)[0]
            allocation[chosen] += 1
        return allocation

    def _weights_from_last_generation(self, players) -> list[float]:
        raw = []
        for p in players:
            history = p.payoff_history()
            raw.append(sum(history) / len(history) if history else 1.0)
        min_w = min(raw)
        shifted = [(w - min_w) + 1e-6 for w in raw]
        return [w ** (1.0 / self.temperature) for w in shifted]
