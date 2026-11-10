
from manim import *
import math
import os
import json


# class RCChargingGraph(Scene):
#     def construct(self):
#         # Read parameters supplied by NoteSpark's planner.
#         parameters = json.loads(
#             os.environ.get("NOTESPARK_ANIMATION_PARAMS", "{}")
#         )

#         vs = float(parameters.get("supply_voltage", 5.0))
#         resistance = float(parameters.get("resistance_ohms", 1000.0))
#         capacitance = float(parameters.get("capacitance_farads", 0.001))

#         if not all(
#             math.isfinite(value) and value > 0
#             for value in (vs, resistance, capacitance)
#         ):
#             raise ValueError("RC parameters must be finite and positive.")

#         tau = resistance * capacitance

#         # The horizontal axis covers five time constants.
#         duration = 5 * tau

#         title = Text(
#             "Capacitor Charging in an RC Circuit",
#             font_size=32
#         ).to_edge(UP)

#         axes = Axes(
#             x_range=[0, duration, duration / 5],
#             y_range=[0, vs * 1.2, vs * 0.2],
#             x_length=9,
#             y_length=4.5,
#             axis_config={"include_numbers": True},
#             tips=False,
#         )

#         axes_labels = axes.get_axis_labels(
#             x_label=Text("Time (s)", font_size=22),
#             y_label=Text("Voltage (V)", font_size=22),
#         )

#         # The engineering equation controlling the graph.
#         def capacitor_voltage(t):
#             return vs * (1 - math.exp(-t / tau))

#         charging_curve = axes.plot(
#             capacitor_voltage,
#             x_range=[0, duration],
#             color=YELLOW,
#         )

#         supply_line = DashedLine(
#             axes.c2p(0, vs),
#             axes.c2p(duration, vs),
#             color=GREEN,
#         )

#         supply_label = Text(
#             f"Supply voltage = {vs:g} V",
#             font_size=22,
#             color=GREEN,
#         ).next_to(supply_line, UP, buff=0.15)

#         # Move a point along the curve as time advances.
#         time_tracker = ValueTracker(0)

#         moving_dot = always_redraw(
#             lambda: Dot(
#                 axes.c2p(
#                     time_tracker.get_value(),
#                     capacitor_voltage(time_tracker.get_value()),
#                 ),
#                 color=RED,
#                 radius=0.09,
#             )
#         )

#         voltage_label = always_redraw(
#             lambda: Text(
#                 f"Vc = {capacitor_voltage(time_tracker.get_value()):.2f} V",
#                 font_size=24,
#             ).to_edge(DOWN)
#         )

#         self.play(Write(title))
#         self.play(Create(axes), Write(axes_labels))
#         self.play(Create(supply_line), Write(supply_label))

#         # Draw the charging curve progressively.
#         self.add(moving_dot, voltage_label)

#         self.play(
#             Create(charging_curve),
#             time_tracker.animate.set_value(duration),
#             run_time=6,
#             rate_func=linear,
#         )

#         self.wait(2)

import os
import json
import math
from manim import *


class FunctionGraph(Scene):
    def construct(self):
        params = json.loads(
            os.environ.get("NOTESPARK_ANIMATION_PARAMS", "{}")
        )

        function_type = params.get("function_type", "exponential_rise")
        amplitude = float(params.get("amplitude", 5))
        time_constant = float(params.get("time_constant") or 1)
        frequency = float(params.get("frequency_hz") or 1)

        if function_type not in {
            "exponential_rise", "exponential_decay", "step", "sine"
        }:
            raise ValueError("Unsupported function type")

        if not math.isfinite(amplitude) or amplitude <= 0:
            raise ValueError("Amplitude must be positive and finite")

        if not math.isfinite(time_constant) or time_constant <= 0:
            raise ValueError("Time constant must be positive and finite")

        if not math.isfinite(frequency) or frequency <= 0:
            raise ValueError("Frequency must be positive and finite")

        if function_type in {"exponential_rise", "exponential_decay"}:
            x_max = 5 * time_constant
        elif function_type == "sine":
            x_max = 3 / frequency
        else:
            x_max = 5

        if function_type == "sine":
            y_min, y_max = -1.3 * amplitude, 1.3 * amplitude
        else:
            y_min, y_max = -0.2 * amplitude, 1.3 * amplitude

        axes = Axes(
            x_range=[0, x_max, x_max / 5],
            y_range=[y_min, y_max, (y_max - y_min) / 5],
            x_length=9,
            y_length=5,
            tips=False,
            axis_config={"include_numbers": True},
        )

        x_label = Text(
            params.get("x_label", "Time (s)"),
            font_size=24
        )
        y_label = Text(
            params.get("y_label", "Amplitude"),
            font_size=24
        )

        x_label.next_to(axes.x_axis, DOWN, buff=0.6)
        y_label.next_to(axes.y_axis, LEFT, buff=0.6).rotate(PI / 2)

        def equation(t):
            if function_type == "exponential_rise":
                return amplitude * (1 - math.exp(-t / time_constant))
            if function_type == "exponential_decay":
                return amplitude * math.exp(-t / time_constant)
            if function_type == "step":
                return amplitude
            return amplitude * math.sin(2 * math.pi * frequency * t)

        curve = axes.plot(
            equation,
            x_range=[0, x_max],
            color=YELLOW,
            use_smoothing=False,
        )

        title = Text(
            params.get("title", "Engineering Function Graph"),
            font_size=32,
        ).to_edge(UP)

        self.play(Write(title))
        self.play(Create(axes), Write(x_label), Write(y_label))
        self.play(Create(curve), run_time=5)
        self.wait(1)

