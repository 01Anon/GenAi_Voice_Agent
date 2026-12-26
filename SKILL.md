---
Name: Genai-voice-agent
Description: Real-time AI voice assistant with zero-shot voice cloning. Transcribes spoken audio using local OpenAI Whisper STT, generates fast conversational responses via Groq Llama 3, and synthesizes cloned speech from a single .wav reference file using Coqui XTTS v2. Use when a user wants to clone a voice, generate spoken audio from text in a custom voice, or run a voice-to-voice AI assistant pipeline.
---

# GenAI Voice Agent (NOVA)

A headless voice cloning and conversational AI skill built on local OpenAI Whisper (STT), Groq Llama 3 (~300 tok/s LLM), and Coqui XTTS v2 (zero-shot TTS).

## When to Use This Skill
* The user wants to **synthesize speech in a cloned voice** using a reference `.wav` sample.
* The user wants to **transcribe an audio file** and generate a spoken AI reply.
* The user wants to run a local or API-assisted **voice-to-voice assistant** without spinning up a web UI.

## Prerequisites & Setup
Before running the scripts, verify that the environment has:
1. **Python 3.10+** installed with dependencies from `requirements.txt` (e.g., `TTS`, `openai-whisper`, `groq`, `torch`, `soundfile`).
2. **FFmpeg** installed and available on the system `PATH` (required by Whisper and audio conversion utilities).
3. **Environment variable:** `GROQ_API_KEY` set for LLM responses (only required if using the conversational/LLM step).
4. **Hardware note:** Coqui XTTS v2 runs significantly faster with a CUDA-capable GPU, though CPU fallback works for short clips.

## Inputs Required
When invoking this skill, gather the following from the user:
* **Reference Voice Sample (`.wav`)**: Path to a clean, single-speaker `.wav` file (ideally 6–15 seconds, minimal background noise).
* **Prompt / Input**: Either:
  * **Text prompt** (for direct TTS cloning or LLM-generated response + TTS), OR
  * **Input audio file** (for Whisper STT → Groq Llama 3 → Coqui XTTS v2).
* **Language** *(optional)*: Target language code (defaults to `en`).
* **Output Path** *(optional)*: Where to save the generated `.wav` file (defaults to `./outputs/response.wav`).

## Execution Workflow

### Mode 1: Direct Text-to-Speech Voice Cloning
Use when the user provides text and wants it read aloud in the reference voice.
```bash
python scripts/clone_voice.py \
  --speaker_wav "<path/to/reference.wav>" \
  --text "<text to synthesize>" \
  --language "en" \
  --output "<path/to/output.wav>"
