"""Render NoteSpark scene plans with optional scene-by-scene Piper narration."""

import copy
import json
import math
import os
import shutil
import subprocess
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any

from claude_animation_planner import validate_scene_plan
from remotion_narration import prepare_scene_narration

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
RENDERER_DIR = Path(os.getenv("NOTESPARK_REMOTION_DIR", str(PROJECT_DIR / "notespark-renderer"))).resolve()
VIDEO_DIR = BASE_DIR / "generated_videos"
VIDEO_DIR.mkdir(parents=True, exist_ok=True)
RENDER_TIMEOUT_SECONDS = 300


def render_remotion_video(scene_data: dict[str, Any]) -> dict[str, Any]:
    """Render an MP4, adding scene-specific narration when supplied."""
    if not isinstance(scene_data, dict):
        raise ValueError("Scene data must be an object.")

    if not (RENDERER_DIR / "package.json").is_file():
        raise RuntimeError("Remotion project not found. Check NOTESPARK_REMOTION_DIR.")
    if not (RENDERER_DIR / "node_modules").is_dir():
        raise RuntimeError("Remotion dependencies missing. Run npm install in notespark-renderer.")

    node_executable = shutil.which("node.exe" if os.name == "nt" else "node")
    if not node_executable:
        raise RuntimeError("Node.js executable not found.")

    remotion_cli = RENDERER_DIR / "node_modules" / "@remotion" / "cli" / "remotion-cli.js"
    if not remotion_cli.is_file():
        raise RuntimeError(f"Remotion CLI not found at {remotion_cli}")

    fps = scene_data.get("fps", 30)
    if isinstance(fps, bool) or not isinstance(fps, int) or not 1 <= fps <= 60:
        raise ValueError("fps must be an integer between 1 and 60.")

    video_id = uuid.uuid4().hex
    filename = f"notespark_{video_id}.mp4"
    output_path = VIDEO_DIR / filename
    public_root = RENDERER_DIR / "public"
    public_root.mkdir(parents=True, exist_ok=True)
    public_audio_dir = public_root / "notespark_audio" / video_id

    try:
        # Generate WAV files in the Remotion public directory, so staticFile()
        # can resolve them during rendering. The directory is unique per render.
        narration_result = prepare_scene_narration(
            copy.deepcopy(scene_data), output_dir=public_audio_dir
        )
        prepared = narration_result["scene_plan"]
        print("NARRATION FILES:", narration_result["audio_files"])
        for audio in narration_result["audio_files"]:
            index = audio["scene_index"]
            audio_name = Path(audio["audio_path"]).name
            scene = prepared["scenes"][index]
            # Remotion rounds scene duration to the nearest frame. Round UP
            # here to guarantee the entire narration fits within its scene.
            scene["duration"] = math.ceil((float(scene["duration"]) - 1e-9) * fps) / fps
            scene["audioSrc"] = f"notespark_audio/{video_id}/{audio_name}"
        
        # Preserve fields added for audio even if the Python validator
        # normalizes or strips fields it does not recognize.
        validated = validate_scene_plan(prepared)
        for index, scene in enumerate(prepared["scenes"]):
            if "audioSrc" in scene:
                validated["scenes"][index]["audioSrc"] = scene["audioSrc"]
            if "narration" in scene:
                validated["scenes"][index]["narration"] = scene["narration"]
        print(
            "SCENE AUDIO SOURCES:",
            [scene.get("audioSrc") for scene in validated["scenes"]],
            flush=True,
        )
        with tempfile.TemporaryDirectory(prefix="notespark_props_") as tmp:
            props_path = Path(tmp) / "props.json"
            props_path.write_text(
                json.dumps({"sceneData": validated}, ensure_ascii=False, allow_nan=False),
                encoding="utf-8",
            )
            command = [
                node_executable,
                str(remotion_cli),
                "render",
                "NoteSparkUniversal",
                str(output_path),
                f"--props={props_path}",
                # "--log=error",
            ]
            render_started = time.perf_counter()
            try:
                result = subprocess.run(
                    command,
                    cwd=str(RENDERER_DIR),
                    timeout=RENDER_TIMEOUT_SECONDS,
                    check=False,
                    shell=False,
                )
            except subprocess.TimeoutExpired as exc:
                print(
                    "REMOTION ELAPSED BEFORE TIMEOUT:",
                    f"{time.perf_counter() - render_started:.2f}s",
                    flush=True,
                )
                raise RuntimeError(
                    "Remotion rendering exceeded the 5-minute limit."
                ) from exc
            except OSError as exc:
                raise RuntimeError(f"Could not start Remotion: {exc}") from exc
            print(
                "REMOTION RENDER ELAPSED:",
                f"{time.perf_counter() - render_started:.2f}s",
                flush=True,
            )
            print("REMOTION RETURN CODE:", result.returncode, flush=True)
            if (
                result.returncode != 0
                or not output_path.is_file()
                or output_path.stat().st_size == 0
            ):
                print("Remotion render failed. Check the terminal output.", flush=True)
                raise RuntimeError(
                    "Remotion failed to render the scene plan. Check backend logs."
                )

            return {
                "filename": filename,
                "video_url": f"/videos/{filename}",
                "duration_seconds": sum(
                    scene["duration"] for scene in validated["scenes"]
                ),
                "scene_count": len(validated["scenes"]),
            }
    except Exception:
        output_path.unlink(missing_ok=True)
        raise
    
    finally:
        shutil.rmtree(public_audio_dir, ignore_errors=True)