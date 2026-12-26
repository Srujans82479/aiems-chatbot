"""Hybrid Text-to-Speech endpoint (safe backend proxy, zero key exposure).

- **Kannada replies** (`[\u0C80-\u0CFF]`) -> free `edge-tts` (`kn-IN-SapnaNeural`),
  a fluent native Kannada female voice.
- **Hindi replies** (`[\u0900-\u097F]`) -> free `edge-tts` (`hi-IN-SwaraNeural`).
- **English replies** -> ElevenLabs (`ELEVENLABS_VOICE_ID`) when configured,
  falling back cleanly to free `edge-tts` (`en-IN-NeerjaNeural`), then browser voice.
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
_KANNADA_RE = re.compile(r"[\u0C80-\u0CFF]")
_HINDI_RE = re.compile(r"[\u0900-\u097F]")

_EDGE_VOICES = {
    "kn": "kn-IN-SapnaNeural",
    "hi": "hi-IN-SwaraNeural",
    "en": "en-IN-NeerjaNeural",
}


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=3000)


def _clean_for_speech(text: str) -> str:
    cleaned = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    cleaned = re.sub(r"https?://\S+", "", cleaned)
    cleaned = re.sub(r"^\s*[-•*]\s+", "", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:MAX_TTS_CHARS]


def _detect_speech_lang(text: str) -> str:
    if _KANNADA_RE.search(text):
        return "kn"
    if _HINDI_RE.search(text):
        return "hi"
    return "en"


async def _synthesize_edge_tts(text: str, lang: str) -> bytes | None:
    """Synthesizes fluent Indian-accent / Kannada speech via free edge-tts."""
    voice = _EDGE_VOICES.get(lang, _EDGE_VOICES["en"])
    try:
        import edge_tts

        communicate = edge_tts.Communicate(text, voice)
        audio_chunks: list[bytes] = []
        async for chunk in communicate.stream():
            if chunk.get("type") == "audio":
                data = chunk.get("data")
                if data:
                    audio_chunks.append(data)
        audio = b"".join(audio_chunks)
        return audio if audio else None
    except Exception as exc:
        logger.warning("edge-tts (%s) failed (%s).", voice, type(exc).__name__)
        return None


@router.get("/tts/status")
def tts_status(request: Request) -> dict[str, str]:
    settings = getattr(request.app.state, "settings", None) or get_settings()
    configured = bool(
        settings.elevenlabs_api_key.strip() and settings.elevenlabs_voice_id.strip()
    )
    return {
        "provider": "elevenlabs+edge-tts-kn" if configured else "edge-tts",
        "model": settings.elevenlabs_model if configured else "kn-IN-SapnaNeural / en-IN-NeerjaNeural",
    }


@router.post("/tts")
async def synthesize_speech(payload: TTSRequest, request: Request) -> Response:
    """Converts short reply text to MP3 audio (ElevenLabs for EN, edge-tts for KN/HI)."""
    enforce_rate_limit(request, "chat")
    settings = getattr(request.app.state, "settings", None) or get_settings()
    cleaned_text = _clean_for_speech(payload.text)
    if not cleaned_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nothing readable to speak.",
        )

    lang = _detect_speech_lang(cleaned_text)

    # 1. Native fluent Kannada / Hindi female voices via free edge-tts
    if lang in ("kn", "hi"):
        audio = await _synthesize_edge_tts(cleaned_text, lang)
        if audio:
            return Response(content=audio, media_type="audio/mpeg")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Regional TTS unavailable; using browser voice.",
        )

    # 2. English: prefer ElevenLabs when configured, otherwise fall back to edge-tts Indian English
    api_key = settings.elevenlabs_api_key.strip()
    voice_id = settings.elevenlabs_voice_id.strip()
    if api_key and voice_id:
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
            logger.warning(
                "ElevenLabs TTS returned HTTP %s; trying edge-tts fallback.",
                exc.response.status_code,
            )
        except Exception as exc:
            logger.warning(
                "ElevenLabs TTS failed (%s); trying edge-tts fallback.",
                type(exc).__name__,
            )

    fallback_audio = await _synthesize_edge_tts(cleaned_text, "en")
    if fallback_audio:
        return Response(content=fallback_audio, media_type="audio/mpeg")

    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Voice synthesis unavailable; using browser voice.",
    )
