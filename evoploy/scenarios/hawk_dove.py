"""
HawkDoveScenario: pairwise Hawk-Dove played on a fixed network. Plugs a
non-Mesa Battlefield backend into the generic Scenario/Environment/Arbiter
contract.

Perception note: the Rational strategy estimates its neighbors' hawk-play
rate from the PREVIOUS realisation within the same generation (not the
previous generation -- that's Player.visible_history()). To support this
without breaking the "fresh environment per realisation" contract, the
running last-round-actions dict lives on the Scenario instance (which
persists for the whole simulation) and the Environment reads/writes it
through a reference. Deliberate and scenario-specific -- most scenarios
won't need it.
"""
from __future__ import annotations

import random

from evoploy.core.deployment import AgentPlacement, DeploymentSpec
from evoploy.core.scenario import Arbiter, Environment, Scenario
from evoploy.games.hawk_dove_game import Action, hawk_dove_payoff


class HawkDoveEnvironment(Environment):
    def __init__(self, last_action_ref: dict):
        # shared, mutable, provided by the Scenario -- persists across
        # realisations within a generation, reset at the top of each generation
        self._last_action = last_action_ref

    def perceive(self, placement: AgentPlacement) -> dict:
        observed = [
            self._last_action[n] for n in placement.neighbor_ids if n in self._last_action
        ]
        if not observed:
            return {}
        hawk_rate = sum(1 for a in observed if a is Action.HAWK) / len(observed)
        return {"neighbor_hawk_rate": hawk_rate}

    def advance(self, aggregated_actions: dict) -> None:
        self._last_action.clear()
        self._last_action.update(aggregated_actions)

    def stats(self) -> dict:
        if not self._last_action:
            return {}
        hawk_count = sum(1 for a in self._last_action.values() if a is Action.HAWK)
        return {"hawk_rate": hawk_count / len(self._last_action)}


class HawkDoveArbiter(Arbiter):
    """Resolves pairwise payoffs along every edge of the fixed network."""

    def __init__(self, graph):
        self.graph = graph
        self._claims: dict = {}
        self._payoffs: dict = {}

    def submit_claim(self, player_id, action) -> None:
        self._claims[player_id] = action

    def resolve(self, environment: HawkDoveEnvironment) -> dict:
        payoffs = {node: 0.0 for node in self.graph.nodes}
        for u, v in self.graph.edges:
            au, av = self._claims.get(u), self._claims.get(v)
            if au is None or av is None:
                continue
            pu, pv = hawk_dove_payoff(au, av)
            payoffs[u] += pu
            payoffs[v] += pv
        self._payoffs = payoffs
        aggregated = dict(self._claims)   # this round's actions, for Environment.advance()
        self._claims = {}
        return aggregated

    def payoff_for(self, player_id, environment: HawkDoveEnvironment) -> float:
        return self._payoffs.get(player_id, 0.0)


class HawkDoveScenario(Scenario):
    def __init__(self, graph_factory):
        """graph_factory(seed) -> networkx.Graph, e.g. a Watts-Strogatz builder."""
        self.graph_factory = graph_factory
        self.graph = None
        self._last_action: dict = {}   # persists across realisations THIS generation

    def build_deployment(self, player_agent_specs, capacity, seed=None) -> DeploymentSpec:
        self.graph = self.graph_factory(seed)
        self._last_action = {}          # reset at the start of each new generation

        placements = []
        node_iter = iter(self.graph.nodes)
        for player, n_instances in player_agent_specs:
            for i in range(n_instances):
                node = next(node_iter)
                placements.append(
                    AgentPlacement(
                        player_id=player.id,
                        instance_index=i,
                        location=node,
                        neighbor_ids=list(self.graph.neighbors(node)),
                    )
                )
        return DeploymentSpec(placements=placements, initial_resources={}, layout_seed=seed)

    def build_environment(self, deployment: DeploymentSpec, rng: random.Random) -> HawkDoveEnvironment:
        return HawkDoveEnvironment(last_action_ref=self._last_action)

    def build_arbiter(self) -> HawkDoveArbiter:
        return HawkDoveArbiter(self.graph)
