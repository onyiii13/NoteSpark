"""Cloudflare R2, Supabase, and Firebase Authentication adapters."""

from __future__ import annotations

import mimetypes
import os
from functools import lru_cache
from pathlib import Path


class CloudConfigurationError(RuntimeError):
    """Raised when a requested cloud service is not configured."""


def firebase_project_id() -> str | None:
    return os.getenv("FIREBASE_PROJECT_ID") or os.getenv("GOOGLE_CLOUD_PROJECT")


def r2_bucket_name() -> str | None:
    return os.getenv("R2_BUCKET")


def r2_endpoint_url() -> str | None:
    endpoint = os.getenv("R2_ENDPOINT_URL")
    if endpoint:
        return endpoint.rstrip("/")
    account_id = os.getenv("R2_ACCOUNT_ID")
    return (
        f"https://{account_id}.r2.cloudflarestorage.com"
        if account_id
        else None
    )


def r2_enabled() -> bool:
    return bool(
        r2_bucket_name()
        and r2_endpoint_url()
        and os.getenv("R2_ACCESS_KEY_ID")
        and os.getenv("R2_SECRET_ACCESS_KEY")
    )


def r2_configured() -> bool:
    return any(
        os.getenv(name)
        for name in (
            "R2_BUCKET",
            "R2_ACCOUNT_ID",
            "R2_ENDPOINT_URL",
            "R2_ACCESS_KEY_ID",
            "R2_SECRET_ACCESS_KEY",
        )
    )


def catalog_enabled() -> bool:
    return bool(
        os.getenv("SUPABASE_URL")
        and os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    )


def catalog_configured() -> bool:
    return bool(
        os.getenv("SUPABASE_URL")
        or os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    )


def cloud_media_enabled() -> bool:
    return r2_enabled() and catalog_enabled()


def _validate_object_name(object_name: str) -> None:
    if (
        not isinstance(object_name, str)
        or not object_name
        or object_name.startswith("/")
        or "\\" in object_name
        or ".." in object_name.split("/")
    ):
        raise ValueError("Invalid cloud storage object name.")


def _require_r2_config() -> tuple[str, str]:
    bucket_name = r2_bucket_name()
    endpoint_url = r2_endpoint_url()
    if not bucket_name or not endpoint_url:
        raise CloudConfigurationError(
            "Set R2_BUCKET and R2_ACCOUNT_ID (or R2_ENDPOINT_URL) to use R2."
        )
    if not os.getenv("R2_ACCESS_KEY_ID") or not os.getenv("R2_SECRET_ACCESS_KEY"):
        raise CloudConfigurationError(
            "Set R2_ACCESS_KEY_ID and R2_SECRET_ACCESS_KEY to use R2."
        )
    return bucket_name, endpoint_url


@lru_cache(maxsize=1)
def storage_client():
    _, endpoint_url = _require_r2_config()
    try:
        import boto3
        from botocore.config import Config
    except ImportError as exc:
        raise CloudConfigurationError(
            "Install boto3 to use Cloudflare R2."
        ) from exc

    return boto3.client(
        "s3",
        endpoint_url=endpoint_url,
        region_name="auto",
        aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],
        config=Config(signature_version="s3v4"),
    )


def _require_catalog_config() -> tuple[str, str]:
    url = os.getenv("SUPABASE_URL")
    service_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not service_key:
        raise CloudConfigurationError(
            "Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY to use the cloud catalog."
        )
    return url, service_key


@lru_cache(maxsize=1)
def catalog_client():
    url, service_key = _require_catalog_config()
    try:
        from supabase import create_client
    except ImportError as exc:
        raise CloudConfigurationError(
            "Install supabase to use the cloud catalog."
        ) from exc
    return create_client(url, service_key)


def load_cloud_catalog() -> list[dict]:
    client = catalog_client()
    videos = []
    page_size = 1000
    offset = 0

    while True:
        response = (
            client.table("video_catalog")
            .select("data")
            .order("id")
            .range(offset, offset + page_size - 1)
            .execute()
        )
        rows = response.data
        if not isinstance(rows, list):
            raise CloudConfigurationError(
                "Supabase returned an invalid video catalog response."
            )
        for row in rows:
            video = row.get("data") if isinstance(row, dict) else None
            if not isinstance(video, dict):
                raise CloudConfigurationError(
                    "The Supabase video catalog contains an invalid entry."
                )
            videos.append(video)
        if len(rows) < page_size:
            return videos
        offset += page_size


