import numpy as np
import manimgx as m
import mujoco
from narrated_scene import NarratedScene

import sim


class Video(NarratedScene):
    title = "PID control: making a robot joint hit its target"

    def build(self):
        target_angle = sim.TARGET
        pivot = np.array([-4.55, -1.15, 0.0])
        link_length = 1.75
        phase = m.ValueTracker(0)
        active = {"times": None, "angles": None}

        # A constant motor torque gives the naive attempt its real, uncontrolled trajectory.
        def constant_push():
            model = mujoco.MjModel.from_xml_string(sim.MODEL_XML)
            model.opt.timestep = sim.DT
            data = mujoco.MjData(model)
            count = int(sim.DURATION / sim.DT)
            times = np.arange(count) * sim.DT
            angles = np.empty(count)
            for index in range(count):
                data.ctrl[0] = 1.2
                mujoco.mj_step(model, data)
                angles[index] = data.qpos[0]
            return times, angles

        constant_times, constant_angles = constant_push()
        responses = {
            name: sim.simulate(gains)
            for name, gains in sim.GAIN_SETS.items()
        }
        active["times"], active["angles"] = responses["P"]

        def angle_at(time):
            return float(np.interp(time, active["times"], active["angles"]))

        def endpoint(angle):
            return pivot + link_length * np.array([np.cos(angle), np.sin(angle), 0])

        # Keep the arm, error arc, and readout tied to the active MuJoCo trajectory.
        arm = m.always_redraw(
            lambda: m.Line(
                pivot,
                endpoint(angle_at(phase.get_value())),
                color=m.BLUE,
                stroke_width=9,
            )
        )
        error_arc = m.always_redraw(
            lambda: m.Arc(
                radius=0.56,
                start_angle=angle_at(phase.get_value()),
                angle=target_angle - angle_at(phase.get_value()),
                arc_center=pivot,
                color=m.RED,
                stroke_width=5,
            )
        )
        error_readout = m.always_redraw(
            lambda: m.Text(
                f"error: {np.rad2deg(target_angle - angle_at(phase.get_value())):.1f}°",
                color=m.RED,
                font_size=22,
            ).move_to(pivot + np.array([0.95, 0.82, 0]))
        )
        correction = m.always_redraw(
            lambda: m.Arrow(
                pivot + np.array([-0.65, 0.0, 0]),
                pivot
                + np.array(
                    [
                        -0.65,
                        0.3
                        + 0.62
                        * min(
                            abs(target_angle - angle_at(phase.get_value())) / target_angle,
                            1,
                        ),
                        0,
                    ]
                ),
                color=m.GREEN,
                buff=0,
                stroke_width=5,
            )
        )
        pivot_dot = m.Dot(pivot, color=m.WHITE)
        target = m.DashedLine(
            pivot,
            pivot + np.array([0, link_length, 0]),
            color=m.YELLOW,
            stroke_width=4,
        )
        target_label = m.Text("target", color=m.YELLOW, font_size=21).move_to(
            pivot + np.array([0.62, 1.52, 0])
        )
        joint = m.VGroup(target, target_label, pivot_dot, arm, error_arc, error_readout)

        # Draw a labeled error-versus-time plot from the proportional run.
        graph_left = 0.42
        graph_bottom = -1.65
        graph_width = 5.55
        graph_height = 2.7

        def graph_point(time, error):
            x = graph_left + graph_width * time / sim.DURATION
            y = graph_bottom + graph_height * (
                (np.rad2deg(error) + 90) / 180
            )
            return np.array([x, y, 0])

        p_times, p_angles = responses["P"]
        p_errors = target_angle - p_angles
        graph_parts = [
            m.Line(
                [graph_left, graph_bottom, 0],
                [graph_left + graph_width, graph_bottom, 0],
                color=m.WHITE,
            ),
            m.Line(
                [graph_left, graph_bottom, 0],
                [graph_left, graph_bottom + graph_height, 0],
                color=m.WHITE,
            ),
        ]
        for tick_time in np.linspace(0, sim.DURATION, 4):
            x = graph_left + graph_width * tick_time / sim.DURATION
            graph_parts.append(
                m.Line([x, graph_bottom - 0.07, 0], [x, graph_bottom + 0.07, 0], color=m.WHITE)
            )
            graph_parts.append(
                m.Text(f"{tick_time:g}", font_size=20).move_to([x, graph_bottom - 0.25, 0])
            )
        for tick_error in (-90, 0, 90):
            y = graph_bottom + graph_height * (tick_error + 90) / 180
            graph_parts.append(
                m.Line([graph_left - 0.07, y, 0], [graph_left + 0.07, y, 0], color=m.WHITE)
            )
            graph_parts.append(
                m.Text(str(tick_error), font_size=20).move_to([graph_left - 0.33, y, 0])
            )
        graph_parts.extend(
            [
                m.Text("error (degrees)", font_size=20).rotate(m.PI / 2).move_to(
                    [graph_left - 0.72, graph_bottom + graph_height / 2, 0]
                ),
                m.Text("time (seconds)", font_size=20).move_to(
                    [graph_left + graph_width / 2, graph_bottom - 0.56, 0]
                ),
            ]
        )
        error_trace = m.VMobject(color=m.RED, stroke_width=3).set_points_as_corners(
            [graph_point(time, error) for time, error in zip(p_times, p_errors)]
        )
        graph = m.VGroup(*graph_parts)
        graph_dot = m.always_redraw(
            lambda: m.Dot(
                graph_point(
                    phase.get_value(),
                    target_angle - angle_at(phase.get_value()),
                ),
                color=m.YELLOW,
                radius=0.06,
            )
        )

        self.play(
            m.Create(target),
            m.FadeIn(target_label, pivot_dot),
            m.Create(arm),
            run_time=1.5,
        )
        self.line(
            "p1",
            m.FadeIn(error_arc),
            m.FadeIn(error_readout),
        )

        active["times"], active["angles"] = constant_times, constant_angles
        phase.set_value(0)
        fixed_push = m.Arrow(
            pivot + np.array([-0.7, -0.35, 0]),
            pivot + np.array([-0.7, 0.65, 0]),
            color=m.GREEN,
            buff=0,
            stroke_width=5,
        )
        self.line(
            "p2",
            m.FadeOut(error_arc, error_readout),
            m.FadeIn(fixed_push),
            phase.animate.set_value(1.5),
        )

        active["times"], active["angles"] = responses["P"]
        phase.set_value(0)
        self.line(
            "p3",
            m.FadeOut(fixed_push),
            m.FadeIn(error_arc, error_readout, correction),
            phase.animate.set_value(0.35),
        )

        phase.set_value(0)
        self.line(
            "p4",
            m.Create(graph),
            m.Create(error_trace),
            m.FadeIn(graph_dot),
            phase.animate.set_value(sim.DURATION),
        )

        active["times"], active["angles"] = responses["PD"]
        phase.set_value(0)
        self.line("p5", phase.animate.set_value(sim.DURATION))

        phase.set_value(0)
        gravity = m.Arrow(
            pivot + np.array([-1.0, 1.05, 0]),
            pivot + np.array([-1.0, 0.35, 0]),
            color=m.WHITE,
            buff=0,
            stroke_width=4,
        )
        self.line(
            "p6",
            m.GrowArrow(gravity),
            phase.animate.set_value(sim.DURATION),
        )

        active["times"], active["angles"] = responses["PID"]
        phase.set_value(0)
        self.line(
            "p7",
            m.FadeOut(gravity),
            phase.animate.set_value(sim.DURATION),
        )

        # Make each comparison row directly from the simulation's response_metrics output.
        table_rows = []
        for name, (times, angles) in responses.items():
            overshoot, settling_time, steady_error = sim.response_metrics(times, angles)
            settling = f"{settling_time:.2f} s" if settling_time is not None else "not settled"
            row = (
                f"{name}: {overshoot:.1f}%  |  {settling}  |  "
                f"{abs(np.rad2deg(steady_error)):.2f}°"
            )
            table_rows.append(m.Text(row, font_size=21))
        table = m.VGroup(
            m.Text("Overshoot | settling time | final error", font_size=21),
            *table_rows,
        ).arrange(m.DOWN, aligned_edge=m.LEFT, buff=0.22).move_to([2.9, 1.0, 0])
        table_title = m.Text("Measured response", font_size=23, color=m.YELLOW).next_to(
            table, m.UP, buff=0.18
        )
        self.line(
            "p8",
            m.FadeOut(graph, error_trace, graph_dot),
            m.FadeIn(table_title),
            m.FadeIn(table),
        )

        # Compare actual saturated PID runs before and after conditional anti-windup.
        stretch_gains = (12.0, 10.0, 1.6)
        torque_limit = 2.0
        wound_times, wound_angles = sim.simulate(stretch_gains, torque_limit=torque_limit)
        clamped_times, clamped_angles = sim.simulate(
            stretch_gains, torque_limit=torque_limit, anti_windup=True
        )
        table_label = m.Text(
            f"Unclamped peak: {np.rad2deg(np.max(wound_angles)):.1f}°",
            color=m.RED,
            font_size=22,
        ).move_to([2.9, 1.0, 0])
        clamped_label = m.Text(
            f"Anti-windup peak: {np.rad2deg(np.max(clamped_angles)):.1f}°",
            color=m.GREEN,
            font_size=22,
        ).move_to([2.9, 0.35, 0])
        active["times"], active["angles"] = wound_times, wound_angles
        phase.set_value(0)
        self.line(
            "p9",
            m.FadeOut(table_title, table),
            m.FadeIn(table_label, clamped_label),
            phase.animate.set_value(sim.DURATION),
        )

        self.line(
            "p10",
            m.FadeOut(table_label, clamped_label, joint),
            m.Write(m.Text("Close the loop.", color=m.YELLOW, font_size=36)),
        )
