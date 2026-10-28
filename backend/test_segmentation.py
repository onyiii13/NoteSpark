
from concept_segmentation import segment_concepts

sample_document = {
    "document": {
        "filename": "test.pdf",
        "file_type": "pdf",
        "unit_count": 2
    },
    "content": {
        "units": [
            {
                "unit_type": "page",
                "unit_number": 1,
                "text": (
                    "NETWORK ARCHITECTURE\n\n"
                    "A computer network connects multiple devices.\n\n"
                    "1.1 Local Area Network\n\n"
                    "A LAN covers a limited geographical area."
                )
            },
            {
                "unit_type": "page",
                "unit_number": 2,
                "text": "Wide Area Network\n\nA WAN covers a large geographical area."
            }
        ]
    }
}

result = segment_concepts(sample_document)

print("Concept count:", result["concept_count"])

for concept in result["concepts"]:
    print("\nTitle:", concept["title"])
    print("Location:", concept["source_location"])
    print("Text:", concept["source_text"])
