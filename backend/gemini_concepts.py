from pathlib import Path
import re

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


def extract_concepts_with_gemini(document_data):
    document = document_data.get('document', {})
    units = document_data.get('content', {}).get('units', [])
    if not units:
        raise ValueError('No extracted document units found.')
    sections = []
    lookup = {}
    for unit in units:
        text = str(unit.get('text') or '').strip()
        number = unit.get('unit_number')
        if text and isinstance(number, int) and not _is_outline_page(text):
            sections.append(f'[UNIT {number}]\n{text}')
            lookup[number] = text
    if not sections:
        raise ValueError('No usable document text found.')
    document_text = '\n\n'.join(sections)
    if len(document_text) > 18000:
        raise ValueError('For this initial test, send a shorter document section.')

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

    """ + document_text


    def validate(result):
        if not isinstance(result, dict) or not isinstance(result.get('concepts'), list):
            raise ValueError('Invalid concepts JSON')
        items = result['concepts']
        if not items:
            raise ValueError('No concepts returned')
        checked = []
        for item in items:
            if not isinstance(item, dict):
                raise ValueError('Invalid concept entry')
            start, end = item.get('start_unit'), item.get('end_unit')
            if (type(start) is not int or type(end) is not int or
                start > end or start not in lookup or end not in lookup):
                raise ValueError('Invalid source unit')
            title = item.get('title')
            explanation = item.get('explanation')
            if not isinstance(title, str) or not title.strip() or not isinstance(explanation, str) or not explanation.strip():
                raise ValueError('Missing concept title or explanation')
            visual = item.get('visualization_hint', 'general')
            checked.append({
                'title': title.strip(), 'explanation': explanation.strip(),
                'start_unit': start, 'end_unit': end,
                'visualization_hint': visual if visual in ALLOWED else 'general'
            })
        return {'concepts': checked}

    result = call_llm_json(
    'concepts_claude_v1',
    prompt,
    document_data,
    _fallback,
    validate
)
    concepts = []
    for item in result['concepts']:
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
