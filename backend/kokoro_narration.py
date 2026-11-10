
import sys
import json
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro import KPipeline


def _write_kokoro_audio(pipeline, text, output_path):
    if not text.strip():
        raise ValueError("Narration text cannot be empty.")

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    generator = pipeline(
        text,
        voice="af_heart",
        speed=1.0,
    )

    audio_parts = []

    for _, _, audio in generator:
        audio_parts.append(np.asarray(audio))

    if not audio_parts:
        raise RuntimeError("Kokoro generated no audio.")

    combined_audio = np.concatenate(audio_parts)

    sf.write(str(output_path), combined_audio, 24000)

    print(f"Audio saved to: {output_path}")


def generate_kokoro_audio(text, output_path):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Narration text cannot be empty.")
    pipeline = KPipeline(lang_code="a")
    _write_kokoro_audio(pipeline, text, output_path)


def generate_kokoro_audio_batch(items):
    if not isinstance(items, list) or not items:
        raise ValueError("Narration batch must be a nonempty list.")

    for item in items:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("text"), str)
            or not item["text"].strip()
            or not isinstance(item.get("output_path"), str)
        ):
            raise ValueError("Narration batch entries need text and output_path.")

    pipeline = KPipeline(lang_code="a")
    for item in items:
        _write_kokoro_audio(
            pipeline,
            item["text"],
            item["output_path"],
        )


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--batch":
        generate_kokoro_audio_batch(json.load(sys.stdin))
    elif len(sys.argv) == 3:
        generate_kokoro_audio(sys.argv[1], sys.argv[2])
    else:
        raise SystemExit(
            "Usage: python kokoro_narration.py <text> <output_path> "
            "or --batch with a JSON array on stdin"
        )
