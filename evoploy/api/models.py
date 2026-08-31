"""Pydantic response models mirroring records/schema.py, for OpenAPI docs."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict


class PlayerRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    player_id: str
    generation: int
    realisation_id: str
    action: Any
    raw_payoff: float
    utility: float
    agent_ids: list
    context: dict


class RealisationLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    realisation_id: str
    generation: int
    generation_seed: int | None
    dynamics_seed: int | None
    agent_ids: list
    environment_stats: dict


class MultiGenerationTrendResponse(BaseModel):
    trend: float
    volatility: float
