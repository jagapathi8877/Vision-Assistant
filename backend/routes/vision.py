"""Vision routes — YOLOv8 object detection endpoint."""

import asyncio
from fastapi import APIRouter
from backend.models.contracts import DetectRequest, DetectResponse, VisionOutput
import backend.main as app_module

router = APIRouter()


@router.post("/detect", response_model=DetectResponse)
async def detect_objects(request: DetectRequest):
    """Run YOLOv8 detection on a camera frame."""
    vision_output = await asyncio.to_thread(app_module.vision_service.detect, request.frame)
    return DetectResponse(vision_output=vision_output)
