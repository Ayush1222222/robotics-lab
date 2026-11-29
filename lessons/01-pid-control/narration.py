import numpy as np

import sim


def _metrics():
    return {
        name: sim.response_metrics(*sim.simulate(gains))
        for name, gains in sim.GAIN_SETS.items()
    }


def _metric_sentence(name, metrics):
    overshoot, settling_time, steady_state_error = metrics
    settling = (
        f"{settling_time:.2f} seconds to settle"
        if settling_time is not None
        else "it does not settle within the simulated window"
    )
    return (
        f"{name} overshoots by {overshoot:.1f} percent, {settling}, "
        f"and finishes with {abs(np.rad2deg(steady_state_error)):.2f} degrees of error."
    )


def gain_sweep():
    reference = sim.GAIN_SETS["P"][0]
    requested_gains = np.array([1.0, 3.0, 10.0, 30.0, 150.0])
    return {
        float(reference * gain / reference): sim.simulate((float(gain), 0.0, 0.0))
        for gain in requested_gains
    }


def _gain_sentence(gain, response):
    times, angles = response
    overshoot, settling_time, _ = sim.response_metrics(times, angles)
    peak = np.rad2deg(np.max(angles))
    settling = (
        f"it enters the target band after {settling_time:.2f} seconds"
        if settling_time is not None
        else "it is still outside the target band at the end"
    )
    return (
        f"At a proportional gain of {gain:g}, the simulated joint peaks at "
        f"{peak:.1f} degrees, overshoots by {overshoot:.1f} percent, and {settling}."
    )