def create_logic_gate_shape(gate_type):
    gate = gate_type.upper()

    if gate not in {
        "AND", "OR", "NOT", "NAND",
        "NOR", "XOR", "XNOR"
    }:
        raise ValueError(f"Unsupported gate: {gate}")

    parts = VGroup()

    if gate == "NOT":
        body = Polygon(
            [-1.0, -0.8, 0],
            [-1.0, 0.8, 0],
            [0.65, 0, 0],
            color=BLUE,
            stroke_width=5
        )
        parts.add(body)

    elif gate in {"AND", "NAND"}:
        body = VMobject(color=BLUE, stroke_width=5)
        body.set_points_as_corners([
            [-1.0, -0.9, 0],
            [0, -0.9, 0]
        ])

        curve = ArcBetweenPoints(
            [0, -0.9, 0],
            [0, 0.9, 0],
            angle=PI
        )

        top = Line([0, 0.9, 0], [-1.0, 0.9, 0])
        left = Line([-1.0, 0.9, 0], [-1.0, -0.9, 0])

        parts.add(body, curve, top, left)

    else:
        body = VMobject(color=BLUE, stroke_width=5)
        body.set_points_smoothly([
            [-1.0, -0.9, 0],
            [-0.2, -0.85, 0],
            [0.55, -0.5, 0],
            [1.0, 0, 0],
            [0.55, 0.5, 0],
            [-0.2, 0.85, 0],
            [-1.0, 0.9, 0]
        ])

        rear = ArcBetweenPoints(
            [-1.0, 0.9, 0],
            [-1.0, -0.9, 0],
            angle=-0.65
        )

        parts.add(body, rear)

        if gate in {"XOR", "XNOR"}:
            extra = rear.copy().shift(LEFT * 0.22)
            parts.add(extra)

    if gate in {"NAND", "NOR", "XNOR", "NOT"}:
        bubble_x = 0.85 if gate == "NOT" else (
            1.2 if gate in {"NOR", "XNOR"} else 1.0
        )

        bubble = Circle(
            radius=0.14,
            color=BLUE,
            stroke_width=4
        ).move_to([bubble_x, 0, 0])

        parts.add(bubble)

    return parts



