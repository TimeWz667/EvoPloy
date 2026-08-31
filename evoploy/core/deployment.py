"""
DeploymentSpec: the part of a generation's setup that stays fixed across
every realisation within that generation -- placements, neighbor graph,
initial resources. Deliberately performance-neutral: spatial/topological
assignment never depends on payoff.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class AgentPlacement:
    player_id: str
    instance_index: int          # which instance of this player (if > 1)
    location: Any                # grid coords, node id, etc. -- scenario-defined
    neighbor_ids: list           # precomputed adjacency, fixed for the generation


@dataclass
class DeploymentSpec:
    """
    Built once per generation by Battlefield.deploy(); reused unchanged by
    every realisation within that generation.
    """
    placements: list[AgentPlacement]
    initial_resources: dict
    layout_seed: int | None      # seed used to generate the layout (reproducibility)
    committed_actions: dict = field(default_factory=dict)
    """
    Optional: actions decided ONCE per generation as part of the deployment
    itself (e.g. a vaccination commitment made before an epidemic season).
    Most scenarios leave this empty and decide per-realisation via
    Strategy.decide() inside the adapter. Keyed however the scenario finds
    natural (often by placement.location).
    """
