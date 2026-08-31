"""
Hawk-Dove example: pairwise contests played on a fixed network.

Everything specific to this example lives here -- the game payoffs, the
four strategies, and the ``Scenario``/``Environment``/``Arbiter`` that plug
into a generic (non-Mesa) ``Battlefield``.

Perception note: the ``Rational`` strategy estimates its neighbors'
hawk-play rate from the PREVIOUS realisation within the same generation
(not the previous generation -- that's ``Player.visible_history()``). To
support this without breaking the "fresh environment per realisation"
contract, the running last-round-actions dict lives on the Scenario
instance (which persists for the whole simulation) and the Environment
reads/writes it through a reference. Deliberate and example-specific --
most scenarios won't need it.
"""

from __future__ import annotations

import random
from enum import Enum

from evoploy.core.deployment import AgentPlacement, DeploymentSpec
from evoploy.core.scenario import Arbiter, Environment, Scenario
from evoploy.core.strategy import Strategy

# --------------------------------------------------------------------------- #
# Game mechanics
# --------------------------------------------------------------------------- #


class Action(Enum):
    HAWK = "Hawk"
    DOVE = "Dove"


V = 2.0  # value of the contested resource
C = 4.0  # cost of injury when two Hawks fight
# Analytical ESS (mixed-strategy hawk probability) for reference: V / C = 0.5

_PAYOFF_TABLE = {
    (Action.HAWK, Action.HAWK): ((V - C) / 2, (V - C) / 2),
    (Action.HAWK, Action.DOVE): (V, 0.0),
    (Action.DOVE, Action.HAWK): (0.0, V),
    (Action.DOVE, Action.DOVE): (V / 2, V / 2),
}


def hawk_dove_payoff(action_a: Action, action_b: Action) -> tuple[float, float]:
    return _PAYOFF_TABLE[(action_a, action_b)]


def expected_payoff(action: Action, opponent_hawk_rate: float) -> float:
    """
    Expected payoff of ``action`` against an opponent playing Hawk with
    probability ``opponent_hawk_rate`` -- used by the Rational strategy.
    """
    hawk_result, _ = hawk_dove_payoff(action, Action.HAWK)
    dove_result, _ = hawk_dove_payoff(action, Action.DOVE)
    return opponent_hawk_rate * hawk_result + (1 - opponent_hawk_rate) * dove_result


# --------------------------------------------------------------------------- #
# Strategies
#
# AlwaysHawk / AlwaysDove / RandomChoice ignore the environment entirely
# (requires_perception = False), so adapters skip Environment.perceive() for
# them. Rational needs perception -- it best-responds to the observed
# neighbor hawk-rate.
# --------------------------------------------------------------------------- #


class AlwaysHawk(Strategy):
    requires_perception = False

    def estimate_utility(self, perception, traits, history) -> float:
        return 0.0

    def decide(self, perception, traits, history) -> Action:
        return Action.HAWK


class AlwaysDove(Strategy):
    requires_perception = False

    def estimate_utility(self, perception, traits, history) -> float:
        return 0.0

    def decide(self, perception, traits, history) -> Action:
        return Action.DOVE


class RandomChoice(Strategy):
    """Plays Hawk with fixed probability p, regardless of the environment."""

    requires_perception = False

    def __init__(self, p: float = 0.5):
        self.p = p

    def estimate_utility(self, perception, traits, history) -> float:
        return 0.0

    def decide(self, perception, traits, history) -> Action:
        return Action.HAWK if random.random() < self.p else Action.DOVE

    def mutate(self, rng: random.Random) -> None:
        self.p = min(1.0, max(0.0, self.p + rng.gauss(0, 0.03)))


class Rational(Strategy):
    """
    Best-responds to the estimated hawk-rate among its neighbors (perceived
    from the prior realisation this generation). Falls back to a coin flip
    when perception is unavailable (e.g. the very first realisation).
    """

    requires_perception = True

    def estimate_utility(self, perception, traits, history) -> float:
        hawk_rate = perception.get("neighbor_hawk_rate", 0.5)
        return max(
            expected_payoff(Action.HAWK, hawk_rate),
            expected_payoff(Action.DOVE, hawk_rate),
        )

    def decide(self, perception, traits, history) -> Action:
        hawk_rate = perception.get("neighbor_hawk_rate")
        if hawk_rate is None:
            return Action.HAWK if random.random() < 0.5 else Action.DOVE
        hawk_ev = expected_payoff(Action.HAWK, hawk_rate)
        dove_ev = expected_payoff(Action.DOVE, hawk_rate)
        if hawk_ev > dove_ev:
            return Action.HAWK
        if dove_ev > hawk_ev:
            return Action.DOVE
        return Action.HAWK if random.random() < 0.5 else Action.DOVE


# --------------------------------------------------------------------------- #
# Scenario / Environment / Arbiter
# --------------------------------------------------------------------------- #


class HawkDoveEnvironment(Environment):
    def __init__(self, last_action_ref: dict):
        # shared, mutable, provided by the Scenario -- persists across
        # realisations within a generation, reset at the top of each generation
        self._last_action = last_action_ref

    def perceive(self, placement: AgentPlacement) -> dict:
        observed = [self._last_action[n] for n in placement.neighbor_ids if n in self._last_action]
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
        aggregated = dict(self._claims)  # this round's actions, for Environment.advance()
        self._claims = {}
        return aggregated

    def payoff_for(self, player_id, environment: HawkDoveEnvironment) -> float:
        return self._payoffs.get(player_id, 0.0)


class HawkDoveScenario(Scenario):
    def __init__(self, graph_factory):
        """graph_factory(seed) -> networkx.Graph, e.g. a Watts-Strogatz builder."""
        self.graph_factory = graph_factory
        self.graph = None
        self._last_action: dict = {}  # persists across realisations THIS generation

    def build_deployment(self, player_agent_specs, capacity, seed=None) -> DeploymentSpec:
        self.graph = self.graph_factory(seed)
        self._last_action = {}  # reset at the start of each new generation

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

    def build_environment(
        self, deployment: DeploymentSpec, rng: random.Random
    ) -> HawkDoveEnvironment:
        return HawkDoveEnvironment(last_action_ref=self._last_action)

    def build_arbiter(self) -> HawkDoveArbiter:
        return HawkDoveArbiter(self.graph)
