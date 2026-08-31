"""Coverage for the deployment dataclasses."""
from __future__ import annotations

from evoploy.core.deployment import AgentPlacement, DeploymentSpec


def test_agent_placement_fields():
    p = AgentPlacement(player_id="alice", instance_index=1, location=(2, 3), neighbor_ids=[1, 2])
    assert p.player_id == "alice"
    assert p.instance_index == 1
    assert p.location == (2, 3)
    assert p.neighbor_ids == [1, 2]


def test_deployment_spec_committed_actions_defaults_empty():
    spec = DeploymentSpec(placements=[], initial_resources={"doses": 3}, layout_seed=7)
    assert spec.committed_actions == {}
    assert spec.layout_seed == 7
    assert spec.initial_resources == {"doses": 3}


def test_deployment_spec_accepts_committed_actions():
    spec = DeploymentSpec(placements=[], initial_resources={}, layout_seed=None,
                          committed_actions={0: "V", 1: "N"})
    assert spec.committed_actions == {0: "V", 1: "N"}
