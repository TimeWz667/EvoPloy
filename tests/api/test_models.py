"""Coverage for the pydantic response models."""

from __future__ import annotations

from evoploy.api.models import (
    MultiGenerationTrendResponse,
    PlayerRecordResponse,
    RealisationLogResponse,
)
from evoploy.records.schema import PlayerRecord, RealisationLog


def test_player_record_response_from_attributes():
    rec = PlayerRecord("alice", 0, "r0", "Hawk", 2.0, 4.0, ["alice"], {"steps": 1})
    model = PlayerRecordResponse.model_validate(rec)
    assert model.player_id == "alice"
    assert model.utility == 4.0


def test_realisation_log_response_from_attributes():
    log = RealisationLog("r0", 0, None, None, ["alice"], {"hawk_rate": 0.5})
    model = RealisationLogResponse.model_validate(log)
    assert model.generation_seed is None
    assert model.environment_stats == {"hawk_rate": 0.5}


def test_multi_generation_trend_response():
    model = MultiGenerationTrendResponse(trend=-0.3, volatility=1.2)
    assert model.model_dump() == {"trend": -0.3, "volatility": 1.2}
