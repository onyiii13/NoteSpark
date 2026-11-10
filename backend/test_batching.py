from gemini_concepts import reconcile_batch_concepts

test_concepts = [
    {
        "title": "RC Circuit Charging",
        "explanation": "The capacitor voltage rises exponentially.",
        "start_unit": 3,
        "end_unit": 5,
        "visualization_hint": "graph"
    },
    {
        "title": "RC Circuit Charging",
        "explanation": "The capacitor voltage rises exponentially.",
        "start_unit": 3,
        "end_unit": 5,
        "visualization_hint": "graph"
    },
    {
        "title": "RC Circuit Discharging",
        "explanation": "The capacitor voltage decreases exponentially.",
        "start_unit": 5,
        "end_unit": 7,
        "visualization_hint": "graph"
    }
]

result = reconcile_batch_concepts(test_concepts)

for concept in result:
    print(
        concept["title"],
        concept["start_unit"],
        concept["end_unit"]
    )