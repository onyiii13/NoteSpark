
import gemini_concepts

# Two overlapping batches.
batches = [
    [
        {"unit_number": 1, "text": "Introduction"},
        {"unit_number": 2, "text": "RC charging"},
        {"unit_number": 3, "text": "Charging equation"},
    ],
    [
        {"unit_number": 3, "text": "Charging equation"},
        {"unit_number": 4, "text": "More charging explanation"},
        {"unit_number": 5, "text": "RC discharging"},
    ],
]

concepts = [
    {
        "title": "RC Circuit Charging",
        "explanation": "Capacitor voltage rises exponentially.",
        "start_unit": 2,
        "end_unit": 3,
        "visualization_hint": "graph",
        "_batch_index": 1,
    },
    {
        "title": "Capacitor Charging in RC Circuits",
        "explanation": "The charging process follows an exponential equation.",
        "start_unit": 3,
        "end_unit": 4,
        "visualization_hint": "graph",
        "_batch_index": 2,
    },
    {
        "title": "RC Circuit Discharging",
        "explanation": "Capacitor voltage decreases exponentially.",
        "start_unit": 5,
        "end_unit": 5,
        "visualization_hint": "graph",
        "_batch_index": 2,
    },
]

# Replace the AI decision temporarily with a predictable
# test function. This does not modify your actual source file.
original = gemini_concepts.reconcile_boundary_pair

def mock_reconcile(first, second):
    if (
        "charging" in first["title"].lower()
        and "charging" in second["title"].lower()
        and "discharging" not in first["title"].lower()
        and "discharging" not in second["title"].lower()
    ):
        return {
            "title": "RC Circuit Charging",
            "explanation": (
                first["explanation"] + " " +
                second["explanation"]
            ),
            "start_unit": min(
                first["start_unit"], second["start_unit"]
            ),
            "end_unit": max(
                first["end_unit"], second["end_unit"]
            ),
            "visualization_hint": "graph",
        }

    return None

gemini_concepts.reconcile_boundary_pair = mock_reconcile

try:
    result = gemini_concepts.reconcile_concept_boundaries(
        concepts, batches
    )
finally:
    gemini_concepts.reconcile_boundary_pair = original

for item in result:
    print(
        item["title"],
        item["start_unit"],
        item["end_unit"]
    )
