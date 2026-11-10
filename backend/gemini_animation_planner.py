import json
import re
from llm_client import call_llm_json
from engineering_plan_schema import EngineeringAnimationPlan



def _fallback(concept):
    title = concept["title"]
    explanation = concept["explanation"]
    text = (title + " " + explanation).lower()

    # Identify the subject.
    if any(word in text for word in [
        "flip-flop", "boolean", "logic gate",
        "xor", "xnor", "nand", "nor",
        "and gate", "or gate", "not gate"
    ]):
        subject = "digital_electronics"

    elif any(word in text for word in [
        "feedback", "controller",
        "transfer function", "control system"
    ]):
        subject = "control_theory"

    else:
        subject = "circuit_theory"

    # Default animation.
    template = "general_explainer"

    sentences = re.split(
        r"(?<=[.!?])\s+",
        explanation.strip()
    )

    points = [
        s.strip()[:180]
        for s in sentences if s.strip()
    ][:4]

    parameters = {
        "title": title[:120],
        "explanation": explanation.strip()[:500],
        "key_points": points
    }

    # Detect specific logic gates.
    # Check longer names first to avoid partial matches.
    gate_names = [
        "XNOR", "NAND", "NOR", "XOR",
        "AND", "NOT", "OR"
    ]

    gate_type = None

    # Prefer the concept title over the explanation.
    # Avoid matching ordinary words such as "and" or "or".
    for source in [title.lower(), explanation.lower()]:
        for gate in gate_names:
            pattern = (
                rf"\b{gate.lower()}\b"
                rf"(?:[\s-]+(?:logic[\s-]+)?gate)?\b"
            )

            if re.search(pattern, source):
                # For AND, OR, and NOT, require "gate"
                # to avoid matching everyday language.
                if gate in {"AND", "OR", "NOT"}:
                    strict_pattern = (
                        rf"\b{gate.lower()}\s+"
                        rf"(?:logic\s+)?gate\b"
                    )

                    if not re.search(strict_pattern, source):
                        continue

                gate_type = gate
                break

        if gate_type:
            break

    if gate_type:
        subject = "digital_electronics"
        template = "logic_gates"

        # The Manim scene will animate all combinations.
        # This is only the starting combination.
        initial_inputs = (
            [0] if gate_type == "NOT"
            else [0, 0]
        )

        parameters = {
            "gate_type": gate_type,
            "input_values": initial_inputs
        }

        narration = (
            f"This animation demonstrates the {gate_type} logic gate. "
            f"We will examine its input combinations and "
            f"observe the corresponding output using its truth table. "
            + explanation.strip()[:350]
        )

    else:
        narration = explanation.strip()[:650]

    return {
        "concept_id": concept["concept_id"],
        "subject": subject,
        "title": title,
        "template": template,
        "parameters": parameters,
        "narration": narration[:650]
    }


def create_gemini_animation_plan(concept):
    if not isinstance(concept, dict):
        raise ValueError('Concept must be a dictionary.')
    for field in ('concept_id', 'title', 'explanation'):
        if not isinstance(concept.get(field), str) or not concept[field].strip():
            raise ValueError(f'Missing concept field: {field}')

    prompt = f'''You are the animation planner for NoteSpark, which covers Circuit Theory,
Digital Electronics, and Control Theory. Convert this concept to ONE animation plan.

Supported templates:
1. function_graph: parameters function_type (exponential_rise, exponential_decay,
step, sine), amplitude (positive), time_constant (positive or null), frequency_hz
(positive or null), x_label, y_label. Only use if the concept genuinely matches.
2. logic_gates: gate_type AND, OR, NOT, NAND, NOR, XOR, XNOR; input_values binary
list. NOT needs one input, others two.
3. block_diagram: blocks (1 to 5 labels), connections ([source_index,target_index]);
forward connections only, NO feedback loops.
4. general_explainer: title, explanation, key_points (up to four).
Use general_explainer whenever the others are unsuitable.

Do not invent engineering facts or pretend illustrative values came from the material.
Narration must match parameters. Keep narration short. Return ONLY one JSON object:
{{"concept_id":"...", "subject":"circuit_theory | digital_electronics | control_theory",
"title":"...", "template":"...", "parameters":{{}}, "narration":"..."}}

CONCEPT:
{json.dumps(concept, ensure_ascii=False)}'''

    def validate(result):
        if not isinstance(result, dict):
            raise ValueError('Plan must be an object')
        result = dict(result)
        result['concept_id'] = concept['concept_id']
        return EngineeringAnimationPlan.model_validate(result).model_dump()

    return call_llm_json('animation_plan_v1', prompt, concept, _fallback, validate)
