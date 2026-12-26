import argparse
import sys
from pathlib import Path
import torch
from TTS.api import TTS


def main():
    parser = argparse.ArgumentParser(
        description="Zero-shot voice cloning TTS using Coqui XTTS v2."
    )
    parser.add_argument("--speaker_wav", required=True, help="Path to reference .wav sample.")
    parser.add_argument("--text", required=True, help="Text to synthesize.")
    parser.add_argument("--language", default="en", help="Target language code (default: en).")
    parser.add_argument("--output", default="./outputs/response.wav", help="Output .wav path.")
    args = parser.parse_args()

    speaker_path = Path(args.speaker_wav)
    if not speaker_path.is_file():
        print(f"Error: Reference audio not found at '{speaker_path}'", file=sys.stderr)
        sys.exit(1)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Loading Coqui XTTS v2 on {device}...")

    tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)
    tts.tts_to_file(
        text=args.text,
        speaker_wav=str(speaker_path),
        language=args.language,
        file_path=str(output_path),
    )
    print(f"Success: Cloned audio saved to '{output_path}'")


if __name__ == "__main__":
    main()