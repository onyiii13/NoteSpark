
import json
import os
import re
import threading
import uuid
from pathlib import Path
from urllib.parse import quote, urlsplit

from cloud_services import (
    CloudConfigurationError,
    catalog_enabled,
    delete_cloud_video,
    delete_storage_object,
    get_cloud_video,
    load_cloud_catalog,
    r2_bucket_name,
    r2_enabled,
    save_cloud_video,
    storage_signed_url,
    storage_object_exists,
    upload_media_file,
)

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
            "thumbnail": video.get("thumbnail", ""),
            "duration_seconds": video.get("duration", 0),
            "icon": video.get("icon", "play_circle"),
            "art": video.get("art", 0),
            "lesson": video.get("lesson", ""),
            "keywords": video.get("keywords", []),
            "concepts": video.get("concepts", []),
            "source": "predefined"
        })

    return library


def load_library():
    if catalog_enabled():
        return load_cloud_catalog()

    if not LIBRARY_FILE.exists():
        return import_predefined_videos()

    with LIBRARY_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_library(videos):
    if catalog_enabled():
        for video in videos:
            if not isinstance(video, dict):
                raise ValueError("Every library video must be an object.")
            save_cloud_video(video)
        return

    temporary_file = LIBRARY_FILE.with_name(
        f".{LIBRARY_FILE.name}.{uuid.uuid4().hex}.tmp"
    )
    try:
        with temporary_file.open("w", encoding="utf-8") as file:
            json.dump(videos, file, indent=2, ensure_ascii=False)
        os.replace(temporary_file, LIBRARY_FILE)
    finally:
        temporary_file.unlink(missing_ok=True)


def find_video(video_id):
    if catalog_enabled():
        return get_cloud_video(video_id)
    return next(
        (video for video in load_library() if video.get("id") == video_id),
        None,
    )


def register_generated_video(video, concept, scene_title, owner_uid=None):
    """Persist a rendered video and searchable concept metadata in the library."""
    if not isinstance(video, dict) or not isinstance(concept, dict):
        raise ValueError("Generated video and concept must be objects.")
    if catalog_enabled() != r2_enabled():
        raise CloudConfigurationError(
            "Configure both Supabase and Cloudflare R2 for cloud video hosting."
        )

    filename = video.get("filename")
    if (
        not isinstance(filename, str)
        or Path(filename).name != filename
        or Path(filename).suffix.lower() != ".mp4"
    ):
        raise ValueError("Generated video file is missing or invalid.")

    title = str(scene_title or concept.get("title") or filename).strip()
    concept_title = str(concept.get("title") or title).strip()
    explanation = str(concept.get("explanation") or "").strip()
    video_id = f"generated-{filename}"

    with _LIBRARY_LOCK:
        existing = find_video(video_id)
        if existing:
            if existing.get("owner_uid") != owner_uid:
                raise ValueError("This generated video belongs to another user.")
            return existing

        if r2_enabled():
            if not isinstance(owner_uid, str) or not owner_uid:
                raise ValueError("A signed-in user is required for cloud video storage.")
            object_name = f"generated-videos/{owner_uid}/{filename}"
            video_path = GENERATED_VIDEO_DIR / filename
            source_url = upload_media_file(video_path, object_name)
            source = source_url
            storage_path = object_name
        else:
            video_path = GENERATED_VIDEO_DIR / filename
            if not video_path.is_file():
                raise ValueError("Generated video file is missing or invalid.")
            source = f"/videos/{filename}"
            storage_path = None

    entry = {
        "id": video_id,
        "title": title,
        "course": "generated",
        "src": source,
        "description": explanation,
        "keywords": [concept_title],
        "concepts": [concept_title],
        "duration_seconds": video.get("duration_seconds", 0),
        "scene_count": video.get("scene_count", 0),
        "source": "generated",
    }
    if storage_path:
        entry["storage_path"] = storage_path
    if owner_uid:
        entry["owner_uid"] = owner_uid

    with _LIBRARY_LOCK:
        existing = find_video(entry["id"])
        if existing:
            if existing.get("owner_uid") != owner_uid:
                raise ValueError("This generated video belongs to another user.")
            return existing
        if catalog_enabled():
            save_cloud_video(entry)
        else:
            library = load_library()
            library.append(entry)
            save_library(library)
    return entry


