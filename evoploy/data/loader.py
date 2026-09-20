"""
data_offset loader: reads an external dataset and produces a callable
``data_offset(traits: dict) -> float`` that Player.calculate_utility()
composes with the base utility function.

``mapping_config`` keys:
  key_field    : column/field in the dataset used as the lookup key
  value_field  : column/field holding the numeric offset
  trait_key    : name of the trait on the Player carrying the lookup value
                 (defaults to key_field)
  default      : offset returned when a player's trait value is not found
                 (defaults to 0.0)

Supported formats: ``.json`` (list of objects or {key: value} mapping) and
``.csv`` (header row required).
"""

from __future__ import annotations

import csv
import json
import os
from collections.abc import Callable


def load_data_offset(source_path: str, mapping_config: dict) -> Callable[[dict], float]:
    key_field = mapping_config["key_field"]
    value_field = mapping_config["value_field"]
    trait_key = mapping_config.get("trait_key", key_field)
    default = float(mapping_config.get("default", 0.0))

    lookup = _build_lookup(source_path, key_field, value_field)

    def data_offset(traits: dict) -> float:
        raw = traits.get(trait_key)
        if raw is None:
            return default
        return lookup.get(str(raw), default)

    return data_offset


def _build_lookup(source_path: str, key_field: str, value_field: str) -> dict[str, float]:
    ext = os.path.splitext(source_path)[1].lower()
    lookup: dict[str, float] = {}

    if ext == ".json":
        with open(source_path, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return {str(k): float(v) for k, v in data.items()}
        for row in data:
            lookup[str(row[key_field])] = float(row[value_field])
        return lookup

    if ext == ".csv":
        with open(source_path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                lookup[str(row[key_field])] = float(row[value_field])
        return lookup

    raise ValueError(f"Unsupported dataset format: {ext!r} (use .json or .csv)")
