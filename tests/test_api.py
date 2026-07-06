"""
Smoke-test suite covering the paths that actually matter for this project:
can a user log in, does ingestion normalize events correctly, and --
the part that actually justifies calling this a SIEM -- does the
correlation engine catch a real brute-force pattern.

Run with:
    pytest
"""
import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client():
    """Fresh tables per test (same DB file/engine for the whole session --
    see conftest.py for why), so tests don't leak state into each other."""
    from backend.database import Base, engine
    from backend.main import app

    Base.metadata.drop_all(bind=engine)

    with TestClient(app) as c:
        yield c


def _login(client):
    resp = client.post(
        "/auth/token",
        data={"username": "admin", "password": "test-password-123"},
    )
    assert resp.status_code == 200
    return resp.json()["access_token"]


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_login_succeeds_with_default_admin(client):
    token = _login(client)
    assert token


def test_login_fails_with_wrong_password(client):
    resp = client.post(
        "/auth/token",
        data={"username": "admin", "password": "wrong-password"},
    )
    assert resp.status_code == 401


def test_submit_and_list_event(client):
    token = _login(client)
    headers = {"Authorization": f"Bearer {token}"}

    resp = client.post(
        "/events",
        json={
            "source": "test-suite",
            "source_ip": "198.51.100.10",
            "event_type": "auth_failure",
            "severity": "medium",
            "message": "Failed password for testuser from 198.51.100.10 port 22 ssh2",
        },
        headers=headers,
    )
    assert resp.status_code == 200

    resp = client.get("/events", headers=headers)
    assert resp.status_code == 200
    events = resp.json()
    assert len(events) == 1
    assert events[0]["event_type"] == "auth_failure"
    assert events[0]["source_ip"] == "198.51.100.10"


def test_brute_force_correlation_raises_alert(client):
    """The core value proposition: 5+ failed logins followed by a success
    from the same IP should raise a critical alert."""
    token = _login(client)
    headers = {"Authorization": f"Bearer {token}"}
    attacker_ip = "203.0.113.99"

    for _ in range(6):
        client.post(
            "/events",
            json={
                "source": "sshd",
                "source_ip": attacker_ip,
                "user": "victim",
                "event_type": "auth_failure",
                "severity": "medium",
                "message": f"Failed password for victim from {attacker_ip} port 22 ssh2",
            },
            headers=headers,
        )

    client.post(
        "/events",
        json={
            "source": "sshd",
            "source_ip": attacker_ip,
            "user": "victim",
            "event_type": "auth_success",
            "severity": "informational",
            "message": f"Accepted password for victim from {attacker_ip} port 22 ssh2",
        },
        headers=headers,
    )

    resp = client.post("/alerts/run-correlation", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["new_alerts"] >= 1

    resp = client.get("/alerts", headers=headers)
    alerts = resp.json()
    rule_names = {a["rule_name"] for a in alerts}
    assert "Brute Force Followed By Success" in rule_names

    critical_alert = next(a for a in alerts if a["rule_name"] == "Brute Force Followed By Success")
    assert critical_alert["severity"] == "critical"
    assert critical_alert["source_ip"] == attacker_ip


def test_isolated_failures_do_not_trigger_brute_force_alert(client):
    """A handful of scattered failures from different IPs shouldn't
    trigger the same alert -- this is what keeps the tool from crying
    wolf on normal background noise."""
    token = _login(client)
    headers = {"Authorization": f"Bearer {token}"}

    for i in range(3):
        client.post(
            "/events",
            json={
                "source": "sshd",
                "source_ip": f"198.51.100.{i}",
                "event_type": "auth_failure",
                "severity": "medium",
                "message": "Failed password for someone",
            },
            headers=headers,
        )

    resp = client.post("/alerts/run-correlation", headers=headers)
    assert resp.json()["new_alerts"] == 0


def test_alert_acknowledge(client):
    token = _login(client)
    headers = {"Authorization": f"Bearer {token}"}
    attacker_ip = "203.0.113.50"

    for _ in range(6):
        client.post(
            "/events",
            json={
                "source": "sshd", "source_ip": attacker_ip, "event_type": "auth_failure",
                "severity": "medium", "message": "Failed password",
            },
            headers=headers,
        )
    client.post("/alerts/run-correlation", headers=headers)

    alerts = client.get("/alerts", headers=headers).json()
    assert len(alerts) >= 1
    alert_id = alerts[0]["id"]

    resp = client.post(f"/alerts/{alert_id}/acknowledge", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["acknowledged"] is True


def test_unauthenticated_request_rejected(client):
    resp = client.get("/events")
    assert resp.status_code == 401


def test_stats_endpoint_shape(client):
    token = _login(client)
    headers = {"Authorization": f"Bearer {token}"}
    resp = client.get("/stats", headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    for key in ("total_events", "events_by_severity", "events_by_type", "events_last_24h", "open_alerts"):
        assert key in body
