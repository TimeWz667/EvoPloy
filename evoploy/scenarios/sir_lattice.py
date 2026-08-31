"""
SIRLatticeScenario: builds the fixed lattice network AND the once-per-
generation vaccination commitments for every player.

Deliberately NOT a core.scenario.Scenario subclass: the generic
Environment/Arbiter abstraction assumes per-realisation claim resolution,
which doesn't fit a multi-step stochastic contagion process. Instead this
is a plain helper paired with a bespoke Battlefield
(adapters.sir_mesa_adapter.SIRBattlefield). The lesson: write a custom
Battlefield when a scenario doesn't fit the generic contract.
"""
from __future__ import annotations

import networkx as nx

from evoploy.core.deployment import AgentPlacement, DeploymentSpec
from evoploy.games.sir_game import Action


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
            neighbor_player_ids = [node_to_player_id[n] for n in placement.neighbor_ids]
            neighbor_actions = [last_action[pid] for pid in neighbor_player_ids if pid in last_action]

            perception: dict = {}
            if neighbor_actions:
                perception["neighbor_vax_rate"] = (
                    sum(1 for a in neighbor_actions if a is Action.VACCINATE) / len(neighbor_actions)
                )

            action = player.strategy.decide(perception, player.traits, player.visible_history())
            committed_actions[placement.location] = action

        return DeploymentSpec(
            placements=placements,
            initial_resources={},
            layout_seed=seed,
            committed_actions=committed_actions,
        )
