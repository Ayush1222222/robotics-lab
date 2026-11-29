from manim import *
import numpy as np


class FramesAndTransforms(ThreeDScene):
    def construct(self):
        # A fixed target keeps the distinction between the point and its coordinates visible.
        title = Text("Same point, different frames", font_size=34).to_edge(UP)
        world_origin = LEFT * 3.2 + DOWN * 0.5
        point = world_origin + RIGHT * 2.2 + UP * 1.1
        world_axes = VGroup(
            Arrow(world_origin, world_origin + RIGHT * 1.4, color=WHITE, buff=0),
            Arrow(world_origin, world_origin + UP * 1.4, color=WHITE, buff=0),
        )
        robot_axes = VGroup(
            Arrow(world_origin, world_origin + RIGHT * 1.4, color=BLUE, buff=0),
            Arrow(world_origin, world_origin + UP * 1.4, color=BLUE, buff=0),
        )
        target = Dot(point, color=YELLOW, radius=0.09)
        frame_label = Text("world frame", font_size=20, color=WHITE).next_to(world_axes, DOWN)
        point_label = Text("target", font_size=20, color=YELLOW).next_to(target, RIGHT)
        self.play(Write(title), Create(world_axes), FadeIn(target), Write(frame_label), Write(point_label))
        self.play(Rotate(robot_axes, angle=PI / 6, about_point=world_origin), run_time=2)
        body_label = Text("robot-body frame", font_size=20, color=BLUE).next_to(robot_axes, LEFT)
        coordinates = Text("world: (2.20, 1.10)   body: (2.46, -0.15)", font_size=20).to_edge(DOWN)
        caption = Text("frames change, the point does not", font_size=25).to_edge(UP, buff=0.8)
        self.play(Write(body_label), Write(coordinates), Write(caption), run_time=2)
        self.wait(4)

        # Translate the body frame after rotating it; the green arrow shows the added offset.
        translation = RIGHT * 1.0 + DOWN * 0.45
        offset_arrow = Arrow(world_origin, world_origin + translation, color=GREEN, buff=0)
        translated_coordinates = Text(
            "world: (2.20, 1.10)   body: (1.81, 0.74)", font_size=20
        ).to_edge(DOWN)
        self.play(
            GrowArrow(offset_arrow),
            robot_axes.animate.shift(translation),
            body_label.animate.shift(translation),
            Transform(coordinates, translated_coordinates),
        )
        transform_caption = Text("T = rotate + translate", font_size=25).to_edge(UP, buff=0.8)
        self.play(Transform(caption, transform_caption), run_time=1)
        self.wait(4)

        # Two transforms carry a hand-frame point into the world one link at a time.
        self.play(
            FadeOut(world_axes, robot_axes, target, frame_label, point_label, body_label, coordinates, offset_arrow),
            Transform(title, Text("world → arm base → hand", font_size=34).to_edge(UP)),
            FadeOut(caption),
            run_time=1.5,
        )
        world_origin = LEFT * 4 + DOWN * 1.1
        base_origin = world_origin + RIGHT * 2.0 + UP * 0.3
        hand_origin = base_origin + RIGHT * 1.7 + UP * 1.0
        world_dot = Dot(world_origin, color=WHITE)
        base = VGroup(
            Arrow(base_origin, base_origin + RIGHT * 0.9, color=BLUE, buff=0),
            Arrow(base_origin, base_origin + UP * 0.9, color=BLUE, buff=0),
        )
        hand = VGroup(
            Arrow(hand_origin, hand_origin + RIGHT * 1.0, color=BLUE, buff=0),
            Arrow(hand_origin, hand_origin + UP * 1.0, color=BLUE, buff=0),
        )
        link_one = Arrow(world_origin, base_origin, color=GREEN, buff=0.12)
        link_two = Arrow(base_origin, hand_origin, color=GREEN, buff=0.12)
        carried_point = Dot(base_origin + RIGHT * 0.5, color=YELLOW, radius=0.09)
        labels = VGroup(
            Text("world", font_size=19).next_to(world_dot, DOWN),
            Text("arm base", font_size=19, color=BLUE).next_to(base, DOWN),
            Text("hand", font_size=19, color=BLUE).next_to(hand_origin, RIGHT),
        )
        self.play(FadeIn(world_dot), Create(link_one), Create(base), FadeIn(labels[0]), FadeIn(labels[1]))
        self.play(Create(link_two), FadeIn(hand), FadeIn(labels[2]), run_time=1.5)
        self.play(carried_point.animate.move_to(hand_origin + RIGHT * 0.5 + UP * 0.2), run_time=1.5)
        caption = Text("chain transforms by multiplying", font_size=25).to_edge(UP, buff=0.8)
        self.play(Write(caption))
        self.wait(4)

        # The same two operations in opposite orders land the box at different positions.
        self.play(
            FadeOut(world_dot, base, hand, link_one, link_two, carried_point, labels, caption),
            Transform(title, Text("Order matters", font_size=34).to_edge(UP)),
            run_time=1,
        )
        left_origin = LEFT * 2.8 + DOWN * 0.5
        right_origin = RIGHT * 2.0 + DOWN * 0.5
        panels = VGroup()
        boxes = []
        for origin, label in ((left_origin, "rotate, then move"), (right_origin, "move, then rotate")):
            panels.add(Line(origin, origin + RIGHT * 1.5, color=WHITE))
            panels.add(Line(origin, origin + UP * 1.5, color=WHITE))
            box = VGroup(
                Square(side_length=0.55, color=BLUE),
                Dot(origin + RIGHT * 0.22 + UP * 0.22, color=YELLOW, radius=0.045),
            ).shift(RIGHT * 0.7)
            boxes.append((box, origin))
            panels.add(Text(label, font_size=19).move_to(origin + DOWN * 1.0))
        self.play(Create(panels), FadeIn(boxes[0][0]), FadeIn(boxes[1][0]))
        first_box, first_origin = boxes[0]
        second_box, second_origin = boxes[1]
        self.play(Rotate(first_box, PI / 2, about_point=first_origin), run_time=1)
        self.play(first_box.animate.shift(RIGHT * 0.7), run_time=1)
        self.play(second_box.animate.shift(RIGHT * 0.7), run_time=1)
        self.play(Rotate(second_box, PI / 2, about_point=second_origin), run_time=1)
        first_center = first_box.get_center()
        second_center = second_box.get_center()
        difference = Arrow(first_center, second_center, color=RED, buff=0.1)
        self.play(GrowArrow(difference), run_time=1)
        caption = Text("rotate-then-move is not move-then-rotate", font_size=24).to_edge(UP, buff=0.8)
        self.play(Write(caption))
        self.wait(4)

        # Rotate a blue 3D frame about z and then x to show spatial rotations also depend on order.
        self.play(FadeOut(panels, first_box, second_box, difference, caption), run_time=1)
        self.play(Transform(title, Text("3D rotations do not commute", font_size=34).to_edge(UP)))
        axes = ThreeDAxes()
        frame = VGroup(
            Line(ORIGIN, RIGHT * 1.4, color=BLUE, stroke_width=8),
            Line(ORIGIN, UP * 1.4, color=BLUE, stroke_width=8),
            Line(ORIGIN, OUT * 1.4, color=BLUE, stroke_width=8),
        )
        self.set_camera_orientation(phi=65 * DEGREES, theta=-45 * DEGREES)
        self.play(Create(axes), Create(frame), run_time=2)
        rotation_z = np.array(
            [[0, -1, 0], [1, 0, 0], [0, 0, 1]], dtype=float
        )
        rotation_x = np.array(
            [[1, 0, 0], [0, 0, -1], [0, 1, 0]], dtype=float
        )
        self.play(ApplyMatrix(rotation_z, frame), run_time=2)
        self.play(ApplyMatrix(rotation_x, frame), run_time=2)
        self.wait(4)

        takeaway = Text("Takeaway: Pick a frame, then state it.", font_size=30, color=YELLOW)
        self.play(FadeOut(axes, frame), Write(takeaway), run_time=2)
        self.wait(6)
