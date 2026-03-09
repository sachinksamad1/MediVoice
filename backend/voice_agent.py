"""
Deepgram Voice Agent WebSocket bridge.

Manages a single voice-agent session:
  • Connects to Deepgram Agent API
  • Sends Twilio audio → Deepgram
  • Receives Deepgram audio → Twilio
  • Handles function-call events by dispatching to ai_functions
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncIterator

import websockets

from functions.ai_functions import handle_function_call

logger = logging.getLogger(__name__)

DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY", "")
DEEPGRAM_AGENT_URL = "wss://agent.deepgram.com/agent"
CONFIG_PATH = os.path.join(
    os.path.dirname(__file__), "..", "config", "voice_agent_config.json"
)


class DeepgramVoiceAgent:
    """Manages a Deepgram Voice Agent WebSocket session."""

    def __init__(self) -> None:
        self._ws: websockets.WebSocketClientProtocol | None = None
        self._audio_queue: asyncio.Queue[str] = asyncio.Queue()
        self._recv_task: asyncio.Task | None = None

    # ── Connection lifecycle ─────────────────────────────────────────

    @asynccontextmanager
    async def connect(self):
        """Open a connection to Deepgram and start the listener loop."""
        headers = {"Authorization": f"Token {DEEPGRAM_API_KEY}"}

        self._ws = await websockets.connect(
            DEEPGRAM_AGENT_URL,
            additional_headers=headers,
        )
        logger.info("Connected to Deepgram Agent API")

        # Send initial settings
        await self._send_settings()

        # Start background listener
        self._recv_task = asyncio.create_task(self._listener())

        try:
            yield self
        finally:
            if self._recv_task:
                self._recv_task.cancel()
            if self._ws:
                await self._ws.close()
            logger.info("Deepgram session closed")

    async def _send_settings(self) -> None:
        """Send the voice agent configuration on connect."""
        with open(CONFIG_PATH) as f:
            config = json.load(f)

        await self._ws.send(json.dumps(config))
        logger.info("Sent agent settings to Deepgram")

    # ── Send / receive audio ─────────────────────────────────────────

    async def send_audio(self, base64_payload: str) -> None:
        """Forward a base64-encoded audio chunk to Deepgram."""
        if self._ws is None:
            return
        audio_bytes = base64.b64decode(base64_payload)
        await self._ws.send(audio_bytes)

    async def receive_audio(self) -> AsyncIterator[str]:
        """Yield any queued audio responses (base64) to send to Twilio."""
        while not self._audio_queue.empty():
            yield self._audio_queue.get_nowait()

    # ── Background listener ──────────────────────────────────────────

    async def _listener(self) -> None:
        """Listen for messages from Deepgram and handle them."""
        try:
            async for raw in self._ws:
                if isinstance(raw, bytes):
                    # Audio response → base64-encode for Twilio
                    encoded = base64.b64encode(raw).decode("utf-8")
                    await self._audio_queue.put(encoded)
                    continue

                msg = json.loads(raw)
                msg_type = msg.get("type", "")

                if msg_type == "FunctionCallRequest":
                    await self._handle_function_call(msg)
                elif msg_type == "Welcome":
                    logger.info("Deepgram agent ready: %s", msg.get("session_id"))
                elif msg_type == "Error":
                    logger.error("Deepgram error: %s", msg)
                else:
                    logger.debug("Deepgram event: %s", msg_type)

        except asyncio.CancelledError:
            pass
        except Exception:
            logger.exception("Deepgram listener error")

    async def _handle_function_call(self, msg: dict) -> None:
        """Process a function-call request from the AI agent."""
        fn_name = msg.get("function_name", "")
        fn_args = msg.get("input", {})
        call_id = msg.get("function_call_id", "")

        logger.info("Function call: %s(%s)  id=%s", fn_name, fn_args, call_id)

        result = await handle_function_call(fn_name, fn_args)

        # Send the result back to Deepgram
        response = {
            "type": "FunctionCallResponse",
            "function_call_id": call_id,
            "output": result,
        }
        await self._ws.send(json.dumps(response))
        logger.info("Function result sent for %s", fn_name)