class LogicGateAnimation(Scene):
    def construct(self):
        import itertools

        params = json.loads(
            os.environ.get("NOTESPARK_ANIMATION_PARAMS", "{}")
        )

        gate = str(params.get("gate_type", "AND")).upper()
        inputs = params.get("input_values", [1, 0])

        supported = {
            "AND", "OR", "NOT",
            "NAND", "NOR", "XOR", "XNOR"
        }

        if gate not in supported:
            raise ValueError(f"Unsupported logic gate: {gate}")

        count = 1 if gate == "NOT" else 2

        if (
            not isinstance(inputs, list)
            or len(inputs) != count
            or any(type(v) is not int or v not in (0, 1)
                   for v in inputs)
        ):
            raise ValueError(
                f"{gate} requires {count} binary input(s)"
            )

        def calculate(values):
            a = values[0]
            b = values[1] if len(values) == 2 else None

            return {
                "AND": lambda: a & b,
                "OR": lambda: a | b,
                "NOT": lambda: 1 - a,
                "NAND": lambda: 1 - (a & b),
                "NOR": lambda: 1 - (a | b),
                "XOR": lambda: a ^ b,
                "XNOR": lambda: 1 - (a ^ b)
            }[gate]()

        combinations = list(
            itertools.product([0, 1], repeat=count)
        )

        # Start with the input combination from the plan.
        initial = tuple(inputs)
        combinations.remove(initial)
        combinations.insert(0, initial)

        title = Text(
            f"{gate} Logic Gate",
            font_size=36
        ).to_edge(UP)

        # Keep the previously implemented gate shapes.
        gate_shape = create_logic_gate_shape(gate)
        gate_shape.shift(LEFT * 1.5)

        input_offsets = (
            [0.45, -0.45] if count == 2 else [0]
        )

        input_lines = VGroup()
        input_values = VGroup()

        for index, y in enumerate(input_offsets):
            line = Line(
                [-4.2, y, 0],
                [-2.5, y, 0],
                stroke_width=4
            )
            input_lines.add(line)

            value_text = Text(
                f"{chr(65 + index)} = {inputs[index]}",
                font_size=24,
                color=GREEN if inputs[index] else RED
             ).next_to(line, LEFT)

            input_values.add(value_text)

        output_start = (
            -0.16 if gate in {"NOR", "XNOR"}
            else -0.36 if gate in {"NAND", "NOT"}
            else -0.5
        )

        output_line = Line(
            [output_start, 0, 0],
            [1.2, 0, 0],
            stroke_width=4
        )

        initial_output = calculate(inputs)

        output_value = Text(
            f"Q = {initial_output}",
            font_size=26,
            color=GREEN if initial_output else RED
        ).next_to(output_line, RIGHT)

        # Truth table on the right side.
        headers = (
            ["A", "Q"] if count == 1
            else ["A", "B", "Q"]
        )

        table_data = [
            [str(v) for v in combination]
            + [str(calculate(combination))]
            for combination in itertools.product(
                [0, 1], repeat=count
            )
        ]

        table = Table(
            table_data,
            col_labels=[
                Text(h, font_size=24)
                for h in headers
            ],
            include_outer_lines=True,
            line_config={"stroke_width": 1.5}
        )

        table.scale(0.48)
        table.to_edge(RIGHT, buff=0.4)
        table.shift(DOWN * 0.3)

        # Move circuit slightly left to make room.
        circuit = VGroup(
            gate_shape,
            input_lines,
            input_values,
            output_line,
            output_value
        )
        circuit.shift(LEFT * 0.6)
        for index, value in enumerate(inputs):
            input_lines[index].set_color(
                GREEN if value else RED
        )       

        output_line.set_color(
            GREEN if initial_output else RED
            )
        self.play(Write(title))
        self.play(Create(gate_shape))
        self.play(
            Create(input_lines),
            Write(input_values)
        )
        self.play(
            Create(output_line),
            Write(output_value)
        )
        self.play(Create(table))

        self.wait(0.5)

        # Iterate over input combinations.
        for combination in combinations:
            result = calculate(combination)

            animations = []

            for index, value in enumerate(combination):
                new_text = Text(
                    f"{chr(65 + index)} = {value}",
                    font_size=24,
                    color=GREEN if value else RED
                ).move_to(input_values[index])

                animations.append(
                    Transform(input_values[index], new_text)
                )

                animations.append(
                    input_lines[index].animate.set_color(
                        GREEN if value else RED
                    )
                )

            new_output = Text(
                f"Q = {result}",
                font_size=26,
                color=GREEN if result else RED
            ).move_to(output_value)

            animations.append(
                Transform(output_value, new_output)
            )

            animations.append(
                output_line.animate.set_color(
                    GREEN if result else RED
                )
            )

            # Locate the matching row in the truth table.
            standard_combinations = list(
                itertools.product([0, 1], repeat=count)
            )

            row_number = (
                standard_combinations.index(combination) + 2
            )

            self.play(*animations, run_time=0.8)

            row_cells = VGroup(*[
                table.get_cell((row_number, col))
                for col in range(1, len(headers) + 1)
            ])

            highlight = SurroundingRectangle(
                row_cells,
                color=YELLOW,
                buff=0.04,
                stroke_width=3
            )

            self.play(Create(highlight), run_time=0.3)
            self.wait(1.2)
            self.play(FadeOut(highlight), run_time=0.2)

        self.wait(1)



