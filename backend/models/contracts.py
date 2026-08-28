"""
Data contracts for the AITAM assistive tech pipeline.

These three schemas are the fixed seam that lets all components
work in parallel. Do NOT change these shapes without coordinating
with the full team.
"""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field
from datetime import datetime


# ──────────────────────────────────────────────
# 1. INPUT EVENT — tagged by type
# ──────────────────────────────────────────────

class InputEvent(BaseModel):
    """Unified input from camera, microphone, or text entry."""
    type: Literal["voice", "text", "frame"]
    payload: str  # base64 image, raw text, or audio reference
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    lang: str = "en"


# ──────────────────────────────────────────────
# 2. VISION OUTPUT — YOLO detection results
# ──────────────────────────────────────────────

class DetectedObject(BaseModel):
    """A single detected object from YOLO inference."""
    label: str            # e.g., "person", "chair", "car"
    conf: float           # confidence 0.0 - 1.0
    bbox: list[float]     # [x1, y1, x2, y2] normalized 0-1
    position: str = ""    # human-readable: "center", "left", "right", "top", "bottom"


class VisionOutput(BaseModel):
    """Full detection result for a single frame."""
    objects: list[DetectedObject] = Field(default_factory=list)
    text_regions: list[str] = Field(default_factory=list)
    frame_id: str = ""
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


# ──────────────────────────────────────────────
# 3. ASSISTANT EVENT — orchestration decision
# ──────────────────────────────────────────────

class AssistantEvent(BaseModel):
    """Output of the orchestration brain — what to say and how."""
    event_type: Literal["object", "obstacle", "ocr", "command", "emergency", "scene", "currency", "identify"]
    priority: int = 0             # 0 (suppress) to 5 (emergency)
    message: str = ""             # what to speak
    should_speak: bool = False    # did it pass the filter?
    tts_route: Literal["browser", "sarvam"] = "browser"  # cost routing
    source_frame_id: Optional[str] = None
    objects: list[DetectedObject] = Field(default_factory=list)


# ──────────────────────────────────────────────
# 4. OBSERVATION DIFF — memory comparison result
# ──────────────────────────────────────────────

class ObservationDiff(BaseModel):
    """Result of comparing current frame against recent memory."""
    new_objects: list[DetectedObject] = Field(default_factory=list)
    disappeared_objects: list[DetectedObject] = Field(default_factory=list)
    is_scene_changed: bool = False


# ──────────────────────────────────────────────
# 5. API REQUEST/RESPONSE SCHEMAS
# ──────────────────────────────────────────────

class DetectRequest(BaseModel):
    """Request to the /api/detect endpoint."""
    frame: str  # base64-encoded JPEG


class DetectResponse(BaseModel):
    """Response from the /api/detect endpoint."""
    vision_output: VisionOutput


class TTSRequest(BaseModel):
    """Request to the /api/tts endpoint."""
    text: str
    lang: str = "en"


class CommandRequest(BaseModel):
    """Request to the /api/process-command endpoint."""
    text: str              # transcribed voice command
    frame: str = ""        # optional current frame (base64)


class CommandResponse(BaseModel):
    """Response from the /api/process-command endpoint."""
    response_text: str
    tts_route: Literal["browser", "sarvam"] = "sarvam"
    event_type: str = "command"


class ProcessFrameRequest(BaseModel):
    """Request to the /api/process-frame endpoint."""
    frame: str  # base64-encoded JPEG


class VLMAnalyzeRequest(BaseModel):
    """Request to the /api/vlm/analyze endpoint."""
    frame: str              # base64-encoded JPEG
    mode: str = "scene"     # scene, currency, ocr, identify, awareness
    question: str = ""      # optional user question for identify mode


class VLMAnalyzeResponse(BaseModel):
    """Response from the /api/vlm/analyze endpoint."""
    description: str
    mode: str
    tts_route: Literal["browser", "sarvam"] = "sarvam"


class EmergencyRequest(BaseModel):
    """Request to the /api/emergency endpoint."""
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    location: Optional[str] = None


class EmergencyResponse(BaseModel):
    """Response from the /api/emergency endpoint."""
    status: str = "triggered"
    message: str = "Emergency alert activated"


class HealthResponse(BaseModel):
    """Response from the /health endpoint."""
    status: str = "ok"
    version: str = "1.0.0"
    vision_mode: str = ""
    yolo_model: str = ""
    keys_loaded: int = 0


class KeyPoolStatus(BaseModel):
    """Status of a single key in the rotation pool."""
    index: int
    is_active: bool = True
    is_rate_limited: bool = False
    is_exhausted: bool = False
    total_calls: int = 0
    cooldown_remaining_seconds: float = 0.0


class DebugStatus(BaseModel):
    """Full debug status for the debug panel."""
    key_pool: list[KeyPoolStatus] = Field(default_factory=list)
    active_key_index: int = 0
    awareness_loop_active: bool = True
    last_detection_count: int = 0
    total_events_processed: int = 0
