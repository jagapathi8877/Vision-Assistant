"""
Reasoning Service — Scene description via sarvam-105b.

Takes YOLO detection results (object list + positions) and generates
a natural language scene description using Sarvam LLM.

No image input needed — YOLO already extracted the visual information.
sarvam-105b converts structured detections into human narration.
"""

from __future__ import annotations

import httpx

from backend import config
from backend.models.contracts import VisionOutput
from backend.services.key_manager import (
    KeyManager,
    AllKeysExhausted,
    RateLimitError,
    CreditExhaustedError,
)


SCENE_DESCRIPTION_PROMPT = """You are an AI assistant helping a visually impaired person understand their surroundings. Based on the detected objects below, describe the scene briefly and clearly. Focus on:
1. What objects are present and where they are relative to the person
2. Any potential safety concerns (obstacles, moving objects, vehicles)
3. Keep it to 2-3 sentences maximum — be concise and helpful

Detected objects:
{object_list}

Describe the scene in plain, helpful English:"""


class ReasoningService:
    """
    Scene description using sarvam-105b text LLM.

    Flow: YOLO detections → text prompt → sarvam-105b → natural language description
    """

    def __init__(self, key_manager: KeyManager):
        self._km = key_manager
        self._client = httpx.AsyncClient(timeout=30.0)

    def _build_object_list(self, vision_output: VisionOutput) -> str:
        """Convert VisionOutput to human-readable object list for the prompt."""
        if not vision_output.objects:
            return "No objects detected in the current view."

        lines = []
        for obj in vision_output.objects:
            line = (
                f"- {obj.label} (confidence: {obj.conf:.0%}) "
                f"at {obj.position} of frame"
            )
            lines.append(line)

        return "\n".join(lines)

    async def describe_scene(self, vision_output: VisionOutput) -> str:
        """
        Generate a natural language scene description from YOLO detections.

        Args:
            vision_output: Detection results from VisionService

        Returns:
            Natural language scene description string

        Raises:
            AllKeysExhausted: If all keys are down
        """
        if not vision_output.objects:
            return "I don't detect any objects in the current view. The area appears clear."

        object_list = self._build_object_list(vision_output)
        prompt = SCENE_DESCRIPTION_PROMPT.format(object_list=object_list)

        async def _call(api_key: str) -> str:
            payload = {
                "model": config.SARVAM_LLM_MODEL,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "You are a concise, helpful assistant for visually impaired users. "
                            "Always describe scenes in clear, spatial terms (left, right, ahead, nearby). "
                            "Prioritize safety-relevant information."
                        ),
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    },
                ],
                "max_tokens": 200,
                "temperature": 0.3,  # Low temp for consistent, reliable descriptions
            }

            response = await self._client.post(
                config.SARVAM_CHAT_ENDPOINT,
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

            # OpenAI-compatible response format
            description = result["choices"][0]["message"]["content"].strip()
            return description

        try:
            return await self._km.execute_with_retry(_call)
        except AllKeysExhausted:
            # Fallback: generate a basic description from the object list itself
            return self._generate_fallback_description(vision_output)

    def _generate_fallback_description(self, vision_output: VisionOutput) -> str:
        """
        Generate a basic scene description without LLM when all keys are exhausted.
        Rule-based, no API call needed.
        """
        if not vision_output.objects:
            return "No objects detected in the current view."

        parts = []
        for obj in vision_output.objects:
            parts.append(f"a {obj.label} to your {obj.position}")

        if len(parts) == 1:
            return f"I can see {parts[0]}."
        elif len(parts) == 2:
            return f"I can see {parts[0]} and {parts[1]}."
        else:
            items = ", ".join(parts[:-1])
            return f"I can see {items}, and {parts[-1]}."

    async def close(self):
        """Close the HTTP client."""
        await self._client.aclose()
