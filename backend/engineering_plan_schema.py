from typing import Literal
from pydantic import BaseModel, Field


Subject = Literal[
    "circuit_theory",
    "digital_electronics",
    "control_theory",
]

Template = Literal[
    "function_graph",
    "logic_gates",
    "block_diagram",
    "general_explainer",
]


class GraphParameters(BaseModel):
    function_type: Literal[
        "exponential_rise",
        "exponential_decay",
        "step",
        "sine",
    ]
    amplitude: float = Field(gt=0)
    time_constant: float | None = Field(default=None, gt=0)
    frequency_hz: float | None = Field(default=None, gt=0)
    x_label: str = "Time (s)"
    y_label: str = "Amplitude"


class LogicGateParameters(BaseModel):
    gate_type: Literal[
        "AND", "OR", "NOT", "NAND", "NOR", "XOR", "XNOR"
    ]
    input_values: list[int] = Field(default_factory=list)


class BlockDiagramParameters(BaseModel):
    blocks: list[str] = Field(default_factory=list)
    connections: list[list[int]] = Field(default_factory=list)



class GeneralExplainerParameters(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    explanation: str = Field(min_length=1, max_length=600)
    key_points: list[str] = Field(default_factory=list, max_length=4)

from pydantic import model_validator


class EngineeringAnimationPlan(BaseModel):
    concept_id: str
    subject: Subject
    title: str
    template: Template
    parameters: dict
    narration: str

    @model_validator(mode="after")
    def validate_template_parameters(self):
        if self.template == "function_graph":
            self.parameters = GraphParameters.model_validate(
                self.parameters
            ).model_dump(exclude_none=True)

        elif self.template == "logic_gates":
            self.parameters = LogicGateParameters.model_validate(
                self.parameters
            ).model_dump()

        elif self.template == "block_diagram":
            self.parameters = BlockDiagramParameters.model_validate(
                self.parameters
            ).model_dump()
        elif self.template == "general_explainer":
            self.parameters = GeneralExplainerParameters.model_validate(
                self.parameters
            ).model_dump()

        return self

