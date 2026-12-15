"""REQ-4008: Health-Check Endpoint."""
from fastapi.testclient import TestClient


def test_health_returns_200(admin_client: TestClient):
    """Health endpoint returns 200 OK."""
    r = admin_client.get("/health")
    assert r.status_code == 200


def test_health_status_ok(admin_client: TestClient):
    """Health status is 'ok' when DB is reachable."""
    r = admin_client.get("/health")
    data = r.json()
    assert data["status"] == "ok"


def test_health_has_required_fields(admin_client: TestClient):
    """Health response contains all required fields."""
    r = admin_client.get("/health")
    data = r.json()
    assert "status" in data
    assert "version" in data
    assert "db" in data
    assert "uptime_seconds" in data
    assert "timestamp" in data


def test_health_db_ok(admin_client: TestClient):
    """Health indicates DB is 'ok'."""
    r = admin_client.get("/health")
    assert r.json()["db"] == "ok"


def test_health_version_format(admin_client: TestClient):
    """Version field is present and non-empty."""
    r = admin_client.get("/health")
    version = r.json()["version"]
    assert isinstance(version, str)
    assert len(version) > 0


def test_health_uptime_is_integer(admin_client: TestClient):
    """Uptime is a non-negative integer."""
    r = admin_client.get("/health")
    uptime = r.json()["uptime_seconds"]
    assert isinstance(uptime, int)
    assert uptime >= 0


def test_health_timestamp_iso_format(admin_client: TestClient):
    """Timestamp is in ISO 8601 format with Z suffix."""
    r = admin_client.get("/health")
    timestamp = r.json()["timestamp"]
    assert timestamp.endswith("Z")
    # Basic validation: should be parseable as ISO datetime
    assert "T" in timestamp
