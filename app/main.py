"""OpenAI-compatible speech endpoint for tiny-voca-de (German TTS, ONNX, CPU only).

Rakazo's "Self-hosted" voice provider (provider id: openai-compatible) calls:
  GET  /v1/models
  GET  /v1/audio/voices?model=...
  POST /v1/audio/speech        -> audio/mpeg (MP3)
  POST /v1/audio/transcriptions (not supported here: tiny-voca-de only speaks)
"""
from __future__ import annotations

import hmac
import io
import os
import subprocess
import threading
import wave
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

from tiny_voca.wyoming_server import OnnxVoice, pcm16

MODEL = Path(os.environ.get("TINY_VOCA_MODEL", "/models/tiny-voca-de.onnx"))
THREADS = int(os.environ.get("TINY_VOCA_THREADS", "0"))

engine = OnnxVoice(MODEL, threads=THREADS)
_lock = threading.Lock()

VOICES = [
    {"id": "DE-F", "name": "Deutsch (weiblich)"},
    {"id": "DE-M", "name": "Deutsch (maennlich)"},
]
VOICE_IDS = [v["id"] for v in VOICES]

app = FastAPI(title="tiny-voca-de")

API_KEY = os.environ.get("TINY_VOCA_API_KEY", "").strip()


@app.middleware("http")
async def _auth(request: Request, call_next):
    """When TINY_VOCA_API_KEY is set, every route except /health needs it as a Bearer token."""
    if API_KEY and request.url.path != "/health":
        given = request.headers.get("authorization", "")
        alt = request.headers.get("x-api-key", "")
        ok = hmac.compare_digest(given, f"Bearer {API_KEY}")
        if not ok and alt:
            ok = hmac.compare_digest(alt, API_KEY)
        if not ok:
            return JSONResponse(
                status_code=401,
                content={"error": {"message": "Invalid API key", "type": "authentication_error"}},
            )
    return await call_next(request)


def _wav(samples) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(engine.sample_rate)
        out.writeframes(pcm16(samples))
    return buf.getvalue()


def _mp3(wav_bytes: bytes) -> bytes:
    done = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error",
            "-f", "wav", "-i", "pipe:0",
            "-codec:a", "libmp3lame", "-b:a", "96k",
            "-f", "mp3", "pipe:1",
        ],
        input=wav_bytes,
        capture_output=True,
        check=True,
    )
    return done.stdout


@app.get("/health")
def health():
    return {"ok": True, "voices": VOICE_IDS, "sample_rate": engine.sample_rate}


@app.get("/v1/models")
@app.get("/models")
def models():
    return {"object": "list", "data": [{"id": "tiny-voca-de", "object": "model", "owned_by": "local"}]}


@app.get("/v1/audio/voices")
@app.get("/audio/voices")
def voices(model: str | None = None):
    return {"voices": VOICES}


class SpeechRequest(BaseModel):
    model: str | None = None
    input: str
    voice: str | None = None
    response_format: str | None = None
    speed: float | None = None


@app.post("/v1/audio/speech")
@app.post("/audio/speech")
def speech(req: SpeechRequest):
    voice = (req.voice or VOICE_IDS[0]).upper()
    if voice not in VOICE_IDS:
        return JSONResponse(
            status_code=400,
            content={"error": {
                "message": f"Unknown voice {req.voice!r}; supported voices: {', '.join(VOICE_IDS)}",
                "type": "invalid_request_error",
            }},
        )
    text = (req.input or "").strip()
    if not text:
        return JSONResponse(status_code=400, content={"error": {"message": "input is empty"}})
    speed = req.speed if req.speed and 0.5 <= req.speed <= 2.0 else 1.0
    with _lock:
        samples = engine.speak(text, voice, speed=speed)
    if samples.size == 0:
        return JSONResponse(status_code=400, content={"error": {"message": "Nothing pronounceable in the input"}})
    return Response(content=_mp3(_wav(samples)), media_type="audio/mpeg")


@app.post("/v1/audio/transcriptions")
@app.post("/audio/transcriptions")
def transcriptions():
    return JSONResponse(
        status_code=501,
        content={"error": {
            "message": "tiny-voca-de is a text-to-speech model only. Set a separate transcription server in Rakazo.",
            "type": "not_implemented",
        }},
    )
