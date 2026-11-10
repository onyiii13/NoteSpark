# tts.py
import base64, os, requests
KEY, VOICE = os.environ["ELEVEN_KEY"], os.environ["ELEVEN_VOICE_ID"]

def tts(text, out_path):
    r = requests.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}/with-timestamps",
        headers={"xi-api-key": KEY},
        json={"text": text, "model_id": "eleven_flash_v2_5"}, timeout=60)
    r.raise_for_status(); d = r.json()
    open(out_path, "wb").write(base64.b64decode(d["audio_base64"]))
    return words_from(d["alignment"])

def words_from(al):
    words, cur, start, prev_end = [], "", 0.0, 0.0
    for c, a, b in zip(al["characters"], al["character_start_times_seconds"],
                       al["character_end_times_seconds"]):
        if c.isspace():
            if cur: words.append({"w": cur, "start": start, "end": prev_end}); cur = ""
        else:
            if not cur: start = a
            cur += c
        prev_end = b
    if cur: words.append({"w": cur, "start": start, "end": prev_end})
    return words

def cue(words, anchor):               # seconds when the anchor word is spoken
    a = anchor.lower().strip(".,;:")
    return next((w["start"] for w in words if w["w"].lower().strip(".,;:") == a), 0.0)