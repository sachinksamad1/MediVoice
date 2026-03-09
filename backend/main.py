"""
MediVoice – FastAPI application entry point.

Endpoints
---------
GET  /health          → health check
POST /twilio/voice    → incoming call webhook (returns TwiML)
WS   /twilio/stream   → Twilio media stream WebSocket
"""

from __future__ import annotations

import json
import logging
import os
import sys
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import Response

# Ensure project root is on sys.path so service imports work
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

load_dotenv()

from database.db import init_db, close_db  # noqa: E402
from backend.voice_agent import DeepgramVoiceAgent  # noqa: E402

# ── Logging ──────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger("medivoice")


# ── Lifespan ─────────────────────────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    logger.info("Starting MediVoice server…")
    await init_db()
    logger.info("Database pool ready.")
    yield
    await close_db()
    logger.info("Database pool closed.")


# ── App ──────────────────────────────────────────────────────────────

app = FastAPI(
    title="MediVoice – Clinic Voice AI",
    version="0.1.0",
    lifespan=lifespan,
)


# ── Health Check ─────────────────────────────────────────────────────


@app.get("/health")
async def health():
    return {"status": "ok", "service": "medivoice"}


# ── Twilio Incoming Call Webhook ─────────────────────────────────────


@app.post("/twilio/voice")
async def twilio_voice(request: Request):
    """
    Twilio calls this URL when a patient phones the clinic number.
    We return TwiML that tells Twilio to open a WebSocket media stream
    back to our /twilio/stream endpoint.
    """
    host = request.headers.get("host", "localhost:8000")
    # Prefer wss in production; ws for local dev
    ws_scheme = "wss" if request.url.scheme == "https" else "ws"

    twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say>Welcome to MediVoice Clinic. Please wait while I connect you to our AI assistant.</Say>
    <Connect>
        <Stream url="{ws_scheme}://{host}/twilio/stream">
            <Parameter name="caller" value="{{{{From}}}}" />
        </Stream>
    </Connect>
</Response>"""

    return Response(content=twiml, media_type="application/xml")


# ── Twilio Media Stream WebSocket ────────────────────────────────────


@app.websocket("/twilio/stream")
async def twilio_stream(ws: WebSocket):
    """
    Receives the Twilio media-stream WebSocket connection and bridges
    it to the Deepgram Voice Agent.
    """
    await ws.accept()
    logger.info("Twilio WebSocket connected")

    agent = DeepgramVoiceAgent()
    stream_sid: str | None = None

    try:
        async with agent.connect() as dg:
            while True:
                raw = await ws.receive_text()
                msg = json.loads(raw)
                event = msg.get("event")

                if event == "start":
                    stream_sid = msg["start"]["streamSid"]
                    caller = (
                        msg["start"]
                        .get("customParameters", {})
                        .get("caller", "unknown")
                    )
                    logger.info("Stream started: sid=%s caller=%s", stream_sid, caller)

                elif event == "media":
                    # Forward raw audio to Deepgram
                    payload = msg["media"]["payload"]
                    await dg.send_audio(payload)

                elif event == "stop":
                    logger.info("Twilio stream stopped")
                    break

                # Check for any Deepgram responses to relay back
                async for audio_payload in dg.receive_audio():
                    await ws.send_json(
                        {
                            "event": "media",
                            "streamSid": stream_sid,
                            "media": {"payload": audio_payload},
                        }
                    )

    except WebSocketDisconnect:
        logger.info("Twilio WebSocket disconnected")
    except Exception:
        logger.exception("Error in Twilio stream handler")
    finally:
        logger.info("Stream session ended")
