"""Tests for evoploy.data.loader.load_data_offset."""

from __future__ import annotations

import json

import pytest

from evoploy.data.loader import load_data_offset


def test_csv_lookup(tmp_path):
    path = tmp_path / "offsets.csv"
    path.write_text("region,adj\nnorth,1.5\nsouth,-0.5\n", encoding="utf-8")
    offset = load_data_offset(str(path), {"key_field": "region", "value_field": "adj"})
    assert offset({"region": "north"}) == 1.5
    assert offset({"region": "south"}) == -0.5
    assert offset({"region": "unknown"}) == 0.0
    assert offset({}) == 0.0


def test_json_list_with_trait_key_and_default(tmp_path):
    path = tmp_path / "offsets.json"
    path.write_text(json.dumps([{"id": "a", "w": 2.0}, {"id": "b", "w": 3.0}]), encoding="utf-8")
    offset = load_data_offset(
        str(path),
        {"key_field": "id", "value_field": "w", "trait_key": "cohort", "default": -1.0},
    )
    assert offset({"cohort": "a"}) == 2.0
    assert offset({"cohort": "missing"}) == -1.0


def test_json_mapping_form(tmp_path):
    path = tmp_path / "m.json"
    path.write_text(json.dumps({"x": 4, "y": 5}), encoding="utf-8")
    offset = load_data_offset(str(path), {"key_field": "k", "value_field": "v"})
    assert offset({"k": "x"}) == 4.0


def test_unsupported_extension(tmp_path):
    path = tmp_path / "data.txt"
    path.write_text("nope", encoding="utf-8")
    with pytest.raises(ValueError):
        load_data_offset(str(path), {"key_field": "a", "value_field": "b"})
