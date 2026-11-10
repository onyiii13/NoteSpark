
import hashlib
import json
from pathlib import Path

CACHE_DIR = Path(__file__).resolve().parent / "animation_plan_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)


def get_cache_path(concept, model_name):
    # Include the model and concept content in the cache key.
    # Changes to either will produce a different cache entry.
    payload = {
        "model": model_name,
        "concept": concept,
    }

    serialized = json.dumps(
        payload,
        sort_keys=True,
        ensure_ascii=False,
        default=str
    )

    cache_key = hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()

    return CACHE_DIR / f"{cache_key}.json"


def load_cached_plan(concept, model_name):
    path = get_cache_path(concept, model_name)

    if not path.exists():
        return None

    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except (OSError, json.JSONDecodeError):
        return None


def save_cached_plan(concept, model_name, plan):
    path = get_cache_path(concept, model_name)

    temporary_path = path.with_suffix(".tmp")

    with temporary_path.open("w", encoding="utf-8") as file:
        json.dump(
            plan,
            file,
            indent=2,
            ensure_ascii=False
        )

    temporary_path.replace(path)
