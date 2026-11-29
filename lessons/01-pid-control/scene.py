import numpy as np
import manimgx as m
import mujoco
from narrated_scene import NarratedScene

import narration
import sim


class Video(NarratedScene):
    title = "PID control: making a robot joint hit its target"

    def build(self):
        target_angle = sim.TARGET
        pivot = np.array([-4.55, -1.15, 0.0])
        link_length = 1.55
        phase = m.ValueTracker(0)
        active = {"times": None, "angles": None, "label": ""}
        responses = {
            name: sim.simulate(gains)
            for name, gains in sim.GAIN_SETS.items()
        }
        sweep = narration.gain_sweep()

        def constant_push():
            model = mujoco.MjModel.from_xml_string(sim.MODEL_XML)
            model.opt.timestep = sim.DT
            data = mujoco.MjData(model)
            count = int(sim.DURATION / sim.DT)
            times = np.arange(count) * sim.DT
            angles = np.empty(count)
            torque = sim.GAIN_SETS["P"][0] * sim.TARGET / 10
            for index in range(count):
                data.ctrl[0] = torque
                mujoco.mj_step(model, data)
                angles[index] = data.qpos[0]
            return times, angles

        constant_response = constant_push()
        active["times"], active["angles"] = responses["P"]

        def angle_at(time):
            return float(np.interp(time, active["times"], active["angles"]))

        def endpoint(angle):
            return pivot + link_length * np.array([np.cos(angle), np.sin(angle), 0])

        # Keep the animated link, error arc, and readout tied to the active simulation.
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
            ).move_to([-4.0, 1.45, 0])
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
        joint = m.VGroup(target, pivot_dot, arm, error_arc, error_readout)

        graph_left, graph_bottom = 0.25, -1.45
        graph_width, graph_height = 5.65, 2.45

        def graph_point(time, error):
            x = graph_left + graph_width * time / sim.DURATION
            error_degrees = np.clip(np.rad2deg(error), -180, 180)
            y = graph_bottom + graph_height * (error_degrees + 180) / 360
            return np.array([x, y, 0])

        def response_trace(response, color, stroke_width=2.5):
            times, angles = response
            stride = max(1, len(times) // 180)
            indices = list(range(0, len(times), stride))
            if indices[-1] != len(times) - 1:
                indices.append(len(times) - 1)
            return m.VMobject(color=color, stroke_width=stroke_width).set_points_as_corners(
                [
                    graph_point(times[index], target_angle - angles[index])
                    for index in indices
                ]
            )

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
            graph_parts.extend(
                [
                    m.Line(
                        [x, graph_bottom - 0.06, 0],
                        [x, graph_bottom + 0.06, 0],
                        color=m.WHITE,
                    ),
                    m.Text(f"{tick_time:g}", font_size=20).move_to(
                        [x, graph_bottom - 0.24, 0]
                    ),
                ]
            )
        for tick_error in (-180, 0, 180):
            y = graph_bottom + graph_height * (tick_error + 180) / 360
            graph_parts.extend(
                [
                    m.Line(
                        [graph_left - 0.06, y, 0],
                        [graph_left + 0.06, y, 0],
                        color=m.WHITE,
                    ),
                    m.Text(str(tick_error), font_size=20).move_to(
                        [graph_left - 0.37, y, 0]
                    ),
                ]
            )
        graph_parts.extend(
            [
                m.Text("error (degrees)", font_size=20)
                .rotate(m.PI / 2)
                .move_to([graph_left - 0.76, graph_bottom + graph_height / 2, 0]),
                m.Text("time (seconds)", font_size=20).move_to(
                    [graph_left + graph_width / 2, graph_bottom - 0.52, 0]
                ),
                m.Text("Error over time", font_size=22, color=m.WHITE).move_to(
                    [graph_left + graph_width / 2, graph_bottom + graph_height + 0.25, 0]
                ),
            ]
        )
        graph = m.VGroup(*graph_parts)
        live_trace = m.always_redraw(
            lambda: response_trace(
                (
                    active["times"][: max(2, int(phase.get_value() / sim.DT) + 1)],
                    active["angles"][: max(2, int(phase.get_value() / sim.DT) + 1)],
                ),
                m.RED,
                3,
            )
        )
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
        section_label = m.always_redraw(
            lambda: m.Text(active["label"], color=m.YELLOW, font_size=22)
            .scale(min(1, 5.8 / max(m.Text(active["label"], font_size=22).width, 0.1)))
            .move_to([-4.0, 2.1, 0])
        )

        def select(response, label):
            active["times"], active["angles"] = response
            active["label"] = label
            phase.set_value(0)

        def play_response(line_id, response, label, *extra):
            select(response, label)
            self.line(
                line_id,
                *extra,
                phase.animate.set_value(sim.DURATION),
            )

        colors = (m.BLUE, m.GREEN, m.RED, m.YELLOW, m.WHITE)
        sweep_traces = m.VGroup(
            *[
                response_trace(response, colors[index], 2.4)
                for index, response in enumerate(sweep.values())
            ]
        )
        sweep_legend = m.VGroup(
            *[
                m.Text(f"Kp = {gain:g}", color=colors[index], font_size=20)
                .move_to([5.0, 2.7 - 0.27 * index, 0])
                for index, gain in enumerate(sweep)
            ]
        )

        self.play(
            m.Create(target),
            m.FadeIn(pivot_dot),
            m.Create(arm),
            run_time=1.5,
        )
        select(sweep[150.0], "Cold open: high gain")
        self.line(
            "p1",
            m.FadeIn(error_arc, error_readout, section_label),
            phase.animate.set_value(sim.DURATION),
        )

        select(responses["P"], "The target is fixed; the joint must move")
        self.line("p2", phase.animate.set_value(0.7))

        fixed_push = m.Arrow(
            pivot + np.array([-0.7, -0.35, 0]),
            pivot + np.array([-0.7, 0.65, 0]),
            color=m.GREEN,
            buff=0,
            stroke_width=5,
        )
        play_response(
            "p3",
            constant_response,
            "A constant torque cannot see position",
            m.FadeIn(fixed_push),
        )
        self.line("p4", phase.animate.set_value(1.0))

        play_response("p5", responses["P"], "Error: target minus measured position")
        self.line("p6", phase.animate.set_value(sim.DURATION * 0.55))

        self.line(
            "p7",
            m.FadeIn(correction),
            phase.animate.set_value(sim.DURATION),
        )
        self.line(
            "p8",
            m.Create(graph),
            m.FadeIn(sweep_traces, sweep_legend, graph_dot),
            phase.animate.set_value(sim.DURATION),
        )
        for line_id, gain in zip(("p9", "p10", "p11", "p12"), list(sweep)[:4]):
            play_response(
                line_id,
                sweep[gain],
                f"Measured response at Kp = {gain:g}",
            )
        play_response(
            "p13",
            sweep[150.0],
            "Computed high-gain instability",
        )

        play_response(
            "p14",
            sweep[3.0],
            "Cruise control: speed error becomes throttle",
            m.FadeOut(sweep_traces, sweep_legend),
        )
        hill = m.Line(
            [-1.4, 1.0, 0],
            [-0.1, 1.65, 0],
            color=m.WHITE,
            stroke_width=4,
        )
        car = m.RoundedRectangle(width=0.8, height=0.35, color=m.BLUE).move_to(
            [-0.9, 1.35, 0]
        )
        self.line(
            "p15",
            m.Create(hill),
            m.FadeIn(car),
            phase.animate.set_value(sim.DURATION),
        )

        shower_label = m.Text(
            "handle moves → water responds later", font_size=22, color=m.BLUE
        ).move_to([2.7, 1.8, 0])
        shower = m.VGroup(
            m.Line([1.2, 1.3, 0], [1.8, 1.3, 0], color=m.WHITE, stroke_width=4),
            m.Line([1.8, 1.3, 0], [1.8, 0.8, 0], color=m.WHITE, stroke_width=4),
            m.Dot([2.0, 0.65, 0], color=m.BLUE),
            m.Dot([2.25, 0.45, 0], color=m.BLUE),
            m.Dot([2.5, 0.25, 0], color=m.BLUE),
        )
        self.line(
            "p16",
            m.FadeOut(hill, car),
            m.FadeIn(shower_label, shower),
            phase.animate.set_value(sim.DURATION * 0.6),
        )

        brake = m.Arrow(
            pivot + np.array([0.6, 0.4, 0]),
            pivot + np.array([0.6, 1.0, 0]),
            color=m.GREEN,
            buff=0,
            stroke_width=5,
        )
        self.line(
            "p17",
            m.FadeOut(shower_label, shower),
            m.FadeIn(brake),
            phase.animate.set_value(sim.DURATION * 0.6),
        )

        play_response(
            "p18",
            responses["PD"],
            "PD: position correction plus motion damping",
        )
        self.line("p19", phase.animate.set_value(sim.DURATION))

        gravity = m.Arrow(
            pivot + np.array([-1.0, 1.05, 0]),
            pivot + np.array([-1.0, 0.35, 0]),
            color=m.WHITE,
            buff=0,
            stroke_width=4,
        )
        play_response(
            "p20",
            responses["PD"],
            "Gravity leaves a steady error",
            m.GrowArrow(gravity),
        )

        positive_errors = np.maximum(0, target_angle - responses["PD"][1])
        area_indices = np.linspace(0, len(positive_errors) - 1, 80, dtype=int)
        area_points = [
            graph_point(responses["PD"][0][index], positive_errors[index])
            for index in area_indices
        ]
        area = m.Polygon(
            *(
                [graph_point(0, 0)]
                + area_points
                + [graph_point(sim.DURATION, 0)]
            ),
            color=m.GREEN,
            fill_opacity=0.2,
            stroke_width=0,
        )
        self.line(
            "p21",
            m.FadeOut(gravity),
            m.FadeIn(area),
            phase.animate.set_value(sim.DURATION),
        )
        play_response("p22", responses["PID"], "PID: the persistent offset fades")

        equation = m.Text("u = Kp × e", font_size=26, color=m.GREEN).move_to(
            [2.7, 2.0, 0]
        )
        self.line("p23", m.Write(equation), phase.animate.set_value(sim.DURATION))
        next_equation = m.Text("u = Kp × e + Ki × ∫e dt", font_size=26, color=m.GREEN).move_to(
            [2.7, 2.0, 0]
        )
        self.line(
            "p24",
            m.Transform(equation, next_equation),
            phase.animate.set_value(sim.DURATION),
        )
        full_equation = m.Text(
            "u = Kp × e + Ki × ∫e dt + Kd × de/dt",
            font_size=25,
            color=m.GREEN,
        ).move_to([2.7, 2.0, 0])
        self.line(
            "p25",
            m.Transform(equation, full_equation),
            phase.animate.set_value(sim.DURATION),
        )
        self.line("p26", phase.animate.set_value(sim.DURATION))

        stretch_gains = (12.0, 10.0, 1.6)
        torque_limit = 2.0
        wound_times, wound_angles = sim.simulate(stretch_gains, torque_limit=torque_limit)
        clamped_times, clamped_angles = sim.simulate(
            stretch_gains, torque_limit=torque_limit, anti_windup=True
        )
        wound_label = m.Text(
            f"Unclamped peak: {np.rad2deg(np.max(wound_angles)):.1f}°",
            color=m.RED,
            font_size=22,
        ).move_to([2.7, 1.8, 0])
        clamped_label = m.Text(
            f"Anti-windup peak: {np.rad2deg(np.max(clamped_angles)):.1f}°",
            color=m.GREEN,
            font_size=22,
        ).move_to([2.7, 1.2, 0])
        play_response(
            "p27",
            (wound_times, wound_angles),
            "Integral windup: requested torque is saturated",
            m.FadeOut(area, equation, graph, sweep_traces, sweep_legend, live_trace, graph_dot),
            m.FadeIn(wound_label),
        )
        play_response(
            "p28",
            (clamped_times, clamped_angles),
            "Conditional integration avoids a stored backlog",
            m.FadeIn(clamped_label),
        )

        # Compare raw and smoothed derivatives of the simulated PID position signal.
        noise_times, noise_angles = responses["PID"]
        sensor_noise = 0.005 * np.sin(2 * np.pi * 40 * noise_times)
        raw_derivative = np.gradient(noise_angles + sensor_noise, sim.DT)
        kernel = np.ones(21) / 21
        filtered_derivative = np.convolve(raw_derivative, kernel, mode="same")
        sample_indices = np.linspace(0, len(noise_times) - 1, 150, dtype=int)
        derivative_scale = max(np.percentile(np.abs(raw_derivative), 90), 0.1)

        def derivative_trace(values, color):
            return m.VMobject(color=color, stroke_width=2.5).set_points_as_corners(
                [
                    [
                        graph_left
                        + graph_width * noise_times[index] / sim.DURATION,
                        0.25
                        + 0.45 * np.clip(values[index] / derivative_scale, -1, 1),
                        0,
                    ]
                    for index in sample_indices
                ]
            )

        noise_visual = m.VGroup(
            derivative_trace(raw_derivative, m.RED),
            derivative_trace(filtered_derivative, m.GREEN),
            m.Text("raw D", color=m.RED, font_size=20).move_to([1.2, 0.9, 0]),
            m.Text("filtered D", color=m.GREEN, font_size=20).move_to([2.5, 0.9, 0]),
        )
        self.line(
            "p29",
            m.FadeOut(wound_label, clamped_label),
            m.FadeIn(noise_visual),
            phase.animate.set_value(sim.DURATION),
        )

        tuning_steps = m.Text(
            "P: raise, then back off  →  add D  →  add a little I",
            font_size=23,
            color=m.GREEN,
        ).move_to([2.7, 1.9, 0])
        play_response(
            "p30",
            responses["PID"],
            "Tune P, then D, then I",
            m.FadeOut(noise_visual),
            m.FadeIn(tuning_steps),
        )
        mistake_labels = m.VGroup(
            m.Text("large gain ≠ always better", font_size=21, color=m.RED),
            m.Text("quiet ≠ at target", font_size=21, color=m.YELLOW),
            m.Text("check noise, delay, and saturation", font_size=21, color=m.WHITE),
        ).arrange(m.DOWN, aligned_edge=m.LEFT, buff=0.2).move_to([2.7, 1.2, 0])
        self.line(
            "p31",
            m.FadeIn(mistake_labels),
            m.FadeOut(tuning_steps),
            phase.animate.set_value(sim.DURATION),
        )

        metric_rows = []
        for name, (times, angles) in responses.items():
            overshoot, settling_time, steady_error = sim.response_metrics(times, angles)
            settling = f"{settling_time:.2f} s" if settling_time is not None else "not settled"
            metric_rows.append(
                m.Text(
                    f"{name}: {overshoot:.1f}% | {settling} | "
                    f"{abs(np.rad2deg(steady_error)):.2f}° error",
                    font_size=21,
                )
            )
        metric_table = m.VGroup(
            m.Text("Measured joint response", color=m.YELLOW, font_size=24),
            *metric_rows,
        ).arrange(m.DOWN, aligned_edge=m.LEFT, buff=0.22).move_to([2.7, 1.0, 0])
        self.line(
            "p32",
            m.FadeOut(mistake_labels, graph, sweep_traces, sweep_legend, live_trace, graph_dot),
            m.FadeIn(metric_table),
            phase.animate.set_value(sim.DURATION),
        )
        self.line("p33", phase.animate.set_value(sim.DURATION * 0.4))
        self.line(
            "p34",
            m.FadeOut(
                metric_table,
                joint,
                fixed_push,
                correction,
                brake,
                live_trace,
                graph_dot,
                section_label,
            ),
            m.Write(m.Text("Close the loop.", color=m.YELLOW, font_size=36)),
        )
