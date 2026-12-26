"""High-accuracy Speech-to-Text endpoint for English, Kannada, and Hindi.

Uses Gemini multimodal audio transcription automatically when `LLM_PROVIDER=gemini`
and `LLM_API_KEY` are configured in `backend/.env` (best accuracy for Kannada and
Indian English). Otherwise runs local offline `faster-whisper` (`small`, int8 CPU)
with beam search and AIEMS domain-vocabulary prompting so acronyms like AIEMS,
KCET, COMEDK, PGCET, CSE, AIML, ISE, ECE, and Bidadi transcribe far more accurately.
"""

import base64
import logging
import os
import re
import tempfile
import threading
from pathlib import Path

import httpx
from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile, status

from app.core.config import Settings, get_settings
from app.core.rate_limit import enforce_rate_limit

logger = logging.getLogger(__name__)
router = APIRouter(tags=["voice"])

MAX_AUDIO_BYTES = 10 * 1024 * 1024  # 10 MB
_MODEL_CACHE: dict[str, object] = {}
_MODEL_LOCK = threading.Lock()

# Domain prompts dramatically improve recognition of AIEMS names, codes, and Kannada/Hindi terms
_WHISPER_PROMPTS: dict[str, str] = {
    "en": "AIEMS Bidadi Bengaluru CSE AIML ISE ECE MBA M.Tech Diploma KCET COMEDK PGCET fees cutoff eligibility hostel library placement bus.",
    "kn": "AIEMS ಬಿಡದಿ ಬೆಂಗಳೂರು CSE AIML ISE ECE MBA KCET ಶುಲ್ಕ ಹಾಸ್ಟೆಲ್ ಬಸ್ ಗ್ರಂಥಾಲಯ ಪ್ಲೇಸ್‌ಮೆಂಟ್ ಪ್ರವೇಶ.",
    "hi": "AIEMS बिडदी बेंगलुरु CSE AIML ISE ECE MBA KCET फीस हॉस्टल बस लाइब्रेरी प्लेसमेंट प्रवेश.",
}

_GEMINI_LANG_NAMES: dict[str, str] = {
    "en": "Indian English",
    "kn": "Kannada (output in Kannada script, keeping acronyms like CSE, AIEMS, KCET in English)",
    "hi": "Hindi (output in Devanagari script, keeping acronyms like CSE, AIEMS, KCET in English)",
}

_MIME_BY_SUFFIX: dict[str, str] = {
    ".webm": "audio/webm",
    ".ogg": "audio/ogg",
    ".wav": "audio/wav",
    ".mp4": "audio/mp4",
    ".m4a": "audio/mp4",
    ".mp3": "audio/mp3",
    ".mpeg": "audio/mpeg",
}


_KANNADA_RE = re.compile(r"[\u0C80-\u0CFF]")
_HINDI_RE = re.compile(r"[\u0900-\u097F]")


def _lang_to_code(raw: str) -> str | None:
    low = (raw or "auto").strip().lower()
    if low == "auto" or not low:
        return None
    if low.startswith("kn"):
        return "kn"
    if low.startswith("hi"):
        return "hi"
    return "en"


def _detect_script_lang(text: str) -> str:
    if _KANNADA_RE.search(text):
        return "kn"
    if _HINDI_RE.search(text):
        return "hi"
    return "en"


def _get_whisper_model(model_name: str):
    model = _MODEL_CACHE.get(model_name)
    if model is not None:
        return model
    with _MODEL_LOCK:
        model = _MODEL_CACHE.get(model_name)
        if model is None:
            from faster_whisper import WhisperModel

            try:
                model = WhisperModel(
                    model_name,
                    device="cpu",
                    compute_type="int8",
                    local_files_only=True,
                )
            except Exception:
                model = WhisperModel(model_name, device="cpu", compute_type="int8")
            _MODEL_CACHE[model_name] = model
    return model


