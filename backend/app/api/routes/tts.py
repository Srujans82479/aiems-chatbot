"""Optional ElevenLabs Text-to-Speech endpoint (safe backend proxy, zero key exposure).

Uses `eleven_v3` by default so English, Kannada, and Hindi voices are all supported.
Returns 503 cleanly when no ElevenLabs key/voice ID is configured so the frontend
falls back automatically to free browser speechSynthesis.
"""

import logging
import re

import httpx
from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.core.rate_limit import enforce_rate_limit

logger = logging.getLogger(__name__)
router = APIRouter(tags=["voice"])

MAX_TTS_CHARS = 1200  # protects free-tier monthly character quota


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=3000)


def _clean_for_speech(text: str) -> str:
    cleaned = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    cleaned = re.sub(r"https?://\S+", "", cleaned)
    cleaned = re.sub(r"^\s*[-•*]\s+", "", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:MAX_TTS_CHARS]


@router.get("/tts/status")
def tts_status(request: Request) -> dict[str, str]:
    settings = getattr(request.app.state, "settings", None) or get_settings()
    configured = bool(
        settings.elevenlabs_api_key.strip() and settings.elevenlabs_voice_id.strip()
    )
    return {
        "provider": "elevenlabs" if configured else "browser",
        "model": settings.elevenlabs_model if configured else "speechSynthesis",
    }


@router.post("/tts")
async def synthesize_speech(payload: TTSRequest, request: Request) -> Response:
    """Converts short reply text to MP3 audio via ElevenLabs."""
    enforce_rate_limit(request, "chat")
    settings = getattr(request.app.state, "settings", None) or get_settings()
    api_key = settings.elevenlabs_api_key.strip()
    voice_id = settings.elevenlabs_voice_id.strip()
    if not api_key or not voice_id:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ElevenLabs voice is not configured; using browser voice.",
        )

    cleaned_text = _clean_for_speech(payload.text)
    if not cleaned_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nothing readable to speak.",
        )

    # Validate voice_id shape so it cannot inject URL paths
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,64}", voice_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid ELEVENLABS_VOICE_ID format.",
        )

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {
        "xi-api-key": api_key,
        "Accept": "audio/mpeg",
        "Content-Type": "application/json",
    }
    body = {
        "text": cleaned_text,
        "model_id": settings.elevenlabs_model.strip() or "eleven_v3",
    }

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                url,
                params={"output_format": "mp3_44100_128"},
                headers=headers,
                json=body,
            )
            resp.raise_for_status()
            return Response(content=resp.content, media_type="audio/mpeg")
    except httpx.HTTPStatusError as exc:
        logger.warning("ElevenLabs TTS returned HTTP %s; frontend will fall back.", exc.response.status_code)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="ElevenLabs TTS unavailable; using browser voice.",
        ) from exc
    except Exception as exc:
        logger.warning("ElevenLabs TTS failed (%s); frontend will fall back.", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="ElevenLabs TTS unavailable; using browser voice.",
        ) from exc