class BlockDiagramAnimation(Scene):
    def construct(self):
        params = json.loads(
            os.environ.get("NOTESPARK_ANIMATION_PARAMS", "{}")
        )

        blocks = params.get("blocks", ["Controller", "Plant"])
        connections = params.get("connections", [[0, 1]])

        if not isinstance(blocks, list) or not (1 <= len(blocks) <= 5):
            raise ValueError("Provide between 1 and 5 blocks")

        if any(
            not isinstance(name, str) or not name.strip()
            or len(name) > 40
            for name in blocks
        ):
            raise ValueError("Each block needs a short text label")

        if not isinstance(connections, list):
            raise ValueError("Connections must be a list")

        for pair in connections:
            if (
                not isinstance(pair, list)
                or len(pair) != 2
                or any(type(i) is not int for i in pair)
                or any(i < 0 or i >= len(blocks) for i in pair)
            ):
                raise ValueError("Invalid block connection")

        title = Text(
            params.get("title", "Control System Block Diagram"),
            font_size=32
        ).to_edge(UP)

        block_width = min(2.2, 9 / (len(blocks) + 0.5))
        spacing = block_width + 0.8
        start_x = -(len(blocks) - 1) * spacing / 2

        block_groups = VGroup()

        for index, name in enumerate(blocks):
            rectangle = RoundedRectangle(
                width=block_width,
                height=1.3,
                corner_radius=0.12,
                color=BLUE
            )

            label = Text(name, font_size=22)
            label.scale_to_fit_width(block_width - 0.2)

            group = VGroup(rectangle, label)
            group.move_to(RIGHT * (start_x + index * spacing))
            block_groups.add(group)

        self.play(Write(title))

        for block in block_groups:
            self.play(FadeIn(block), run_time=0.5)

        for source, target in connections:
            source_block = block_groups[source]
            target_block = block_groups[target]

            if source == target:
                continue

            if source < target:
                start = source_block.get_right()
                end = target_block.get_left()
            else:
                start = source_block.get_left()
                end = target_block.get_right()

            arrow = Arrow(
                start,
                end,
                buff=0.1,
                color=YELLOW,
                stroke_width=3,
                max_tip_length_to_length_ratio=0.15
            )

            self.play(GrowArrow(arrow), run_time=0.7)

        self.wait(2)

class GeneralExplainer(Scene):
    def construct(self):
        params = json.loads(
            os.environ.get("NOTESPARK_ANIMATION_PARAMS", "{}")
        )

        title_text = params.get(
            "title", "Engineering Concept"
        )

        explanation = params.get(
            "explanation",
            "Let's explore this engineering concept."
        )

        key_points = params.get("key_points", [])

        if not isinstance(title_text, str):
            raise ValueError("Title must be text")

        if not isinstance(explanation, str):
            raise ValueError("Explanation must be text")

        if not isinstance(key_points, list):
            raise ValueError("Key points must be a list")

        title = Text(
            title_text,
            font_size=36,
            color=BLUE
        )
        title.scale_to_fit_width(11)
        title.to_edge(UP)

        explanation_text = Paragraph(
            *self.wrap_text(explanation, 55),
            alignment="center",
            font_size=26
        )

        explanation_text.scale_to_fit_width(11)
        explanation_text.next_to(
            title, DOWN, buff=0.7
        )

        self.play(Write(title))
        self.play(FadeIn(explanation_text))
        self.wait(1)

        if key_points:
            points_group = VGroup()

            for point in key_points[:4]:
                if not isinstance(point, str):
                    continue

                point_text = Text(
                    f"• {point}",
                    font_size=24
                )

                point_text.scale_to_fit_width(10)
                points_group.add(point_text)

            if len(points_group) > 0:
                points_group.arrange(
                    DOWN,
                    aligned_edge=LEFT,
                    buff=0.35
                )

                points_group.next_to(
                    explanation_text,
                    DOWN,
                    buff=0.6
                )

                points_group.scale_to_fit_height(
                    min(points_group.height, 3)
                )

                for point in points_group:
                    self.play(
                        FadeIn(point, shift=RIGHT * 0.3),
                        run_time=0.6
                    )

        self.wait(2)

    @staticmethod
    def wrap_text(text, max_chars=55):
        import textwrap

        return textwrap.wrap(
            text,
            width=max_chars
        ) or [""]
