"""
GenAI Voice Assistant — WebSocket Router
==========================================
Real-time voice conversation pipeline over WebSocket.

Protocol:
  Client → Server:
    - Binary frame: Raw audio data (from MediaRecorder)
    - Text frame: JSON config message {"type": "config", "voice": "name.wav"}

  Server → Client:
    - Text frame: JSON status/transcript/response messages
    - Binary frame: Synthesized audio (WAV)

Pipeline Flow:
  🎤 Audio Blob → 🗣️ Whisper STT → 🧠 Groq LLM → 🔊 XTTS TTS → 🔈 Audio Response
"""

import json
import logging
from typing import Optional, List, Dict

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from services.stt_service import transcribe_audio
from services.llm_service import generate_response_async
from services.tts_service import synthesize_speech

logger = logging.getLogger(__name__)

router = APIRouter()


class VoiceSession:
    """
    Manages state for a single WebSocket voice conversation.

    Tracks:
    - Selected voice profile
    - Conversation history for multi-turn context
    """

    def __init__(self):
        self.voice_name: Optional[str] = None
        self.conversation_history: List[Dict[str, str]] = []
        self.is_processing: bool = False

    def add_message(self, role: str, content: str):
        """Add a message to conversation history (capped at 20)."""
        self.conversation_history.append({"role": role, "content": content})
        # Keep only the last 20 messages to stay within context limits
        if len(self.conversation_history) > 20:
            self.conversation_history = self.conversation_history[-20:]


async def send_json(ws: WebSocket, msg_type: str, **kwargs):
    """Helper to send a typed JSON message over WebSocket."""
    await ws.send_json({"type": msg_type, **kwargs})


@router.websocket("/ws/voice")
async def voice_websocket(websocket: WebSocket):
    """
    WebSocket endpoint for real-time voice conversations.

    Lifecycle:
      1. Client connects and optionally sends config (voice selection)
      2. Client sends audio blobs (binary frames) when user speaks
      3. Server processes: STT → LLM → TTS
      4. Server sends back transcript, response text, and audio
      5. Repeat until disconnect
    """
    await websocket.accept()
    session = VoiceSession()

    logger.info("🔌 WebSocket client connected")
    await send_json(websocket, "status", message="Connected to NOVA Voice Assistant")

    try:
        while True:
            # ── Receive message from client ───────────────────
            message = await websocket.receive()

            # ── Handle text messages (config/commands) ────────
            if "text" in message:
                try:
                    data = json.loads(message["text"])
                    msg_type = data.get("type", "")

                    if msg_type == "config":
                        # Update session voice preference
                        session.voice_name = data.get("voice")
                        await send_json(
                            websocket, "status",
                            message=f"Voice set to: {session.voice_name or 'default'}"
                        )
                        logger.info(f"🎙️ Voice configured: {session.voice_name}")

                    elif msg_type == "text_chat":
                        # Handle text-only chat via WebSocket
                        user_text = data.get("text", "")
                        if user_text:
                            await process_text_message(
                                websocket, session, user_text
                            )

                    elif msg_type == "clear_history":
                        session.conversation_history.clear()
                        await send_json(
                            websocket, "status",
                            message="Conversation history cleared"
                        )

                except json.JSONDecodeError:
                    await send_json(
                        websocket, "error",
                        message="Invalid JSON message"
                    )

            # ── Handle binary messages (audio data) ──────────
            elif "bytes" in message:
                audio_bytes = message["bytes"]

                if session.is_processing:
                    await send_json(
                        websocket, "status",
                        message="Still processing previous message..."
                    )
                    continue

                if len(audio_bytes) == 0:
                    await send_json(
                        websocket, "error",
                        message="Empty audio received. Please check your microphone."
                    )
                    continue

                # Process the full voice pipeline
                await process_voice_message(
                    websocket, session, audio_bytes
                )

    except WebSocketDisconnect:
        logger.info("🔌 WebSocket client disconnected")
    except Exception as e:
        logger.error(f"❌ WebSocket error: {e}")
        try:
            await send_json(websocket, "error", message=str(e))
        except Exception:
            pass


async def process_voice_message(
    ws: WebSocket,
    session: VoiceSession,
    audio_bytes: bytes
):
    """
    Process a voice message through the full STT → LLM → TTS pipeline.

    Steps:
        1. Transcribe audio to text (Whisper)
        2. Send transcript to client
        3. Generate LLM response
        4. Send response text to client
        5. Synthesize speech (XTTS)
        6. Send audio to client
    """
    session.is_processing = True

    try:
        # ── Step 1: Speech-to-Text ────────────────────────────
        await send_json(ws, "status", message="🎤 Transcribing your speech...")

        transcript = transcribe_audio(audio_bytes)

        if not transcript:
            await send_json(
                ws, "error",
                message="Could not understand audio. Please try again."
            )
            return

        # Send transcript to client
        await send_json(ws, "transcript", text=transcript)
        session.add_message("user", transcript)

        # ── Step 2: LLM Response ──────────────────────────────
        await send_json(ws, "status", message="🧠 Thinking...")

        response_text = await generate_response_async(
            user_message=transcript,
            conversation_history=session.conversation_history,
        )

        # Send response text to client
        await send_json(ws, "response", text=response_text)
        session.add_message("assistant", response_text)

        # ── Step 3: Text-to-Speech ────────────────────────────
        await send_json(ws, "status", message="🔊 Generating voice response...")

        audio_response = await synthesize_speech(
            text=response_text,
            voice_name=session.voice_name,
        )

        if audio_response:
            # Send audio as binary frame
            await ws.send_bytes(audio_response)
            await send_json(ws, "status", message="✅ Response complete")
        else:
            await send_json(
                ws, "status",
                message="⚠️ Voice synthesis unavailable — text response only"
            )

    except Exception as e:
        logger.error(f"❌ Pipeline error: {e}")
        await send_json(ws, "error", message=f"Processing error: {e}")

    finally:
        session.is_processing = False


async def process_text_message(
    ws: WebSocket,
    session: VoiceSession,
    user_text: str
):
    """
    Process a text-only message (no STT needed).
    Still goes through LLM → TTS pipeline.
    """
    session.is_processing = True

    try:
        session.add_message("user", user_text)

        # ── LLM Response ──────────────────────────────────────
        await send_json(ws, "status", message="🧠 Thinking...")

        response_text = await generate_response_async(
            user_message=user_text,
            conversation_history=session.conversation_history,
        )

        await send_json(ws, "response", text=response_text)
        session.add_message("assistant", response_text)

        # ── TTS ───────────────────────────────────────────────
        await send_json(ws, "status", message="🔊 Generating voice...")

        audio_response = await synthesize_speech(
            text=response_text,
            voice_name=session.voice_name,
        )

        if audio_response:
            await ws.send_bytes(audio_response)

        await send_json(ws, "status", message="✅ Ready")

    except Exception as e:
        logger.error(f"❌ Text pipeline error: {e}")
        await send_json(ws, "error", message=f"Error: {e}")

    finally:
        session.is_processing = False
