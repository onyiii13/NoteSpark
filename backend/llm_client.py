import hashlib
import json
import os
import re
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
        timeout=20000, retry_options=types.HttpRetryOptions(attempts=1)))
    response = client.interactions.create(
        model=os.getenv('GEMINI_MODEL', 'gemini-3.8-flash'), input=prompt)
    return parse_json(response.output_text)


def groq(prompt):
    key = os.getenv('GROQ_API_KEY')
    if not key:
        raise RuntimeError('Groq key not configured')
    body = json.dumps({
        'model': os.getenv('GROQ_MODEL', 'llama-3.3-70b-versatile'),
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
    try:
        with request.urlopen(req, timeout=25) as response:
            result = json.load(response)
    except error.HTTPError as exc:
        detail = exc.read(400).decode('utf-8', errors='replace')
        raise RuntimeError(f'Groq HTTP {exc.code}: {detail}') from exc
    return parse_json(result['choices'][0]['message']['content'])


def call_llm_json(task, prompt, payload, fallback_fn, validate_fn):
    key_data = json.dumps([task, payload], sort_keys=True, ensure_ascii=False, default=str)
    path = CACHE / (hashlib.sha256(key_data.encode()).hexdigest() + '.json')
    if path.exists():
        try:
            result = validate_fn(json.loads(path.read_text(encoding='utf-8')))
            print(f'[{task}] cached AI result', flush=True)
            return result
        except Exception as exc:
            print(f'[{task}] invalid cache: {exc}', flush=True)
    for name, provider in [('Gemini', gemini), ('Groq', groq)]:
        try:
            print(f'[{task}] trying {name}', flush=True)
            result = validate_fn(provider(prompt))
            path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding='utf-8')
            print(f'[{task}] {name} succeeded', flush=True)
            return result
        except Exception as exc:
            print(f'[{task}] {name} failed: {exc}', flush=True)
    print(f'[{task}] using rule-based fallback', flush=True)
    return validate_fn(fallback_fn(payload))
