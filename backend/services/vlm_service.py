"""
VLM Service — Gemini 2.0 Flash Vision multimodal analysis.

Sends camera frames directly to Gemini Vision with task-specific
assistive prompts for scene understanding, currency recognition,
document reading, and interactive object identification.
"""

from __future__ import annotations

import base64
from google import genai
from google.genai import types

from backend import config


# ─── Assistive Prompt Templates ──────────────────────────

PROMPTS = {
    "awareness": (
        "You are an AI assistant helping a visually impaired person navigate safely. "
        "Analyze this camera frame and provide a VERY brief (1 sentence max) summary of what's important. "
        "Focus ONLY on: obstacles in the path, people nearby, or significant objects. "
        "Use spatial directions (left, right, ahead, behind). "
        "If the scene is clear and safe, respond with exactly: 'Path is clear.' "
        "Do NOT describe colors, lighting, or irrelevant background details."
    ),

    "scene": (
        "You are an AI assistant helping a visually impaired person understand their surroundings. "
        "Describe what you see in this image in 2-3 clear sentences. "
        "Focus on:\n"
        "1. Objects present and their spatial positions (left, right, ahead, nearby)\n"
        "2. Any obstacles or safety concerns\n"
        "3. The general environment (indoor/outdoor, room type)\n"
        "Use simple, helpful language. Speak as if guiding someone who cannot see."
    ),

    "currency": (
        "You are an AI assistant helping a visually impaired person identify currency. "
        "Look at this image carefully and identify any currency notes or coins. "
        "For Indian Rupee notes, identify:\n"
        "1. The exact denomination (₹10, ₹20, ₹50, ₹100, ₹200, ₹500, ₹2000)\n"
        "2. Which side is facing up (front/back)\n"
        "3. The condition (new, worn, torn)\n"
        "If no currency is visible, say 'I don't see any currency in the image.' "
        "Be confident and precise — the user depends on your accuracy for financial transactions."
    ),

    "ocr": (
        "You are an AI assistant helping a visually impaired person read text. "
        "Read ALL text visible in this image. This could be:\n"
        "- Medicine labels (name, dosage, expiry date)\n"
        "- Street signs or door signs\n"
        "- Food packaging or ingredient lists\n"
        "- Documents, receipts, or printed text\n"
        "- Digital screens or displays\n"
        "Read the text exactly as written, then briefly explain what it means if relevant. "
        "If no text is visible, say 'I don't see any readable text in this image.'"
    ),

    "identify": (
        "You are an AI assistant helping a visually impaired person identify objects. "
        "Look at this image and identify the main object(s) the person is likely asking about. "
        "Describe:\n"
        "1. What the object is (be specific — e.g., 'blue plastic lunch box' not just 'container')\n"
        "2. Its approximate size and shape\n"
        "3. Any text, labels, or brand names visible on it\n"
        "4. Its condition or state (open, closed, full, empty)\n"
        "Be precise and helpful — the user cannot see and depends entirely on your description."
    ),
}


class VLMService:
    """
    Gemini 2.0 Flash Vision service for multimodal scene analysis.
    
    Supports multiple assistive modes: awareness, scene, currency, ocr, identify.
    """

    def __init__(self):
        self._client = None
        self._model = config.GEMINI_MODEL
        self._last_scene = ""  # Track last scene to detect changes
        self._ensure_client()

    def _ensure_client(self):
        """Initialize or reload genai.Client if API key is available."""
        import os
        api_key = config.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY", "")
        if api_key and not self._client:
            self._client = genai.Client(api_key=api_key)
            print(f"[VLM] Gemini Vision service active (model={self._model})")

    async def analyze_scene(
        self,
        frame_b64: str,
        mode: str = "scene",
        user_question: str = "",
    ) -> str:
        """
        Analyze a camera frame using Gemini Vision with multi-model fallback.

        Args:
            frame_b64: Base64-encoded JPEG image
            mode: One of 'awareness', 'scene', 'currency', 'ocr', 'identify'
            user_question: Optional user question for 'identify' mode

        Returns:
            Natural language description string
        """
        self._ensure_client()
        if not self._client:
            return "Gemini API key is not configured. Please add GEMINI_API_KEY to your .env file."

        try:
            # Strip data URI prefix if present
            if "," in frame_b64:
                frame_b64 = frame_b64.split(",", 1)[1]

            image_bytes = base64.b64decode(frame_b64)

            # Build the prompt
            system_prompt = PROMPTS.get(mode, PROMPTS["scene"])
            
            # For identify mode with a user question, append it
            user_content = system_prompt
            if mode == "identify" and user_question:
                user_content += f"\n\nThe user asks: \"{user_question}\""

            # Create image part
            image_part = types.Part.from_bytes(
                data=image_bytes,
                mime_type="image/jpeg",
            )

            # Try primary model, fallback to alternative models on rate limit
            models_to_try = [
                self._model,
                "gemini-3.6-flash",
                "gemini-3.5-flash-lite",
                "gemini-2.5-flash",
            ]
            # Deduplicate while preserving order
            seen = set()
            models_to_try = [m for m in models_to_try if not (m in seen or seen.add(m))]

            last_error = None
            for model_name in models_to_try:
                try:
                    response = self._client.models.generate_content(
                        model=model_name,
                        contents=[user_content, image_part],
                        config=types.GenerateContentConfig(
                            temperature=0.3,
                            max_output_tokens=300,
                        ),
                    )

                    description = response.text.strip() if response.text else ""

                    if description:
                        # For awareness mode, track scene changes
                        if mode == "awareness":
                            if description == self._last_scene:
                                return ""
                            self._last_scene = description

                        print(f"[VLM] ({model_name}) {mode}: {description[:80]}...")
                        return description

                except Exception as model_err:
                    err_str = str(model_err).lower()
                    last_error = model_err
                    print(f"[VLM] Model {model_name} failed: {model_err}")
                    if "429" in err_str or "quota" in err_str or "404" in err_str or "not_found" in err_str:
                        continue  # Try next model
                    break

            if last_error:
                error_msg = str(last_error)
                if "quota" in error_msg.lower() or "429" in error_msg:
                    return "Rate limit reached. Please wait a few seconds and try again."
                return f"Vision error: {error_msg[:100]}"

            return "I couldn't analyze the image. Please try again."

        except Exception as e:
            print(f"[VLM] Error in {mode} analysis: {e}")
            return "Sorry, I couldn't analyze the image right now. Please try again."

    def has_scene_changed(self, new_description: str) -> bool:
        """Check if the scene has meaningfully changed from the last analysis."""
        if not self._last_scene:
            return True
        if not new_description:
            return False
        # Simple check — if descriptions differ significantly
        return new_description != self._last_scene

    def get_info(self) -> dict:
        """Return service info."""
        return {
            "model": self._model,
            "loaded": True,
            "type": "gemini-vlm",
        }
