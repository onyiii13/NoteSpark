
import os
import sys
import json
import math
import uuid
import subprocess

from pathlib import Path

from narration_engine import generate_narration, combine_audio_video

BASE_DIR = Path(__file__).resolve().parent
ANIMATION_FILE = BASE_DIR / "engineering_animations.py"
OUTPUT_DIR = BASE_DIR / "generated_videos"

# Only registered, trusted scenes can be executed.
TEMPLATE_REGISTRY = {
    "rc_charging_graph": "RCChargingGraph",
    "function_graph": "FunctionGraph",
    "logic_gates": "LogicGateAnimation",
    "block_diagram": "BlockDiagramAnimation",
    "general_explainer": "GeneralExplainer",
}


def render_animation(plan):
    template = plan.get("template")

    if template not in TEMPLATE_REGISTRY:
        raise ValueError(
            f"Unsupported animation template: {template}"
        )

    parameters = plan.get("parameters", {})

    if not isinstance(parameters, dict):
        raise ValueError("Animation parameters must be an object.")

    # Validate numerical parameters for the RC template.
    if template == "rc_charging_graph":
        required = (
            "supply_voltage",
            "resistance_ohms",
            "capacitance_farads",
        )

        validated = {}

        for name in required:
            value = parameters.get(name)

            if isinstance(value, bool) or not isinstance(
                value, (int, float)
            ):
                raise ValueError(f"Invalid parameter: {name}")

            if not math.isfinite(value) or value <= 0:
                raise ValueError(
                    f"{name} must be finite and positive."
                )

            validated[name] = float(value)

        # Prevent unreasonable values from producing
        # unusable axes or rendering problems.
        if not 0.01 <= validated["supply_voltage"] <= 1000:
            raise ValueError("Supply voltage is out of range.")

        tau = (
            validated["resistance_ohms"]
            * validated["capacitance_farads"]
        )

        if not 0.000001 <= tau <= 100000:
            raise ValueError("RC time constant is out of range.")

        parameters = validated

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    video_id = uuid.uuid4().hex
    output_filename = f"{video_id}.mp4"

    # Pass parameters to Manim through the environment.
    env = os.environ.copy()
    env["NOTESPARK_ANIMATION_PARAMS"] = json.dumps(parameters)

    command = [
        sys.executable,
        "-m",
        "manim",
        "-ql",
        "--media_dir",
        str(OUTPUT_DIR),
        "-o",
        output_filename,
        str(ANIMATION_FILE),
        TEMPLATE_REGISTRY[template],
    ]

    try:
        result = subprocess.run(
            command,
            cwd=BASE_DIR,
            env=env,
            capture_output=True,
            text=True,
            timeout=180,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError("Animation rendering timed out.")

    if result.returncode != 0:
        print("Manim stdout:", result.stdout)
        print("Manim stderr:", result.stderr)
        raise RuntimeError("Manim failed to render the animation.")

    # Manim normally stores rendered videos in a
    # nested media/videos/... directory.
    matches = list(OUTPUT_DIR.rglob(output_filename))

    if not matches:
        raise RuntimeError("Rendered video file was not found.")

    rendered_file = matches[0]

    # Copy the completed video to a predictable public path.
    public_file = OUTPUT_DIR / output_filename

    if rendered_file != public_file:
        import shutil
        shutil.copy2(rendered_file, public_file)
    # Generate voice narration if provided.
    narration = plan.get("narration", "")

    if not isinstance(narration, str):
        raise ValueError("Narration must be text.")

    if narration.strip():
        audio_file = OUTPUT_DIR / f"{video_id}.wav"
        narrated_file = OUTPUT_DIR / f"{video_id}_narrated.mp4"

        generate_narration(narration, audio_file)

        combine_audio_video(
            video_path=public_file,
            audio_path=audio_file,
            output_path=narrated_file,
        )

        # Return the narrated version instead of the silent one.
        output_filename = narrated_file.name
    return {
        "status": "success",
        "video_id": video_id,
        "template": template,
        "video_url": f"/videos/{output_filename}",
    }
