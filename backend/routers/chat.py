"""
GenAI Voice Assistant — Chat Router
=====================================
REST endpoint for text-based chat with the LLM.
Supports optional TTS response with voice cloning.
"""

import logging
from fastapi import APIRouter, HTTPException

from models.schemas import ChatRequest, ChatResponse
from services.llm_service import generate_response_async

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """
    Send a text message and receive an AI response.

    Request Body:
        - message: The user's text message
        - conversation_history: Optional list of previous messages
        - voice_name: Optional voice profile for TTS

    Returns:
        - response: The AI's text response
        - audio_url: URL to audio (if voice_name was provided)
        - timestamp: ISO timestamp
    """
    try:
        # Convert conversation history to dict format
        history = None
        if request.conversation_history:
            history = [
                {"role": msg.role, "content": msg.content}
                for msg in request.conversation_history
            ]

        # Generate LLM response
        response_text = await generate_response_async(
            user_message=request.message,
            conversation_history=history,
        )

        # Optionally generate TTS audio
        audio_url = None
        if request.voice_name:
            try:
                from services.tts_service import synthesize_speech
                import base64

                audio_bytes = await synthesize_speech(
                    text=response_text,
                    voice_name=request.voice_name,
                )
                if audio_bytes:
                    # Return as base64 data URL for simplicity
                    audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")
                    audio_url = f"data:audio/wav;base64,{audio_b64}"
            except Exception as tts_err:
                logger.warning(f"TTS failed (non-critical): {tts_err}")

        return ChatResponse(
            response=response_text,
            audio_url=audio_url,
        )

    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        logger.error(f"❌ Chat endpoint error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