def remove_generated_video(video_id, owner_uid=None):
    """Remove a generated video from the catalog and its owned cloud object."""
    if not isinstance(video_id, str) or not video_id.startswith("generated-"):
        return False

    with _LIBRARY_LOCK:
        if catalog_enabled():
            video = find_video(video_id)
            if (
                not video
                or video.get("source") != "generated"
                or video.get("owner_uid") != owner_uid
            ):
                return False
            storage_path = video.get("storage_path")
            if isinstance(storage_path, str) and storage_path:
                delete_storage_object(storage_path)
            delete_cloud_video(video_id)
            return True

        library = load_library()
        remaining = [
            item for item in library
            if not (
                item.get("id") == video_id
                and item.get("source") == "generated"
                and (
                    owner_uid is None
                    or item.get("owner_uid") == owner_uid
                )
            )
        ]
        if len(remaining) == len(library):
            return False
        save_library(remaining)
    return True


def register_saved_generated_video(item, owner_uid=None):
    """Validate a browser-saved generated video and add it to the shared library."""
    if not isinstance(item, dict):
        raise ValueError("Invalid generated video entry.")
    if catalog_enabled() != r2_enabled():
        raise CloudConfigurationError(
            "Configure both Supabase and Cloudflare R2 for cloud video hosting."
        )

    title = item.get("title")
    source = item.get("src")
    filename = Path(urlsplit(source).path).name if isinstance(source, str) else ""
    if not isinstance(title, str) or not title.strip():
        raise ValueError("Generated video title is required.")
    if not filename.endswith(".mp4") or item.get("id") != f"generated-{filename}":
        raise ValueError("Generated video URL or ID is invalid.")

    if r2_enabled():
        video_id = f"generated-{filename}"
        existing = find_video(video_id)
        if existing:
            if existing.get("owner_uid") != owner_uid:
                raise ValueError("This generated video belongs to another user.")
            return existing

        if not isinstance(owner_uid, str) or not owner_uid:
            raise ValueError("A Firebase user is required for cloud video storage.")
        object_name = f"generated-videos/{owner_uid}/{filename}"
        if not storage_object_exists(object_name):
            raise ValueError("Generated video is not present in R2.")
        entry = {
            "id": video_id,
            "title": title.strip(),
            "course": "generated",
            "src": f"r2://{r2_bucket_name()}/{object_name}",
            "storage_path": object_name,
            "owner_uid": owner_uid,
            "description": item.get("desc", ""),
            "keywords": [title.strip()],
            "concepts": [title.strip()],
            "duration_seconds": item.get("duration", 0),
            "scene_count": item.get("sceneCount", 0),
            "source": "generated",
        }
        with _LIBRARY_LOCK:
            existing = find_video(video_id)
            if existing:
                if existing.get("owner_uid") != owner_uid:
                    raise ValueError("This generated video belongs to another user.")
                return existing
            save_cloud_video(entry)
        return entry

    if urlsplit(source).path != f"/videos/{filename}":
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
        owner_uid=owner_uid,
    )


def get_public_video_url(video):
    """Return a backend-served URL for a valid library asset."""
    source = video.get("src") if isinstance(video, dict) else None
    if not isinstance(source, str):
        return None

    if source.startswith(("https://", "http://")):
        return source
    if source.startswith("r2://"):
        return source

    if r2_enabled():
        if source.startswith("/videos/"):
            owner_uid = video.get("owner_uid")
            if not isinstance(owner_uid, str) or not owner_uid:
                return None
            object_name = (
                f"generated-videos/{owner_uid}/"
                f"{source.removeprefix('/videos/')}"
            )
        elif source.startswith("videos/"):
            object_name = f"library-videos/{source}"
        else:
            return None
        return f"r2://{r2_bucket_name()}/{object_name}"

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


def get_signed_video_url(video, owner_uid=None):
    """Return a short-lived URL after enforcing private-video ownership."""
    if not isinstance(video, dict):
        return None
    if catalog_enabled() != r2_enabled():
        return None

    if video.get("source") == "generated" and catalog_enabled():
        if not owner_uid or video.get("owner_uid") != owner_uid:
            return None

    source = get_public_video_url(video)
    if not isinstance(source, str):
        return None

    if source.startswith("r2://"):
        bucket_and_object = source[5:].split("/", 1)
        if (
            len(bucket_and_object) != 2
            or bucket_and_object[0] != r2_bucket_name()
        ):
            return None
        object_name = bucket_and_object[1]
    elif r2_enabled():
        object_name = video.get("storage_path")
        if not isinstance(object_name, str) or not object_name:
            return None
    else:
        return get_public_video_url(video)

    return storage_signed_url(object_name)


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