async def _transcribe_with_gemini(
    raw: bytes, mime_type: str, lang_code: str | None, settings: Settings
) -> str | None:
    if settings.llm_provider.strip().lower() != "gemini" or not settings.llm_api_key.strip():
        return None
    if lang_code is None:
        prompt = (
            "Listen carefully to the audio. If there is no clear human speech (silence or noise only), "
            "output strictly [SILENCE] and nothing else. Otherwise, auto-detect the spoken language "
            "(English, Kannada, or Hindi) and transcribe the exact spoken words verbatim in their "
            "native script (Latin for English, Kannada script for Kannada, Devanagari for Hindi). "
            "Keep spoken abbreviations in uppercase English letters."
        )
    else:
        lang_desc = _GEMINI_LANG_NAMES.get(lang_code, "English")
        prompt = (
            f"Transcribe ONLY speech actually spoken in this audio verbatim in {lang_desc}. "
            "Do NOT guess or invent a question. If the audio is silent or has no clear speech, "
            "return exactly: [SILENCE]"
        )
    # Prioritize gemini-3.5-flash-lite (minimal thinking, ~8x faster than gemini-3.6-flash for STT)
    models_to_try = ["gemini-3.5-flash-lite"]
    if settings.llm_model != "gemini-3.5-flash-lite":
        models_to_try.append(settings.llm_model)

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {
                        "inline_data": {
                            "mime_type": mime_type,
                            "data": base64.b64encode(raw).decode("ascii"),
                        }
                    },
                ]
            }
        ],
    }
    headers = {"x-goog-api-key": settings.llm_api_key}

    async with httpx.AsyncClient(timeout=10.0) as client:
        for model_id in models_to_try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent"
            try:
                resp = await client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                candidates = data.get("candidates") or []
                if not candidates:
                    return None
                parts = candidates[0].get("content", {}).get("parts") or []
                text = "".join(p.get("text", "") for p in parts).strip()
                if not text or text.upper() == "[SILENCE]" or "[SILENCE]" in text.upper():
                    return ""
                return text
            except httpx.HTTPStatusError as exc:
                logger.warning(
                    "Gemini STT (%s) returned HTTP %s; trying fallback.",
                    model_id,
                    exc.response.status_code,
                )
            except Exception as exc:
                logger.warning(
                    "Gemini STT (%s) failed (%s); trying fallback.",
                    model_id,
                    type(exc).__name__,
                )
    return None


@router.post("/transcribe")
async def transcribe_audio(
    request: Request,
    audio: UploadFile = File(...),
    language: str = Form("auto"),
) -> dict[str, str]:
    """Transcribes uploaded microphone audio using Gemini (if configured) or local faster-whisper."""
    enforce_rate_limit(request, "chat")
    raw = await audio.read()
    if not raw:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Empty audio recording received.",
        )
    if len(raw) > MAX_AUDIO_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Audio clip exceeds 10 MB limit.",
        )

    suffix = Path(audio.filename or "recording.webm").suffix.lower() or ".webm"
    if suffix not in _MIME_BY_SUFFIX:
        suffix = ".webm"
    mime_type = _MIME_BY_SUFFIX[suffix]

    lang_code = _lang_to_code(language)
    settings = getattr(request.app.state, "settings", None) or get_settings()

    # Optional highest-accuracy path when a Gemini API key is configured
    gemini_text = await _transcribe_with_gemini(raw, mime_type, lang_code, settings)
    if gemini_text is not None:
        detected = _detect_script_lang(gemini_text) if gemini_text else (lang_code or "en")
        return {"text": gemini_text, "language": detected, "engine": "gemini"}

    tmp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(raw)
            tmp_path = tmp.name

        model = _get_whisper_model(settings.whisper_model)
        whisper_kwargs: dict[str, object] = {
            "beam_size": 2,
            "best_of": 1,
            "temperature": 0.0,
            "condition_on_previous_text": False,
            "no_speech_threshold": 0.6,
            "vad_filter": True,
            "vad_parameters": {"min_silence_duration_ms": 500, "speech_pad_ms": 400},
        }
        if lang_code is not None:
            whisper_kwargs["language"] = lang_code
            whisper_kwargs["initial_prompt"] = _WHISPER_PROMPTS.get(lang_code, _WHISPER_PROMPTS["en"])
        segments, info = model.transcribe(tmp_path, **whisper_kwargs)
        # Filter obvious silence hallucinations (very high no_speech_prob)
        clean_parts = [
            seg.text.strip()
            for seg in segments
            if seg.text.strip() and getattr(seg, "no_speech_prob", 0.0) < 0.75
        ]
        text = " ".join(clean_parts).strip()
        detected = (
            _detect_script_lang(text)
            if text
            else (lang_code or getattr(info, "language", "en") or "en")
        )
        return {"text": text, "language": detected, "engine": f"whisper-{settings.whisper_model}"}
    except ImportError as exc:
        logger.warning("faster-whisper is not installed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Offline voice transcription is not installed on the server.",
        ) from exc
    except Exception as exc:
        logger.warning("Audio transcription failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not transcribe audio. Please try speaking again or type your question.",
        ) from exc
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
