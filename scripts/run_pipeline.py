import argparse
import os
import sys
from pathlib import Path
import torch
import whisper
from groq import Groq
from TTS.api import TTS


def main():
    parser = argparse.ArgumentParser(
        description="Voice-to-voice pipeline: Whisper STT -> Groq LLM -> Coqui XTTS v2."
    )
    parser.add_argument(
        "--input_audio",
        required=True,
        help="Path to the user's spoken query audio file.",
    )
    parser.add_argument(
        "--speaker_wav",
        required=True,
        help="Path to the reference .wav voice sample for cloning the reply.",
    )
    parser.add_argument(
        "--model",
        default="openai/gpt-oss-20b",
        help="Groq LLM model ID (check console.groq.com/docs/models for active IDs).",
    )
    parser.add_argument(
        "--whisper_model",
        default="base",
        help="Local Whisper model size: tiny, base, small, medium, large (default: base).",
    )
    parser.add_argument(
        "--language",
        default="en",
        help="Target language code for TTS output (default: en).",
    )
    parser.add_argument(
        "--output",
        default="./outputs/response.wav",
        help="Output .wav file path (default: ./outputs/response.wav).",
    )
    args = parser.parse_args()

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        print(
            "Error: GROQ_API_KEY environment variable is not set. "
            "Export it before running Mode 2.",
            file=sys.stderr,
        )
        sys.exit(1)

    input_path = Path(args.input_audio)
    speaker_path = Path(args.speaker_wav)
    if not input_path.is_file():
        print(f"Error: Input audio not found at '{input_path}'", file=sys.stderr)
        sys.exit(1)
    if not speaker_path.is_file():
        print(f"Error: Reference voice sample not found at '{speaker_path}'", file=sys.stderr)
        sys.exit(1)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # 1. Speech-to-Text with local Whisper
    print(f"Transcribing '{input_path}' with Whisper ({args.whisper_model})...")
    stt_model = whisper.load_model(args.whisper_model)
    transcription = stt_model.transcribe(str(input_path))["text"].strip()
    print(f"User said: {transcription}")

    if not transcription:
        print("Error: No speech detected in input audio.", file=sys.stderr)
        sys.exit(1)

    # 2. LLM Response with Groq
    print(f"Generating response via Groq ({args.model})...")
    client = Groq(api_key=api_key)
    completion = client.chat.completions.create(
        model=args.model,
        messages=[
            {
                "role": "system",
                "content": "You are NOVA, a helpful, concise voice assistant. Keep replies natural and brief for spoken output.",
            },
            {"role": "user", "content": transcription},
        ],
    )
    reply_text = completion.choices[0].message.content.strip()
    print(f"NOVA reply: {reply_text}")

    # 3. Text-to-Speech Voice Cloning with Coqui XTTS v2
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Synthesizing cloned speech on {device}...")
    tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)
    tts.tts_to_file(
        text=reply_text,
        speaker_wav=str(speaker_path),
        language=args.language,
        file_path=str(output_path),
    )

    print(f"Success: Pipeline output saved to '{output_path}'")


if __name__ == "__main__":
    main()