from manim import *
import numpy as np


class PIDIntuition(Scene):
    def construct(self):
        target_angle = PI / 2
        pivot = LEFT * 3.2 + DOWN * 1.35
        link_length = 2.1
        phase = ValueTracker(0)
        active_case = ["P"]

        def error_at(time):
            if active_case[0] == "P":
                return target_angle * np.exp(-0.09 * time) * np.cos(1.7 * time)
            if active_case[0] == "PD":
                return target_angle * np.exp(-0.55 * time) * np.cos(1.4 * time)
            if active_case[0] == "PD + gravity":
                return 0.38 + (target_angle - 0.38) * np.exp(-0.55 * time) * np.cos(1.2 * time)
            return 0.38 * np.exp(-0.42 * time) + (target_angle - 0.38) * np.exp(-0.62 * time) * np.cos(1.2 * time)

        def current_angle():
            return target_angle - error_at(phase.get_value())

        def endpoint(angle):
            return pivot + link_length * np.array([np.cos(angle), np.sin(angle), 0])

        title = Text("Go to the target", font_size=36).to_edge(UP)
        pivot_dot = Dot(pivot, color=WHITE)
        target = DashedLine(pivot, pivot + UP * link_length, color=YELLOW, stroke_width=5)
        arm = always_redraw(
            lambda: Line(pivot, endpoint(current_angle()), color=BLUE, stroke_width=10)
        )
        error_arc = always_redraw(
            lambda: Arc(
                radius=0.65,
                start_angle=current_angle(),
                angle=target_angle - current_angle(),
                arc_center=pivot,
                color=RED,
                stroke_width=5,
            )
        )
        error_label = Text("error", color=RED, font_size=22).move_to(pivot + RIGHT * 0.8 + UP * 0.75)
        push_arrow = Arrow(
            pivot + RIGHT * 0.15,
            pivot + RIGHT * 0.15 + UP * 0.85,
            color=GREEN,
            buff=0,
            stroke_width=6,
        )
        case_label = always_redraw(
            lambda: Text(active_case[0], font_size=22, color=GREEN).move_to(pivot + DOWN * 0.55)
        )

        # Draw a live error trace on a compact, white coordinate frame.
        graph_origin = RIGHT * 2.25 + DOWN * 1.7
        graph_width, graph_height = 3.7, 2.8
        graph_axes = VGroup(
            Line(graph_origin, graph_origin + RIGHT * graph_width, color=WHITE),
            Line(graph_origin, graph_origin + UP * graph_height, color=WHITE),
        )
        graph_title = Text("error vs time", font_size=20).next_to(graph_axes, UP, buff=0.12)
        graph_zero = Text("0", font_size=16).next_to(graph_origin, DOWN, buff=0.08)
        graph_top = Text("error", font_size=16).next_to(graph_origin + UP * graph_height, LEFT, buff=0.1)

        def draw_error_trace():
            end_time = max(phase.get_value(), 0.02)
            samples = np.linspace(0, end_time, 50)
            points = []
            for sample in samples:
                error = error_at(sample)
                x = graph_origin[0] + graph_width * sample / 8
                y = graph_origin[1] + graph_height * (0.5 + error / (2 * target_angle))
                points.append([x, y, 0])
            return VMobject(color=RED, stroke_width=4).set_points_as_corners(points)

        trace = always_redraw(draw_error_trace)
        self.play(Write(title), Create(target), FadeIn(pivot_dot), Create(arm), run_time=3)
        self.play(FadeIn(error_arc), FadeIn(error_label), Create(graph_axes), Write(graph_title), FadeIn(graph_zero), FadeIn(graph_top), run_time=3)

        # A proportional-only controller moves quickly but keeps swinging past the goal.
        self.play(FadeIn(push_arrow), FadeIn(case_label), FadeIn(trace), run_time=2)
        self.play(phase.animate.set_value(8), run_time=10, rate_func=linear)
        p_caption = Text("P: push harder when far away", font_size=24).to_edge(DOWN)
        self.play(Write(p_caption), run_time=2)
        self.wait(2)
        self.play(FadeOut(p_caption), run_time=1)

        # Derivative action brakes motion and damps the oscillation.
        active_case[0] = "PD"
        phase.set_value(0)
        self.play(Transform(title, Text("Add D: brake when moving fast", font_size=32).to_edge(UP)), run_time=2)
        self.play(phase.animate.set_value(8), run_time=10, rate_func=linear)
        self.wait(2)

        # Gravity pushes the joint away from the target until integral action builds.
        active_case[0] = "PD + gravity"
        phase.set_value(8)
        self.play(
            Transform(title, Text("Gravity leaves a steady offset", font_size=32).to_edge(UP)),
            FadeOut(push_arrow),
            run_time=2,
        )
        gravity_arrow = Arrow(pivot + LEFT * 0.8 + UP * 0.8, pivot + LEFT * 0.8 + UP * 0.15, color=WHITE, buff=0)
        self.play(GrowArrow(gravity_arrow), run_time=1)
        self.wait(3)
        active_case[0] = "PID"
        phase.set_value(0)
        self.play(
            Transform(title, Text("I: fix the leftover error", font_size=32).to_edge(UP)),
            FadeOut(gravity_arrow),
            FadeIn(push_arrow),
            run_time=2,
        )
        self.play(phase.animate.set_value(8), run_time=10, rate_func=linear)
        self.wait(2)

        takeaway = Text("Takeaway: Close the loop.", font_size=34, color=YELLOW).to_edge(DOWN)
        self.play(Transform(title, Text("Measure. Compare. Correct.", font_size=32).to_edge(UP)), FadeOut(error_label), run_time=2)
        self.play(Write(takeaway), run_time=2)
        self.wait(3)
