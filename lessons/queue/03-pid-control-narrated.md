# Lesson 01 (narrated rewrite): PID control: making a robot joint hit its target
**Folder:** lessons/01-pid-control/   (EDIT IN PLACE: keep `sim.py` and `lesson.md`; replace the old Manim CE `scene.py`; add `narration.py`)

This lesson already exists as a silent video. Rebuild the video as a **narrated ManimGX video** following `.github/copilot-instructions.md`. Do not append to `takeaways.md` again (row 01 already exists). Keep sim.py's numbers; the video must animate values computed from sim.py's controller (import a helper from sim.py, or move the PID simulation into a small function both files use).

## Hook
A robot arm joint is told "go to 90 degrees". Push too gently and it never arrives; push too hard and it overshoots and wobbles. Every servo in a robot, drone and pump controller solves this with a feedback loop, usually PID.

## Narrated video (scene.py + narration.py), 8 to 12 minutes (about 1,700 spoken words)
**This is a long-form explainer in the spirit of 3Blue1Brown and Brian Douglas's control lectures, not a short clip.** The ten beats below are the skeleton; expand them to 25-40 beats of 20-45 s each. The build fails under 7 minutes. Grow it with depth, never filler. Required additions, placed where they fit best:
- **Cold open**: before the puzzle, a 30 s real-world failure (a robot arm that shakes itself apart because of bad gains, a drone that drifts), then the puzzle.
- **Three scenarios**: the robot joint, a car's cruise control going up a hill (gravity again), and a shower you adjust by hand (delay makes you overshoot). Same P, I, D roles in each.
- **Discovery**: let the viewer propose the controller. After the constant push fails, ask what information the controller is missing, and reveal "the error" as the answer. Only then name it P.
- **Gain sweep**: animate the same system with Kp = 1, 3, 10, 30 and show it going from sluggish, to good, to oscillating, to unstable, with real traces computed from sim.py.
- **Maths, slowly**: build u = Kp*e + Ki*integral(e) + Kd*de/dt one term at a time, each term tied to a picture (the arrow, the area under the error curve, the slope of the error curve).
- **Edge cases**: integral windup (already beat 9) and **derivative noise** (a noisy sensor makes D spike; show it, then a filtered D).
- **Hand tuning recipe**: raise P until it oscillates, back off, add D, add a little I; run it on screen.
- **Mid-video recap** after the D term, **final recap**, a "common mistakes" section, and a closing question for the viewer.

Skeleton beats (on screen / what the narrator says; rewrite the wording naturally, keep the meaning and the order; insert the additions above):
1. **hook** (concrete puzzle, `prompt` 1) / BLUE link pivoting at a dot, YELLOW dashed target at 90 degrees. Say: "Here's a little puzzle. This robot joint has to swing up to ninety degrees and stop there. All you control is how hard the motor pushes. How would you decide how hard to push? Pause the video and think about it."
2. **naive_attempt** / link moves with a constant push; it overshoots and keeps swinging. Say: "The obvious idea is a constant push. But a constant push has no idea where the arm is, so it sails right past the target and keeps going."
3. **idea** / RED arc labelled "error" between link and target, live error number. Say: "Here's the trick. Measure the error, which is just how far we are from where we want to be, and let the push depend on it. Measure, compare, correct, repeat. That loop is called feedback."
4. **P** / GREEN arrow proportional to the error; error-vs-time plot (real axes with tick labels and a time axis) shows oscillation. Say: "Pushing in proportion to the error is the P in PID. Far away, push hard. Close, push gently. But watch what happens. The arm arrives with speed, and sails past."
5. **D** / the same run with damping, oscillation dies out. Say: "So we add a brake. D looks at how fast the error is changing, and pushes back when the arm is moving quickly. Now it settles instead of wobbling."
6. **gravity** / small downward arrow; PD run settles short of the target with a visible gap. Say: "But here's the catch. Gravity is always pulling the arm down, so with just P and D, the arm settles a little short of the target. A small error is left over, and a small error means a small push, which can't beat gravity."
7. **I** / add I; the offset slowly disappears. Say: "That's what the I is for. It adds up the leftover error over time, so even a tiny gap keeps growing the push until the gap is gone."
8. **numbers** / table of overshoot %, settling time, steady-state error for P, PD, PID, computed from sim.py. Say the real values.
9. **windup** (edge case) / torque saturation: the integral keeps growing while the motor is maxed out, then overshoots; anti-windup clamp fixes it. Say: "One more trap. If the motor is already at full power, the I term keeps adding up anyway. When the arm finally arrives, all that stored push sends it flying past. The fix is to stop adding when the motor is maxed out."
10. **wrap** / end frame "Close the loop." Say: "No model of the world is perfect, so the controller keeps measuring and correcting. Close the loop. The same idea works well beyond robots: plans fail, so measure and correct."

## Simulation exercise (sim.py)
Unchanged. It must still pass `python lessons/01-pid-control/sim.py --headless`.

## lesson.md contents
Unchanged, except add a short "Watch the video" line at the top.

## Takeaway
**Close the loop.** in robotics: no model is perfect, so the controller keeps measuring the error and correcting it. / beyond robotics: plans fail; measure-and-correct beats predicting perfectly.

## Done when
- `python lessons/01-pid-control/sim.py --headless` exits 0
- `python lib/build_lesson.py lessons/01-pid-control --no-voice --draft` passes (layout check + render)
- `narration.py` has 8-12 minutes of speech (1,500-2,200 words) and every number in it is computed from code
