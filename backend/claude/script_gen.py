# script_gen.py
import json, anthropic
from typing import Literal
from pydantic import BaseModel, Field

class Item(BaseModel):
    text: str
    anchor: str                       # a word from this scene's narration
class Scene(BaseModel):
    id: int
    visual: Literal["title","bullets","logic_gate","truth_table","waveform","equation"]
    title: str
    narration: str                    # 1-3 short sentences
    items: list[Item] = []
    gate: str | None = None           # e.g. "XOR" for logic_gate scenes
class Script(BaseModel):
    title: str
    scenes: list[Scene] = Field(min_length=2, max_length=8)

SYSTEM = """You write short narrated explainers for Electronic and Computer Engineering students.
Return ONLY valid JSON matching this schema: {title, scenes:[{id, visual, title, narration, items:[{text, anchor}], gate}]}.
Use only these visuals: title, bullets, logic_gate, truth_table, waveform, equation.
Rules: one idea per scene; narration max 2 sentences; item text max 4 words;
each anchor must be an exact word from that scene's narration; never invent facts not in the source."""

client = anthropic.Anthropic()        # reads ANTHROPIC_API_KEY

def write_script(concept: dict) -> Script:
    for attempt in range(2):
        r = client.messages.create(
            model="claude-haiku-5-5", max_tokens=4000, system=SYSTEM,
            messages=[{"role":"user","content":json.dumps(concept)}])
        text = "".join(b.text for b in r.content if b.type == "text").strip()
        text = text.removeprefix("```json").removesuffix("```").strip()
        try:
            return Script.model_validate_json(text)
        except Exception:
            continue
    raise RuntimeError("Haiku returned invalid JSON twice")