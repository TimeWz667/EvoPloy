"""Tests for the FastAPI transport layer."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from evoploy.api.app import create_app
from evoploy.records.recorder import MetaRecorder
from evoploy.records.schema import PlayerRecord, RealisationLog


@pytest.fixture
def client() -> TestClient:
    recorder = MetaRecorder()
    recorder.backend.insert_player_record(
        PlayerRecord("alice", 0, "r0", "Hawk", 2.0, 4.0, ["alice", "bob"], {})
    )
    recorder.backend.insert_player_record(
        PlayerRecord("bob", 0, "r0", "Dove", 0.0, 0.0, ["alice", "bob"], {})
    )
    recorder.backend.insert_player_record(
        PlayerRecord("alice", 1, "r1", "Dove", 1.0, 1.0, ["alice"], {})
    )
    recorder.backend.insert_realisation_log(
        RealisationLog("r0", 0, 1, 2, ["alice", "bob"], {"hawk_rate": 0.5})
    )
    with TestClient(create_app(recorder=recorder)) as c:
        yield c


def test_all_records(client):
    resp = client.get("/records")
    assert resp.status_code == 200
    assert len(resp.json()) == 3


def test_player_records_with_generation_filter(client):
    resp = client.get("/players/alice/records", params={"generation": 1})
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 1
    assert body[0]["action"] == "Dove"


def test_player_records_404_when_missing(client):
    assert client.get("/players/nobody/records").status_code == 404


def test_generation_records(client):
    assert len(client.get("/generations/0/records").json()) == 2
    assert client.get("/generations/9/records").status_code == 404


def test_realisation_logs(client):
    body = client.get("/realisations").json()
    assert len(body) == 1
    assert body[0]["environment_stats"] == {"hawk_rate": 0.5}


def test_openapi_lists_all_routes(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert {
        "/records",
        "/realisations",
        "/players/{player_id}/records",
        "/generations/{generation}/records",
    } <= set(paths)
