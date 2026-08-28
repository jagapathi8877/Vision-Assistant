"""
OCR Service — Text extraction via Sarvam Document AI.

Uses the Sarvam doc-ai/digitise endpoint to extract text from camera frames.
Falls through Key Manager for rotation.
"""

from __future__ import annotations

import base64
import httpx

from backend import config
from backend.services.key_manager import (
    KeyManager,
    AllKeysExhausted,
    RateLimitError,
    CreditExhaustedError,
)


class OCRService:
    """
    OCR via Sarvam Document AI.

    Extracts text from camera frame images using Sarvam's
    document digitization endpoint.
    """

    def __init__(self, key_manager: KeyManager):
        self._km = key_manager
        self._client = httpx.AsyncClient(timeout=30.0)

    async def extract_text(self, frame_b64: str) -> str:
        """
        Extract text from a base64-encoded image frame.

        Args:
            frame_b64: Base64-encoded JPEG/PNG image

        Returns:
            Extracted text string, or error message

        Raises:
            AllKeysExhausted: If all keys are down
        """
        # Strip data URL prefix if present
        clean_b64 = frame_b64.split(",", 1)[-1] if "," in frame_b64 else frame_b64
        image_bytes = base64.b64decode(clean_b64)

        async def _call(api_key: str) -> str:
            # Send as binary image upload
            files = {
                "file": ("frame.jpg", image_bytes, "image/jpeg"),
            }

            response = await self._client.post(
                config.SARVAM_OCR_ENDPOINT,
                headers={"api-subscription-key": api_key},
                files=files,
            )

            if response.status_code == 429:
                retry_after = float(response.headers.get("Retry-After", "60"))
                raise RateLimitError(key=api_key, retry_after=retry_after)
            elif response.status_code in (402, 403):
                raise CreditExhaustedError(key=api_key)

            response.raise_for_status()
            result = response.json()

            # Extract text from the response
            # Sarvam DocAI may return structured output — extract plain text
            extracted_text = ""
            if isinstance(result, dict):
                # Try common response fields
                extracted_text = (
                    result.get("text", "")
                    or result.get("content", "")
                    or result.get("extracted_text", "")
                    or result.get("output", "")
                )

                # If it's a job-based response, check for pages
                pages = result.get("pages", [])
                if pages:
                    page_texts = []
                    for page in pages:
                        page_text = page.get("text", "") or page.get("content", "")
                        if page_text:
                            page_texts.append(page_text)
                    extracted_text = " ".join(page_texts)

            elif isinstance(result, str):
                extracted_text = result

            return extracted_text.strip() if extracted_text else "No text detected in the image."

        try:
            return await self._km.execute_with_retry(_call)
        except AllKeysExhausted:
            return "Unable to read text right now. Please try again in a moment."
        except Exception as e:
            print(f"[OCR] Error: {e}")
            return "Sorry, I couldn't read the text. Try pointing the camera more directly at the text."

    async def close(self):
        """Close the HTTP client."""
        await self._client.aclose()
