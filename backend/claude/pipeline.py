# pipeline.py (core)
import json, math, time, subprocess, uuid
from backend.claude.script_gen import write_script
from backend.claude.tts import tts, cue
FPS = 30

def generate(concept, base_url="http://localhost:8000/media"):
    job = uuid.uuid4().hex[:8]; t = {}; t0 = time.time()
    script = write_script(concept);                      t["haiku"] = time.time()-t0
    scenes = []
    for s in script.scenes:
        mp3 = f"media/{job}_{s.id}.mp3"
        words = tts(s.narration, mp3)
        dur = words[-1]["end"] + 0.5
        scenes.append({**s.model_dump(), "audio": f"{base_url}/{job}_{s.id}.mp3",
                       "frames": math.ceil(dur*FPS),
                       "cues": [cue(words, i.anchor) for i in s.items]})
    t["tts"] = time.time()-t0-t["haiku"]
    json.dump({"title": script.title, "scenes": scenes}, open(f"media/{job}.json","w"))
    subprocess.run(["node","remotion/render.mjs",f"media/{job}.json",f"media/{job}.mp4"], check=True)
    t["total"] = time.time()-t0
    return f"media/{job}.mp4", t          # log t for your Chapter 4 timing table