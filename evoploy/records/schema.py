"""
Persistence-layer schema. Distinct from core.player.PlayerRecord (the
short-term, in-memory record) -- these are the long-term records written
to the MetaRecorder's backend.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class PlayerRecord:
    player_id: str
    generation: int
    realisation_id: str
    action: Any
    raw_payoff: float
    utility: float
    agent_ids: list
    context: dict = field(default_factory=dict)


@dataclass
class RealisationLog:
    """One shared record per realisation -- environment-level, not per-player."""

    realisation_id: str
    generation: int
    generation_seed: int | None
    dynamics_seed: int | None
    agent_ids: list
    environment_stats: dict = field(default_factory=dict)
