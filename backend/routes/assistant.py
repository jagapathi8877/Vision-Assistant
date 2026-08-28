"""
Assistant routes — the full orchestration pipeline.

POST /api/process-frame  → Awareness loop (frame → YOLO → Memory → Filter → Priority → Cooldown)
POST /api/process-command → Interaction loop (text → CommandRouter → Service → Response)
POST /api/scene-describe  → Scene description via sarvam-105b
"""

from fastapi import APIRouter
from backend.models.contracts import (
    ProcessFrameRequest, AssistantEvent,
    CommandRequest, CommandResponse,
)
from backend.services.key_manager import AllKeysExhausted

router = APIRouter()


@router.post("/process-frame", response_model=AssistantEvent)
async def process_frame(request: ProcessFrameRequest):
    """
    Awareness loop endpoint — full orchestration pipeline.
    
    frame → YOLOv8 → ObservationMemory.diff() → EventFilter
          → PriorityEngine.select() → SpeechCooldown.apply()
          → AssistantEvent (what to say, if anything)
    """
    import backend.main as app_module

    # 1. Run YOLOv8 detection
    vision_output = app_module.vision_service.detect(request.frame)

    # 2. Diff against recent memory
    diff = app_module.observation_memory.diff(vision_output)

    # 3. Convert diff to candidate events
    events = app_module.event_filter.filter(diff)

    # 4. Select highest-priority event
    selected = app_module.priority_engine.select(events)

    if selected is None:
        # Nothing to announce
        return AssistantEvent(
            event_type="object",
            priority=0,
            message="",
            should_speak=False,
            tts_route="browser",
        )

    # 5. Apply speech cooldown
    selected = app_module.speech_cooldown.apply(selected)

    # Set the source frame ID
    selected.source_frame_id = vision_output.frame_id

    return selected


@router.post("/process-command", response_model=CommandResponse)
async def process_command(request: CommandRequest):
    """
    Interaction loop endpoint — process a voice command.
    
    text → CommandRouter → appropriate service → response
    """
    import backend.main as app_module

    # 1. Route the command
    match = app_module.command_router.route(request.text)

    # 2. Execute based on action
    if match.action == "emergency":
        return CommandResponse(
            response_text="Emergency mode activated. Sending alert now.",
            tts_route="browser",  # Emergency uses free, instant TTS
            event_type="emergency",
        )

    elif match.action == "describe":
        # Scene description via sarvam-105b
        try:
            # Run YOLOv8 on current frame if provided
            if request.frame:
                vision_output = app_module.vision_service.detect(request.frame)
            else:
                # Use recent memory
                recent = app_module.observation_memory.get_recent_objects()
                from backend.models.contracts import VisionOutput
                vision_output = VisionOutput(objects=recent)

            description = await app_module.reasoning_service.describe_scene(vision_output)
            return CommandResponse(
                response_text=description,
                tts_route="sarvam",  # On-demand = paid Sarvam TTS
                event_type="scene",
            )
        except AllKeysExhausted:
            # Fallback: basic description from object list
            description = app_module.reasoning_service._generate_fallback_description(vision_output)
            return CommandResponse(
                response_text=description,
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

    elif match.action == "ocr":
        # OCR via Sarvam Document AI
        try:
            if request.frame:
                text = await app_module.ocr_service.extract_text(request.frame)
                if text and text != "No text detected in the image.":
                    return CommandResponse(
                        response_text=f"I can read: {text}",
                        tts_route="sarvam",
                        event_type="ocr",
                    )
                else:
                    return CommandResponse(
                        response_text="I don't see any text in the current view. Try pointing the camera at the text.",
                        tts_route="browser",
                        event_type="ocr",
                    )
            else:
                return CommandResponse(
                    response_text="Please enable the camera so I can read text for you.",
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
            response_text="",  # Frontend handles repeat from its own memory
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
        # Unknown command — pass through as general text
        return CommandResponse(
            response_text=f"I heard: {request.text}. Try saying 'describe surroundings', 'read this', or 'emergency'.",
            tts_route="browser",
            event_type="command",
        )
