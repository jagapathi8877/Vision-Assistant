"""
AITAM Backend — FastAPI application entry point.

AI Assistive Tech for Visually Impaired Users.
Primary: Gemini 2.0 Flash Vision (Multimodal VLM)
Voice: Sarvam AI services (STT/TTS)
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend import config
from backend.models.contracts import HealthResponse

# Services
from backend.services.key_manager import KeyManager
from backend.services.speech_service import SpeechService
from backend.services.vlm_service import VLMService

# Orchestration core
from backend.core.speech_cooldown import SpeechCooldown
from backend.core.command_router import CommandRouter


# ─── Global service instances ────────────────────────────
key_manager: KeyManager = None
vlm_service: VLMService = None
speech_service: SpeechService = None

# Orchestration core
speech_cooldown: SpeechCooldown = None
command_router: CommandRouter = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize all services at startup, clean up on shutdown."""
    global key_manager, vlm_service, speech_service
    global speech_cooldown, command_router

    print("=" * 60)
    print("  AITAM 2.0 Backend — Starting Up")
    print("  Powered by Gemini 2.0 Flash Vision")
    print("=" * 60)

    # 1. Load API keys from Sarvam_API_keys file
    sarvam_keys = config.load_sarvam_keys()
    key_manager = KeyManager(sarvam_keys)

    # 2. Initialize Gemini VLM (primary vision engine)
    print("[STARTUP] Initializing Gemini Vision...")
    vlm_service = VLMService()
    if config.GEMINI_API_KEY:
        print(f"[STARTUP] Gemini VLM ready (model={config.GEMINI_MODEL})")
    else:
        print("[STARTUP] [NOTE] Add GEMINI_API_KEY to backend/.env to activate vision features.")

    # 3. Initialize Sarvam services
    speech_service = SpeechService(key_manager)

    # 4. Initialize orchestration core
    speech_cooldown = SpeechCooldown()
    command_router = CommandRouter()

    print("[STARTUP] Orchestration core initialized")
    print(f"  - Speech cooldown: {config.SPEECH_COOLDOWN_SECONDS}s")
    print(f"  - VLM scene interval: {config.VLM_SCENE_INTERVAL_MS}ms")

    print("=" * 60)
    print("  AITAM 2.0 Backend — Ready")
    print(f"  Vision: Gemini {config.GEMINI_MODEL}")
    print(f"  Sarvam keys: {key_manager.pool_size}")
    print(f"  Server: http://{config.HOST}:{config.PORT}")
    print("=" * 60)

    yield  # App runs here

    # Shutdown cleanup
    print("[SHUTDOWN] Cleaning up services...")
    await speech_service.close()
    print("[SHUTDOWN] Done.")


# ─── Create FastAPI app ──────────────────────────────────

app = FastAPI(
    title="AITAM 2.0 - AI Assistive Tech",
    description="Multimodal AI-powered assistive technology for visually impaired users",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS — allow frontend to call backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Health Check & Root ─────────────────────────────────

@app.get("/")
async def root():
    """Root endpoint — service status."""
    return {
        "status": "ok",
        "service": "AITAM 2.0 - Multimodal Vision Assistant",
        "version": "2.0.0",
        "docs": "/docs",
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check — verifies all services are loaded."""
    vlm_info = vlm_service.get_info() if vlm_service else {}
    return HealthResponse(
        status="ok",
        version="2.0.0",
        vision_mode="gemini-vlm",
        yolo_model=vlm_info.get("model", ""),
        keys_loaded=key_manager.pool_size if key_manager else 0,
    )


@app.get("/api/debug/keys")
async def debug_key_status():
    """Debug — returns key pool status."""
    if not key_manager:
        return {"error": "Key manager not initialized"}
    return {"keys": key_manager.get_pool_status()}


# ─── Import and include route modules ────────────────────
from backend.routes import speech, assistant, emergency, vlm

app.include_router(speech.router, prefix="/api", tags=["Speech"])
app.include_router(assistant.router, prefix="/api", tags=["Assistant"])
app.include_router(emergency.router, prefix="/api", tags=["Emergency"])
app.include_router(vlm.router, prefix="/api", tags=["VLM"])
