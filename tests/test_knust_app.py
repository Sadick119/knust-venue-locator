from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

APP_ROOT = Path(__file__).resolve().parent.parent
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from app.main import app  # noqa: E402


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("KNUST_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("SMS_PROVIDER", "simulator")
    with TestClient(app) as tc:
        yield tc


def test_knust_campus_seed_and_routing(client: TestClient) -> None:
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["buildings_count"] >= 15

    buildings = client.get("/api/buildings").json()
    telecom_imgs = [b for b in buildings if b["image_url"]]
    assert len(telecom_imgs) == 5

    venues = client.get("/api/venues", params={"search": "CE 204"}).json()
    assert len(venues) == 1
    ce204 = venues[0]
    assert ce204["building_id"] == "caesar-building"

    route_res = client.get(
        "/api/route",
        params={"from_id": "unity-hall", "to_venue_id": ce204["id"]},
    )
    assert route_res.status_code == 200
    route = route_res.json()
    assert route["total_distance_meters"] > 300
    assert route["estimated_walk_minutes"] >= 4
    assert route["total_leave_ahead_minutes"] == route["estimated_walk_minutes"] + 10
    assert len(route["polyline"]) >= 3
    assert "CAESAR" in route["sms_summary"]


def test_sms_commands_and_venue_change_notifications(client: TestClient) -> None:
    # Subscribe a student
    sub_res = client.post(
        "/api/subscriptions",
        json={
            "student_name": "Kofi Mensah",
            "index_number": "20919999",
            "phone_number": "+233241234567",
            "program": "BSc. Telecommunication Engineering",
            "year_level": 1,
            "origin_building_id": "commercial-area",
            "lead_minutes": 30,
        },
    )
    assert sub_res.status_code == 200

    # Test inbound SMS LOC & DIR commands
    loc_res = client.post(
        "/api/sms/inbound",
        json={"phone_number": "+233241234567", "message": "LOC CE 204"},
    )
    assert loc_res.status_code == 200
    assert "Caesar Building" in loc_res.json()["message_body"]

    dir_res = client.post(
        "/api/sms/inbound",
        json={"phone_number": "+233241234567", "message": "DIR CONTI TO BK FF1"},
    )
    assert dir_res.status_code == 200
    assert "KNUST Route" in dir_res.json()["message_body"]

    # Test lecture venue change triggers SMS notifications to subscribers
    lectures = client.get("/api/lectures").json()
    venues = client.get("/api/venues").json()
    alt_venue = next(v for v in venues if v["id"] != lectures[0]["venue_id"])

    chg = client.patch(
        f"/api/lectures/{lectures[0]['id']}/venue",
        json={
            "new_venue_id": alt_venue["id"],
            "change_note": "Projector maintenance",
            "notify_sms": True,
        },
    )
    assert chg.status_code == 200
    assert chg.json()["sms_sent"] >= 2

    logs = client.get("/api/sms/logs").json()
    assert any("VENUE CHANGE ALERT" in m["message_body"] for m in logs)
