"""
GenAI Voice Assistant — Voice Profile Manager
===============================================
Handles CRUD operations for user-uploaded voice profiles (.wav files).
Voice profiles are stored on disk and used as reference speakers
for the XTTS v2 voice cloning engine.
"""

import os
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Optional

import soundfile as sf

from config import VOICE_UPLOAD_DIR, DEFAULT_VOICE

logger = logging.getLogger(__name__)

# ── Allowed Audio Formats ─────────────────────────────────────
ALLOWED_EXTENSIONS = {".wav", ".mp3", ".flac", ".ogg", ".m4a"}
MAX_FILE_SIZE_MB = 50  # Maximum upload size


def list_voices() -> List[dict]:
    """
    List all available voice profiles in the upload directory.

    Returns:
        List of dicts with name, size_bytes, and created_at for each voice.
    """
    voices = []
    if not VOICE_UPLOAD_DIR.exists():
        return voices

    for filepath in sorted(VOICE_UPLOAD_DIR.iterdir()):
        if filepath.suffix.lower() in ALLOWED_EXTENSIONS:
            stat = filepath.stat()
            voices.append({
                "name": filepath.name,
                "size_bytes": stat.st_size,
                "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat(),
            })

    return voices


def save_voice(filename: str, file_bytes: bytes) -> dict:
    """
    Save an uploaded voice profile to disk.

    Args:
        filename: Original filename from the upload.
        file_bytes: Raw bytes of the audio file.

    Returns:
        Dict with success status, saved filename, and message.

    Validation:
        - Checks file extension against allowlist
        - Checks file size against maximum
        - Validates audio can be read by soundfile
    """
    # Sanitize filename (remove path traversal attempts)
    safe_name = Path(filename).name
    extension = Path(safe_name).suffix.lower()

    # Validate extension
    if extension not in ALLOWED_EXTENSIONS:
        return {
            "success": False,
            "filename": safe_name,
            "message": f"Invalid format '{extension}'. Allowed: {', '.join(ALLOWED_EXTENSIONS)}",
        }

    # Validate file size
    size_mb = len(file_bytes) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        return {
            "success": False,
            "filename": safe_name,
            "message": f"File too large ({size_mb:.1f} MB). Maximum: {MAX_FILE_SIZE_MB} MB",
        }

    # Ensure the target name ends with .wav (convert if needed)
    target_name = Path(safe_name).stem + ".wav"
    target_path = VOICE_UPLOAD_DIR / target_name

    try:
        # If the uploaded file is already WAV, save directly
        if extension == ".wav":
            with open(target_path, "wb") as f:
                f.write(file_bytes)
        else:
            # Convert to WAV using soundfile (via a temp read)
            import io
            import numpy as np

            audio_data, sample_rate = sf.read(io.BytesIO(file_bytes))
            sf.write(str(target_path), audio_data, sample_rate, format="WAV")

        # Validate the saved file is readable
        info = sf.info(str(target_path))
        logger.info(
            f"✅ Voice saved: {target_name} "
            f"({info.duration:.1f}s, {info.samplerate}Hz, {info.channels}ch)"
        )

        return {
            "success": True,
            "filename": target_name,
            "message": f"Voice profile '{target_name}' saved successfully "
                       f"({info.duration:.1f}s, {info.samplerate}Hz)",
        }

    except Exception as e:
        logger.error(f"❌ Failed to save voice: {e}")
        # Clean up failed file
        target_path.unlink(missing_ok=True)
        return {
            "success": False,
            "filename": safe_name,
            "message": f"Failed to process audio file: {e}",
        }


def delete_voice(voice_name: str) -> dict:
    """
    Delete a voice profile from disk.

    Args:
        voice_name: Filename of the voice to delete.

    Returns:
        Dict with success status and message.
    """
    voice_path = VOICE_UPLOAD_DIR / voice_name

    if not voice_path.exists():
        return {
            "success": False,
            "message": f"Voice profile '{voice_name}' not found.",
        }

    # Prevent deletion of the default voice
    if voice_name == DEFAULT_VOICE:
        return {
            "success": False,
            "message": "Cannot delete the default voice profile.",
        }

    try:
        voice_path.unlink()
        logger.info(f"🗑️ Deleted voice profile: {voice_name}")
        return {
            "success": True,
            "message": f"Voice profile '{voice_name}' deleted.",
        }
    except Exception as e:
        logger.error(f"❌ Failed to delete voice: {e}")
        return {
            "success": False,
            "message": f"Failed to delete: {e}",
        }


def get_voice_info(voice_name: str) -> Optional[dict]:
    """
    Get detailed info about a specific voice profile.

    Returns:
        Dict with audio metadata, or None if not found.
    """
    voice_path = VOICE_UPLOAD_DIR / voice_name

    if not voice_path.exists():
        return None

    try:
        info = sf.info(str(voice_path))
        stat = voice_path.stat()
        return {
            "name": voice_name,
            "duration_seconds": round(info.duration, 2),
            "sample_rate": info.samplerate,
            "channels": info.channels,
            "format": info.format,
            "size_bytes": stat.st_size,
            "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat(),
        }
    except Exception as e:
        logger.error(f"❌ Failed to read voice info: {e}")
        return None
