# Lesson 01: PID control: making a robot joint hit its target
**Folder:** lessons/01-pid-control/

## Hook
A robot arm joint is told "go to 90°". Push too gently and it never arrives; push too hard and it overshoots and wobbles. Every servo in a robot, drone and pump controller solves this with a feedback loop, usually PID.

## Manim video (scene.py)
Scene class name: `PIDIntuition`. Total 60-90 s.
1. A single arm link (BLUE line pivoting at a dot) and a YELLOW dashed target line at 90°. Title text "Go to the target".
2. Show the error as a RED arc between the link and the target, with a label "error".
3. **P only:** a GREEN arrow at the joint proportional to the error. Animate the link moving: it oscillates around the target. Label "P: push harder when far away".
4. **Add D:** the oscillation dies out (damped motion). Label "D: brake when moving fast".
5. **Add I:** add a constant "gravity" disturbance (small downward arrow) that leaves a steady offset with PD; then I slowly removes it. Label "I: fix the leftover error".
6. Side panel: a small error-vs-time plot (axes WHITE) drawn live with `always_redraw` for each case.
7. End frame: "Takeaway: Close the loop."

## Simulation exercise (sim.py)
- Simulate a single pendulum joint (MJCF string defined in the script: one hinge, one capsule link, gravity on) in MuJoCo, torque-controlled.
- Implement a PID controller from scratch to move from 0° to 90°.
- Run three gain sets: P only, PD, PID. Plot angle vs time for all three on one PNG (`pid_response.png`).
- Print for each: overshoot %, settling time (2% band), steady-state error.
- Stretch: add actuator torque saturation and show integral windup, then add anti-windup clamping.

## lesson.md contents
- What feedback is: measure, compare, correct, repeat.
- What P, I, D each do, with a driving or shower-temperature analogy.
- Minimum math: u = Kp*e + Ki*∫e dt + Kd*de/dt, each term explained in one line.
- Tuning by hand: raise P until it oscillates, add D to calm it, add a little I for offset.
- Check questions: What happens if Kd is too large? Why does gravity cause steady-state error with PD? What is integral windup?

## Readings (only if math needed)
- Åström & Murray, *Feedback Systems* (free online), the "PID Control" chapter: first sections on basic control functions and simple tuning, plus the integrator windup section. ~45 min, Medium. Skip frequency-domain proofs on a first pass.

## Takeaway
**Close the loop.**: in robotics: no model is perfect, so the controller keeps measuring the error and correcting it. / beyond robotics: plans fail; measure-and-correct beats predicting perfectly (mock tests while studying, shipping and iterating in a startup).

## Done when
- `manim -ql -a lessons/01-pid-control/scene.py` renders with no errors
- `python lessons/01-pid-control/sim.py --headless` exits 0 and prints the metrics
- takeaway appended to takeaways.md
