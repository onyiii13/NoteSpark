from pathlib import Path
from llm_client import call_llm_json

ALLOWED = {'circuit', 'graph', 'block_diagram', 'process_flow', 'equation', 'general'}


def _fallback(document_data):
    units = document_data.get('content', {}).get('units', [])
    concepts = []
    for unit in units:
        text = str(unit.get('text') or '').strip()
        number = unit.get('unit_number')
        if not text or not isinstance(number, int):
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
        if text and isinstance(number, int):
            sections.append(f'[UNIT {number}]\n{text}')
            lookup[number] = text
    if not sections:
        raise ValueError('No usable document text found.')
    document_text = '\n\n'.join(sections)
    if len(document_text) > 18000:
        raise ValueError('For this initial test, send a shorter document section.')

    prompt = '''You are NoteSpark's engineering concept extractor.
Identify meaningful educational concepts, combine explanations continuing across units,
ignore fragments, preserve technical relationships, and never invent information.
Return ONLY JSON: {"concepts": [{"title":"...","explanation":"...",
"start_unit":1,"end_unit":1,"visualization_hint":"general"}]}.
Allowed visualization_hint values: circuit, graph, block_diagram, process_flow,
equation, general. Source units MUST exist in the supplied material.
DOCUMENT:\n''' + document_text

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

    result = call_llm_json('concepts_v1', prompt, document_data, _fallback, validate)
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
