"""
GenAI Voice Assistant — Application Configuration
===================================================
Centralized settings loaded from environment variables.
Uses Pydantic for validation and python-dotenv for .env loading.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# ── Load .env from project root ──────────────────────────────
# Walk up from backend/ to find the project root .env
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# ── Directory Paths ──────────────────────────────────────────
BACKEND_DIR = Path(__file__).resolve().parent
VOICE_UPLOAD_DIR = BACKEND_DIR / os.getenv("VOICE_UPLOAD_DIR", "uploads/voices")

# Ensure upload directories exist at import time
VOICE_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# ── Groq LLM Settings ───────────────────────────────────────
GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

# ── Whisper STT Settings ─────────────────────────────────────
WHISPER_MODEL_SIZE: str = os.getenv("WHISPER_MODEL_SIZE", "base")
WHISPER_DEVICE: str = os.getenv("WHISPER_DEVICE", "cpu")

# ── TTS Settings ─────────────────────────────────────────────
TTS_MODEL: str = os.getenv(
    "TTS_MODEL",
    "tts_models/multilingual/multi-dataset/xtts_v2"
)
DEFAULT_VOICE: str = os.getenv("DEFAULT_VOICE", "default.wav")

# ── Application Settings ─────────────────────────────────────
APP_HOST: str = os.getenv("APP_HOST", "0.0.0.0")
APP_PORT: int = int(os.getenv("APP_PORT", "8000"))
DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"

# ── System Prompt for the LLM ────────────────────────────────
SYSTEM_PROMPT: str = """You are NOVA, a friendly and intelligent AI voice assistant. 
You provide clear, concise, and conversational responses. 
Keep responses under 3 sentences for voice conversations to sound natural.
Be warm, helpful, and occasionally witty. 
Never mention that you are an AI unless directly asked."""
