"""
VLM routes — direct Gemini Vision analysis endpoint.

POST /api/vlm/analyze → Analyze a frame with a specific assistive mode
"""

from fastapi import APIRouter
from backend.models.contracts import VLMAnalyzeRequest, VLMAnalyzeResponse

router = APIRouter()


@router.post("/vlm/analyze", response_model=VLMAnalyzeResponse)
async def vlm_analyze(request: VLMAnalyzeRequest):
    """
    Analyze a camera frame using Gemini Vision with a specific assistive mode.
    
    Modes: scene, currency, ocr, identify, awareness
    """
    import backend.main as app_module

    if not app_module.vlm_service:
        return VLMAnalyzeResponse(
            description="Vision service is not available. Please check the API key.",
            mode=request.mode,
            tts_route="browser",
        )

    description = await app_module.vlm_service.analyze_scene(
        frame_b64=request.frame,
        mode=request.mode,
        user_question=request.question,
    )

    # Use browser TTS for quick awareness, Sarvam for detailed descriptions
    tts_route = "browser" if request.mode == "awareness" else "sarvam"

    return VLMAnalyzeResponse(
        description=description,
        mode=request.mode,
        tts_route=tts_route,
    )
