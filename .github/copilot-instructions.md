# Instructions for Copilot: robotics-lab

This repo is a hands-on robotics course. Each GitHub issue is a **lesson spec**. Implement it exactly.

## Output layout (one folder per lesson)
```
lessons/NN-slug/
  scene.py    # Manim Community Edition video
  sim.py      # runnable exercise (MuJoCo or NumPy)
  lesson.md   # explanation, minimum math, check questions, readings, takeaway
```
Also append the lesson's takeaway to `takeaways.md` as:
`| NN | <topic> | **<takeaway phrase>** | <one-line beyond-robotics example> |`

Never commit rendered media (`media/`, `*.mp4`, `__pycache__/`). The PR body must contain `Fixes #<issue number>`.

## scene.py rules (Manim Community Edition, `from manim import *`)
- **No LaTeX.** Do not use `Tex`, `MathTex` or `Matrix`. Use `Text` (or `MarkupText`) for labels and equations. LaTeX is not installed on the render machine.
- One idea per video, 30-120 seconds. Build step by step with `Create`, `Transform`, `FadeIn`, `Indicate`, `Write`.
- Color code (always): `BLUE` = robot/state, `YELLOW` = target/goal, `RED` = error, `GREEN` = control action/correction, `WHITE` = axes/frames.
- Use `ValueTracker` + `always_redraw` for continuously changing quantities.
- Minimal on-screen text. End on a frame that states the takeaway phrase.
- Comment the code so a learner can follow and modify it.
- Only use Manim and NumPy in scene.py.

## sim.py rules
- Must support `python sim.py --headless`: run without opening any window, print key metrics (e.g. overshoot, settling time, final error), save plots as PNG next to the script, exit with code 0.
- Without `--headless` it may open a MuJoCo viewer or matplotlib window.
- Robot models: `from robot_descriptions.loaders.mujoco import load_robot_description` (e.g. `"so_arm100_mj_description"`, `"panda_mj_description"`). Fall back to a simple MJCF string defined in the script if a model fails to load.
- Allowed libraries: numpy, matplotlib, mujoco, robot_descriptions, scipy.
- Finish in under 2 minutes on a laptop CPU.

## lesson.md rules
Sections: Hook, The idea in plain words, Minimum math (plain text, explained line by line), Exercise (how to run sim.py and what to try), Check yourself (2-3 questions, answers at the bottom), Readings (exact chapter, only if needed), Takeaway (in robotics / beyond robotics). Short sentences, practical tone.

## Before you finish (required)
Run both and make sure they pass:
```
manim -ql -a lessons/NN-slug/scene.py
python lessons/NN-slug/sim.py --headless
```
If a reviewer comment contains an error log, fix the root cause and run both commands again.
