"""
Speech Service — Sarvam STT and TTS with Key Manager rotation.

STT: Sarvam saaras:v3 → browser fallback
TTS: Sarvam bulbul:v3 → browser fallback

All calls go through the Key Manager for automatic rotation on 429/exhaustion.
"""

from __future__ import annotations

import base64
import io
import httpx

from backend import config
from backend.services.key_manager import (
    KeyManager,
    AllKeysExhausted,
    RateLimitError,
    CreditExhaustedError,
)


class SpeechService:
    """Sarvam STT + TTS service with key rotation."""

    def __init__(self, key_manager: KeyManager):
        self._km = key_manager
        self._client = httpx.AsyncClient(timeout=30.0)

    async def speech_to_text(self, audio_bytes: bytes, filename: str = "audio.wav") -> dict:
        """
        Transcribe audio using Sarvam STT (saaras:v3).

        Args:
            audio_bytes: Raw audio file bytes (WAV or MP3)
            filename: Original filename for content-type detection

        Returns:
            {"text": "transcribed text", "lang": "en"}

        Raises:
            AllKeysExhausted: If all keys are down (caller should use browser STT)
        """
        async def _call(api_key: str) -> dict:
            files = {
                "file": (filename, audio_bytes, "audio/wav"),
            }
            data = {
                "model": config.SARVAM_STT_MODEL,
                "language_code": config.DEFAULT_LANGUAGE,
            }

            response = await self._client.post(
                config.SARVAM_STT_ENDPOINT,
                headers={"api-subscription-key": api_key},
                files=files,
                data=data,
            )

            if response.status_code == 429:
                retry_after = float(response.headers.get("Retry-After", "60"))
                raise RateLimitError(key=api_key, retry_after=retry_after)
            elif response.status_code in (402, 403):
                raise CreditExhaustedError(key=api_key)

            response.raise_for_status()
            result = response.json()

            return {
                "text": result.get("transcript", ""),
                "lang": "en",
            }

        return await self._km.execute_with_retry(_call)

    async def text_to_speech(self, text: str) -> bytes:
        """
        Convert text to speech using Sarvam TTS (bulbul:v3).

        Args:
            text: Text to synthesize

        Returns:
            Audio bytes (WAV format)

        Raises:
            AllKeysExhausted: If all keys are down (caller should use browser TTS)
        """
        async def _call(api_key: str) -> bytes:
            payload = {
                "input": text,
                "model": config.SARVAM_TTS_MODEL,
                "language_code": config.DEFAULT_LANGUAGE,
                "speaker": "meera",  # Default English voice
                "enable_preprocessing": True,
            }

            response = await self._client.post(
                config.SARVAM_TTS_ENDPOINT,
                headers={
                    "api-subscription-key": api_key,
                    "Content-Type": "application/json",
                },
                json=payload,
            )

            if response.status_code == 429:
                retry_after = float(response.headers.get("Retry-After", "60"))
                raise RateLimitError(key=api_key, retry_after=retry_after)
            elif response.status_code in (402, 403):
                raise CreditExhaustedError(key=api_key)

            response.raise_for_status()
            result = response.json()

            # Sarvam TTS returns base64-encoded audio
            audio_b64 = result.get("audio", result.get("audios", [""])[0])
            if isinstance(audio_b64, list):
                audio_b64 = audio_b64[0] if audio_b64 else ""

            audio_bytes = base64.b64decode(audio_b64)
            return audio_bytes

        return await self._km.execute_with_retry(_call)

    async def close(self):
        """Close the HTTP client."""
        await self._client.aclose()
