"""
GenAI Voice Assistant — Voice Profile Router
==============================================
REST endpoints for managing voice profiles.
Handles file upload, listing, and deletion of .wav voice references.
"""

import logging
from fastapi import APIRouter, UploadFile, File, HTTPException

from models.schemas import VoiceListResponse, VoiceUploadResponse, VoiceProfile
from services.voice_manager import list_voices, save_voice, delete_voice, get_voice_info
from config import DEFAULT_VOICE

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/upload-voice", response_model=VoiceUploadResponse)
async def upload_voice(file: UploadFile = File(...)):
    """
    Upload a .wav file as a voice profile for TTS voice cloning.

    The uploaded file will be validated, converted to WAV if needed,
    and stored in the voice profiles directory.

    Accepts: .wav, .mp3, .flac, .ogg, .m4a
    Max size: 50 MB
    """
    try:
        # Read file bytes
        file_bytes = await file.read()

        if not file_bytes:
            raise HTTPException(status_code=400, detail="Empty file uploaded")

        # Save voice profile
        result = save_voice(
            filename=file.filename or "unnamed.wav",
            file_bytes=file_bytes,
        )

        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["message"])

        return VoiceUploadResponse(**result)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Upload error: {e}")
        raise HTTPException(status_code=500, detail="Failed to process upload")


@router.get("/voices", response_model=VoiceListResponse)
async def list_voice_profiles():
    """
    List all available voice profiles.

    Returns:
        List of voice profiles with metadata (name, size, creation date).
    """
    voices = list_voices()
    voice_profiles = [VoiceProfile(**v) for v in voices]

    return VoiceListResponse(
        voices=voice_profiles,
        default_voice=DEFAULT_VOICE,
    )


@router.get("/voices/{voice_name}")
async def get_voice_details(voice_name: str):
    """
    Get detailed information about a specific voice profile.
    """
    info = get_voice_info(voice_name)
    if info is None:
        raise HTTPException(status_code=404, detail=f"Voice '{voice_name}' not found")
    return info


@router.delete("/voices/{voice_name}")
async def delete_voice_profile(voice_name: str):
    """
    Delete a voice profile by name.

    The default voice profile cannot be deleted.
    """
    result = delete_voice(voice_name)

    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])

    return result
