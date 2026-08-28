"""
AITAM Backend — FastAPI application entry point.

AI Assistive Tech for Visually Impaired Users.
Runs YOLOv8 object detection + Sarvam AI services (STT/TTS/LLM/OCR)
with full orchestration pipeline (Memory → Filter → Priority → Cooldown).
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend import config
from backend.models.contracts import HealthResponse

# Services
from backend.services.key_manager import KeyManager
from backend.services.vision_service import VisionService
from backend.services.speech_service import SpeechService
from backend.services.reasoning_service import ReasoningService
from backend.services.ocr_service import OCRService

# Orchestration core
from backend.core.observation_memory import ObservationMemory
from backend.core.event_filter import EventFilter
from backend.core.priority_engine import PriorityEngine
from backend.core.speech_cooldown import SpeechCooldown
from backend.core.command_router import CommandRouter


# ─── Global service instances ────────────────────────────
key_manager: KeyManager = None
vision_service: VisionService = None
speech_service: SpeechService = None
reasoning_service: ReasoningService = None
ocr_service: OCRService = None

# Orchestration core
observation_memory: ObservationMemory = None
event_filter: EventFilter = None
priority_engine: PriorityEngine = None
speech_cooldown: SpeechCooldown = None
command_router: CommandRouter = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize all services at startup, clean up on shutdown."""
    global key_manager, vision_service, speech_service, reasoning_service, ocr_service
    global observation_memory, event_filter, priority_engine, speech_cooldown, command_router

    print("=" * 60)
    print("  AITAM Backend — Starting Up")
    print("=" * 60)

    # 1. Load API keys from Sarvam_API_keys file
    sarvam_keys = config.load_sarvam_keys()
    key_manager = KeyManager(sarvam_keys)

    # 2. Initialize YOLOv8
    print("[STARTUP] Loading YOLOv8...")
    vision_service = VisionService()

    # 3. Initialize Sarvam services (all go through Key Manager)
    speech_service = SpeechService(key_manager)
    reasoning_service = ReasoningService(key_manager)
    ocr_service = OCRService(key_manager)

    # 4. Initialize orchestration core
    observation_memory = ObservationMemory()
    event_filter = EventFilter()
    priority_engine = PriorityEngine()
    speech_cooldown = SpeechCooldown()
    command_router = CommandRouter()

    print("[STARTUP] Orchestration core initialized")
    print(f"  - Observation memory: {config.OBSERVATION_MEMORY_SIZE} frames")
    print(f"  - Speech cooldown: {config.SPEECH_COOLDOWN_SECONDS}s")
    print(f"  - Min priority threshold: {config.MIN_PRIORITY_THRESHOLD}")

    print("=" * 60)
    print("  AITAM Backend — Ready")
    print(f"  YOLOv8 model: {config.YOLO_MODEL_PATH}")
    print(f"  Sarvam keys loaded: {key_manager.pool_size}")
    print(f"  Server: http://{config.HOST}:{config.PORT}")
    print("=" * 60)

    yield  # App runs here

    # Shutdown cleanup
    print("[SHUTDOWN] Cleaning up services...")
    await speech_service.close()
    await reasoning_service.close()
    await ocr_service.close()
    print("[SHUTDOWN] Done.")


# ─── Create FastAPI app ──────────────────────────────────

app = FastAPI(
    title="AITAM - AI Assistive Tech",
    description="AI-powered assistive technology for visually impaired users",
    version="1.0.0",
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


# ─── Health Check ────────────────────────────────────────

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check — verifies all services are loaded."""
    model_info = vision_service.get_model_info() if vision_service else {}
    return HealthResponse(
        status="ok",
        version="1.0.0",
        vision_mode="yolov8",
        yolo_model=model_info.get("model", ""),
        keys_loaded=key_manager.pool_size if key_manager else 0,
    )


@app.get("/api/debug/keys")
async def debug_key_status():
    """Debug — returns key pool status."""
    if not key_manager:
        return {"error": "Key manager not initialized"}
    return {"keys": key_manager.get_pool_status()}


@app.get("/api/debug/memory")
async def debug_memory_status():
    """Debug — returns observation memory status."""
    if not observation_memory:
        return {"error": "Memory not initialized"}
    return {
        "frame_count": observation_memory.frame_count,
        "recent_objects": [
            {"label": obj.label, "position": obj.position, "conf": obj.conf}
            for obj in observation_memory.get_recent_objects()
        ],
    }


# ─── Import and include route modules ────────────────────
from backend.routes import vision, speech, assistant, emergency

app.include_router(vision.router, prefix="/api", tags=["Vision"])
app.include_router(speech.router, prefix="/api", tags=["Speech"])
app.include_router(assistant.router, prefix="/api", tags=["Assistant"])
app.include_router(emergency.router, prefix="/api", tags=["Emergency"])
