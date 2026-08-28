"""Test emergency alert endpoint."""
import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_emergency_trigger_endpoint():
    """Verify POST /api/emergency returns triggered status."""
    response = client.post("/api/emergency", json={"location": "Test Room"})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "triggered"
    assert "Emergency" in data["message"]
