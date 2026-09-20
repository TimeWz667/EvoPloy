"""Coverage for records._encoding."""

from __future__ import annotations

from enum import Enum

from evoploy.records import _encoding


class Color(Enum):
    RED = "red"
    BLUE = 2


def test_to_jsonable_unwraps_enums_recursively():
    obj = {
        "action": Color.RED,
        "trajectory": [Color.RED, Color.BLUE],
        "nested": {"x": Color.BLUE, "y": [1, {"z": Color.RED}]},
        "scalar": 3.5,
        "tuple": (Color.RED, 1),
    }
    out = _encoding.to_jsonable(obj)
    assert out == {
        "action": "red",
        "trajectory": ["red", 2],
        "nested": {"x": 2, "y": [1, {"z": "red"}]},
        "scalar": 3.5,
        "tuple": ["red", 1],
    }


def test_to_jsonable_passthrough_for_plain_values():
    assert _encoding.to_jsonable(42) == 42
    assert _encoding.to_jsonable("s") == "s"
    assert _encoding.to_jsonable(None) is None


def test_dumps_and_loads_round_trip():
    text = _encoding.dumps({"a": Color.RED, "b": [Color.BLUE]})
    assert _encoding.loads(text) == {"a": "red", "b": [2]}
