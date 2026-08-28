"""Test Pydantic models and data validation contracts."""
import pytest
from pydantic import ValidationError
from backend.models.contracts import (
    DetectRequest,
    DetectResponse,
    TTSRequest,
    CommandRequest,
    CommandResponse,
    VLMAnalyzeRequest,
    VLMAnalyzeResponse,
    EmergencyRequest,
    EmergencyResponse,
    HealthResponse,
)


def test_vlm_analyze_request_defaults():
    """Verify VLMAnalyzeRequest has correct defaults and validation."""
    req = VLMAnalyzeRequest(frame="data:image/jpeg;base64,12345")
    assert req.mode == "scene"
    assert req.question == ""
    assert req.frame == "data:image/jpeg;base64,12345"


def test_vlm_analyze_request_modes():
    """Verify VLMAnalyzeRequest accepts custom mode and question."""
    req = VLMAnalyzeRequest(
        frame="data:image/jpeg;base64,abcde",
        mode="currency",
        question="Identify note"
    )
    assert req.mode == "currency"
    assert req.question == "Identify note"


def test_vlm_analyze_response():
    """Verify VLMAnalyzeResponse schema."""
    res = VLMAnalyzeResponse(
        description="A chair 3 feet ahead",
        mode="scene",
        tts_route="sarvam"
    )
    assert res.description == "A chair 3 feet ahead"
    assert res.mode == "scene"
    assert res.tts_route == "sarvam"


def test_command_request():
    """Verify CommandRequest validation."""
    req = CommandRequest(text="what is this?")
    assert req.text == "what is this?"
    assert req.frame == ""


def test_tts_request_validation():
    """Verify TTSRequest validates required fields."""
    req = TTSRequest(text="Hello", lang="en")
    assert req.text == "Hello"
    assert req.lang == "en"

    with pytest.raises(ValidationError):
        TTSRequest()  # missing required 'text'
