
def create_animation_plans(segmentation_result):
    concepts = segmentation_result.get("concepts", [])
    plans = []

    for concept in concepts:
        title = concept.get("title", "")
        explanation = concept.get("explanation", "")
        hint = concept.get("visualization_hint", "general")

        plan = {
            "concept_id": concept["concept_id"],
            "title": title,
            "template": "general_explainer",
            "parameters": {},
            "narration": explanation,
            "visualization_hint": hint,
        }

        # Initial supported engineering template
        normalized_title = title.lower()

        if (
            "capacitor" in normalized_title
            and "charg" in normalized_title
            and "rc" in normalized_title
        ):
            plan["template"] = "rc_charging_graph"
            plan["parameters"] = {
                "supply_voltage": 5.0,
                "resistance_ohms": 1000.0,
                "capacitance_farads": 0.001,
                "parameter_source": "illustrative_defaults",
            }

        plans.append(plan)

    return {
        "status": "success",
        "plan_count": len(plans),
        "animation_plans": plans,
    }
