"""Speech routes — Sarvam STT and TTS endpoints."""

from fastapi import APIRouter, UploadFile, File
from fastapi.responses import Response
from backend.models.contracts import TTSRequest
from backend.services.key_manager import AllKeysExhausted
import backend.main as app_module

router = APIRouter()


@router.post("/stt")
async def speech_to_text(file: UploadFile = File(...)):
    """Transcribe audio using Sarvam STT."""
    try:
        audio_bytes = await file.read()
        result = await app_module.speech_service.speech_to_text(
            audio_bytes, filename=file.filename or "audio.wav"
        )
        return result
    except AllKeysExhausted:
        return {"text": "", "error": "all_keys_exhausted", "fallback": "browser"}


@router.post("/tts")
async def text_to_speech(request: TTSRequest):
    """Convert text to speech using Sarvam TTS with browser fallback."""
    try:
        audio_bytes = await app_module.speech_service.text_to_speech(request.text)
        return Response(content=audio_bytes, media_type="audio/wav")
    except Exception as e:
        print(f"[TTS] Sarvam TTS unavailable ({e}), using browser speech synthesis fallback")
        return {"error": str(e), "fallback": "browser", "text": request.text}
