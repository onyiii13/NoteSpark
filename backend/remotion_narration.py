"""Prepare scene-by-scene Piper narration for NoteSpark Remotion videos.

This module does not modify the existing narration_engine.py or render video.
"""

from __future__ import annotations

import copy
import json
import math
import shutil
import subprocess
import uuid
from pathlib import Path
from typing import Any

from narration_engine import generate_narrations

BASE_DIR = Path(__file__).resolve().parent
AUDIO_DIR = BASE_DIR / "generated_audio"
FFPROBE_TIMEOUT_SECONDS = 30
MAX_NARRATION_CHARACTERS = 3000
MAX_AUDIO_SECONDS = 120.0
AUDIO_PADDING_SECONDS = 0.5


def get_audio_duration(audio_path: str | Path) -> float:
    """Read the duration of a WAV/audio file using FFprobe."""
    audio_path = Path(audio_path).resolve()
    if not audio_path.is_file() or audio_path.stat().st_size == 0:
        raise RuntimeError(f"Audio file is missing or empty: {audio_path.name}")

    ffprobe = shutil.which("ffprobe.exe") or shutil.which("ffprobe")
    if not ffprobe:
        raise RuntimeError("FFprobe was not found on PATH. Check your FFmpeg installation.")

    command = [
        ffprobe,
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=FFPROBE_TIMEOUT_SECONDS,
            check=False,
            shell=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("FFprobe timed out while measuring narration.") from exc
    except OSError as exc:
        raise RuntimeError(f"Could not launch FFprobe: {exc}") from exc

    if result.returncode != 0:
        raise RuntimeError(f"FFprobe failed: {result.stderr[-1000:]}")
    try:
        duration = float(result.stdout.strip())
    except ValueError as exc:
        raise RuntimeError("FFprobe returned an invalid audio duration.") from exc
    if not math.isfinite(duration) or duration <= 0:
        raise RuntimeError("Audio duration must be a positive finite number.")
    return duration


def prepare_scene_narration(
    scene_plan: dict[str, Any],
    output_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Generate scene WAVs and return timing-adjusted plan plus audio metadata.

    Expected scene extension: ``narration`` (optional string).
    The original scene plan is not mutated. Returned ``audio_files`` records
    include absolute WAV paths for backend use only; do not send these paths
    directly to public API clients.

    No audio is generated for scenes without narration. If a generated WAV
    would require a scene longer than the supported 120-second maximum,
    this function raises an error instead of returning invalid scene data.
    """
    if not isinstance(scene_plan, dict):
        raise ValueError("Scene plan must be an object.")

    scenes = scene_plan.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("Scene plan must contain a nonempty scenes list.")

    updated_plan = copy.deepcopy(scene_plan)
    target_dir = Path(output_dir) if output_dir is not None else AUDIO_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    audio_files: list[dict[str, Any]] = []
    created_paths: list[Path] = []

    try:
        pending_audio: list[tuple[int, str, Path, float]] = []
        for index, scene in enumerate(updated_plan["scenes"]):
            if not isinstance(scene, dict):
                raise ValueError(f"Scene {index + 1} must be an object.")

            narration = scene.get("narration")
            if narration is None or narration == "":
                continue
            if not isinstance(narration, str):
                raise ValueError(f"Scene {index + 1}: narration must be a string.")

            narration = narration.strip()
            if not narration:
                continue
            if len(narration) > MAX_NARRATION_CHARACTERS:
                raise ValueError(
                    f"Scene {index + 1}: narration exceeds "
                    f"{MAX_NARRATION_CHARACTERS} characters."
                )

            original_duration = scene.get("duration")
            if (
                isinstance(original_duration, bool)
                or not isinstance(original_duration, (int, float))
                or not math.isfinite(original_duration)
                or original_duration <= 0
            ):
                raise ValueError(f"Scene {index + 1}: invalid duration.")

            audio_path = target_dir / f"scene_{index + 1}_{uuid.uuid4().hex}.wav"
            created_paths.append(audio_path)
            pending_audio.append((
                index,
                narration,
                audio_path,
                float(original_duration),
            ))

        if pending_audio:
            generate_narrations([
                (narration, audio_path)
                for _, narration, audio_path, _ in pending_audio
            ])

        for index, narration, audio_path, original_duration in pending_audio:
            scene = updated_plan["scenes"][index]
            duration = get_audio_duration(audio_path)
            adjusted_duration = max(
                float(original_duration),
                math.ceil((duration + AUDIO_PADDING_SECONDS) * 100) / 100,
            )
            if adjusted_duration > MAX_AUDIO_SECONDS:
                raise ValueError(
                    f"Scene {index + 1}: narration requires {adjusted_duration:.2f}s, "
                    "which exceeds the 120-second scene limit."
                )

            scene["duration"] = adjusted_duration
            audio_files.append({
                "scene_index": index,
                "scene_id": str(scene.get("id", f"scene_{index + 1}")),
                "audio_path": str(audio_path.resolve()),
                "audio_duration_seconds": round(duration, 3),
                "scene_duration_seconds": adjusted_duration,
            })

        return {"scene_plan": updated_plan, "audio_files": audio_files}
    except Exception:
        for path in created_paths:
            path.unlink(missing_ok=True)
        raise
