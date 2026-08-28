"""
Configuration loader for AITAM backend.

Reads:
  - API keys from ../Sarvam_API_keys (one raw key per line)
  - All other config from .env file
"""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from backend directory
_backend_dir = Path(__file__).parent
_project_root = _backend_dir.parent

load_dotenv(_backend_dir / ".env")


def load_sarvam_keys() -> list[str]:
    """
    Read API keys from the Sarvam_API_keys file in the project root.
    File format: one raw key per line, no quotes, no commas.
    """
    keys_file = _project_root / "Sarvam_API_keys"

    if not keys_file.exists():
        print(f"[CONFIG] WARNING: Sarvam_API_keys file not found at {keys_file}")
        print("[CONFIG] Create this file with one API key per line.")
        return []

    keys = []
    with open(keys_file, "r", encoding="utf-8") as f:
        for line in f:
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                keys.append(stripped)

    print(f"[CONFIG] Loaded {len(keys)} Sarvam API keys")
    return keys


# ─── Gemini Vision-Language Model ─────────────────────────

GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
VLM_SCENE_INTERVAL_MS: int = int(os.getenv("VLM_SCENE_INTERVAL_MS", "3000"))

# ─── YOLO (optional fallback, not primary) ────────────────

YOLO_MODEL_PATH: str = os.getenv("YOLO_MODEL_PATH", "")
CUSTOM_CLASSES_STR: str = os.getenv("CUSTOM_CLASSES", "")
CUSTOM_CLASSES: list[str] = [c.strip() for c in CUSTOM_CLASSES_STR.split(",") if c.strip()]

# ─── Frame Processing & Detection Quality ─────────────────

FRAME_SAMPLE_INTERVAL_MS: int = int(os.getenv("FRAME_SAMPLE_INTERVAL_MS", "500"))
DETECTION_CONFIDENCE_THRESHOLD: float = float(os.getenv("DETECTION_CONFIDENCE_THRESHOLD", "0.30"))
MIN_BBOX_AREA_THRESHOLD: float = float(os.getenv("MIN_BBOX_AREA_THRESHOLD", "0.015"))
TEMPORAL_CONFIRMATION_FRAMES: int = int(os.getenv("TEMPORAL_CONFIRMATION_FRAMES", "2"))

# ─── Orchestration ───────────────────────────────────────

SPEECH_COOLDOWN_SECONDS: int = int(os.getenv("SPEECH_COOLDOWN_SECONDS", "30"))
MIN_PRIORITY_THRESHOLD: int = int(os.getenv("MIN_PRIORITY_THRESHOLD", "1"))
OBSERVATION_MEMORY_SIZE: int = int(os.getenv("OBSERVATION_MEMORY_SIZE", "5"))

# ─── Server ──────────────────────────────────────────────

HOST: str = os.getenv("HOST", "0.0.0.0")
PORT: int = int(os.getenv("PORT", "8000"))
CORS_ORIGINS: list[str] = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5500,http://127.0.0.1:5500,http://localhost:3000,http://127.0.0.1:3000"
    ).split(",")
    if origin.strip()
]

# ─── Sarvam API ──────────────────────────────────────────

SARVAM_BASE_URL: str = "https://api.sarvam.ai"
SARVAM_STT_ENDPOINT: str = f"{SARVAM_BASE_URL}/speech-to-text"
SARVAM_TTS_ENDPOINT: str = f"{SARVAM_BASE_URL}/text-to-speech"
SARVAM_CHAT_ENDPOINT: str = f"{SARVAM_BASE_URL}/v1/chat/completions"
SARVAM_OCR_ENDPOINT: str = f"{SARVAM_BASE_URL}/doc-ai/v1/job/digitise"

SARVAM_STT_MODEL: str = "saaras:v3"
SARVAM_TTS_MODEL: str = "bulbul:v3"
SARVAM_LLM_MODEL: str = "sarvam-105b"

DEFAULT_LANGUAGE: str = "en-IN"
