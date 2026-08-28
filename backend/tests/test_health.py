"""Test health and basic API endpoints."""
import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_root_endpoint():
    """Verify root endpoint responds with active service status."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "AITAM" in data["service"]
    assert data["version"] == "2.0.0"


def test_health_endpoint():
    """Verify health endpoint returns valid telemetry."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["version"] == "2.0.0"
    assert data["vision_mode"] == "gemini-vlm"
    assert "keys_loaded" in data
