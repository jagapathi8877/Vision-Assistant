"""
Assistant routes — the full orchestration pipeline.

POST /api/process-frame  → Awareness loop (frame → VLM awareness → speech)
POST /api/process-command → Interaction loop (text → CommandRouter → VLM → Response)
"""

from fastapi import APIRouter
from backend.models.contracts import (
    ProcessFrameRequest, AssistantEvent,
    CommandRequest, CommandResponse,
)

router = APIRouter()


@router.post("/process-frame", response_model=AssistantEvent)
async def process_frame(request: ProcessFrameRequest):
    """
    Awareness loop endpoint — VLM-based scene analysis.
    
    frame → Gemini Vision (awareness mode) → scene description
          → speech cooldown → AssistantEvent
    """
    import backend.main as app_module

    if not request.frame:
        return AssistantEvent(
            event_type="scene", priority=0, message="",
            should_speak=False, tts_route="browser",
        )

    # Use VLM for awareness
    if app_module.vlm_service:
        description = await app_module.vlm_service.analyze_scene(
            frame_b64=request.frame,
            mode="awareness",
        )

        if not description or description == "Path is clear.":
            return AssistantEvent(
                event_type="scene", priority=0, message="",
                should_speak=False, tts_route="browser",
            )

        # Apply speech cooldown
        event = AssistantEvent(
            event_type="scene",
            priority=3,
            message=description,
            should_speak=True,
            tts_route="browser",
        )
        event = app_module.speech_cooldown.apply(event)
        return event

    # No VLM available
    return AssistantEvent(
        event_type="scene", priority=0, message="",
        should_speak=False, tts_route="browser",
    )


@router.post("/process-command", response_model=CommandResponse)
async def process_command(request: CommandRequest):
    """
    Interaction loop endpoint — process a voice command.
    
    text → CommandRouter → VLM/Service → response
    """
    import backend.main as app_module

    # 1. Route the command
    match = app_module.command_router.route(request.text)

    # 2. Execute based on action
    if match.action == "emergency":
        return CommandResponse(
            response_text="Emergency mode activated. Sending alert now.",
            tts_route="browser",
            event_type="emergency",
        )

    elif match.action == "describe":
        # Scene description via Gemini VLM
        try:
            if request.frame and app_module.vlm_service:
                description = await app_module.vlm_service.analyze_scene(
                    request.frame, "scene"
                )
                return CommandResponse(
                    response_text=description,
                    tts_route="sarvam",
                    event_type="scene",
                )
            else:
                return CommandResponse(
                    response_text="Please enable the camera so I can describe your surroundings.",
                    tts_route="browser",
                    event_type="scene",
                )
        except Exception as e:
            print(f"[ASSISTANT] Scene description error: {e}")
            return CommandResponse(
                response_text="Sorry, I couldn't describe the scene right now. Please try again.",
                tts_route="browser",
                event_type="command",
            )

    elif match.action == "currency":
        # Currency recognition via Gemini VLM
        try:
            if request.frame and app_module.vlm_service:
                description = await app_module.vlm_service.analyze_scene(
                    request.frame, "currency"
                )
                return CommandResponse(
                    response_text=description,
                    tts_route="sarvam",
                    event_type="currency",
                )
            else:
                return CommandResponse(
                    response_text="Please point the camera at the currency note.",
                    tts_route="browser",
                    event_type="currency",
                )
        except Exception as e:
            print(f"[ASSISTANT] Currency recognition error: {e}")
            return CommandResponse(
                response_text="Sorry, I couldn't identify the currency. Please try again.",
                tts_route="browser",
                event_type="command",
            )

    elif match.action == "identify":
        # Object identification via Gemini VLM
        try:
            if request.frame and app_module.vlm_service:
                description = await app_module.vlm_service.analyze_scene(
                    request.frame, "identify", request.text
                )
                return CommandResponse(
                    response_text=description,
                    tts_route="sarvam",
                    event_type="identify",
                )
            else:
                return CommandResponse(
                    response_text="Please enable the camera so I can identify the object.",
                    tts_route="browser",
                    event_type="identify",
                )
        except Exception as e:
            print(f"[ASSISTANT] Object identification error: {e}")
            return CommandResponse(
                response_text="Sorry, I couldn't identify the object. Please try again.",
                tts_route="browser",
                event_type="command",
            )

    elif match.action == "ocr":
        # Text reading via Gemini VLM
        try:
            if request.frame and app_module.vlm_service:
                text = await app_module.vlm_service.analyze_scene(
                    request.frame, "ocr"
                )
                return CommandResponse(
                    response_text=text,
                    tts_route="sarvam",
                    event_type="ocr",
                )
            else:
                return CommandResponse(
                    response_text="Please point the camera at the text you want me to read.",
                    tts_route="browser",
                    event_type="ocr",
                )
        except Exception as e:
            print(f"[ASSISTANT] OCR error: {e}")
            return CommandResponse(
                response_text="Sorry, I couldn't read the text. Try again.",
                tts_route="browser",
                event_type="ocr",
            )

    elif match.action == "repeat":
        return CommandResponse(
            response_text="",
            tts_route="browser",
            event_type="command",
        )

    elif match.action == "stop":
        return CommandResponse(
            response_text="Okay, going quiet. I'll resume in 60 seconds.",
            tts_route="browser",
            event_type="command",
        )

    else:
        # Unknown command — try as a general question with VLM identify mode
        if request.frame and app_module.vlm_service:
            try:
                description = await app_module.vlm_service.analyze_scene(
                    request.frame, "identify", request.text
                )
                return CommandResponse(
                    response_text=description,
                    tts_route="sarvam",
                    event_type="identify",
                )
            except Exception:
                pass

        return CommandResponse(
            response_text=f"I heard: {request.text}. Try saying 'describe surroundings', 'read this', 'currency', or 'what is this'.",
            tts_route="browser",
            event_type="command",
        )
