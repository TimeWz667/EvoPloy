"""
MesaBattlefield: the default battlefield backend. Scenario-agnostic -- it
depends only on the Scenario/Environment/Arbiter interfaces, never on any
specific game's rules.

Three-phase per-step scheduling:
  1. perceive_and_decide  -- lazy perception (only if strategy.requires_perception),
                             ex-ante utility estimate, action choice
  2. (model resolves)     -- Arbiter.resolve() + Environment.advance()
  3. evaluate_and_record  -- ex-post payoff accumulation per agent

Mesa's own RNG (self.random plus the numpy.random Generator on self.rng)
governs scheduling/shuffle order only, seeded from dynamics_seed -- which
defaults to a value derived from Battlefield.DEFAULT_SEED (11667). The
Environment gets its own plain random.Random (env_seed), fully decoupled
from Mesa internals.
"""

from __future__ import annotations

import random

from mesa import Agent, Model

from evoploy.core.battlefield import Battlefield
from evoploy.core.deployment import DeploymentSpec


class PlayerAgent(Agent):
    """One independent actor. Multiple PlayerAgents may reference the same Player."""

    def __init__(self, model, player, placement):
        super().__init__(model)
        self.player = player
        self.placement = placement  # fixed location/neighbors for this generation
        self.action_trajectory: list = []
        self.cumulative_raw_payoff: float = 0.0

    def perceive_and_decide(self) -> None:
        strategy = self.player.strategy
        history = self.player.visible_history()

        perception = (
            self.model.environment.perceive(self.placement)
            if getattr(strategy, "requires_perception", True)
            else {}
        )
        try:
            strategy.estimate_utility(perception, self.player.traits, history)
        except NotImplementedError:
            pass

        action = strategy.decide(perception, self.player.traits, history)
        self.action_trajectory.append(action)
        self.model.arbiter.submit_claim(self.unique_id, action)

    def evaluate_and_record(self, raw_step_payoff: float) -> None:
        self.cumulative_raw_payoff += raw_step_payoff


class SharedEnvironmentModel(Model):
    """Scenario-agnostic: works for epidemics, markets, commons, anything."""

    def __init__(
        self,
        deployment: DeploymentSpec,
        scenario,
        player_lookup: dict,
        env_seed=None,
        dynamics_seed=None,
    ):
        super().__init__(rng=dynamics_seed)
        self.dynamics_seed = dynamics_seed

        scenario_rng = random.Random(env_seed)
        self.environment = scenario.build_environment(deployment, scenario_rng)
        self.arbiter = scenario.build_arbiter()

        self.player_agents: list[PlayerAgent] = [
            PlayerAgent(self, player_lookup[p.player_id], p) for p in deployment.placements
        ]

    def step(self) -> None:
        self.agents.shuffle_do("perceive_and_decide")
        aggregated = self.arbiter.resolve(self.environment)
        self.environment.advance(aggregated)
        for agent in self.player_agents:
            raw_payoff = self.arbiter.payoff_for(agent.unique_id, self.environment)
            agent.evaluate_and_record(raw_payoff)


class MesaBattlefield(Battlefield):
    """Default Battlefield backend."""

    def build_deployment(self, player_agent_specs, capacity, seed=None):
        return self.scenario.build_deployment(player_agent_specs, capacity, seed)

    def build_model(self, deployment, player_lookup, env_seed=None, dynamics_seed=None):
        return SharedEnvironmentModel(
            deployment, self.scenario, player_lookup, env_seed, dynamics_seed
        )

    def run(self, model: SharedEnvironmentModel, steps: int) -> dict:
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
                for a in model.player_agents
            },
            "environment_stats": model.environment.stats(),
        }
