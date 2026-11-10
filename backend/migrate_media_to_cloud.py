"""Migrate local course and generated MP4 files to Cloudflare R2/Supabase."""

import argparse
import json
import re
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

from cloud_services import (
    catalog_enabled,
    r2_bucket_name,
    r2_enabled,
    save_cloud_video,
    storage_object_exists,
    upload_media_file,
)
from video_library import (
    FRONTEND_DIR,
    FRONTEND_VIDEO_DIR,
    GENERATED_VIDEO_DIR,
    LIBRARY_FILE,
    import_predefined_videos,
)

LEGACY_OWNER_UID = "legacy-admin"


def _read_local_library():
    if not LIBRARY_FILE.exists():
        return []
    with LIBRARY_FILE.open("r", encoding="utf-8") as file:
        videos = json.load(file)
    if not isinstance(videos, list):
        raise ValueError(f"{LIBRARY_FILE} must contain a JSON array.")
    return videos


def _safe_asset_path(root, relative_path):
    root = root.resolve()
    path = (root / relative_path).resolve()
    try:
        path.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"Media path is outside {root}: {relative_path}") from exc
    if not path.is_file():
        raise FileNotFoundError(f"Media file does not exist: {path}")
    return path


def _fallback_id(relative_path):
    slug = re.sub(r"[^a-z0-9]+", "-", relative_path.lower()).strip("-")
    return f"course-{slug}"


def build_migration_entries():
    predefined_by_source = {
        video["src"]: video for video in import_predefined_videos()
    }
    predefined_paths = sorted(FRONTEND_VIDEO_DIR.rglob("*.mp4"))
    discovered_predefined = {
        path.relative_to(FRONTEND_DIR).as_posix()
        for path in predefined_paths
    }
    missing_predefined = sorted(set(predefined_by_source) - discovered_predefined)
    if missing_predefined:
        raise FileNotFoundError(
            "Predefined videos are missing from frontend/videos: "
            + ", ".join(missing_predefined)
        )
    entries = []

    for path in predefined_paths:
        relative_path = path.relative_to(FRONTEND_DIR).as_posix()
        item = predefined_by_source.get(relative_path, {
            "id": _fallback_id(relative_path),
            "title": path.stem.replace("_", " "),
            "course": "course-library",
            "description": "",
            "thumbnail": "",
            "duration_seconds": 0,
            "keywords": [],
            "concepts": [],
            "source": "predefined",
        })
        entries.append((
            _safe_asset_path(FRONTEND_DIR, relative_path),
            f"library-videos/{relative_path}",
            {
                **item,
                "src": item["src"],
                "storage_path": f"library-videos/{relative_path}",
                "source": "predefined",
            },
        ))

    local_generated = _read_local_library()
    generated_by_filename = {}
    for item in local_generated:
        if item.get("source") != "generated":
            continue
        filename = Path(item.get("src", "")).name
        if filename:
            generated_by_filename[filename] = item

    generated_paths = {
        path.name for path in GENERATED_VIDEO_DIR.glob("*.mp4")
    }
    missing_generated = sorted(set(generated_by_filename) - generated_paths)
    if missing_generated:
        raise FileNotFoundError(
            "Generated videos are missing from backend/generated_videos: "
            + ", ".join(missing_generated)
        )

    for path in sorted(GENERATED_VIDEO_DIR.glob("*.mp4")):
        filename = path.name
        item = generated_by_filename.get(filename, {})
        object_name = f"generated-videos/{LEGACY_OWNER_UID}/{filename}"
        entry = {
            **item,
            "id": f"generated-{filename}",
            "title": item.get("title") or path.stem.replace("_", " "),
            "course": "generated",
            "src": item.get("src", ""),
            "storage_path": object_name,
            "owner_uid": LEGACY_OWNER_UID,
            "source": "generated",
        }
        entries.append((path, object_name, entry))
    return entries


def _bucket_name():
    bucket = r2_bucket_name()
    if not bucket:
        raise RuntimeError("Set R2_BUCKET before migrating media.")
    return bucket


def migrate_media(dry_run=False, limit=None):
    bucket_name = None
    if not dry_run and (not r2_enabled() or not catalog_enabled()):
        raise RuntimeError(
            "Configure Cloudflare R2 and Supabase before migrating media."
        )
    if not dry_run:
        bucket_name = _bucket_name()

    entries = build_migration_entries()
    if limit is not None:
        entries = entries[:limit]
    uploaded = 0
    skipped = 0

    for local_path, object_name, entry in entries:
        if bucket_name:
            entry["src"] = f"r2://{bucket_name}/{object_name}"
        exists = False if dry_run else storage_object_exists(object_name)
        if not exists:
            if not dry_run:
                upload_media_file(local_path, object_name)
            uploaded += 1
        else:
            skipped += 1
        if not dry_run:
            save_cloud_video(entry)
        action = "would upload" if dry_run else "uploaded" if not exists else "already present"
        print(f"{action}: {local_path.name} -> {object_name}", flush=True)

    return {
        "assets": len(entries),
        "uploaded": uploaded,
        "already_present": skipped,
        "dry_run": dry_run,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List planned file and catalog changes without contacting cloud services.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="Process only the first N assets, useful for a small test migration.",
    )
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be at least 1.")

    try:
        result = migrate_media(dry_run=args.dry_run, limit=args.limit)
    except Exception as exc:
        print(f"Media migration failed: {exc}", file=sys.stderr, flush=True)
        return 1
    print(json.dumps(result, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
