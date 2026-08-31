"""JSONSerializer: human-readable, cross-language archive format."""
from __future__ import annotations

import json
from dataclasses import asdict

from evoploy.records import _encoding
from evoploy.records.serializers.base import Serializer


class JSONSerializer(Serializer):
    def dump(self, data: dict, path: str) -> None:
        serialisable = {
            "player_records": [_encoding.to_jsonable(asdict(r)) for r in data["player_records"]],
            "realisation_logs": [_encoding.to_jsonable(asdict(log)) for log in data["realisation_logs"]],
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(serialisable, f, indent=2)

    def load(self, path: str) -> dict:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
