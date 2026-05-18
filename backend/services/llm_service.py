"""
GenAI Voice Assistant — LLM Service
=====================================
Integrates with the Groq API for ultra-fast LLM inference.
Supports both synchronous and streaming response modes.

Groq provides ~300 tokens/second inference speed with models
like Llama 3 70B and Mixtral 8x7B — perfect for real-time voice.
"""

import logging
from typing import List, Dict, Optional, AsyncGenerator

from groq import Groq, AsyncGroq
from config import GROQ_API_KEY, GROQ_MODEL, SYSTEM_PROMPT

logger = logging.getLogger(__name__)

# ── Validate API Key ─────────────────────────────────────────
if not GROQ_API_KEY or GROQ_API_KEY == "your_groq_api_key_here":
    logger.warning(
        "⚠️  GROQ_API_KEY not set! LLM service will fail. "
        "Get a free key at https://console.groq.com"
    )

# ── Client Instances ─────────────────────────────────────────
_sync_client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None
_async_client = AsyncGroq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None


def build_messages(
    user_message: str,
    conversation_history: Optional[List[Dict[str, str]]] = None,
) -> List[Dict[str, str]]:
    """
    Build the messages array for the Groq API.

    Args:
        user_message: The current user message.
        conversation_history: Previous messages for context.

    Returns:
        Formatted messages list with system prompt prepended.
    """
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    # Add conversation history (limit to last 20 messages for context window)
    if conversation_history:
        messages.extend(conversation_history[-20:])

    # Add the current user message
    messages.append({"role": "user", "content": user_message})

    return messages


def generate_response(
    user_message: str,
    conversation_history: Optional[List[Dict[str, str]]] = None,
) -> str:
    """
    Generate a synchronous LLM response.

    Args:
        user_message: The user's input text.
        conversation_history: Previous messages for multi-turn context.

    Returns:
        The AI assistant's response text.

    Raises:
        RuntimeError: If the API key is missing or the API call fails.
    """
    if not _sync_client:
        raise RuntimeError("Groq API key not configured. Set GROQ_API_KEY in .env")

    try:
        messages = build_messages(user_message, conversation_history)

        completion = _sync_client.chat.completions.create(
            model=GROQ_MODEL,
            messages=messages,
            temperature=0.7,        # Balanced creativity
            max_tokens=512,         # Keep responses concise for voice
            top_p=0.9,
            stop=None,
        )

        response_text = completion.choices[0].message.content.strip()
        logger.info(f"🧠 LLM Response: '{response_text[:80]}...'")
        return response_text

    except Exception as e:
        logger.error(f"❌ LLM Error: {e}")
        raise RuntimeError(f"LLM generation failed: {e}")


async def generate_response_async(
    user_message: str,
    conversation_history: Optional[List[Dict[str, str]]] = None,
) -> str:
    """
    Generate an async LLM response (preferred for FastAPI endpoints).

    Args:
        user_message: The user's input text.
        conversation_history: Previous messages for multi-turn context.

    Returns:
        The AI assistant's response text.
    """
    if not _async_client:
        raise RuntimeError("Groq API key not configured. Set GROQ_API_KEY in .env")

    try:
        messages = build_messages(user_message, conversation_history)

        completion = await _async_client.chat.completions.create(
            model=GROQ_MODEL,
            messages=messages,
            temperature=0.7,
            max_tokens=512,
            top_p=0.9,
        )

        response_text = completion.choices[0].message.content.strip()
        logger.info(f"🧠 LLM Response (async): '{response_text[:80]}...'")
        return response_text

    except Exception as e:
        logger.error(f"❌ LLM Async Error: {e}")
        raise RuntimeError(f"LLM generation failed: {e}")


async def generate_response_stream(
    user_message: str,
    conversation_history: Optional[List[Dict[str, str]]] = None,
) -> AsyncGenerator[str, None]:
    """
    Stream LLM response token-by-token (for real-time UI updates).

    Args:
        user_message: The user's input text.
        conversation_history: Previous messages.

    Yields:
        Individual text chunks as they arrive from the API.
    """
    if not _async_client:
        raise RuntimeError("Groq API key not configured. Set GROQ_API_KEY in .env")

    try:
        messages = build_messages(user_message, conversation_history)

        stream = await _async_client.chat.completions.create(
            model=GROQ_MODEL,
            messages=messages,
            temperature=0.7,
            max_tokens=512,
            top_p=0.9,
            stream=True,
        )

        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    except Exception as e:
        logger.error(f"❌ LLM Stream Error: {e}")
        yield f"[Error: {e}]"
