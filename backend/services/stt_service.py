"""
GenAI Voice Assistant — Speech-to-Text Service
================================================
Uses faster-whisper (CTranslate2-optimized) for local,
high-quality speech transcription.

Key Features:
- Lazy model loading (loaded on first use)
- Supports CPU and CUDA acceleration
- Returns transcribed text with confidence info
"""

import io
import tempfile
import logging
from pathlib import Path
from typing import Optional

import numpy as np
import soundfile as sf

logger = logging.getLogger(__name__)

# ── Global Model Instance (Lazy Loaded) ──────────────────────
_whisper_model = None


def _get_model():
    """
    Lazily load the Whisper model on first use.
    This avoids slow startup when STT isn't immediately needed.
    """
    global _whisper_model
    if _whisper_model is None:
        from faster_whisper import WhisperModel
        from config import WHISPER_MODEL_SIZE, WHISPER_DEVICE

        logger.info(
            f"⏳ Loading Whisper model '{WHISPER_MODEL_SIZE}' on '{WHISPER_DEVICE}'..."
        )
        _whisper_model = WhisperModel(
            WHISPER_MODEL_SIZE,
            device=WHISPER_DEVICE,
            compute_type="int8" if WHISPER_DEVICE == "cpu" else "float16",
        )
        logger.info("✅ Whisper model loaded successfully.")
    return _whisper_model


def transcribe_audio(audio_bytes: bytes) -> Optional[str]:
    """
    Transcribe raw audio bytes to text using Whisper.

    Args:
        audio_bytes: Raw audio data (WAV, WebM, or any ffmpeg-compatible format).

    Returns:
        Transcribed text string, or None if transcription failed.

    Pipeline:
        1. Write bytes to a temporary file (Whisper needs a file path)
        2. Run Whisper inference
        3. Concatenate all segments into a single string
        4. Clean up temp file
    """
    try:
        model = _get_model()

        # Write audio bytes to a temporary file
        # faster-whisper requires a file path, not raw bytes
        with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp:
            tmp.write(audio_bytes)
            tmp_path = tmp.name

        # Run transcription
        # Run transcription
        # vad_filter=True prevents Whisper from hallucinating on silence
        segments, info = model.transcribe(
            tmp_path,
            beam_size=5,
            language="en",
            vad_filter=True,
            vad_parameters={
                "min_silence_duration_ms": 500,
            },
        )

        # Concatenate all segment texts
        transcript = " ".join(segment.text.strip() for segment in segments).strip()

        # Filter out common Whisper hallucinations on silence/noise
        hallucinations = {"you", "you.", "thank you.", "thank you", "yeah.", "yeah"}
        if not transcript or transcript.lower() in hallucinations:
            logger.warning("⚠️ Whisper hallucination or silence detected. Ignoring.")
            return None

        # Clean up temp file
        Path(tmp_path).unlink(missing_ok=True)

        if transcript.strip():
            logger.info(f"📝 Transcription: '{transcript[:80]}...'")
            return transcript.strip()
        else:
            logger.warning("⚠️ Whisper returned empty transcription.")
            return None

    except Exception as e:
        logger.error(f"❌ STT Error: {e}")
        return None


def transcribe_audio_numpy(audio_array: np.ndarray, sample_rate: int = 16000) -> Optional[str]:
    """
    Transcribe a numpy audio array to text.
    Useful when audio has already been decoded in memory.

    Args:
        audio_array: Numpy array of audio samples (float32, mono).
        sample_rate: Sample rate of the audio (default 16000 Hz).

    Returns:
        Transcribed text string, or None if failed.
    """
    try:
        model = _get_model()

        # Ensure correct dtype and shape
        if audio_array.dtype != np.float32:
            audio_array = audio_array.astype(np.float32)
        if len(audio_array.shape) > 1:
            audio_array = audio_array.mean(axis=1)  # Convert stereo to mono

        # Write to temp WAV for Whisper
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            sf.write(tmp.name, audio_array, sample_rate)
            tmp_path = tmp.name

        segments, info = model.transcribe(
            tmp_path,
            beam_size=5,
            language="en",
            vad_filter=True,
        )

        transcript = " ".join(seg.text.strip() for seg in segments)
        Path(tmp_path).unlink(missing_ok=True)

        return transcript.strip() if transcript.strip() else None

    except Exception as e:
        logger.error(f"❌ STT (numpy) Error: {e}")
        return None
