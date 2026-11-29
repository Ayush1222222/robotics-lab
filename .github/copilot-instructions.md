# Instructions for Copilot: robotics-lab

This repo is a hands-on robotics course. Each GitHub issue is a **lesson spec** written by Claude. Implement it exactly. Each lesson is a **narrated video** (ManimGX animation + voice-over) plus a runnable simulation and notes.

## Output layout (one folder per lesson)
```
lessons/NN-slug/
  narration.py   # what is said and shown, one dict per spoken line
  scene.py       # class Video(NarratedScene): the animation
  sim.py         # runnable exercise (MuJoCo or NumPy)
  lesson.md      # explanation, minimum math, check questions, readings, takeaway
```
Also append the lesson's takeaway to `takeaways.md` as:
`| NN | <topic> | **<takeaway phrase>** | <one-line beyond-robotics example> |`

Never commit generated media (`*.mp4`, `*.wav`, `audio/`, `storyboard/`, `*_frames/`, `__pycache__/`). The PR body must contain `Fixes #<issue number>`.
The voice is generated later on the owner's PC. You never run text-to-speech.

## narration.py
```python
def lines():
    return [
        {"id": "p1", "op": "hook", "prompt": 0,
         "say": "Spoken text, as a human would say it.", "cap": "Short on-screen caption"},
        ...
    ]
```
- `id` unique per line; `op` is a short beat name (hook, naive_attempt, idea, trace, edge_case, wrap...); `prompt` is 1 for a "pause and think" line, else 0.
- **`say` must sound human**: full sentences, contractions, connectives ("But here's the thing...", "So..."), varied phrasing in repeated steps. Never telegraph style ("79. Over the limit. Skip."): viewers call that robotic.
- Spell out symbols in `say` ("less than or equal to", "theta", "big O of n log n"). `cap` is the short on-screen version and may use symbols.
- **Every number comes from code**: import it from `sim.py`/a helper and compute it. Never hard-code results.
- **Length: 8-12 minutes of speech** (about 3 words per second, so 1,500-2,200 spoken words in `say`). The build FAILS below 7 minutes or above 15. Never pad: the length must come from depth.
- Open with a concrete problem, show the naive attempt before the fix, state the idea before naming the technique, end on the takeaway phrase.

### Depth: how to fill 8-12 minutes (inspiration: 3Blue1Brown, Brian Douglas's control lectures, Welch Labs)
- **Cold open (20-40 s)**: a striking real-world failure or puzzle, then "pause and think" before any answer.
- **Discovery, not announcement**: let the viewer *invent* the idea. Try the obvious thing, watch it break, ask why, and only then reveal the fix. Name the technique after the idea.
- **Visual first**: every claim gets an animation driven by real computed values; show the same scene with different parameters ("what if we double it?").
- **At least 3 distinct examples or scenarios** (e.g. a real robot, an everyday analogy, a failure case), and **at least 2 "what goes wrong" edge cases**.
- **Build the maths slowly**: one symbol at a time, each tied to something visible. Minimum maths only, but explain it fully.
- **A mid-video recap** and a **final recap**, plus one "common mistake" section and a closing question for the viewer.
- Each beat is 20-45 s of speech; use 25-45 beats. Vary the pacing: short punchy lines after a long explanation.

## scene.py (ManimGX, `import manimgx as m`; same API as Manim Community Edition)
```python
import manimgx as m
from narrated_scene import NarratedScene   # lib/narrated_scene.py

class Video(NarratedScene):
    title = "Lesson title"
    def build(self):
        ...
        self.line("p1", m.Create(...), m.FadeIn(...))   # call for EVERY narration line, in order
```
- `self.line(id, *animations)` plays the audio, shows the caption and waits for the clip to end. Run silent multi-step animations *before* the line that narrates their result. `self.clear()` wipes the stage between sections.
- Math may use `m.MathTex`/`m.Tex` (typeset by Typst, no LaTeX install). Text must be >= 20 pt at its final scale.
- **Layout**: frame is 14.2 x 8. Keep content inside y in [-3.1, 3.1]; the title sits at y = 3.55 and captions at y = -3.55. Nothing may overlap. `manimgx inspect` checks this and failing it fails the build.
- Colour code (always): `BLUE` = robot/state, `YELLOW` = target/goal, `RED` = error, `GREEN` = control action/correction, `WHITE` = axes/frames.
- Animate the **real state** from the simulation (computed values), not a cartoon. Use `ValueTracker` + `always_redraw` for changing quantities. Comment the code so a learner can follow it.
- Docs: https://manimgx.academa.ai/llms.txt

## sim.py rules
- Must support `python sim.py --headless`: no window, print key metrics, save plots as PNG next to the script, exit 0.
- Robot models: `from robot_descriptions.loaders.mujoco import load_robot_description` (e.g. `"so_arm100_mj_description"`, `"panda_mj_description"`). Fall back to a MJCF string if a model fails to load.
- Allowed libraries: numpy, matplotlib, mujoco, robot_descriptions, scipy. Finish in under 2 minutes on a laptop CPU.

## lesson.md rules
Sections: Hook, The idea in plain words, Minimum math (plain text, explained line by line), Exercise (how to run sim.py and what to try), Check yourself (2-3 questions, answers at the bottom), Readings (exact chapter, only if needed), Takeaway (in robotics / beyond robotics). Short sentences, practical tone.

## Before you finish (required)
```
python lessons/NN-slug/sim.py --headless
python lib/build_lesson.py lessons/NN-slug --no-voice --draft
```
The second command checks the narration length (7-15 min), that the scene runs and passes the layout inspection (silent, 720p). If a reviewer comment contains an error log, fix the root cause and run both commands again.
