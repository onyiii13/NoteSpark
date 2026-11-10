import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import main
import video_library


class GeneratedVideoRouteTests(unittest.TestCase):
    def test_catalog_lists_generated_videos_and_delete_keeps_the_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            generated_dir = temp_path / "generated_videos"
            generated_dir.mkdir()
            library_file = temp_path / "video_library.json"
            filename = "notespark_route-test.mp4"
            video_path = generated_dir / filename
            video_path.write_bytes(b"test video")

            generated = {
                "id": f"generated-{filename}",
                "title": "Generated lesson",
                "course": "generated",
                "src": f"/videos/{filename}",
                "description": "A test lesson.",
                "duration_seconds": 18,
                "source": "generated",
            }
            predefined = {
                "id": "circuit-theory-1",
                "title": "Predefined lesson",
                "src": "videos/circuit_theory/circuit-theory-1.mp4",
                "source": "predefined",
            }

            with (
                patch.object(video_library, "GENERATED_VIDEO_DIR", generated_dir),
                patch.object(video_library, "LIBRARY_FILE", library_file),
            ):
                video_library.save_library([generated, predefined])
                with TestClient(main.app) as client:
                    response = client.get("/generated-videos")
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.json()["videos"], [{
                        "id": generated["id"],
                        "title": generated["title"],
                        "course": "generated",
                        "src": f"http://testserver/videos/{filename}",
                        "desc": generated["description"],
                        "duration": 18,
                        "icon": "play_circle",
                        "art": 0,
                    }])

                    deleted = client.delete(f"/generated-videos/{generated['id']}")
                    self.assertEqual(deleted.status_code, 200)
                    self.assertTrue(video_path.is_file())
                    self.assertEqual(client.get("/generated-videos").json()["videos"], [])

                    protected = client.delete("/generated-videos/circuit-theory-1")
                    self.assertEqual(protected.status_code, 404)

    def test_remote_origin_cannot_delete_generated_videos(self):
        with TestClient(main.app) as client:
            response = client.delete(
                "/generated-videos/generated-example.mp4",
                headers={"Origin": "https://example.com"},
            )
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
