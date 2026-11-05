
import json
import os
import re
import threading
import uuid
from pathlib import Path
from urllib.parse import quote, urlsplit

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"
FRONTEND_VIDEO_DIR = FRONTEND_DIR / "videos"
VIDEOS_JS = FRONTEND_DIR / "videos.js"

LIBRARY_FILE = BASE_DIR / "video_library.json"
GENERATED_VIDEO_DIR = BASE_DIR / "generated_videos"
_LIBRARY_LOCK = threading.RLock()


def import_predefined_videos():
    """
    Import video metadata from the existing frontend videos.js.
    Does not modify the original JavaScript file.
    """
    if not VIDEOS_JS.exists():
        raise FileNotFoundError(
            f"Could not find videos.js at {VIDEOS_JS}"
        )

    content = VIDEOS_JS.read_text(encoding="utf-8")

    match = re.search(
        r"window\.VIDEOS\s*=\s*(\[[\s\S]*?\]);",
        content
    )

    if not match:
        raise ValueError(
            "Could not locate window.VIDEOS in videos.js"
        )

    array_text = match.group(1)

    # Convert JavaScript object keys into JSON keys.
    json_text = re.sub(
        r'(?<=[{,])\s*([A-Za-z_]\w*)\s*:',
        lambda m: f' "{m.group(1)}":',
        array_text
    )

    videos = json.loads(json_text)

    library = []

    for video in videos:
        library.append({
            "id": video["id"],
            "title": video["title"],
            "course": video["course"],
            "src": video["src"],
            "description": video.get("desc", ""),
            "keywords": video.get("keywords", []),
            "concepts": video.get("concepts", []),
            "source": "predefined"
        })

    return library


def load_library():
    if not LIBRARY_FILE.exists():
        return []

    with LIBRARY_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_library(videos):
    temporary_file = LIBRARY_FILE.with_name(
        f".{LIBRARY_FILE.name}.{uuid.uuid4().hex}.tmp"
    )
    try:
        with temporary_file.open("w", encoding="utf-8") as file:
            json.dump(videos, file, indent=2, ensure_ascii=False)
        os.replace(temporary_file, LIBRARY_FILE)
    finally:
        temporary_file.unlink(missing_ok=True)


def register_generated_video(video, concept, scene_title):
    """Persist a rendered video and searchable concept metadata in the library."""
    if not isinstance(video, dict) or not isinstance(concept, dict):
        raise ValueError("Generated video and concept must be objects.")

    filename = video.get("filename")
    if (
        not isinstance(filename, str)
        or Path(filename).name != filename
        or Path(filename).suffix.lower() != ".mp4"
        or not (GENERATED_VIDEO_DIR / filename).is_file()
    ):
        raise ValueError("Generated video file is missing or invalid.")

    title = str(scene_title or concept.get("title") or filename).strip()
    concept_title = str(concept.get("title") or title).strip()
    explanation = str(concept.get("explanation") or "").strip()
    entry = {
        "id": f"generated-{filename}",
        "title": title,
        "course": "generated",
        "src": f"/videos/{filename}",
        "description": explanation,
        "keywords": [concept_title],
        "concepts": [concept_title],
        "duration_seconds": video.get("duration_seconds", 0),
        "scene_count": video.get("scene_count", 0),
        "source": "generated",
    }

    with _LIBRARY_LOCK:
        library = load_library()
        existing = next(
            (item for item in library if item.get("id") == entry["id"]),
            None,
        )
        if existing:
            return existing
        library.append(entry)
        save_library(library)
    return entry


def remove_generated_video(video_id):
    """Remove generated-video metadata without deleting the MP4 file."""
    if not isinstance(video_id, str) or not video_id.startswith("generated-"):
        return False

    with _LIBRARY_LOCK:
        library = load_library()
        remaining = [
            item for item in library
            if not (
                item.get("id") == video_id
                and item.get("source") == "generated"
            )
        ]
        if len(remaining) == len(library):
            return False
        save_library(remaining)
    return True


def register_saved_generated_video(item):
    """Validate a browser-saved generated video and add it to the shared library."""
    if not isinstance(item, dict):
        raise ValueError("Invalid generated video entry.")

    title = item.get("title")
    source = item.get("src")
    filename = Path(urlsplit(source).path).name if isinstance(source, str) else ""
    if not isinstance(title, str) or not title.strip():
        raise ValueError("Generated video title is required.")
    if (
        not filename.endswith(".mp4")
        or urlsplit(source).path != f"/videos/{filename}"
        or item.get("id") != f"generated-{filename}"
    ):
        raise ValueError("Generated video URL or ID is invalid.")

    return register_generated_video(
        {
            "filename": filename,
            "duration_seconds": item.get("duration", 0),
            "scene_count": item.get("sceneCount", 0),
        },
        {
            "title": title,
            "explanation": item.get("desc", ""),
        },
        title,
    )


def get_public_video_url(video):
    """Return a backend-served URL for a valid library asset."""
    source = video.get("src") if isinstance(video, dict) else None
    if not isinstance(source, str):
        return None

    if source.startswith("/videos/"):
        root = GENERATED_VIDEO_DIR.resolve()
        asset_path = (root / source.removeprefix("/videos/")).resolve()
        public_prefix = "/videos"
    else:
        root = FRONTEND_VIDEO_DIR.resolve()
        asset_path = (FRONTEND_DIR / source).resolve()
        public_prefix = "/library-videos"

    try:
        relative_path = asset_path.relative_to(root)
    except ValueError:
        return None
    if not asset_path.is_file():
        return None

    return f"{public_prefix}/{quote(relative_path.as_posix(), safe='/')}"


def initialize_library():
    predefined = import_predefined_videos()
    existing = load_library()

    # Preserve previously registered generated videos.
    generated = [
        video for video in existing
        if video.get("source") == "generated"
    ]

    combined = predefined + generated
    save_library(combined)

    return {
        "predefined": len(predefined),
        "generated": len(generated),
        "total": len(combined)
    }


if __name__ == "__main__":
    result = initialize_library()
    print("Video library initialized:", result)
