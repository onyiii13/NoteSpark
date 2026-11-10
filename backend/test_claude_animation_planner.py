import copy
import json
import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from claude_animation_planner import (
    generate_animation_scenes,
    validate_scene_plan,
)


class ClaudeAnimationPlannerTests(unittest.TestCase):
    def setUp(self):
        self.plan = {
            "title": "Circuit voltage",
            "fps": 30,
            "scenes": [{
                "id": "scene_1",
                "duration": 6,
                "background": "#101827",
                "narration": "Voltage is measured across a component.",
                "elements": [{
                    "type": "svg",
                    "x": 15,
                    "y": 30,
                    "width": 70,
                    "height": 50,
                    "viewBox": "0 0 600 350",
                    "lines": [{
                        "x1": 100,
                        "y1": 175,
                        "x2": 500,
                        "y2": 175,
                    }],
                    "texts": [{
                        "x": 300,
                        "y": 150,
                        "text": "V₁",
                        "fontSize": 28,
                        "textAnchor": "middle",
                    }],
                }],
            }],
        }

    def test_accepts_svg_local_text_labels(self):
        validated = validate_scene_plan(copy.deepcopy(self.plan))
        svg = validated["scenes"][0]["elements"][0]
        self.assertEqual(svg["texts"][0]["text"], "V₁")

    def test_rejects_svg_text_without_local_position(self):
        invalid_plan = copy.deepcopy(self.plan)
        del invalid_plan["scenes"][0]["elements"][0]["texts"][0]["x"]
        with self.assertRaisesRegex(ValueError, "SVG text 1 x"):
            validate_scene_plan(invalid_plan)

    def test_truncation_retry_requests_compact_plan(self):
        complete_plan = {
            "title": "Test concept",
            "fps": 30,
            "scenes": [{
                "id": "scene_1",
                "duration": 5,
                "background": "#101827",
                "narration": "This concept has a concise explanation.",
                "elements": [{
                    "type": "text",
                    "content": "Test concept",
                    "x": 8,
                    "y": 8,
                    "width": 80,
                    "fontSize": 48,
                }],
            }],
        }
        client = SimpleNamespace(
            messages=SimpleNamespace(
                create=Mock(side_effect=[
                    SimpleNamespace(stop_reason="max_tokens", content=[]),
                    SimpleNamespace(
                        stop_reason="end_turn",
                        content=[SimpleNamespace(
                            type="text",
                            text=json.dumps(complete_plan),
                        )],
                    ),
                ])
            )
        )

        with (
            patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key"}),
            patch("claude_animation_planner.load_image_assets", return_value={}),
            patch("claude_animation_planner.Anthropic", return_value=client),
        ):
            result = generate_animation_scenes({
                "title": "Test concept",
                "explanation": "A simple concept.",
            })

        self.assertEqual(result["title"], "Test concept")
        self.assertEqual(client.messages.create.call_count, 2)
        retry_messages = client.messages.create.call_args.kwargs["messages"]
        retry_instruction = retry_messages[-1]["content"]
        self.assertIn("at most 4 elements per scene", retry_instruction)
        self.assertIn("at most 8 total SVG drawing primitives", retry_instruction)


if __name__ == "__main__":
    unittest.main()
