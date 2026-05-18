"""
GenAI Voice Assistant — Text-to-Speech Service
================================================
Uses edge-tts (Microsoft Edge TTS) for fast, free synthesis.
Since Coqui XTTS v2 is incompatible with Python 3.14 on Windows,
this serves as a high-quality fallback.
"""

import io
import logging
import tempfile
import asyncio
from pathlib import Path
from typing import Optional

import numpy as np
import soundfile as sf
import edge_tts

from config import VOICE_UPLOAD_DIR, DEFAULT_VOICE

logger = logging.getLogger(__name__)

# Edge TTS voices
DEFAULT_EDGE_VOICE = "en-US-AriaNeural"

def get_voice_path(voice_name: Optional[str] = None) -> Optional[Path]:
    name = voice_name or DEFAULT_VOICE
    voice_path = VOICE_UPLOAD_DIR / name
    if voice_path.exists():
        return voice_path
    return None

async def _synthesize_async(text: str, voice: str, output_path: str):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_path)

async def synthesize_speech(
    text: str,
    voice_name: Optional[str] = None,
    language: str = "en",
) -> Optional[bytes]:
    if not text or not text.strip():
        return None

    try:
        # We can't do zero-shot voice cloning with edge-tts easily, 
        # so we just map to a high quality neural voice.
        voice = DEFAULT_EDGE_VOICE
        
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
            tmp_path = tmp.name

        await _synthesize_async(text, voice, tmp_path)

        # Convert MP3 to WAV using soundfile? soundfile doesn't read MP3 natively without libs.
        # Edge-tts outputs MP3. We can just return the MP3 bytes and the browser will play it.
        with open(tmp_path, "rb") as f:
            audio_bytes = f.read()

        Path(tmp_path).unlink(missing_ok=True)
        logger.info(f"🔊 Synthesized {len(audio_bytes)} bytes of audio (Edge TTS)")
        return audio_bytes

    except Exception as e:
        logger.error(f"❌ TTS Error: {e}")
        return None