def lines():
    target = np.rad2deg(sim.TARGET)
    metrics = _metrics()
    p, pd, pid = (_metric_sentence(name, metrics[name]) for name in ("P", "PD", "PID"))
    sweep = gain_sweep()
    gain_labels = tuple(f"{gain:g}" for gain in sweep)
    gain_details = tuple(_gain_sentence(gain, response) for gain, response in sweep.items())
    return [
        {
            "id": "p1",
            "op": "cold_open",
            "prompt": 0,
            "say": (
                "Picture a robot arm carrying a glass panel. Near the workbench, its joint "
                "starts to shake. Each correction arrives too strongly and too late, so the "
                "arm rocks past its goal and back again. That can ruin a part or loosen a tool, "
                "even when the motor is healthy. Often the problem is how we choose the push."
            ),
            "cap": "When a correction makes the wobble worse",
        },
        {
            "id": "p2",
            "op": "hook",
            "prompt": 1,
            "say": (
                f"This joint starts at rest and needs to reach {target:.0f} degrees, then stay "
                "there against gravity. We can command only motor torque. Push gently and it "
                "may crawl; push hard and it may overshoot. Before I show a controller, pause "
                "and decide what information the motor should use for its next push."
            ),
            "cap": f"Joint target: {target:.0f}° — what should the motor measure?",
        },
        {
            "id": "p3",
            "op": "naive_attempt",
            "prompt": 0,
            "say": (
                "Try the simplest answer: hold one constant push. The MuJoCo joint moves under "
                "that torque, inertia, and gravity. At first it rises, then passes the dashed "
                "goal while the same push keeps adding energy. Without looking at the arm, the "
                "motor cannot know whether it is far away, nearly there, or already past."
            ),
            "cap": "Constant torque: the arm moves, the command does not",
        },
        {
            "id": "p4",
            "op": "discover",
            "prompt": 1,
            "say": (
                "What is missing? We need a measurement that changes with the arm and reverses "
                "when it crosses the goal. Compare the measured angle with the requested one: "
                "how much gap remains? What would you call that gap? The sign of this comparison "
                "will tell us which way to push. A useful controller begins with that evidence, "
                "not a clever prediction."
            ),
            "cap": "What single measurement tells us which way to correct?",
        },
        {
            "id": "p5",
            "op": "idea",
            "prompt": 0,
            "say": (
                "That gap is the error: target angle minus measured angle. The red arc shows "
                "it. Below the target, the error is positive; after crossing, its sign reverses. "
                "Now the motor has a meaningful signal. Measure the state, compare it with the "
                "goal, correct, and measure again. This repeated loop is feedback exactly, "
                "not a one-time command."
            ),
            "cap": "Error = target minus measured position",
        },
        {
            "id": "p6",
            "op": "sign",
            "prompt": 0,
            "say": (
                "The sign matters: error tells us both how far and which way to correct. Before "
                "the target, drive upward; after crossing, oppose the motion instead of pushing "
                "on. Watch the red error change continuously as the blue arm follows the joint. "
                "The target stays fixed while the measured state moves in the plot, frame by frame."
            ),
            "cap": "The error changes sign when the joint crosses its goal",
        },
        {
            "id": "p7",
            "op": "P",
            "prompt": 0,
            "say": (
                "Now name the idea: let the push grow with the error. A large gap asks for "
                "strong torque; a small one asks for a gentle push. That is proportional "
                "action, the P in PID. The green arrow follows the measured gap, unlike a "
                "constant command. The controller is reacting to the present position."
            ),
            "cap": "P: make the push proportional to the gap",
        },
        {
            "id": "p8",
            "op": "gain_sweep",
            "prompt": 0,
            "say": (
                f"Sweep the proportional gain through {', '.join(gain_labels[:-1])}, and "
                f"{gain_labels[-1]}. Each trace comes from the same simulator with only that "
                "gain changed. More gain makes the joint chase the target urgently, but can "
                "also add energy. Watch the arm and error plot: faster is not always better. "
                "The zero line marks the moment the joint reaches its target."
            ),
            "cap": f"Same plant, P gains: {', '.join(gain_labels)}",
        },
        {
            "id": "p9",
            "op": "gain_low",
            "prompt": 0,
            "say": (
                f"{gain_details[0]} The blue link climbs slowly, leaving a large error. The "
                "controller asks for too little torque for the current gap. Its calm response "
                "is partly just caution; avoiding overshoot alone does not mean success."
            ),
            "cap": f"P gain {gain_labels[0]}: gentle, but sluggish",
        },
        {
            "id": "p10",
            "op": "gain_mid",
            "prompt": 0,
            "say": (
                f"Now look at the next gain. {gain_details[1]} The joint moves sooner, but may "
                "carry more speed toward the goal. Tuning is a tradeoff, not a contest to make "
                "the gain large. We need enough authority against gravity without making every "
                "small error demand an aggressive response."
            ),
            "cap": f"P gain {gain_labels[1]}: more authority, more momentum",
        },
        {
            "id": "p11",
            "op": "gain_high",
            "prompt": 0,
            "say": (
                f"At the next gain, the response swings beyond the goal. {gain_details[2]} "
                "Position tells the controller where the joint is, but not how quickly it is "
                "moving. It keeps asking for correction even after momentum builds. The "
                "overshoot shows that position alone cannot tell us when to brake."
            ),
            "cap": f"P gain {gain_labels[2]}: overshoot reveals missing velocity information",
        },
        {
            "id": "p12",
            "op": "gain_extreme",
            "prompt": 0,
            "say": (
                f"At the upper end of the requested sweep, gain {gain_labels[3]} rings strongly. "
                f"{gain_details[3]} This undelayed model has not yet shown instability. Real "
                "robots add sensor delay, flexible links, and torque limits; those can turn "
                "ringing into instability. We should distinguish what the model actually shows."
            ),
            "cap": f"P gain {gain_labels[3]}: strong ringing; real delays matter",
        },
        {
            "id": "p13",
            "op": "gain_read",
            "prompt": 0,
            "say": (
                f"To see a genuinely unstable numerical response, extend the sweep beyond those "
                f"four settings. {gain_details[-1]} At this extreme, the simulated motion grows "
                "rather than settling. Do not copy that gain; it is a boundary demonstration. "
                "The exact threshold depends on the discrete model, and real delay or flexibility "
                "can make trouble begin much earlier."
            ),
            "cap": "Gain is a response strength, not a universal setting",
        },
        {
            "id": "p14",
            "op": "cruise_p",
            "prompt": 0,
            "say": (
                "Transfer the idea to cruise control on a hill. The controller compares target "
                "speed with measured speed. P presses the accelerator harder when the car falls "
                "farther below the goal; as it recovers, the error and push shrink. The "
                "feedback loop is the same, even though the actuator differs at the desired road speed."
            ),
            "cap": "Cruise control: speed error becomes throttle",
        },
        {
            "id": "p15",
            "op": "cruise_i",
            "prompt": 0,
            "say": (
                "The hill is a persistent load, like gravity on the arm. P may settle with the "
                "car below its requested speed, because that remaining error creates the extra "
                "throttle needed to climb. Integral action accumulates the shortfall and adds "
                "throttle until the target is maintained. That is the same leftover-error "
                "problem we saw at the joint."
            ),
            "cap": "A hill is a persistent load, like gravity on the joint",
        },
        {
            "id": "p16",
            "op": "shower",
            "prompt": 0,
            "say": (
                "A shower illustrates delay. You turn the handle, wait for water to travel "
                "through the pipes, then feel the result. Keep turning while you wait and you "
                "may overshoot from cold to hot. The feedback arrives late, so a strong "
                "correction can hurt before the system shows its response. That delay explains "
                "why careful adjustment matters."
            ),
            "cap": "Shower control: the water responds after a delay",
        },
        {
            "id": "p17",
            "op": "derivative",
            "prompt": 0,
            "say": (
                "We need another clue: how quickly is the gap changing? If the arm moves fast "
                "toward the goal, brake before it crosses. Derivative action responds to the "
                "error's slope. Here, joint velocity supplies that clue, opposing fast motion "
                "before a large error appears on the other side. The brake scales with speed."
            ),
            "cap": "D: use the rate of change as a brake",
        },
        {
            "id": "p18",
            "op": "D_trace",
            "prompt": 0,
            "say": (
                "Compare P with PD on the same joint. P pulls toward the target; D resists fast "
                "motion as the joint approaches. The PD trace swings less. D acts like a brake: "
                "it shapes motion but does not erase position error by itself. That distinction "
                "will matter when we look at gravity in this example, with the same target."
            ),
            "cap": "PD: position correction plus motion damping",
        },
        {
            "id": "p19",
            "op": "mid_recap",
            "prompt": 0,
            "say": (
                "Recap: error tells us the gap, P turns it into a push, and D notices how fast "
                "that gap changes. Together they calm the motion. But calm does not mean "
                "accurate: gravity still applies torque after the arm seems to stop. Next we "
                "need a term that remembers the persistent mismatch in this example, over time."
            ),
            "cap": "So far: P moves; D damps",
        },
        {
            "id": "p20",
            "op": "gravity",
            "prompt": 0,
            "say": (
                "The PD run settles short, leaving a visible gap. The proportional correction "
                "is small because the error is small, yet gravity keeps pulling down. The "
                "motor needs torque just to hold the arm up, so a steady-looking joint can "
                "still have a steady position error. This is the reason to add integral action."
            ),
            "cap": "PD holds steady, but gravity leaves an offset",
        },
        {
            "id": "p21",
            "op": "integral",
            "prompt": 0,
            "say": (
                "Add a running total of error over time. If the joint stays short, each moment "
                "adds to that total: the integral term. Imagine the area under the error curve. "
                "A small error matters if it lasts, gradually building torque to balance "
                "gravity. The accumulated quantity grows only while an error persists over time, "
                "not merely while it is large."
            ),
            "cap": "I: accumulate the area under persistent error",
        },
        {
            "id": "p22",
            "op": "integral_trace",
            "prompt": 0,
            "say": (
                "Add accumulated correction and watch the same joint. The offset shrinks "
                "because the controller remembers it has been below target. This helps cancel "
                "steady loads without a position gap. But memory creates a new failure when "
                "the actuator cannot obey. We will examine that limit when the motor cannot keep "
                "up under these conditions."
            ),
            "cap": "PID: the persistent offset fades",
        },
        {
            "id": "p23",
            "op": "math_p",
            "prompt": 0,
            "say": (
                "Build the equation one term at a time. The letter e means target minus "
                "measured state. Multiply it by gain K P to get the immediate proportional "
                "torque. If the gap doubles, this part of the command doubles too, until the "
                "motor saturates. The symbol names the green arrow, not a separate sensor in this model."
            ),
            "cap": "First term: K P times error",
        },
        {
            "id": "p24",
            "op": "math_i",
            "prompt": 0,
            "say": (
                "Next add accumulated error. The integral means adding small pieces of error "
                "across time; a digital controller uses a running sum scaled by its time step. "
                "K I sets how strongly memory affects torque. A persistent small error can "
                "build a useful correction, but an aggressive gain can outrun the motor in this model."
            ),
            "cap": "Second term: K I times accumulated error",
        },
        {
            "id": "p25",
            "op": "math_d",
            "prompt": 0,
            "say": (
                "Finally add the derivative: the error's slope, or how quickly the gap opens "
                "or closes. K D scales that rate into damping torque. With a fixed target, "
                "joint velocity gives the same braking clue. Each term answers a different "
                "question about the state, and all act on the same motor when the target is fixed."
            ),
            "cap": "Third term: K D times error slope",
        },
        {
            "id": "p26",
            "op": "formula",
            "prompt": 0,
            "say": (
                "Together: u equals K P times e, plus K I times the integral of e, plus K D "
                "times the derivative of e. U is requested motor torque. The gains shape the "
                "response, while measurements determine each next command. Use the equation "
                "as a map, not a substitute for observing the system."
            ),
            "cap": "u = Kp e + Ki ∫e dt + Kd de/dt",
        },
        {
            "id": "p27",
            "op": "windup",
            "prompt": 0,
            "say": (
                "The motor has a maximum torque. If the command exceeds it, the actuator stays "
                "at its limit while a naive integrator keeps accumulating error. The stored "
                "correction grows as the arm struggles to move, then drives it past the goal. "
                "That is integral windup: memory grows while the motor is maxed out."
            ),
            "cap": "Windup: the integral grows while torque is saturated",
        },
        {
            "id": "p28",
            "op": "anti_windup",
            "prompt": 0,
            "say": (
                "The saturated PID comparison shows ordinary integration and conditional "
                "anti-windup. In the protected run, integration stops when the command would "
                "push farther into saturation. The motor is not stronger; it simply avoids "
                "storing a huge backlog. Compare the measured peaks beside the trajectories. "
                "The clamp protects the response, not the motor's physical torque limit."
            ),
            "cap": "Conditional integration limits the stored backlog",
        },
        {
            "id": "p29",
            "op": "derivative_noise",
            "prompt": 0,
            "say": (
                "D has a trap: it reacts to rapid changes, including sensor noise. Tiny "
                "position jitter can become a sharp torque spike when we take a slope. A "
                "practical controller filters the measurement or derivative, trading some "
                "delay for less noise. Too much filtering weakens the brake, so compare both "
                "the raw and filtered signal."
            ),
            "cap": "Derivative action can amplify sensor noise",
        },
        {
            "id": "p30",
            "op": "tuning",
            "prompt": 0,
            "say": (
                "For hand tuning, start with integral action off. Raise P until the joint moves "
                "promptly, then back away when it oscillates. Add D to calm the approach. Only "
                "after motion is controlled, add a little I to remove steady offset. Change "
                "one gain at a time and compare measured traces under the same load."
            ),
            "cap": "Tune P, then D, then a little I",
        },
        {
            "id": "p31",
            "op": "common_mistakes",
            "prompt": 0,
            "say": (
                "Avoid common traps: larger gain is not always better, and a quiet response "
                "may still miss the target. Watch for windup when the motor is pinned. Before "
                "turning up D, check noise and timing. Change one cause at a time and record "
                "what the state actually did. A plot is more useful than a hunch."
            ),
            "cap": "Common mistakes: bigger, quieter, or faster is not always better",
        },
        {
            "id": "p32",
            "op": "final_recap",
            "prompt": 0,
            "say": (
                f"Compare the measured results. {p} {pd} {pid} P can overshoot, D damps "
                "motion but leaves a gravity offset, and I works on the leftover error. These "
                "values belong to this model. What transfers is the method: inspect, identify "
                "what is missing, and make a measured change."
            ),
            "cap": "P moves; D damps; I removes persistent offset",
        },
        {
            "id": "p33",
            "op": "closing_question",
            "prompt": 1,
            "say": (
                "Imagine this joint carrying a heavier tool or using a slower sensor. Which "
                "term would you inspect, and what trace would convince you to change it? No "
                "single gain set answers every case. Predict a change, test the system, and "
                "revise when evidence disagrees. That is how tuning becomes an experiment on the graph, "
                "not a guess."
            ),
            "cap": "What would you measure before changing a gain?",
        },
        {
            "id": "p34",
            "op": "wrap",
            "prompt": 0,
            "say": (
                "No model is perfect, so a controller keeps measuring and correcting. P "
                "responds to the gap, D to motion, and I to persistent shortfall. That closes "
                "the loop against gravity, uphill, or after a delayed shower adjustment. Close "
                "the loop. Beyond robotics, plans fail, so measure and correct in the next cycle, too."
            ),
            "cap": "Close the loop.",
        },
    ]
