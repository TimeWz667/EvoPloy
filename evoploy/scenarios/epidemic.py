"""
EpidemicScenario: a small reference scenario showing how to plug the
Scenario/Environment/Arbiter interfaces into a disease-outbreak setting
where players compete for a shared, scarce resource (e.g. vaccine doses)
while embedded in the same environment instance.

Kept intentionally simple -- a template for new scenarios, not a
research-grade epidemic model.
"""

from __future__ import annotations

import random

from evoploy.core.deployment import AgentPlacement, DeploymentSpec
from evoploy.core.scenario import Arbiter, Environment, Scenario


class EpidemicEnvironment(Environment):
    """A textbook discrete SIR update over shared compartments."""

    def __init__(self, config: dict, rng: random.Random):
        self.rng = rng
        self.resource_pool: float = float(config.get("initial_resources", 0.0))
        population = int(config["population"])
        initial_infected = int(config.get("initial_infected", 1))
        self.compartments = {
            "S": population - initial_infected,
            "I": initial_infected,
            "R": 0,
        }
        self.beta = float(config.get("beta", 0.3))
        self.gamma = float(config.get("gamma", 0.2))

    def _population(self) -> int:
        return sum(self.compartments.values())

    def _stochastic_round(self, x: float) -> int:
        """Round to int, carrying the fractional part as a probability."""
        base = int(x)
        return base + (1 if self.rng.random() < (x - base) else 0)

    def advance(self, aggregated_actions: dict) -> None:
        granted = aggregated_actions.get("total_granted", 0.0)
        self.resource_pool = max(0.0, self.resource_pool - granted)

        s, i = self.compartments["S"], self.compartments["I"]
        n = self._population() or 1
        # doses granted this step move people straight S -> R (immunised)
        immunised = min(s, self._stochastic_round(granted))
        s -= immunised
        self.compartments["R"] += immunised

        new_infections = min(s, self._stochastic_round(self.beta * s * i / n))
        recoveries = min(i, self._stochastic_round(self.gamma * i))
        self.compartments["S"] = s - new_infections
        self.compartments["I"] = i + new_infections - recoveries
        self.compartments["R"] += recoveries

    def is_terminal(self) -> bool:
        return self.compartments["I"] == 0

    def perceive(self, placement: AgentPlacement) -> dict:
        n = self._population() or 1
        return {
            "infected_fraction": self.compartments["I"] / n,
            "resource_pool": self.resource_pool,
        }

    def stats(self) -> dict:
        return {
            "compartments": dict(self.compartments),
            "resource_pool": self.resource_pool,
        }


class ProportionalArbiter(Arbiter):
    """Splits the scarce resource pool proportionally to claim size."""

    def __init__(self):
        self._claims: dict = {}
        self._grants: dict = {}

    def submit_claim(self, player_id, action) -> None:
        self._claims[player_id] = max(0.0, float(action))

    def resolve(self, environment: EpidemicEnvironment) -> dict:
        total_claimed = sum(self._claims.values())
        pool = environment.resource_pool
        self._grants = {}
        if total_claimed <= 0 or pool <= 0:
            granted_total = 0.0
        elif total_claimed <= pool:
            self._grants = dict(self._claims)
            granted_total = total_claimed
        else:
            scale = pool / total_claimed
            self._grants = {pid: c * scale for pid, c in self._claims.items()}
            granted_total = pool
        self._claims = {}
        return {"total_granted": granted_total}

    def payoff_for(self, player_id, environment: EpidemicEnvironment) -> float:
        # protective value of secured doses, net of a small claiming cost
        grant = self._grants.get(player_id, 0.0)
        return grant - 0.1 * grant


class EpidemicScenario(Scenario):
    def __init__(self, config: dict):
        self.config = config

    def build_deployment(self, player_agent_specs, capacity, seed=None) -> DeploymentSpec:
        placements: list[AgentPlacement] = []
        idx = 0
        for player, n_instances in player_agent_specs:
            for i in range(n_instances):
                placements.append(
                    AgentPlacement(
                        player_id=player.id,
                        instance_index=i,
                        location=idx,
                        neighbor_ids=[],
                    )
                )
                idx += 1
        return DeploymentSpec(
            placements=placements,
            initial_resources={"doses": self.config.get("initial_resources", 0.0)},
            layout_seed=seed,
        )

    def build_environment(
        self, deployment: DeploymentSpec, rng: random.Random
    ) -> EpidemicEnvironment:
        return EpidemicEnvironment(self.config, rng)

    def build_arbiter(self) -> ProportionalArbiter:
        return ProportionalArbiter()
