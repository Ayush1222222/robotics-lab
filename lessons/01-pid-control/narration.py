import numpy as np

import sim


def _metrics():
    return {
        name: sim.response_metrics(*sim.simulate(gains))
        for name, gains in sim.GAIN_SETS.items()
    }


def _metric_sentence(name, metrics):
    overshoot, settling_time, steady_state_error = metrics
    overshoot_text = f"{overshoot:.1f} percent"
    settling_text = (
        f"{settling_time:.2f} seconds to settle"
        if settling_time is not None
        else "it does not settle within the simulated window"
    )
    error_text = f"{abs(np.rad2deg(steady_state_error)):.2f} degrees of final error"
    return (
        f"{name} overshoots by {overshoot_text}, {settling_text}, "
        f"and finishes with {error_text}."
    )


def lines():
    target = np.rad2deg(sim.TARGET)
    metrics = _metrics()
    p, pd, pid = (_metric_sentence(name, metrics[name]) for name in ("P", "PD", "PID"))
    return [
        {
            "id": "p1",
            "op": "hook",
            "prompt": 1,
            "say": (
                f"Here's a little puzzle. This robot joint has to swing up to {target:.0f} "
                "degrees and stop there. All you control is how hard the motor pushes. "
                "How hard should it push? Pause and think."
            ),
            "cap": f"Target: {target:.0f}°",
        },
        {
            "id": "p2",
            "op": "naive_attempt",
            "prompt": 0,
            "say": (
                "The obvious idea is a constant push. But a constant push has no idea where "
                "the arm is, so it sails past the target and keeps swinging, even when it "
                "should be slowing down."
            ),
            "cap": "A constant push cannot see the target",
        },
        {
            "id": "p3",
            "op": "idea",
            "prompt": 0,
            "say": (
                "Here's the trick. Measure the error, or how far we are from where we want to "
                "be, and let the push depend on it. Measure, compare, correct, and repeat. "
                "The controller can react to what the joint actually does. That loop is called "
                "feedback."
            ),
            "cap": "Measure → compare → correct → repeat",
        },
        {
            "id": "p4",
            "op": "P",
            "prompt": 0,
            "say": (
                "Pushing in proportion to the error is the P in PID. Far away, push hard. "
                "Close to the goal, push gently. The plot follows the real joint error over "
                "time. It changes sign as the arm swings past the target. But the arm arrives "
                "with speed, sails past, and swings back. A strong proportional push does not "
                "know when to brake."
            ),
            "cap": "P: push in proportion to the error",
        },
        {
            "id": "p5",
            "op": "D",
            "prompt": 0,
            "say": (
                "So we add a brake. D looks at how fast the error is changing, and pushes back "
                "when the arm is moving quickly. The swing is much calmer, and the joint "
                "settles instead of wobbling around the target. D responds to motion happening "
                "right now."
            ),
            "cap": "D: resist fast motion",
        },
        {
            "id": "p6",
            "op": "gravity",
            "prompt": 0,
            "say": (
                "But here's the catch. Gravity is always pulling the arm down, so with just P "
                "and D, the arm settles short of the target. That small error means a small "
                "proportional push, which cannot beat gravity. The joint can look steady and "
                "still be wrong."
            ),
            "cap": "Gravity leaves a steady offset",
        },
        {
            "id": "p7",
            "op": "I",
            "prompt": 0,
            "say": (
                "That's what the I is for. It adds up the leftover error over time, so even a "
                "tiny gap keeps growing the push until it is gone. Watch the offset shrink. "
                "P gets us moving, D calms the motion, and I works against a persistent load."
            ),
            "cap": "I: accumulate the leftover error",
        },
        {
            "id": "p8",
            "op": "numbers",
            "prompt": 0,
            "say": (
                f"Here are the measured results from the same simulated joint. {p} "
                f"{pd} {pid} Settling means entering and staying in the target band. P "
                "overshoots, PD calms the swing but leaves a gravity offset, and PID brings "
                "the final error close to zero."
            ),
            "cap": "Measured response: P · PD · PID",
        },
        {
            "id": "p9",
            "op": "windup",
            "prompt": 0,
            "say": (
                "One more trap. If the motor is already at full power, the I term keeps adding "
                "up. When the arm arrives, that stored push sends it flying past. Anti-windup "
                "stops adding to the integral when the motor is maxed out in the direction the "
                "error asks for. These traces compare the same motor with and without that fix."
            ),
            "cap": "Anti-windup stops the integral at saturation",
        },
        {
            "id": "p10",
            "op": "wrap",
            "prompt": 0,
            "say": (
                "No model of the world is perfect, so the controller keeps measuring and "
                "correcting. Close the loop. The same idea works well beyond robots: plans "
                "fail, so measure and correct."
            ),
            "cap": "Close the loop.",
        },
    ]
