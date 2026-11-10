
import json
import os
import subprocess
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

KOKORO_PYTHON = Path(
    os.getenv(
        "KOKORO_PYTHON",
        str(BASE_DIR / "kokoro-env" / "Scripts" / "python.exe"),
    )
)
KOKORO_SCRIPT = BASE_DIR / "kokoro_narration.py"

# Initialize Kokoro once, rather than loading it for every narration.
kokoro_pipeline = None


def get_kokoro_pipeline():
    global kokoro_pipeline

    if kokoro_pipeline is None:
        kokoro_pipeline = KPipeline(lang_code="a")

    return kokoro_pipeline


def generate_narration(text, output_path):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Narration text cannot be empty.")

    if not KOKORO_PYTHON.is_file():
        raise RuntimeError("Kokoro Python environment was not found.")

    if not KOKORO_SCRIPT.is_file():
        raise RuntimeError("Kokoro narration script was not found.")

    output_path = Path(output_path).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    result = subprocess.run(
        [
            str(KOKORO_PYTHON),
            str(KOKORO_SCRIPT),
            text,
            str(output_path),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=BASE_DIR,
        timeout=600,
    )

    if result.returncode != 0 or not output_path.is_file():
        raise RuntimeError(
            f"Kokoro narration failed: {result.stderr[-1500:]}"
        )

    return output_path


def generate_narrations(narrations):
    """Generate multiple WAV files while loading Kokoro only once."""
    if not isinstance(narrations, list) or not narrations:
        raise ValueError("Narrations must be a nonempty list.")
    if not KOKORO_PYTHON.is_file():
        raise RuntimeError("Kokoro Python environment was not found.")
    if not KOKORO_SCRIPT.is_file():
        raise RuntimeError("Kokoro narration script was not found.")

    output_paths = []
    items = []
    for narration in narrations:
        if (
            not isinstance(narration, (tuple, list))
            or len(narration) != 2
            or not isinstance(narration[0], str)
            or not narration[0].strip()
            or not isinstance(narration[1], (str, Path))
        ):
            raise ValueError("Each narration must contain text and an output path.")

        output_path = Path(narration[1]).resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_paths.append(output_path)
        items.append({
            "text": narration[0],
            "output_path": str(output_path),
        })

    started = time.perf_counter()
    result = subprocess.run(
        [str(KOKORO_PYTHON), str(KOKORO_SCRIPT), "--batch"],
        input=json.dumps(items, ensure_ascii=False),
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=BASE_DIR,
        timeout=600,
    )
    elapsed = time.perf_counter() - started

    if result.returncode != 0:
        raise RuntimeError(
            f"Kokoro narration failed: {result.stderr[-1500:]}"
        )
    missing_outputs = [
        path.name for path in output_paths
        if not path.is_file() or path.stat().st_size == 0
    ]
    if missing_outputs:
        raise RuntimeError(
            "Kokoro did not create narration files: "
            + ", ".join(missing_outputs)
        )
    print(
        f"Kokoro generated {len(output_paths)} narration file(s) "
        f"in {elapsed:.2f}s.",
        flush=True,
    )
    return output_paths


def combine_audio_video(video_path, audio_path, output_path):
    video_path = Path(video_path)
    audio_path = Path(audio_path)
    output_path = Path(output_path)

    command = [
        "ffmpeg",
        "-y",
        "-i", str(video_path),
        "-i", str(audio_path),
        "-filter_complex",
        "[0:v]tpad=stop_mode=clone:stop_duration=120[v]",
        "-map", "[v]",
        "-map", "1:a:0",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "160k",
        "-shortest",
        "-movflags", "+faststart",
        str(output_path),
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=240,
    )

    if result.returncode != 0 or not output_path.is_file():
        raise RuntimeError(
            f"FFmpeg combination failed: {result.stderr[-1500:]}"
        )

    return output_path







# def generate_narration(text, output_path):
#     if not isinstance(text, str) or not text.strip():
#         raise ValueError("Narration text cannot be empty.")

#     if not PIPER_EXE.is_file():
#         raise RuntimeError("Piper executable was not found.")

#     if not VOICE_MODEL.is_file():
#         raise RuntimeError("Piper voice model was not found.")

#     output_path = Path(output_path)

#     result = subprocess.run(
#         [
#             str(PIPER_EXE),
#             "--model", str(VOICE_MODEL),
#             "--output_file", str(output_path),
#         ],
#         input=text,
#         text=True,
#         encoding="utf-8",
#         capture_output=True,
#         cwd=BASE_DIR,
#         timeout=120,
#     )

#     if result.returncode != 0 or not output_path.is_file():
#         raise RuntimeError(
#             f"Piper narration failed: {result.stderr[-1000:]}"
#         )

#     return output_path


# def combine_audio_video(video_path, audio_path, output_path):
#     video_path = Path(video_path)
#     audio_path = Path(audio_path)
#     output_path = Path(output_path)

#     # Extend the final video frame if the narration
#     # lasts longer than the Manim animation.
#     command = [
#         "ffmpeg",
#         "-y",
#         "-i", str(video_path),
#         "-i", str(audio_path),
#         "-filter_complex",
#         "[0:v]tpad=stop_mode=clone:stop_duration=120[v]",
#         "-map", "[v]",
#         "-map", "1:a:0",
#         "-c:v", "libx264",
#         "-pix_fmt", "yuv420p",
#         "-c:a", "aac",
#         "-b:a", "160k",
#         "-shortest",
#         "-movflags", "+faststart",
#         str(output_path),
#     ]

#     result = subprocess.run(
#         command,
#         capture_output=True,
#         text=True,
#         timeout=240,
#     )

#     if result.returncode != 0 or not output_path.is_file():
#         raise RuntimeError(
#             f"FFmpeg combination failed: {result.stderr[-1500:]}"
#         )

#     return output_path
