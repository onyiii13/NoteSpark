from pathlib import Path
import re
import json
from llm_client import call_llm_json

ALLOWED = {'circuit', 'graph', 'block_diagram', 'process_flow', 'equation', 'general'}
PAGE_REFERENCE = re.compile(r'(?:\(\s*p(?:age)?\.?\s*\d+\s*\)|\.{2,}\s*\d+\s*$)', re.IGNORECASE)
OUTLINE_HEADING = re.compile(
    r'\b(?:table of contents|contents|paper roadmap|chapter roadmap|chapter outline)\b',
    re.IGNORECASE,
)


def _is_outline_page(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    page_references = sum(bool(PAGE_REFERENCE.search(line)) for line in lines)
    if page_references < 3:
        return False
    return bool(OUTLINE_HEADING.search(text)) or page_references >= max(5, len(lines) // 3)


def _fallback(document_data):
    units = document_data.get('content', {}).get('units', [])
    concepts = []
    for unit in units:
        text = str(unit.get('text') or '').strip()
        number = unit.get('unit_number')
        if not text or not isinstance(number, int) or _is_outline_page(text):
            continue
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        title = next((line for line in lines[:3] if len(line) <= 100), f'Section {number}')
        concepts.append({
            'title': title[:120],
            'explanation': text[:1500],
            'start_unit': number,
            'end_unit': number,
            'visualization_hint': 'general'
        })
    return {'concepts': concepts}


def build_document_batches(
    units: list[dict],
    max_chars: int = 12000,
    overlap_units: int = 1,
) -> list[list[dict]]:
    """
    Divide document units into batches while preserving
    original unit numbers.

    Adjacent batches share a small number of units to
    provide context across batch boundaries.
    """
    
    if max_chars <= 0:
        raise ValueError("max_chars must be positive.")

    if overlap_units < 0:
        raise ValueError("overlap_units cannot be negative.")

    prepared_units = []

    for unit in units:
        text = unit.get("text", "").strip()
        number = unit.get("unit_number")

        if not text or type(number) is not int:
            continue

        prepared_units.append({
            "unit_number": number,
            "text": text,
        })

    if not prepared_units:
        raise ValueError("No usable document units found.")

    batches = []
    current_batch = []
    current_length = 0

    for unit in prepared_units:
        unit_text = (
            f"[UNIT {unit['unit_number']}]\n"
            f"{unit['text']}"
        )

        unit_length = len(unit_text) + 2

        if unit_length > max_chars:
            raise ValueError(
                f"Unit {unit['unit_number']} exceeds the "
                f"{max_chars:,}-character batch limit. "
                "Oversized units require splitting."
            )

        if (
            current_batch
            and current_length + unit_length > max_chars
        ):
            batches.append(current_batch)

            # Carry recent units into the next batch,
            # without allowing overlap to fill the batch.
            overlap = (
                current_batch[-overlap_units:]
                if overlap_units > 0
                else []
            )

            current_batch = list(overlap)

            current_length = sum(
                len(
                    f"[UNIT {item['unit_number']}]\n"
                    f"{item['text']}"
                ) + 2
                for item in current_batch
            )

            # If the overlap would prevent the new unit
            # from fitting, reduce the overlap.
            while (
                current_batch
                and current_length + unit_length > max_chars
            ):
                removed = current_batch.pop(0)

                current_length -= len(
                    f"[UNIT {removed['unit_number']}]\n"
                    f"{removed['text']}"
                ) + 2

        current_batch.append(unit)
        current_length += unit_length

    if current_batch:
        batches.append(current_batch)

    return batches

def reconcile_batch_concepts(batch_results):
    """
    Remove duplicate concept entries introduced by
    overlapping document batches.

    Preserve distinct concepts, even when their titles
    or source ranges are similar.
    """

    reconciled = []
    seen = set()

    for item in batch_results:
        title = " ".join(
            item["title"].lower().split()
        )

        explanation = " ".join(
            item["explanation"].lower().split()
        )

        key = (
            title,
            explanation,
            item["start_unit"],
            item["end_unit"]
        )

        if key in seen:
            continue

        seen.add(key)
        reconciled.append(item)

    return reconciled

def reconcile_boundary_pair(first, second):
    """
    Determine whether two concepts represent the same
    lesson continuing across a batch boundary.
    """

    prompt = f"""
You are reconciling concepts extracted from overlapping
sections of an engineering document.

Determine whether the two entries describe the SAME
independently teachable engineering concept.

Merge only when they are genuinely the same concept
or one is a continuation of the other.

Do not merge merely because they:
- share a unit number
- use similar terminology
- belong to the same broad topic

For example, RC charging and RC discharging are
distinct concepts.

Return valid JSON:

{{
    "merge": true,
    "title": "Unified technical title",
    "explanation": "Combined source-grounded explanation",
    "visualization_hint": "graph"
}}

If they are distinct, return:

{{"merge": false}}

FIRST CONCEPT:
{json.dumps(first, ensure_ascii=False)}

SECOND CONCEPT:
{json.dumps(second, ensure_ascii=False)}
"""

    def validate(result):
        if not isinstance(result, dict):
            raise ValueError("Invalid reconciliation JSON")

        if type(result.get("merge")) is not bool:
            raise ValueError("Missing merge decision")

        if result["merge"]:
            if not isinstance(result.get("title"), str) or not result["title"].strip():
                raise ValueError("Missing merged title")

            if not isinstance(result.get("explanation"), str) or not result["explanation"].strip():
                raise ValueError("Missing merged explanation")

        return result

    result = call_llm_json(
        "concept_boundary_reconciliation_v1",
        prompt,
        {"first": first, "second": second},
        lambda _: {"merge": False},
        validate
    )

    if not result["merge"]:
        return None

    visual = result.get(
        "visualization_hint",
        first["visualization_hint"]
    )

    return {
        "title": result["title"].strip(),
        "explanation": result["explanation"].strip(),
        "start_unit": min(
            first["start_unit"],
            second["start_unit"]
        ),
        "end_unit": max(
            first["end_unit"],
            second["end_unit"]
        ),
        "visualization_hint": (
            visual if visual in ALLOWED else "general"
        )
    }

def reconcile_concept_boundaries(concepts, batches):
    """
    Reconcile concepts extracted from adjacent batches.

    Only compare concepts whose source ranges touch
    the actual shared units between batches.
    """

    remaining = [dict(item) for item in concepts]

    for batch_number in range(1, len(batches)):

        left_units = {
            unit["unit_number"]
            for unit in batches[batch_number - 1]
        }

        right_units = {
            unit["unit_number"]
            for unit in batches[batch_number]
        }

        shared_units = left_units & right_units

        if not shared_units:
            continue

        boundary_start = min(shared_units)
        boundary_end = max(shared_units)

        left_candidates = [
            item for item in remaining
            if item.get("_batch_index") == batch_number
            and item["start_unit"] <= boundary_end
            and item["end_unit"] >= boundary_start
        ]

        right_candidates = [
            item for item in remaining
            if item.get("_batch_index") == batch_number + 1
            and item["start_unit"] <= boundary_end
            and item["end_unit"] >= boundary_start
        ]

        used_right = set()

        for left in left_candidates:
            if left not in remaining:
                continue

            for right in right_candidates:
                if (
                    right not in remaining
                    or id(right) in used_right
                ):
                    continue

                merged = reconcile_boundary_pair(
                    left, right
                )

                if merged is not None:
                    merged["_batch_index"] = batch_number + 1

                    remaining.remove(left)
                    remaining.remove(right)
                    remaining.append(merged)

                    used_right.add(id(right))
                    break

    remaining.sort(
        key=lambda item: (
            item["start_unit"],
            item["end_unit"]
        )
    )

    return remaining

def extract_concepts_with_gemini(document_data):
    document = document_data.get('document', {})
    units = document_data.get('content', {}).get('units', [])
    if not units:
        raise ValueError('No extracted document units found.')
    filtered_units = []
    lookup = {}

    for unit in units:
        text = str(unit.get('text') or '').strip()
        number = unit.get('unit_number')

        if (
            text
            and type(number) is int
            and not _is_outline_page(text)
        ):
            filtered_units.append({
                'unit_number': number,
                'text': text
            })
            lookup[number] = text

    if not filtered_units:
        raise ValueError('No usable document text found.')
   # Divide the extracted document into manageable batches.
    batches = build_document_batches(
        filtered_units,
        max_chars=12000,
        overlap_units=1
    )
    total_chars = sum(
        len(unit.get("text", ""))
        for unit in filtered_units
        )

    print("\n===== BATCH DIAGNOSTICS =====")
    print("Total units:", len(filtered_units))
    print("Total characters:", total_chars)
    print("Total batches:", len(batches))

    for i, batch in enumerate(batches, 1):
        batch_chars = sum(
            len(unit.get("text", ""))
            for unit in batch
        )

        print(
            f"Batch {i}: "
            f"{len(batch)} units, "
            f"{batch_chars} characters"
        )

    print("=============================\n")

    print(
        f"Document divided into {len(batches)} batches.",
        flush=True
    )
    prompt = """
    You are NoteSpark's engineering concept extraction engine.

    Your task is to identify distinct, teachable concepts from
    engineering lecture materials.

    The material may cover:
    - Circuit Theory
    - Digital Electronics
    - Physical Electronics

    EXTRACTION RULES:

    1. Identify every meaningful concept explicitly supported
    by the supplied document.

    2. A concept is a technical idea that can be explained
    independently in an educational animation.

    3. Split a section when it contains multiple independently
    teachable concepts.

    4. Combine information across consecutive units when
    those units continue explaining the same concept.

    5. Do not create a separate concept for every paragraph
    or every example.

    6. Preserve important equations, definitions, physical
    relationships, operating principles, and conditions.

    7. Never invent concepts, equations, or explanations
    that are absent from the document.

    8. Ignore tables of contents, references, page numbers,
    and unrelated document metadata.

    9. Give each concept a precise technical title.

    10. The explanation must be grounded in the supplied
        document rather than general background knowledge.

    11. Every concept must reference the source units
        containing its supporting information.

    12. Use the most appropriate visualization_hint:
        - circuit: electrical circuits and connections
        - graph: plots, waveforms, or mathematical trends
        - block_diagram: functional system blocks
        - process_flow: sequential operations or processes
        - equation: mathematical relationships
        - general: other concepts

    13. Return valid JSON only, with no markdown or
        explanatory text outside the JSON.

    CONCEPT GRANULARITY:

    Extract concepts at the level of independently teachable
    engineering lessons.

    Do not create a separate concept for every technical fact,
    property, equation, or supporting statement.

    When a property directly supports a broader concept,
    include it in that concept's explanation.

    However, separate topics that involve substantially
    different operating principles, processes, or behaviors.

    For example:
    - Capacitor charge, energy storage, and voltage continuity
    may form one concept.
    - RC charging and RC discharging may form separate concepts
    because they describe different transient behaviors.

    Do not force a fixed number of concepts.
    
    CONCEPT BOUNDARY RULES:

    Group supporting definitions, properties, conditions,
    equations, and examples with the main concept they explain.

    Separate related topics when they have independently
    teachable mechanisms, operating behaviors, mathematical
    models, or visualization requirements.

    A concept should be sufficiently complete to support
    one focused educational animation.

    Avoid both extremes:
    - Excessively narrow concepts consisting of a single
    supporting fact.
    - Excessively broad concepts combining several
    independently teachable processes.

    Use the source material, not a predetermined concept
    count, to determine the final segmentation.


    OUTPUT FORMAT:

    {
    "concepts": [
        {
        "title": "Precise concept title",
        "explanation": "Detailed source-grounded explanation",
        "start_unit": 1,
        "end_unit": 2,
        "visualization_hint": "general"
        }
    ]
    }

    DOCUMENT:

    """ 



    batch_results = []

    for batch_index, batch in enumerate(batches, start=1):

        batch_lookup = {
            unit['unit_number']: unit['text']
            for unit in batch
        }

        batch_text = "\n\n".join(
            f"[UNIT {unit['unit_number']}]\n{unit['text']}"
            for unit in batch
        )

        batch_prompt = prompt + batch_text

        batch_document_data = {
            'document': document,
            'content': {'units': batch}
        }

        def validate(result):
            if (
                not isinstance(result, dict)
                or not isinstance(result.get('concepts'), list)
            ):
                raise ValueError('Invalid concepts JSON')

            items = result['concepts']

            if not items:
                raise ValueError('No concepts returned')

            checked = []

            for item in items:
                if not isinstance(item, dict):
                    raise ValueError('Invalid concept entry')

                start = item.get('start_unit')
                end = item.get('end_unit')

                if (
                    type(start) is not int
                    or type(end) is not int
                    or start > end
                    or start not in batch_lookup
                    or end not in batch_lookup
                ):
                    raise ValueError(
                        f'Invalid source unit in batch {batch_index}'
                    )

                title = item.get('title')
                explanation = item.get('explanation')

                if (
                    not isinstance(title, str)
                    or not title.strip()
                    or not isinstance(explanation, str)
                    or not explanation.strip()
                ):
                    raise ValueError(
                        'Missing concept title or explanation'
                    )

                visual = item.get(
                    'visualization_hint', 'general'
                )

                checked.append({
                    'title': title.strip(),
                    'explanation': explanation.strip(),
                    'start_unit': start,
                    'end_unit': end,
                    'visualization_hint': (
                        visual if visual in ALLOWED else 'general'
                    )
                })

            return {'concepts': checked}

        print(
            f'Processing concept batch '
            f'{batch_index}/{len(batches)}',
            flush=True
        )

        result = call_llm_json(
            'concepts_claude_batched_v1',
            batch_prompt,
            batch_document_data,
            _fallback,
            validate
        )

        for item in result['concepts']:
            batch_results.append({
                **item,
                '_batch_index': batch_index
            })

        boundary_reconciled = reconcile_concept_boundaries(
            batch_results,
            batches
        )

        reconciled_results = reconcile_batch_concepts(
            boundary_reconciled
        )

    print(
        f"Reconciled {len(batch_results)} candidates "
        f"into {len(reconciled_results)} concepts.",
        flush=True
    )

    concepts = []

    for item in reconciled_results:
        concepts.append({
            'concept_id': f'concept_{len(concepts) + 1:03d}',
            'title': item['title'],
            'explanation': item['explanation'],
            'visualization_hint': item['visualization_hint'],
            'source_location': {
                'filename': document.get('filename', 'unknown'),
                'start_unit': item['start_unit'],
                'end_unit': item['end_unit']
            },
            'related_concepts': []
        })
    return {
        'status': 'success', 'schema_version': '1.0',
        'document': document, 'concept_count': len(concepts), 'concepts': concepts
    }
