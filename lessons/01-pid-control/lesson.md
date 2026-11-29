# PID control: making a robot joint hit its target

**Watch the video:** The narrated animation for this lesson.

## Hook

Tell a robot joint to move to 90°. Push too gently and gravity leaves it short. Push too hard and it overshoots and wobbles. Feedback lets the joint measure where it is and correct its motion.

## The idea in plain words

Feedback is a repeated loop: measure the joint, compare it with the target, apply a correction, and measure again.

- **P (proportional):** push harder when the joint is far from the target. Like steering a car more sharply when it is far from the center of the lane.
- **D (derivative):** brake when the joint is moving quickly toward or past the target. Like easing off the accelerator before a stop sign.
- **I (integral):** build up correction while a small error remains. Like turning up a shower when it stays cooler than the temperature you asked for.

## Minimum math

`u = Kp*e + Ki*∫e dt + Kd*de/dt`

- `e` is target angle minus measured angle.
- `Kp*e` is the immediate push: a larger error gives a larger correction.
- `Ki*∫e dt` adds up error over time to remove a persistent offset, such as gravity's pull.
- `Kd*de/dt` reacts to how quickly error is changing and damps overshoot.
- `u` is the torque sent to the joint. The gains set how strongly each term acts.

## Exercise

Run `python lessons/01-pid-control/sim.py --headless`. It simulates a gravity-loaded pendulum joint, prints overshoot, settling time, and final error for P, PD, and PID, and saves `pid_response.png` beside the script.

Try changing one gain at a time in `GAIN_SETS`: raise P until the response swings, add D to calm it, then add a little I to remove gravity's leftover error. The saturation stretch compares integral windup with conditional-integral anti-windup. Reduce its torque limit to see how a controller can keep accumulating correction while its actuator cannot supply it.

## Check yourself

1. What happens if `Kd` is too large?
2. Why does gravity cause steady-state error with PD?
3. What is integral windup?

## Readings

Åström & Murray, *Feedback Systems* (free online), the “PID Control” chapter: the first sections on basic control functions and simple tuning, plus the integrator windup section. About 45 minutes, medium difficulty. Skip frequency-domain proofs on a first pass.

## Takeaway

**Close the loop.** In robotics, no model is perfect, so a controller keeps measuring error and correcting it. Beyond robotics, plans fail too: measuring and correcting beats predicting perfectly, whether you are using mock tests to study or shipping and iterating at a startup.

### Answers

1. Too much derivative action can make the joint sluggish and overly sensitive to measurement noise.
2. Gravity supplies a constant torque. PD needs a nonzero angle error to produce the opposing proportional torque, so it settles short of the target.
3. Integral windup is the accumulation of integral error while an actuator is saturated, which can cause a large overshoot when it can move again.