def get_cloud_video(video_id: str) -> dict | None:
    response = (
        catalog_client()
        .table("video_catalog")
        .select("data")
        .eq("id", video_id)
        .limit(1)
        .execute()
    )
    rows = response.data
    if not isinstance(rows, list):
        raise CloudConfigurationError(
            "Supabase returned an invalid video catalog response."
        )
    if not rows:
        return None
    video = rows[0].get("data")
    if not isinstance(video, dict):
        raise CloudConfigurationError(
            "The Supabase video catalog contains an invalid entry."
        )
    return video


def save_cloud_video(video: dict) -> None:
    video_id = video.get("id")
    if not isinstance(video_id, str) or not video_id:
        raise ValueError("Every library video requires a nonempty id.")
    catalog_client().table("video_catalog").upsert(
        {"id": video_id, "data": video},
        on_conflict="id",
    ).execute()


def delete_cloud_video(video_id: str) -> None:
    catalog_client().table("video_catalog").delete().eq("id", video_id).execute()


def upload_media_file(
    local_path: str | Path,
    object_name: str,
    metadata: dict[str, str] | None = None,
) -> str:
    """Upload a private R2 object and return its r2:// path."""
    path = Path(local_path)
    if not path.is_file():
        raise FileNotFoundError(f"Media file does not exist: {path}")
    _validate_object_name(object_name)
    bucket_name, _ = _require_r2_config()
    extra_args: dict[str, object] = {
        "ContentType": mimetypes.guess_type(path.name)[0]
        or "application/octet-stream"
    }
    if metadata:
        extra_args["Metadata"] = metadata
    storage_client().upload_file(
        str(path),
        bucket_name,
        object_name,
        ExtraArgs=extra_args,
    )
    return f"r2://{bucket_name}/{object_name}"


def storage_object_exists(object_name: str) -> bool:
    from botocore.exceptions import ClientError

    bucket_name, _ = _require_r2_config()
    _validate_object_name(object_name)
    try:
        storage_client().head_object(Bucket=bucket_name, Key=object_name)
    except ClientError as exc:
        error = exc.response.get("Error", {})
        status_code = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
        if status_code == 404 or error.get("Code") in {
            "404",
            "NoSuchKey",
            "NotFound",
        }:
            return False
        raise
    return True


def storage_signed_url(
    object_name: str,
    expiration_minutes: int = 60,
) -> str | None:
    """Create a short-lived URL for authorized video playback."""
    bucket_name, _ = _require_r2_config()
    _validate_object_name(object_name)
    if not storage_object_exists(object_name):
        return None
    return storage_client().generate_presigned_url(
        "get_object",
        Params={"Bucket": bucket_name, "Key": object_name},
        ExpiresIn=expiration_minutes * 60,
    )


def download_media_file(object_name: str, destination: str | Path) -> Path:
    """Download an R2 object to a local working path for video composition."""
    bucket_name, _ = _require_r2_config()
    _validate_object_name(object_name)
    destination_path = Path(destination)
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    storage_client().download_file(
        bucket_name,
        object_name,
        str(destination_path),
    )
    return destination_path


def delete_storage_object(object_name: str) -> None:
    bucket_name, _ = _require_r2_config()
    _validate_object_name(object_name)
    storage_client().delete_object(Bucket=bucket_name, Key=object_name)


def verify_firebase_id_token(token: str) -> dict:
    """Verify a Firebase Authentication ID token using the configured project."""
    project_id = firebase_project_id()
    if not project_id:
        raise CloudConfigurationError("Set FIREBASE_PROJECT_ID to verify Firebase tokens.")
    try:
        import firebase_admin
        from firebase_admin import auth
    except ImportError as exc:
        raise CloudConfigurationError(
            "Install firebase-admin to verify Firebase Authentication tokens."
        ) from exc

    try:
        app = firebase_admin.get_app()
    except ValueError:
        app = firebase_admin.initialize_app(options={"projectId": project_id})

    return auth.verify_id_token(token, app=app)
