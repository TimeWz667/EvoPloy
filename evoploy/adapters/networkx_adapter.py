"""
NetworkXBattlefield: a Battlefield backend that does NOT use Mesa. Built
directly on the same Scenario/Environment/Arbiter contract as
MesaBattlefield -- a plain Python scheduler is enough for games that don't
need Mesa's spatial/scheduling machinery.

Three-phase step, matching MesaBattlefield:
  1. perceive_and_decide (lazy perception, per agent)
  2. arbiter.resolve() + environment.advance()
  3. evaluate_and_record (payoff accumulation)

Agents are keyed by ``placement.location`` (the graph node), so node-keyed
arbiters resolve correctly.
"""

from __future__ import annotations

import random

from evoploy.core.battlefield import Battlefield
from evoploy.core.deployment import DeploymentSpec


class PlainAgent:
    """The non-Mesa equivalent of adapters.mesa_adapter.PlayerAgent."""

    def __init__(self, agent_id, player, placement):
        self.unique_id = agent_id
        self.player = player
        self.placement = placement
        self.action_trajectory: list = []
        self.cumulative_raw_payoff: float = 0.0

    def perceive_and_decide(self, environment, arbiter) -> None:
        strategy = self.player.strategy
        history = self.player.visible_history()

        perception = (
            environment.perceive(self.placement)
            if getattr(strategy, "requires_perception", True)
            else {}
        )
        try:
            strategy.estimate_utility(perception, self.player.traits, history)
        except NotImplementedError:
            pass

        action = strategy.decide(perception, self.player.traits, history)
        self.action_trajectory.append(action)
        arbiter.submit_claim(self.unique_id, action)

    def evaluate_and_record(self, raw_step_payoff: float) -> None:
        self.cumulative_raw_payoff += raw_step_payoff


class PlainModel:
    """The non-Mesa equivalent of SharedEnvironmentModel -- no Mesa dependency."""

    def __init__(
        self,
        deployment: DeploymentSpec,
        scenario,
        player_lookup: dict,
        env_seed=None,
        dynamics_seed=None,
    ):
        self.dynamics_rng = random.Random(dynamics_seed)
        scenario_rng = random.Random(env_seed)

        self.environment = scenario.build_environment(deployment, scenario_rng)
        self.arbiter = scenario.build_arbiter()

        self.agents: list[PlainAgent] = [
            PlainAgent(agent_id=p.location, player=player_lookup[p.player_id], placement=p)
            for p in deployment.placements
        ]

    def step(self) -> None:
        order = list(self.agents)
        self.dynamics_rng.shuffle(order)
        for agent in order:
            agent.perceive_and_decide(self.environment, self.arbiter)

        aggregated = self.arbiter.resolve(self.environment)
        self.environment.advance(aggregated)

        for agent in self.agents:
            raw_payoff = self.arbiter.payoff_for(agent.unique_id, self.environment)
            agent.evaluate_and_record(raw_payoff)


class NetworkXBattlefield(Battlefield):
    """Battlefield backend requiring no ABM framework."""

    def build_deployment(self, player_agent_specs, capacity, seed=None):
        return self.scenario.build_deployment(player_agent_specs, capacity, seed)

    def build_model(self, deployment, player_lookup, env_seed=None, dynamics_seed=None):
        return PlainModel(deployment, self.scenario, player_lookup, env_seed, dynamics_seed)

    def run(self, model: PlainModel, steps: int) -> dict:
        for _ in range(steps):
            model.step()
            if model.environment.is_terminal():
                break
        return {
            "agents": {
                a.unique_id: {
                    "player_id": a.player.id,
                    "action": list(a.action_trajectory),
                    "raw_payoff": a.cumulative_raw_payoff,
                }
                for a in model.agents
            },
            "environment_stats": model.environment.stats(),
        }
