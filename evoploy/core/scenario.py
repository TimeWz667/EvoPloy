"""
Scenario / Environment / Arbiter: the pluggable "rules of the game" layer.

Environment is deliberately decoupled from any execution backend -- it
receives a plain random.Random, never a Mesa model -- so Battlefield
adapters can be swapped without touching scenario code. Adapters only
manage scheduling/execution and emit raw game statistics; utility/fitness
calculation happens outside, in Player/Population.
"""
from __future__ import annotations

import random
from abc import ABC, abstractmethod
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from evoploy.core.deployment import DeploymentSpec, AgentPlacement
    from evoploy.core.player import Player


class Environment(ABC):
    """Shared world state. Scenario-specific; no execution-backend dependency."""

    @abstractmethod
    def advance(self, aggregated_actions: dict) -> None:
        """Mutate world state given all players' aggregated actions this step."""
        raise NotImplementedError

    def is_terminal(self) -> bool:
        """Optional early-stop condition."""
        return False

    def perceive(self, placement: "AgentPlacement") -> dict:
        """What a given agent can observe. Called only if strategy.requires_perception."""
        return {}

    def stats(self) -> dict:
        """Raw game statistics only (NOT payoff/utility) -- consumed by RealisationLog."""
        return {}


class Arbiter(ABC):
    """Converts submitted actions + environment state into per-player payoff each step."""

    @abstractmethod
    def submit_claim(self, player_id: str, action: Any) -> None:
        raise NotImplementedError

    @abstractmethod
    def resolve(self, environment: Environment) -> dict:
        """Returns the aggregated info the Environment needs to advance()."""
        raise NotImplementedError

    @abstractmethod
    def payoff_for(self, player_id: str, environment: Environment) -> float:
        raise NotImplementedError


class Scenario(ABC):
    """Factory/bundle: produces Deployment, Environment, and Arbiter for a run."""

    @abstractmethod
    def build_deployment(
        self,
        player_agent_specs: list[tuple["Player", int]],
        capacity: int,
        seed: int | None,
    ) -> "DeploymentSpec":
        """Called ONCE per generation. Performance-neutral placement."""
        raise NotImplementedError

    @abstractmethod
    def build_environment(self, deployment: "DeploymentSpec", rng: random.Random) -> Environment:
        """
        Called once PER REALISATION. Rebuilds environment state from the
        fixed deployment using an RNG seeded from the shared generation seed
        (identical starting state every realisation).
        """
        raise NotImplementedError

    @abstractmethod
    def build_arbiter(self) -> Arbiter:
        raise NotImplementedError
