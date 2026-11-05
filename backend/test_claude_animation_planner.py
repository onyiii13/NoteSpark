import copy
import unittest

from claude_animation_planner import validate_scene_plan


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


if __name__ == "__main__":
    unittest.main()
