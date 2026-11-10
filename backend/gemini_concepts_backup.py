
import os
import json
import re
from pathlib import Path

from dotenv import load_dotenv
from google import genai

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def extract_concepts_with_gemini(document_data):
    document = document_data.get("document", {})
    units = document_data.get("content", {}).get("units", [])

    if not units:
        raise ValueError("No extracted document units found.")

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing.")

    # Build document text while preserving source locations.
    sections = []
    unit_lookup = {}

    for unit in units:
        text = unit.get("text", "").strip()
        number = unit.get("unit_number")

        if text and isinstance(number, int):
            sections.append(f"[UNIT {number}]\n{text}")
            unit_lookup[number] = text

    if not sections:
        raise ValueError("No usable document text found.")

    # Limit input for the initial integration test.
    document_text = "\n\n".join(sections)
    if len(document_text) > 18000:
        raise ValueError(
            "For this initial test, send a shorter document section."
        )

    prompt = """
You are the concept extraction engine of NoteSpark,
an AI-based animated engineering learning system.

Analyze the supplied learning material.

TASK:
1. Identify meaningful educational concepts.
2. Recognize concepts regardless of subject.
3. Group explanations that continue across pages.
4. Distinguish important subtopics.
5. Ignore page numbers, isolated bullets, and diagram fragments.
6. Preserve technical terminology and mathematical relationships.
7. Do not invent information absent from the material.

Return ONLY valid JSON in this exact structure:

{
  "concepts": [
    {
      "title": "Concept name",
      "explanation": "Accurate educational explanation",
      "start_unit": 1,
      "end_unit": 1,
      "visualization_hint": "graph"
    }
  ]
}

visualization_hint must be one of:
"circuit", "graph", "block_diagram", "process_flow",
"equation", "general".

Choose the visualization that best explains the concept.
Do not assume that every concept needs a circuit diagram.

Use the UNIT markers to identify source locations.

DOCUMENT:
""" + document_text

    client = genai.Client(api_key=api_key)

    response = client.interactions.create(
        model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
        input=prompt,
    )

    raw_output = response.output_text

    if not raw_output:
        raise ValueError("Gemini returned an empty response.")

    # Handle accidental Markdown code fences.
    cleaned = raw_output.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        result = json.loads(cleaned)
    except json.JSONDecodeError:
        raise ValueError("Gemini did not return valid JSON.")

    if not isinstance(result, dict):
        raise ValueError("Gemini returned an unexpected JSON structure.")

    concepts = []
    allowed_visuals = {
        "circuit", "graph", "block_diagram",
        "process_flow", "equation", "general"
    }

    for item in result.get("concepts", []):
        start = item["start_unit"]
        end = item["end_unit"]

        if (
            not isinstance(start, int)
            or not isinstance(end, int)
            or start > end
            or start not in unit_lookup
            or end not in unit_lookup
        ):
            raise ValueError("Gemini returned an invalid source location.")

        visual = item.get("visualization_hint", "general")
        if visual not in allowed_visuals:
            visual = "general"

        concepts.append({
            "concept_id": f"concept_{len(concepts) + 1:03d}",
            "title": item["title"],
            "explanation": item["explanation"],
            "visualization_hint": visual,
            "source_location": {
                "filename": document.get("filename", "unknown"),
                "start_unit": start,
                "end_unit": end,
            },
            "related_concepts": [],
        })

    return {
        "status": "success",
        "schema_version": "1.0",
        "document": document,
        "concept_count": len(concepts),
        "concepts": concepts,
    }
