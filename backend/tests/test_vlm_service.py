"""Test VLM prompt templates and service helpers."""
import pytest
from unittest.mock import AsyncMock, patch
from backend.services.vlm_service import PROMPTS, VLMService


def test_prompts_coverage():
    """Verify all specialized assistive prompt modes are defined."""
    required_modes = ["awareness", "scene", "currency", "ocr", "identify"]
    for mode in required_modes:
        assert mode in PROMPTS
        assert len(PROMPTS[mode]) > 50


def test_currency_prompt_contains_inr_denominations():
    """Verify Indian currency prompt contains key rupee denominations."""
    currency_prompt = PROMPTS["currency"]
    assert "Indian Rupee" in currency_prompt
    assert "₹500" in currency_prompt
    assert "₹100" in currency_prompt


def test_ocr_prompt_contains_medical_and_signs():
    """Verify OCR prompt emphasizes medicine and signage."""
    ocr_prompt = PROMPTS["ocr"]
    assert "Medicine labels" in ocr_prompt
    assert "Street signs" in ocr_prompt


@pytest.mark.asyncio
async def test_vlm_service_no_key():
    """Verify clean fallback message when no API key is set."""
    service = VLMService()
    service._client = None
    with patch.object(service, '_ensure_client'):
        result = await service.analyze_scene("fake_base64", mode="scene")
        assert "Gemini API key is not configured" in result
