"""
SIR vaccination example: a once-per-generation vaccination commitment
followed by a genuine multi-step stochastic epidemic on a lattice.

This case does NOT fit the generic ``Environment``/``Arbiter`` contract
(which assumes per-realisation claim resolution), so it ships a bespoke
``SIRBattlefield``. ``Battlefield.deploy()`` -- generation/realisation
seeding, allocator, recorder-writing -- is reused unchanged; only
``build_deployment`` / ``build_model`` / ``run`` are example-specific.

Everything specific to this example lives here: the cost model, the four
strategies, the lattice scenario helper, and the Mesa battlefield.
"""

from __future__ import annotations

import random
from enum import Enum
from typing import ClassVar

import networkx as nx
from mesa import Agent, Model
from mesa.space import NetworkGrid

from evoploy.core.battlefield import Battlefield
from evoploy.core.deployment import AgentPlacement, DeploymentSpec
from evoploy.core.strategy import DiscreteChoiceStrategy, Strategy

# --------------------------------------------------------------------------- #
# Game mechanics
# --------------------------------------------------------------------------- #


class Action(Enum):
    VACCINATE = "Vaccinate"
    NO_VACCINATE = "NoVaccinate"


class Health(Enum):
    SUSCEPTIBLE = "S"
    INFECTED = "I"
    RECOVERED = "R"
    VACCINATED = "V"


BETA = 0.35  # per-edge transmission probability per step
GAMMA = 0.25  # recovery probability per step
INITIAL_INFECTED_FRACTION = 0.03
MAX_EPIDEMIC_STEPS = 30

COST_VACCINATION = 1.0
COST_INFECTION = 6.0


def realized_cost(action: Action, got_infected: bool) -> float:
    """Actual cost incurred this realisation -- returned as negative utility."""
    cost = 0.0
    if action is Action.VACCINATE:
        cost += COST_VACCINATION
    if got_infected:
        cost += COST_INFECTION
    return -cost


def expected_cost(action: Action, neighbor_vax_rate: float) -> float:
    """
    Rough ex-ante cost estimate (crude force-of-infection proxy), used by
    RationalVaccinator -- not a full epidemic model.
    """
    if action is Action.VACCINATE:
        return COST_VACCINATION
    infection_prob = min(1.0, max(0.0, BETA * (1 - neighbor_vax_rate)))
    return infection_prob * COST_INFECTION


# --------------------------------------------------------------------------- #
# Strategies
#
# These decide ONCE per generation (a "flu season" commitment), so decide()
# is called from SIRLatticeScenario.build_deployment() rather than from an
# adapter's per-realisation perceive_and_decide phase.
# --------------------------------------------------------------------------- #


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


class LogitVaccinator(DiscreteChoiceStrategy):
    """
    Multinomial-logit vaccination choice: trades off vaccination cost against
    perceived infection risk from unvaccinated neighbors via two independently
    evolvable coefficients -- a probabilistic counterpart to RationalVaccinator's
    deterministic argmax over the same two costs.
    """

    requires_perception = True
    DEFAULT_BETA: ClassVar[dict[str, float]] = {"cost": -1.0, "infection_risk": -1.0}

    def __init__(self, beta: dict[str, float] | None = None, mutation_sigma: float = 0.1):
        super().__init__(dict(self.DEFAULT_BETA) if beta is None else beta, mutation_sigma)

    def alternative_features(self, perception, traits, history) -> dict[Action, dict[str, float]]:
        neighbor_vax_rate = perception.get("neighbor_vax_rate", 0.5)
        return {
            Action.VACCINATE: {"cost": expected_cost(Action.VACCINATE, neighbor_vax_rate)},
            Action.NO_VACCINATE: {
                "infection_risk": expected_cost(Action.NO_VACCINATE, neighbor_vax_rate)
            },
        }


# --------------------------------------------------------------------------- #
# Scenario helper
#
# Deliberately NOT a core.scenario.Scenario subclass -- it is a plain helper
# paired with the bespoke SIRBattlefield below.
# --------------------------------------------------------------------------- #


class SIRLatticeScenario:
    def __init__(self, rows: int, cols: int):
        self.rows = rows
        self.cols = cols
        self.graph = None

    def build_deployment(self, player_agent_specs, capacity, seed=None) -> DeploymentSpec:
        """
        Build a periodic 2D lattice (von Neumann neighborhood, degree 4),
        assign one node per player, and decide each player's vaccination
        action ONCE for this generation from their strategy + the perceived
        neighbor vaccination rate from LAST generation.
        """
        graph = nx.grid_2d_graph(self.rows, self.cols, periodic=True)
        graph = nx.convert_node_labels_to_integers(graph)
        self.graph = graph

        placements: list[AgentPlacement] = []
        node_iter = iter(graph.nodes)
        node_to_player_id: dict[int, str] = {}
        player_by_id: dict[str, object] = {}
        for player, n_instances in player_agent_specs:
            player_by_id[player.id] = player
            for i in range(n_instances):
                node = next(node_iter)
                node_to_player_id[node] = player.id
                placements.append(
                    AgentPlacement(
                        player_id=player.id,
                        instance_index=i,
                        location=node,
                        neighbor_ids=list(graph.neighbors(node)),
                    )
                )

        # last generation's committed action per player, for perception
        last_action: dict[str, Action] = {}
        for player in player_by_id.values():
            history = player.visible_history()
            if history:
                last_action[player.id] = history[-1].action

        committed_actions: dict[int, Action] = {}
        for placement in placements:
            player = player_by_id[placement.player_id]
            neighbor_ids = [node_to_player_id[n] for n in placement.neighbor_ids]
            neighbor_actions = [last_action[pid] for pid in neighbor_ids if pid in last_action]

            perception: dict = {}
            if neighbor_actions:
                vaccinated = sum(1 for a in neighbor_actions if a is Action.VACCINATE)
                perception["neighbor_vax_rate"] = vaccinated / len(neighbor_actions)

            action = player.strategy.decide(perception, player.traits, player.visible_history())
            committed_actions[placement.location] = action

        return DeploymentSpec(
            placements=placements,
            initial_resources={},
            layout_seed=seed,
            committed_actions=committed_actions,
        )


# --------------------------------------------------------------------------- #
# Bespoke Mesa battlefield
#
# Vaccination is decided ONCE per generation (baked into
# DeploymentSpec.committed_actions by SIRLatticeScenario.build_deployment),
# so build_model() just constructs the Mesa model from those fixed actions
# and run() executes the epidemic to completion. Mesa manages
# scheduling/execution only; cost calculation happens afterward. The
# per-realisation dynamics_seed (numpy.random via Mesa) defaults to a value
# derived from Battlefield.DEFAULT_SEED (11667).
# --------------------------------------------------------------------------- #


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

        infected = sum(1 for a in model.sir_agents if a.was_infected)
        return {
            "agents": {
                agent.pos: {
                    "player_id": agent.player_id,
                    "action": agent.action,
                    "raw_payoff": realized_cost(agent.action, agent.was_infected),
                }
                for agent in model.sir_agents
            },
            "environment_stats": {"infection_rate": infected / len(model.sir_agents)},
        }
