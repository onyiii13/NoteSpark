import unittest
from unittest.mock import patch

from video_library import import_predefined_videos
from video_retrieval import (
    MIN_MATCH_SCORE,
    _lemmatizing_tokenizer,
    search_videos,
)


class VideoRetrievalTests(unittest.TestCase):
    def test_user_search_excludes_other_users_and_unassigned_generated_videos(self):
        catalog = [
            {
                "id": "generated-own.mp4",
                "title": "Quartz oscillator",
                "description": "A quartz oscillator creates a stable clock signal.",
                "source": "generated",
                "owner_uid": "user-1",
                "keywords": [],
                "concepts": [],
            },
            {
                "id": "generated-other.mp4",
                "title": "Quartz oscillator",
                "description": "A quartz oscillator creates a stable clock signal.",
                "source": "generated",
                "owner_uid": "user-2",
                "keywords": [],
                "concepts": [],
            },
            {
                "id": "generated-legacy.mp4",
                "title": "Quartz oscillator",
                "description": "A quartz oscillator creates a stable clock signal.",
                "source": "generated",
                "keywords": [],
                "concepts": [],
            },
        ]
        with (
            patch("video_retrieval.load_library", return_value=catalog),
            patch(
                "video_retrieval.VIDEO_SEARCH_ALIASES",
                {"generated-own.mp4": "quartz oscillator"},
            ),
        ):
            results = search_videos(
                "quartz oscillator stable clock signal",
                top_k=5,
                min_score=0,
                user_uid="user-1",
            )

        self.assertEqual([item["id"] for item in results], ["generated-own.mp4"])

    def setUp(self):
        self.catalog_patch = patch(
            "video_retrieval.load_library",
            return_value=import_predefined_videos(),
        )
        self.catalog_patch.start()

    def tearDown(self):
        self.catalog_patch.stop()

    def test_exact_topic_and_alias_match_above_threshold(self):
        results = search_videos(
            "Digital Logic Basics\nLogic gates, truth tables, AND OR NOT XOR NAND NOR.",
            top_k=1,
        )

        self.assertEqual(results[0]["id"], "digital-electronics-digital-logic-basics")
        self.assertGreaterEqual(results[0]["similarity"], MIN_MATCH_SCORE)

    def test_related_lesson_matches_using_kirchhoff_aliases(self):
        results = search_videos(
            "Kirchhoff's Laws in Practice\n"
            "Apply current and voltage laws using KCL and KVL.",
            top_k=1,
        )

        self.assertEqual(results[0]["id"], "circuit-theory-basic-laws-topology-kcl")
        self.assertGreaterEqual(results[0]["similarity"], MIN_MATCH_SCORE)

    def test_related_lesson_matches_using_rc_transient_alias(self):
        results = search_videos(
            "RC and RL Transient Response\n"
            "Capacitors and inductors charge and discharge over time.",
            top_k=1,
        )

        self.assertEqual(
            results[0]["id"],
            "circuit-theory-network-topology-energy-storage",
        )
        self.assertGreaterEqual(results[0]["similarity"], MIN_MATCH_SCORE)

    def test_8241_binary_code_suggests_beyond_the_binary(self):
        results = search_videos("8241 binary code", top_k=3)

        self.assertEqual(results[0]["id"], "digital-electronics-beyond-the-binary")
        self.assertGreaterEqual(results[0]["similarity"], MIN_MATCH_SCORE)

    def test_beyond_the_binary_appears_alongside_specific_bcd_matches(self):
        results = search_videos("8421 BCD code decimal digits", top_k=3)

        self.assertIn(
            "digital-electronics-beyond-the-binary",
            [result["id"] for result in results],
        )

    def test_unmatched_topic_returns_no_match_for_generation_fallback(self):
        results = search_videos(
            "PN junction diode\n"
            "A depletion region forms between P-type and N-type semiconductors.",
            top_k=1,
        )

        self.assertEqual(results, [])

    def test_threshold_can_be_raised_for_stricter_matching(self):
        self.assertEqual(
            search_videos(
                "Kirchhoff's Laws in Practice",
                top_k=1,
                min_score=0.9,
            ),
            [],
        )
        with self.assertRaises(ValueError):
            search_videos("Digital Logic Basics", min_score=1.01)

    def test_lemmatizer_normalizes_common_technical_inflections(self):
        self.assertEqual(
            _lemmatizing_tokenizer("Capacitors are charging and switches"),
            ["capacitor", "be", "charge", "and", "switch"],
        )

    def test_inflected_query_matches_singular_library_terms(self):
        video = {
            "id": "circuit-theory-network-topology-energy-storage",
            "title": "Network Topology, Energy Storage, and Op-Amps",
            "course": "circuit-theory",
            "src": "/videos/generated/example.mp4",
            "description": "Capacitor charge and discharge behavior.",
            "source": "generated",
        }
        with (
            patch("video_retrieval.load_library", return_value=[video]),
            patch(
                "video_retrieval.VIDEO_SEARCH_ALIASES",
                {video["id"]: "capacitor charge"},
            ),
            patch(
                "video_retrieval.VIDEO_SEARCH_DETAILS",
                {video["id"]: "capacitor charge"},
            ),
        ):
            results = search_videos("Capacitors are charging", top_k=1)

        self.assertEqual(results[0]["id"], video["id"])
        self.assertGreaterEqual(results[0]["similarity"], MIN_MATCH_SCORE)


if __name__ == "__main__":
    unittest.main()
