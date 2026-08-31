"""
AgentpyBattlefield: an optional alternate backend slot implementing the
same Battlefield contract as MesaBattlefield / NetworkXBattlefield.

Not implemented in this release. The generic Scenario/Environment/Arbiter
contract already runs Mesa-free through NetworkXBattlefield; an agentpy
port would follow the same three-phase structure. Kept here so the
extension point is discoverable, and gated behind the optional dependency:

    pip install evoploy[agentpy]
"""

from __future__ import annotations

from evoploy.core.battlefield import Battlefield

_MSG = (
    "AgentpyBattlefield is not implemented in this release. Use "
    "NetworkXBattlefield for a Mesa-free backend, or MesaBattlefield / "
    "SIRBattlefield. Contributions welcome."
)


class AgentpyBattlefield(Battlefield):
    def build_deployment(self, player_agent_specs, capacity, seed=None):
        raise NotImplementedError(_MSG)

    def build_model(self, deployment, player_lookup, env_seed=None, dynamics_seed=None):
        raise NotImplementedError(_MSG)

    def run(self, model, steps: int) -> dict:
        raise NotImplementedError(_MSG)
