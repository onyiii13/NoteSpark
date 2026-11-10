
import re


def segment_concepts(document_data):
    """
    Convert Stage 2C document output into structured concepts.
    Keeps source text and document locations for traceability.
    """

    document = document_data.get("document", {})
    content = document_data.get("content", {})
    filename = document.get("filename", "unknown")

    units = content.get("units", [])
    concepts = []

    for unit in units:
        source_text = unit.get("text", "").strip()

        if not source_text:
            continue

        # Split text into paragraph-sized sections.
        sections = re.split(r"\n\s*\n", source_text)

        for section in sections:
            section = section.strip()

            if not section:
                continue

            # Remove excess spaces while preserving the original meaning.
            section = re.sub(r"[ \t]+", " ", section)

            # Use the first line as a potential concept title.
            lines = section.splitlines()
            first_line = lines[0].strip()

            is_heading = (
                len(first_line) <= 100
                and (
                    first_line.isupper()
                    or re.match(r"^\d+(\.\d+)*[.)]?\s+\S+", first_line)
                    or first_line.endswith(":")
                )
            )

            title = first_line if is_heading else first_line[:80].strip()

            concepts.append({
                "concept_id": f"concept_{len(concepts) + 1:03d}",
                "title": title,
                "source_text": section,
                "source_location": {
                    "filename": filename,
                    "unit_number": unit.get("unit_number"),
                    "page_number": (
                        unit.get("unit_number")
                        if unit.get("unit_type") == "page"
                        else None
                    )
                },
                "related_concepts": []
            })

    return {
        "status": "success",
        "schema_version": "1.0",
        "document": document,
        "concept_count": len(concepts),
        "concepts": concepts
    }
