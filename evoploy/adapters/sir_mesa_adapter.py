"""
SIRBattlefield: a bespoke Battlefield backend using Mesa's NetworkGrid for
genuine multi-step epidemic spread. Vaccination is decided ONCE per
generation (baked into DeploymentSpec.committed_actions by
SIRLatticeScenario.build_deployment), so build_model() just constructs the
Mesa model from those fixed actions and run() executes the epidemic to
completion. Mesa manages scheduling/execution only; utility (cost)
calculation happens afterward, outside Mesa.
"""
from __future__ import annotations

from mesa import Agent, Model
from mesa.space import NetworkGrid

from evoploy.core.battlefield import Battlefield
from evoploy.core.deployment import DeploymentSpec
from evoploy.games.sir_game import (
    BETA,
    GAMMA,
    INITIAL_INFECTED_FRACTION,
    MAX_EPIDEMIC_STEPS,
    Action,
    Health,
    realized_cost,
)


class SIRAgent(Agent):
    def __init__(self, model, player_id: str, action: Action):
        super().__init__(model)
        self.player_id = player_id
        self.action = action
        self.health = Health.VACCINATED if action is Action.VACCINATE else Health.SUSCEPTIBLE
        self.was_infected = False

    def step(self) -> None:
        if self.health is not Health.INFECTED:
            return
        neighbors = self.model.grid.get_neighbors(self.pos, include_center=False)
        for neighbor in neighbors:
            if neighbor.health is Health.SUSCEPTIBLE and self.model.random.random() < BETA:
                neighbor.health = Health.INFECTED
                neighbor.was_infected = True
        if self.model.random.random() < GAMMA:
            self.health = Health.RECOVERED


class SIRModel(Model):
    def __init__(self, graph, deployment: DeploymentSpec, seed=None):
        super().__init__(rng=seed)
        self.grid = NetworkGrid(graph)
        self.sir_agents: list[SIRAgent] = []

        for placement in deployment.placements:
            action = deployment.committed_actions[placement.location]
            agent = SIRAgent(self, placement.player_id, action)
            self.grid.place_agent(agent, placement.location)
            self.sir_agents.append(agent)

        susceptible = [a for a in self.sir_agents if a.health is Health.SUSCEPTIBLE]
        n_seed = max(1, int(len(self.sir_agents) * INITIAL_INFECTED_FRACTION))
        for agent in self.random.sample(susceptible, min(n_seed, len(susceptible))):
            agent.health = Health.INFECTED
            agent.was_infected = True

    def any_infected(self) -> bool:
        return any(a.health is Health.INFECTED for a in self.sir_agents)

    def step(self) -> None:
        self.agents.shuffle_do("step")


class SIRBattlefield(Battlefield):
    def build_deployment(self, player_agent_specs, capacity, seed=None):
        return self.scenario.build_deployment(player_agent_specs, capacity, seed)

    def build_model(self, deployment, player_lookup, env_seed=None, dynamics_seed=None):
        return SIRModel(self.scenario.graph, deployment, seed=dynamics_seed)

    def run(self, model: SIRModel, steps: int) -> dict:
        for _ in range(MAX_EPIDEMIC_STEPS):
            if not model.any_infected():
                break
            model.step()

        return {
            "agents": {
                agent.pos: {
                    "player_id": agent.player_id,
                    "action": agent.action,
                    "raw_payoff": realized_cost(agent.action, agent.was_infected),
                }
                for agent in model.sir_agents
            },
            "environment_stats": {
                "infection_rate": sum(1 for a in model.sir_agents if a.was_infected) / len(model.sir_agents),
            },
        }
