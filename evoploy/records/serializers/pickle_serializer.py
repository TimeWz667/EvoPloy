"""
PickleSerializer: preserves dataclass types exactly -- use for internal
archive/restore, not for cross-language or long-term format stability
(use JSONSerializer for that).
"""

from __future__ import annotations

import pickle

from evoploy.records.serializers.base import Serializer


class PickleSerializer(Serializer):
    def dump(self, data: dict, path: str) -> None:
        with open(path, "wb") as f:
            pickle.dump(data, f)

    def load(self, path: str) -> dict:
        with open(path, "rb") as f:
            return pickle.load(f)
