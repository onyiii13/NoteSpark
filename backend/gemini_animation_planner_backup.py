from animation_cache import load_cached_plan, save_cached_plan
import json
import os
import re

from dotenv import load_dotenv
from google import genai
from pydantic import ValidationError

from engineering_plan_schema import EngineeringAnimationPlan

import time
import random
load_dotenv()

from google.genai import types

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(
        timeout=60000,
        retry_options=types.HttpRetryOptions(
            attempts=1
        )
    )
)


def extract_json(text):
    """
    Extract a JSON object from Gemini's response.
    """

    text = text.strip()

    # Remove optional Markdown code fences
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    return json.loads(text)


def create_gemini_animation_plan(concept):
    """
    Convert an extracted engineering concept into
    a validated NoteSpark animation plan.
    """

    if not isinstance(concept, dict):
        raise ValueError("Concept must be a dictionary.")

    required_fields = ["concept_id", "title", "explanation"]

    for field in required_fields:
        if not concept.get(field):
            raise ValueError(f"Missing concept field: {field}")

    prompt = f"""
You are the engineering animation planner for NoteSpark.

NoteSpark teaches three engineering subjects:
1. Circuit Theory
2. Digital Electronics
3. Control Theory

Your task is to convert an extracted engineering concept
into a structured animation plan.

CONCEPT:
{json.dumps(concept, indent=2)}

AVAILABLE ANIMATION TEMPLATES:

1. function_graph

Parameters:
- function_type: exponential_rise, exponential_decay, step, sine
- amplitude: positive number
- time_constant: positive number or null
- frequency_hz: positive number or null
- x_label: string
- y_label: string

Use for mathematical relationships that genuinely match
one of these four functions.

2. logic_gates

Parameters:
- gate_type: AND, OR, NOT, NAND, NOR, XOR, XNOR
- input_values: list containing binary inputs

Use for explaining individual digital logic gates.

NOT requires one input.
All other supported gates require two inputs.

3. block_diagram

Parameters:
- blocks: list of 1 to 5 short labels
- connections: list of [source_index, target_index]

Use for straightforward signal-flow diagrams.

The current renderer supports simple forward connections.
Do not represent a closed-loop feedback system using
this template because feedback routing is not implemented.

4. general_explainer

Parameters:
- title: short concept title
- explanation: concise educational explanation
- key_points: list of up to four important points

Use when none of the specialized templates can accurately
represent the concept.

The explanation and key points must be based on the
engineering concept provided.

Prefer a specialized engineering animation when appropriate,
but do not force an unsuitable visualization.
IMPORTANT RULES:

- Select a template based on engineering meaning,
  not keyword matching.
- Do not invent technical facts.
- Do not invent component values and present them
  as values from the uploaded document.
- If numerical values are missing but a graph is useful,
  you may use clearly identified illustrative values.
- Mention illustrative values in the narration.
- Do not force a concept into an unsuitable template.
- Keep narration educational, clear, and concise.
- The narration must agree with the selected parameters.
- Return exactly one JSON object.
- Do not include Markdown or explanations outside JSON.

REQUIRED JSON STRUCTURE:

{{
  "concept_id": "original concept ID",
  "subject": "circuit_theory | digital_electronics | control_theory",
  "title": "concept title",
  "template": "selected template",
  "parameters": {{}},
  "narration": "spoken explanation"
}}
"""

   
    max_attempts = 4
    for attempt in range(1):
        try:
            print("Starting Gemini animation planning...", flush=True)
            response = client.interactions.create(
                model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
                input=prompt,
            )
            print("Gemini returned a response.", flush=True)
            break

        except Exception as error:
            error_text = str(error).lower()

            # Retry only temporary service/rate-limit errors.
            retryable = (
                "503" in error_text
                or "429" in error_text
                or "service_unavailable" in error_text
            )

            if not retryable or attempt == max_attempts - 1:
                raise

            delay = min(2 ** attempt, 8) + random.uniform(0, 0.5)

            print(
                f"Gemini temporarily unavailable. "
                f"Retrying in {delay:.1f} seconds..."
            )

            time.sleep(delay)


    response_text = response.output_text

    if not response_text:
        raise ValueError("Gemini returned an empty animation plan.")
    try:
        raw_plan = extract_json(response_text)

        # Keep the ID tied to the original concept.
        raw_plan["concept_id"] = concept["concept_id"]

        validated_plan = EngineeringAnimationPlan.model_validate(
            raw_plan
        )

        return validated_plan.model_dump()

    except (json.JSONDecodeError, ValidationError) as error:
        raise ValueError(
            f"Gemini returned an invalid animation plan: {error}"
        ) from error
