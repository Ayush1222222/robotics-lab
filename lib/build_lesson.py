"""Build one narrated lesson on this PC (the part Copilot's cloud cannot do: GPU voice + final render).

  python lib/build_lesson.py lessons/NN-slug [--draft] [--no-voice] [--allow-layout]

Steps, stopping at the first failure (the message is what the orchestrator sends back to Copilot):
  0. length   narration must be 7-15 minutes of speech (about 2.9 words/s)
  1. sim      python sim.py --headless
  2. voice    Chatterbox TTS in the audio venv (cached per line)
  3. audio    Whisper round-trip; regenerates truncated clips (3 tries)
  4. inspect  manimgx layout check: overlapping/small text fails the build
  5. render   manimgx render -> <slug>.mp4 (1080p60; --draft = 720p30)
  6. frames   ffmpeg stills every 10 s -> <slug>_frames/ (for a quality look)

Needs the two tool environments from the studychops project: ~/.studychops/venvs/{mgx,audio}.
Prints a final line `RESULT: OK <mp4 path>` or `RESULT: FAIL <step>`.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

LIB = Path(__file__).resolve().parent
VENVS = Path.home() / ".studychops" / "venvs"
MGX_PY = VENVS / "mgx" / "Scripts" / "python.exe"
AUDIO_PY = VENVS / "audio" / "Scripts" / "python.exe"
SCENE_CLASS = "Video"
MIN_MINUTES, MAX_MINUTES = 7, 15


def run(cmd, cwd, timeout=None):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONUNBUFFERED="1")
    env["PYTHONPATH"] = os.pathsep.join([str(LIB), str(cwd)])
    return subprocess.run([str(c) for c in cmd], cwd=cwd, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)


def tail(text, n=30):
    return "\n".join([l for l in text.strip().splitlines() if l.strip()][-n:])


def fail(step, msg):
    print(f"\n[{step}] FAILED\n{msg}")
    print(f"RESULT: FAIL {step}")
    sys.exit(1)


def voice_settings(lesson):
    m = lesson / "audio" / "manifest.json"
    if not m.exists():
        return []
    engine, *p = json.loads(m.read_text()).get("settings", "chatterbox:0.5:0.5").split(":")
    if engine == "kokoro":
        return ["--engine", "kokoro", "--voice", p[0], "--speed", p[1]]
    return ["--engine", "chatterbox", "--exaggeration", p[0], "--cfg", p[1]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lesson", type=Path)
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--no-voice", action="store_true", help="silent build (word-count pacing)")
    ap.add_argument("--allow-layout", action="store_true")
    a = ap.parse_args()
    lesson = a.lesson.resolve()
    slug = lesson.name
    for need in ("scene.py", "narration.py"):
        if not (lesson / need).exists():
            fail("files", f"{lesson.name}/{need} is missing. Each lesson needs scene.py "
                          f"(class Video(NarratedScene)) and narration.py (lines()).")
    for py in (MGX_PY, AUDIO_PY):
        if not py.exists():
            fail("setup", f"{py} not found. Create the tool venvs (see README, 'Narration setup').")

    import importlib.util
    spec = importlib.util.spec_from_file_location("lesson_narration", lesson / "narration.py")
    try:
        mod = importlib.util.module_from_spec(spec)
        sys.path.insert(0, str(lesson))
        spec.loader.exec_module(mod)
        words = sum(len(l["say"].split()) for l in mod.lines())
    except Exception as e:
        fail("narration", f"narration.py could not be loaded: {e}")
    minutes = words / 2.9 / 60
    print(f"[length] {words} spoken words = about {minutes:.1f} min")
    if not (MIN_MINUTES <= minutes <= MAX_MINUTES):
        fail("length", f"Narration is {words} words, about {minutes:.1f} minutes. The target is 8-12 minutes "
                       f"(1,500-2,200 words of `say`); the build accepts {MIN_MINUTES}-{MAX_MINUTES}. "
                       f"{'Add depth, not filler: more worked examples, what-if variations, edge cases, a mid-video recap.' if minutes < MIN_MINUTES else 'Tighten it: cut repetition.'}")

    sim = lesson / "sim.py"
    if sim.exists():
        r = run([sys.executable, sim, "--headless"], lesson, timeout=300)
        print(f"[sim] exit {r.returncode}")
        if r.returncode:
            fail("sim", f"`python {sim.relative_to(lesson.parent.parent)} --headless` failed:\n"
                        f"{tail(r.stdout + r.stderr)}")

    if not a.no_voice:
        r = run([AUDIO_PY, LIB / "voice.py", lesson], lesson, timeout=1800)
        print(tail(r.stdout, 6))
        if r.returncode:
            fail("voice", f"voice generation failed (is narration.py's lines() valid?):\n{tail(r.stdout + r.stderr)}")
        for attempt in range(4):
            r = run([AUDIO_PY, LIB / "check_audio.py", lesson], lesson, timeout=1800)
            print("\n".join(l for l in r.stdout.splitlines() if not l.startswith("FAILING=")))
            failing = (re.search(r"^FAILING=(.*)$", r.stdout, re.M) or [None, ""])[1]
            if r.returncode == 0 or not failing:
                break
            if attempt < 3:
                print(f"[audio] regenerating {failing} (attempt {attempt + 1}/3)")
                run([AUDIO_PY, LIB / "voice.py", lesson, "--only", failing, *voice_settings(lesson)],
                    lesson, timeout=1800)
        else:
            fail("audio", f"narration lines {failing} are still garbled or truncated after 3 tries. "
                          f"Reword them: shorter sentences, spell out symbols.\n{tail(r.stdout)}")

    boards = lesson / "storyboard"
    shutil.rmtree(boards, ignore_errors=True)
    r = run([MGX_PY, "-m", "manimgx", "inspect", "scene.py", SCENE_CLASS], lesson, timeout=600)
    for png in lesson.glob(f"{SCENE_CLASS}.storyboard*.png"):
        boards.mkdir(exist_ok=True)
        png.replace(boards / png.name)
    report = [l for l in r.stdout.splitlines() if not re.match(r"\s+#\d+ ", l)]
    if r.returncode not in (0, 1) or "Traceback" in r.stdout + r.stderr:
        fail("inspect", f"scene.py does not run under ManimGX:\n{tail(r.stdout + r.stderr, 40)}")
    if not re.search(r"layout: no problems", r.stdout) and not a.allow_layout:
        fail("inspect", "Layout problems (overlapping or too-small text, content out of frame). "
                        "Keep content in y in [-3.1, 3.1], text >= 20pt, nothing overlapping:\n" + tail("\n".join(report), 30))
    print("[inspect] layout ok")

    quality = ["-r", "1280x720", "--fps", "30"] if a.draft else []
    r = run([MGX_PY, "-m", "manimgx", "render", "scene.py", SCENE_CLASS, *quality], lesson, timeout=1800)
    if r.returncode or not (lesson / f"{SCENE_CLASS}.mp4").exists():
        fail("render", f"manimgx render failed:\n{tail(r.stdout + r.stderr, 40)}")
    mp4 = lesson / f"{slug}.mp4"
    (lesson / f"{SCENE_CLASS}.mp4").replace(mp4)

    frames = lesson / f"{slug}_frames"
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-vf", "fps=1/10,scale=960:-1",
                    str(frames / "f_%02d.png")], capture_output=True)
    print(f"RESULT: OK {mp4}")


if __name__ == "__main__":
    main()
