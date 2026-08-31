"""
JSON encoding helpers shared by the SQLite backend and the JSON serializer.

Actions in the shipped games are Enum members (or lists of them). We render
an Enum as its ``.value`` -- lossless for the shipped games, whose values
are plain strings. Round-tripping back to the Enum object is intentionally
NOT attempted here; callers that need the object keep their own decoder.
"""

from __future__ import annotations

import json
from enum import Enum
from typing import Any


def to_jsonable(obj: Any) -> Any:
    """Recursively convert Enums (and containers of them) to plain JSON types."""
    if isinstance(obj, Enum):
        return obj.value
    if isinstance(obj, dict):
        return {str(k): to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_jsonable(v) for v in obj]
    return obj


def dumps(obj: Any) -> str:
    return json.dumps(to_jsonable(obj))


def loads(text: str) -> Any:
    return json.loads(text)
