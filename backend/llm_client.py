import hashlib
import json
import os
import re
import time
from pathlib import Path
from urllib import request, error
from dotenv import load_dotenv

BASE = Path(__file__).resolve().parent
load_dotenv(BASE / '.env')
CACHE = BASE / 'llm_cache'
CACHE.mkdir(exist_ok=True)


def parse_json(text):
    if not text:
        raise ValueError('Empty model response')
    text = re.sub(r'^```(?:json)?\s*', '', text.strip())
    text = re.sub(r'\s*```$', '', text)
    return json.loads(text)


def gemini(prompt):
    from google import genai
    from google.genai import types
    key = os.getenv('GEMINI_API_KEY')
    if not key:
        raise RuntimeError('Gemini key not configured')
    client = genai.Client(api_key=key, http_options=types.HttpOptions(
        timeout=90000, retry_options=types.HttpRetryOptions(attempts=3)))
    response = client.interactions.create(
        model=os.getenv('GEMINI_MODEL') or 'gemini-3.8-flash', input=prompt)
    return parse_json(response.output_text)


def groq(prompt):
    key = os.getenv('GROQ_API_KEY')
    if not key:
        raise RuntimeError('Groq key not configured')
    body = json.dumps({
        'model': os.getenv('GROQ_MODEL') or 'openai/gpt-oss-120b',
        'messages': [
            {'role': 'system', 'content': 'Return only a valid JSON object.'},
            {'role': 'user', 'content': prompt}],
        'temperature': 0,
        'response_format': {'type': 'json_object'}
    }).encode('utf-8')
    req = request.Request('https://api.groq.com/openai/v1/chat/completions',
        data=body, method='POST', headers={
            'Authorization': f'Bearer {key}',
            'Content-Type': 'application/json'})
    retryable_statuses = {408, 409, 429, 500, 502, 503, 504}
    for attempt in range(3):
        try:
            with request.urlopen(req, timeout=60) as response:
                result = json.load(response)
            break
        except error.HTTPError as exc:
            detail = exc.read(400).decode('utf-8', errors='replace')
            if exc.code not in retryable_statuses or attempt == 2:
                raise RuntimeError(f'Groq HTTP {exc.code}: {detail}') from exc
            time.sleep(2 ** attempt)
        except (TimeoutError, error.URLError) as exc:
            if attempt == 2:
                raise RuntimeError('Groq request timed out or could not connect after 3 attempts.') from exc
            time.sleep(2 ** attempt)
    return parse_json(result['choices'][0]['message']['content'])


def claude(prompt):
    key = os.getenv("ANTHROPIC_API_KEY")

    if not key:
        raise RuntimeError("Anthropic API key not configured")

    model = os.getenv("CLAUDE_MODEL")

    if not model:
        raise RuntimeError(
            "Set CLAUDE_MODEL in .env to the model ID "
            "used by your working animation planner."
        )

    body = json.dumps({
        "model": model,
        "max_tokens": 8000,
        # "temperature": 0,
        "system": (
            "You are NoteSpark's engineering concept extractor. "
            "Return only a valid JSON object. "
            "Preserve technical accuracy and source references."
        ),
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ]
    }).encode("utf-8")

    req = request.Request(
        "https://api.anthropic.com/v1/messages",
        data=body,
        method="POST",
        headers={
            "x-api-key": key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        }
    )

    try:
        with request.urlopen(req, timeout=120) as response:
            result = json.load(response)
    except error.HTTPError as exc:
        detail = exc.read(600).decode(
            "utf-8", errors="replace"
        )
        raise RuntimeError(
            f"Claude HTTP {exc.code}: {detail}"
        ) from exc

    if result.get("stop_reason") == "max_tokens":
        raise ValueError(
            "Claude response was truncated. "
            "Try a shorter document section."
        )

    text = "\n".join(
        block.get("text", "")
        for block in result.get("content", [])
        if block.get("type") == "text"
    )

    return parse_json(text)


def call_llm_json(
    task,
    prompt,
    payload,
    fallback_fn,
    validate_fn
):
    providers = [
        ("Claude", claude),
        ("Groq", groq),
        ("Gemini", gemini),
    ]

    # Include prompt and provider configuration in the
    # cache key so old Gemini results aren't reused
    # when testing a new extraction prompt.
    cache_data = {
        "task": task,
        "prompt": prompt,
        "payload": payload,
        "providers": [
            {
                "name": name,
                "model": {
                    "Claude": os.getenv("CLAUDE_MODEL"),
                    "Groq": os.getenv("GROQ_MODEL"),
                    "Gemini": os.getenv("GEMINI_MODEL"),
                }.get(name)
            }
            for name, _ in providers
        ],
        "cache_version": 2
    }

    key_data = json.dumps(
        cache_data,
        sort_keys=True,
        ensure_ascii=False,
        default=str
    )

    cache_path = CACHE / (
        hashlib.sha256(key_data.encode()).hexdigest()
        + ".json"
    )

    if cache_path.exists():
        try:
            result = validate_fn(
                json.loads(
                    cache_path.read_text(encoding="utf-8")
                )
            )
            print(f"[{task}] cached AI result", flush=True)
            return result

        except Exception as exc:
            print(
                f"[{task}] invalid cache: {exc}",
                flush=True
            )

    for name, provider in providers:
        try:
            print(f"[{task}] trying {name}", flush=True)

            result = validate_fn(provider(prompt))

            cache_path.write_text(
                json.dumps(
                    result,
                    indent=2,
                    ensure_ascii=False
                ),
                encoding="utf-8"
            )

            print(
                f"[{task}] {name} succeeded",
                flush=True
            )

            return result

        except Exception as exc:
            print(
                f"[{task}] {name} failed: {exc}",
                flush=True
            )

    print(
        f"[{task}] using rule-based fallback",
        flush=True
    )

    return validate_fn(fallback_fn(payload))

