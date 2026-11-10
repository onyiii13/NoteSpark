
from gemini_concepts import extract_concepts_with_gemini

document_data = {
    "document": {
        "filename": "circuit_test.txt",
        "file_type": "txt",
        "unit_count": 4
    },
    "content": {
        "units": [
            {
                "unit_number": 1,
                "text": (
                    "RC Charging: A capacitor connected to a "
                    "DC voltage source through a resistor "
                    "charges gradually."
                )
            },
            {
                "unit_number": 2,
                "text": (
                    "During charging, the capacitor voltage "
                    "increases exponentially according to "
                    "Vc(t) = Vs(1 - exp(-t/RC)). "
                    "The time constant is tau = RC."
                )
            },
            {
                "unit_number": 3,
                "text": (
                    "RC Discharging: When a charged capacitor "
                    "discharges through a resistor, its "
                    "voltage decreases exponentially."
                )
            },
            {
                "unit_number": 4,
                "text": (
                    "The discharge voltage follows "
                    "Vc(t) = V0 exp(-t/RC). "
                    "The time constant determines how quickly "
                    "the voltage decreases."
                )
            }
        ]
    }
}

result = extract_concepts_with_gemini(document_data)

print("\nEXTRACTION RESULTS")
print("------------------")

print("Status:", result["status"])
print("Concept count:", result["concept_count"])

for concept in result["concepts"]:
    location = concept["source_location"]

    print(
        concept["concept_id"],
        concept["title"],
        f"Units {location['start_unit']}-"
        f"{location['end_unit']}"
    )
