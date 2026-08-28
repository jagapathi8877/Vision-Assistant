"""Test voice command router and intent matching."""
import pytest
from backend.core.command_router import CommandRouter


@pytest.fixture
def router():
    return CommandRouter()


def test_route_emergency_commands(router):
    """Verify emergency commands route with high priority."""
    for phrase in ["emergency", "help me please", "danger ahead", "i need help"]:
        match = router.route(phrase)
        assert match.action == "emergency"
        assert match.confidence > 0.0


def test_route_currency_commands(router):
    """Verify currency identification commands route properly."""
    for phrase in ["how much money is this", "what note is this", "identify currency", "check cash"]:
        match = router.route(phrase)
        assert match.action == "currency"


def test_route_scene_commands(router):
    """Verify scene description commands route properly."""
    for phrase in ["describe surroundings", "what is in front of me", "look around", "scene"]:
        match = router.route(phrase)
        assert match.action == "describe"


def test_route_ocr_commands(router):
    """Verify OCR commands route properly."""
    for phrase in ["read this text", "what does it say", "read the sign"]:
        match = router.route(phrase)
        assert match.action == "ocr"


def test_route_repeat_and_stop(router):
    """Verify repeat and stop commands route properly."""
    assert router.route("say that again").action == "repeat"
    assert router.route("please quiet").action == "stop"
    assert router.route("shut up").action == "stop"


def test_route_empty_and_unknown(router):
    """Verify empty and unknown phrases return unknown action."""
    assert router.route("").action == "unknown"
    assert router.route("play quantum computing podcast").action == "unknown"
