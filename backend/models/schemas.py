"""
GenAI Voice Assistant — Pydantic Schemas
=========================================
Request and response models for the REST API endpoints.
Provides strong typing and automatic validation.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# ── Chat Schemas ──────────────────────────────────────────────

class ChatMessage(BaseModel):
    """A single message in a conversation."""
    role: str = Field(
        ..., 
        description="Message role: 'user' or 'assistant'",
        pattern="^(user|assistant|system)$"
    )
    content: str = Field(
        ..., 
        description="The text content of the message",
        min_length=1
    )


class ChatRequest(BaseModel):
    """Request body for the /api/chat endpoint."""
    message: str = Field(
        ..., 
        description="The user's text message",
        min_length=1,
        max_length=4000
    )
    conversation_history: Optional[List[ChatMessage]] = Field(
        default=[],
        description="Previous messages for context (max 20)"
    )
    voice_name: Optional[str] = Field(
        default=None,
        description="Voice profile name for TTS response"
    )


class ChatResponse(BaseModel):
    """Response body from the /api/chat endpoint."""
    response: str = Field(..., description="The AI assistant's text response")
    audio_url: Optional[str] = Field(
        default=None, 
        description="URL to the synthesized audio response"
    )
    timestamp: str = Field(
        default_factory=lambda: datetime.now().isoformat(),
        description="ISO timestamp of the response"
    )


# ── Voice Profile Schemas ────────────────────────────────────

class VoiceProfile(BaseModel):
    """Metadata for a stored voice profile."""
    name: str = Field(..., description="Voice profile filename")
    size_bytes: int = Field(..., description="File size in bytes")
    created_at: str = Field(..., description="Upload timestamp")


class VoiceListResponse(BaseModel):
    """Response body for GET /api/voices."""
    voices: List[VoiceProfile] = Field(
        default=[], 
        description="List of available voice profiles"
    )
    default_voice: Optional[str] = Field(
        default=None,
        description="Currently selected default voice"
    )


class VoiceUploadResponse(BaseModel):
    """Response body for POST /api/upload-voice."""
    success: bool
    filename: str
    message: str


# ── WebSocket Message Schemas ─────────────────────────────────

class WSConfigMessage(BaseModel):
    """WebSocket configuration message from client."""
    type: str = "config"
    voice: Optional[str] = Field(
        default=None, 
        description="Voice profile to use for TTS"
    )


class WSStatusMessage(BaseModel):
    """WebSocket status update to client."""
    type: str = "status"
    message: str


class WSTranscriptMessage(BaseModel):
    """WebSocket transcription result to client."""
    type: str = "transcript"
    text: str


class WSResponseMessage(BaseModel):
    """WebSocket LLM response to client."""
    type: str = "response"
    text: str


class WSErrorMessage(BaseModel):
    """WebSocket error message to client."""
    type: str = "error"
    message: str
