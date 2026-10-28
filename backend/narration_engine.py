
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

PIPER_EXE = BASE_DIR / "piper" / "piper.exe"
VOICE_MODEL = BASE_DIR / "voices" / "en_US-lessac-medium.onnx"


def generate_narration(text, output_path):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Narration text cannot be empty.")

    if not PIPER_EXE.is_file():
        raise RuntimeError("Piper executable was not found.")

    if not VOICE_MODEL.is_file():
        raise RuntimeError("Piper voice model was not found.")

    output_path = Path(output_path)

    result = subprocess.run(
        [
            str(PIPER_EXE),
            "--model", str(VOICE_MODEL),
            "--output_file", str(output_path),
        ],
        input=text,
        text=True,
        encoding="utf-8",
        capture_output=True,
        cwd=BASE_DIR,
        timeout=120,
    )

    if result.returncode != 0 or not output_path.is_file():
        raise RuntimeError(
            f"Piper narration failed: {result.stderr[-1000:]}"
        )

    return output_path


def combine_audio_video(video_path, audio_path, output_path):
    video_path = Path(video_path)
    audio_path = Path(audio_path)
    output_path = Path(output_path)

    # Extend the final video frame if the narration
    # lasts longer than the Manim animation.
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
