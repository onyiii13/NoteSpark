import unittest
from unittest.mock import patch

from gemini_concepts import extract_concepts_with_gemini


class GeminiConceptFallbackTests(unittest.TestCase):
    def test_fallback_skips_a_textbook_roadmap_page(self):
        document_data = {
            "document": {"filename": "chapter.pdf"},
            "content": {
                "units": [
                    {
                        "unit_number": 1,
                        "text": (
                            "Paper Roadmap\n"
                            "Background (p. 4)\n"
                            "Lowpass (p. 7)\n"
                            "Highpass/Bandpass (p. 11)\n"
                            "Spool (p. 13)\n"
                            "Future Directions (p. 16)"
                        ),
                    },
                    {
                        "unit_number": 2,
                        "text": (
                            "Lowpass Filter Design\n"
                            "A lowpass filter passes low-frequency signals and "
                            "attenuates higher-frequency components."
                        ),
                    },
                ]
            },
        }

        def use_fallback(_task, _prompt, payload, fallback, validate):
            return validate(fallback(payload))

        with patch("gemini_concepts.call_llm_json", side_effect=use_fallback):
            result = extract_concepts_with_gemini(document_data)

        self.assertEqual(len(result["concepts"]), 1)
        self.assertEqual(result["concepts"][0]["title"], "Lowpass Filter Design")
        self.assertEqual(result["concepts"][0]["source_location"]["start_unit"], 2)

    def test_fallback_does_not_create_a_video_concept_from_only_a_roadmap(self):
        document_data = {
            "document": {"filename": "chapter.pdf"},
            "content": {
                "units": [
                    {
                        "unit_number": 1,
                        "text": (
                            "Paper Roadmap\n"
                            "Background (p. 4)\n"
                            "Lowpass (p. 7)\n"
                            "Highpass/Bandpass (p. 11)\n"
                            "Spool (p. 13)"
                        ),
                    }
                ]
            },
        }

        def use_fallback(_task, _prompt, payload, fallback, validate):
            return validate(fallback(payload))

        with patch("gemini_concepts.call_llm_json", side_effect=use_fallback):
            with self.assertRaisesRegex(ValueError, "No concepts returned"):
                extract_concepts_with_gemini(document_data)


if __name__ == "__main__":
    unittest.main()
