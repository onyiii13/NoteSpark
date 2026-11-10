import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from narration_engine import generate_narrations
from remotion_narration import prepare_scene_narration


class RemotionNarrationTests(unittest.TestCase):
    def test_batch_generator_uses_one_kokoro_process(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output_paths = [
                Path(temp_dir) / "first.wav",
                Path(temp_dir) / "second.wav",
            ]

            def run_batch(command, **kwargs):
                payload = json.loads(kwargs["input"])
                for item in payload:
                    Path(item["output_path"]).write_bytes(b"test audio")
                return type("CompletedProcess", (), {
                    "returncode": 0,
                    "stderr": "",
                })()

            with (
                patch("narration_engine.KOKORO_PYTHON", Path(__file__)),
                patch("narration_engine.KOKORO_SCRIPT", Path(__file__)),
                patch("narration_engine.subprocess.run", side_effect=run_batch) as run,
            ):
                result = generate_narrations([
                    ("First scene.", output_paths[0]),
                    ("Second scene.", output_paths[1]),
                ])

            self.assertEqual(run.call_count, 1)
            self.assertEqual(run.call_args.args[0][-1], "--batch")
            self.assertEqual(result, output_paths)
            self.assertTrue(all(path.is_file() for path in output_paths))

    def test_scene_narrations_are_generated_in_one_batch(self):
        scene_plan = {
            "scenes": [
                {"id": "scene_1", "duration": 3, "narration": "First scene."},
                {"id": "scene_2", "duration": 4, "narration": "Second scene."},
            ]
        }

        with tempfile.TemporaryDirectory() as temp_dir:
            def create_audio_files(narrations):
                for _, output_path in narrations:
                    Path(output_path).write_bytes(b"test audio")

            with (
                patch(
                    "remotion_narration.generate_narrations",
                    side_effect=create_audio_files,
                ) as generate_batch,
                patch(
                    "remotion_narration.get_audio_duration",
                    side_effect=[2.5, 5.2],
                ),
            ):
                result = prepare_scene_narration(scene_plan, temp_dir)

            self.assertEqual(generate_batch.call_count, 1)
            self.assertEqual(
                [text for text, _ in generate_batch.call_args.args[0]],
                ["First scene.", "Second scene."],
            )
            self.assertEqual(result["scene_plan"]["scenes"][0]["duration"], 3)
            self.assertEqual(result["scene_plan"]["scenes"][1]["duration"], 5.7)
            self.assertEqual(scene_plan["scenes"][1]["duration"], 4)
            self.assertEqual(len(result["audio_files"]), 2)


if __name__ == "__main__":
    unittest.main()
