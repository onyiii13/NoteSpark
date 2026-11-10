import tempfile
import unittest
from pathlib import Path
from urllib.parse import quote
from unittest.mock import patch

import video_library
from video_retrieval import search_videos


class VideoLibraryTests(unittest.TestCase):
    def test_missing_local_library_uses_predefined_catalog(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            library_file = Path(temp_dir) / "video_library.json"
            with patch.object(video_library, "LIBRARY_FILE", library_file):
                self.assertEqual(
                    video_library.load_library(),
                    video_library.import_predefined_videos(),
                )

    def test_generated_video_is_persisted_and_searchable(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            generated_dir = temp_path / "generated_videos"
            generated_dir.mkdir()
            library_file = temp_path / "video_library.json"
            filename = "notespark_test-video.mp4"
            (generated_dir / filename).write_bytes(b"test video")

            with (
                patch.object(video_library, "GENERATED_VIDEO_DIR", generated_dir),
                patch.object(video_library, "LIBRARY_FILE", library_file),
            ):
                video_library.save_library(video_library.import_predefined_videos())
                video = {
                    "filename": filename,
                    "video_url": f"/videos/{filename}",
                    "duration_seconds": 30,
                    "scene_count": 3,
                }
                concept = {
                    "title": "Fourier Series in Signal Analysis",
                    "explanation": "Represent periodic signals as sums of sinusoidal components.",
                }
                entry = video_library.register_generated_video(
                    video, concept, concept["title"]
                )
                duplicate = video_library.register_generated_video(
                    video, concept, concept["title"]
                )

                self.assertEqual(entry, duplicate)
                self.assertEqual(
                    sum(
                        item["source"] == "generated"
                        for item in video_library.load_library()
                    ),
                    1,
                )

                matches = search_videos(
                    "Fourier Series in Signal Analysis",
                    top_k=1,
                    min_score=0.1,
                )
                self.assertEqual(matches[0]["id"], f"generated-{filename}")
                self.assertEqual(matches[0]["src"], f"/videos/{filename}")

    def test_generated_video_records_its_owner(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            generated_dir = temp_path / "generated_videos"
            generated_dir.mkdir()
            filename = "notespark_owned-video.mp4"
            (generated_dir / filename).write_bytes(b"test video")

            with (
                patch.object(video_library, "GENERATED_VIDEO_DIR", generated_dir),
                patch.object(video_library, "LIBRARY_FILE", temp_path / "library.json"),
            ):
                entry = video_library.register_generated_video(
                    {
                        "filename": filename,
                        "video_url": f"/videos/{filename}",
                    },
                    {"title": "Private lesson"},
                    "Private lesson",
                    owner_uid="user-123",
                )

            self.assertEqual(entry["owner_uid"], "user-123")

    def test_predefined_video_gets_a_backend_library_url(self):
        video = {
            "src": "videos/circuit_theory/circuit-theory-1.mp4",
        }
        self.assertEqual(
            video_library.get_public_video_url(video),
            "/library-videos/circuit_theory/circuit-theory-1.mp4",
        )

    def test_video_url_with_spaces_is_encoded_for_browser_playback(self):
        video = {
            "src": "videos/circuit_theory/Basic Laws, Topology, KCL.mp4",
        }
        self.assertEqual(
            video_library.get_public_video_url(video),
            "/library-videos/circuit_theory/Basic%20Laws%2C%20Topology%2C%20KCL.mp4",
        )

    def test_predefined_video_uses_private_r2_object_path_when_configured(self):
        with (
            patch.object(video_library, "r2_enabled", return_value=True),
            patch.object(
                video_library,
                "r2_bucket_name",
                return_value="notespark-media",
            ),
        ):
            self.assertEqual(
                video_library.get_public_video_url({
                    "src": "videos/circuit_theory/lesson.mp4",
                }),
                "r2://notespark-media/library-videos/videos/circuit_theory/lesson.mp4",
            )

    def test_cloud_generated_video_is_uploaded_and_cataloged_for_its_owner(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            generated_dir = Path(temp_dir)
            filename = "notespark_cloud-video.mp4"
            (generated_dir / filename).write_bytes(b"test video")
            with (
                patch.object(video_library, "GENERATED_VIDEO_DIR", generated_dir),
                patch.object(video_library, "catalog_enabled", return_value=True),
                patch.object(video_library, "r2_enabled", return_value=True),
                patch.object(video_library, "find_video", return_value=None),
                patch.object(
                    video_library,
                    "upload_media_file",
                    return_value=(
                        "r2://notespark-media/"
                        "generated-videos/user-123/notespark_cloud-video.mp4"
                    ),
                ) as upload,
                patch.object(video_library, "save_cloud_video") as save,
            ):
                entry = video_library.register_generated_video(
                    {"filename": filename, "duration_seconds": 30},
                    {"title": "Private lesson"},
                    "Private lesson",
                    owner_uid="user-123",
                )

        self.assertEqual(entry["owner_uid"], "user-123")
        self.assertEqual(
            entry["src"],
            "r2://notespark-media/"
            "generated-videos/user-123/notespark_cloud-video.mp4",
        )
        upload.assert_called_once()
        save.assert_called_once_with(entry)

    def test_saved_browser_video_sync_adds_video_to_shared_library(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            generated_dir = temp_path / "generated_videos"
            generated_dir.mkdir()
            library_file = temp_path / "video_library.json"
            filename = "notespark_existing.mp4"
            (generated_dir / filename).write_bytes(b"test video")

            with (
                patch.object(video_library, "GENERATED_VIDEO_DIR", generated_dir),
                patch.object(video_library, "LIBRARY_FILE", library_file),
            ):
                entry = video_library.register_saved_generated_video({
                    "id": f"generated-{filename}",
                    "title": "Saved Fourier Analysis",
                    "src": f"http://127.0.0.1:8000/videos/{filename}",
                    "duration": 30,
                    "sceneCount": 2,
                    "desc": "Fourier series analysis of periodic signals.",
                })

                self.assertEqual(entry["source"], "generated")
                self.assertEqual(video_library.load_library()[-1], entry)

    def test_saved_video_sync_rejects_non_backend_urls(self):
        with self.assertRaises(ValueError):
            video_library.register_saved_generated_video({
                "id": "generated-evil.mp4",
                "title": "Invalid video",
                "src": "https://example.com/evil.mp4",
            })

    def test_removing_generated_video_keeps_mp4_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            generated_dir = temp_path / "generated_videos"
            generated_dir.mkdir()
            library_file = temp_path / "video_library.json"
            filename = "notespark_keep-file.mp4"
            video_path = generated_dir / filename
            video_path.write_bytes(b"test video")

            with (
                patch.object(video_library, "GENERATED_VIDEO_DIR", generated_dir),
                patch.object(video_library, "LIBRARY_FILE", library_file),
            ):
                video_library.save_library([{
                    "id": f"generated-{filename}",
                    "title": "Keep the video file",
                    "src": f"/videos/{filename}",
                    "source": "generated",
                }])

                self.assertTrue(
                    video_library.remove_generated_video(f"generated-{filename}")
                )
                self.assertEqual(video_library.load_library(), [])
                self.assertTrue(video_path.is_file())

    def test_removing_predefined_video_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            library_file = Path(temp_dir) / "video_library.json"
            predefined = {
                "id": "circuit-theory-1",
                "title": "Predefined lesson",
                "source": "predefined",
            }

            with patch.object(video_library, "LIBRARY_FILE", library_file):
                video_library.save_library([predefined])

                self.assertFalse(
                    video_library.remove_generated_video("circuit-theory-1")
                )
                self.assertEqual(video_library.load_library(), [predefined])

    def test_signed_playback_rejects_another_users_generated_video(self):
        video = {
            "id": "generated-private.mp4",
            "source": "generated",
            "owner_uid": "owner-1",
            "src": "r2://notespark-bucket/generated-videos/owner-1/private.mp4",
        }
        with (
            patch.object(video_library, "catalog_enabled", return_value=True),
            patch.object(video_library, "r2_enabled", return_value=True),
            patch.object(
                video_library,
                "r2_bucket_name",
                return_value="notespark-bucket",
            ),
            patch.object(
                video_library,
                "storage_signed_url",
                return_value="https://signed.example/video",
            ) as signed_url,
        ):
            self.assertIsNone(video_library.get_signed_video_url(video, "owner-2"))
            signed_url.assert_not_called()
            self.assertEqual(
                video_library.get_signed_video_url(video, "owner-1"),
                "https://signed.example/video",
            )
            signed_url.assert_called_once_with("generated-videos/owner-1/private.mp4")


if __name__ == "__main__":
    unittest.main()
