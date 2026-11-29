"""
robotics-lab orchestrator -- runs on your PC and loops:

  lesson spec (lessons/queue/*.md)
    -> GitHub issue, assigned to Copilot coding agent
    -> Copilot opens a PR
    -> this script renders the Manim video + runs the sim LOCALLY
    -> fail?  comment "@copilot fix this: <error>" on the PR (retry, max N)
    -> pass?  copy video + notes to your Robotics-Notes folder (and optionally merge)

Commands (run from the repo folder):
  python orchestrator.py init            one-time: labels, local test checkout
  python orchestrator.py plan            Claude (Sonnet) writes the next lesson spec into lessons/queue/
  python orchestrator.py plan "Kalman filters"   ...or a specific topic
  python orchestrator.py once            one pass of the loop
  python orchestrator.py run             loop forever (Ctrl+C to stop)
  python orchestrator.py status          show what's going on

Needs: git, GitHub CLI (gh, logged in), Python with mujoco (pip install -r requirements.txt) and the studychops tool venvs (~/.studychops/venvs: mgx = ManimGX, audio = Chatterbox),
ffmpeg on PATH. Optional: Claude Code CLI (claude) for `plan`.
"""

import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
WORK = ROOT / ".orchestrator"
STATE_FILE = WORK / "state.json"
LOG_FILE = WORK / "log.txt"
TEST_DIR = WORK / "test-checkout"
QUEUE = ROOT / "lessons" / "queue"

ACTIVE = {"issue_created", "waiting_for_copilot", "fix_requested"}


# ---------------------------------------------------------------- helpers
def log(msg):
    line = f"[{dt.datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    print(line, flush=True)
    WORK.mkdir(exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def exe(name):
    """Resolve a CLI on PATH (handles .cmd/.exe on Windows)."""
    path = shutil.which(name)
    if not path:
        raise SystemExit(f"'{name}' not found on PATH. Install it first (see README).")
    return path


def sh(cmd, cwd=ROOT, check=True, timeout=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    if check and r.returncode != 0:
        raise RuntimeError(f"{' '.join(map(str, cmd))}\n{r.stdout}\n{r.stderr}")
    return r


def gh(*args, check=True, cwd=ROOT):
    return sh([exe("gh"), *args], cwd=cwd, check=check)


def gh_json(*args):
    return json.loads(gh(*args).stdout or "null")


def load_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"lessons": {}, "budget": {"date": "", "copilot_sessions": 0}}


def save_state(st):
    WORK.mkdir(exist_ok=True)
    STATE_FILE.write_text(json.dumps(st, indent=2), encoding="utf-8")


def budget_ok(st):
    today = dt.date.today().isoformat()
    if st["budget"]["date"] != today:
        st["budget"] = {"date": today, "copilot_sessions": 0}
    return st["budget"]["copilot_sessions"] < CFG["max_copilot_sessions_per_day"]


def spend(st):
    st["budget"]["copilot_sessions"] += 1


def tail(text, n):
    lines = [l for l in text.strip().splitlines() if l.strip()]
    return "\n".join(lines[-n:])


# ---------------------------------------------------------------- init
def cmd_init():
    exe("git"); exe("gh")
    gh("auth", "status")
    gh("label", "create", "lesson", "--color", "1D76DB", "--force",
       "--description", "Robotics lesson for Copilot")
    gh("label", "create", "needs-human", "--color", "D93F0B", "--force",
       "--description", "Orchestrator gave up; please look")
    if not TEST_DIR.exists():
        sh([exe("git"), "worktree", "add", "--detach", str(TEST_DIR)])
    Path(CFG["notes_dir"]).expanduser().mkdir(parents=True, exist_ok=True)
    log("init done. Next: python orchestrator.py plan   (or write a spec in lessons/queue/)")


# ---------------------------------------------------------------- plan (Claude)
PLAN_PROMPT = """You are a robotics teacher planning the next lesson of a hands-on course for an
EE student who knows Python/PyTorch. Course map (in order): spatial math; kinematics (FK/IK, Jacobians);
dynamics; control (PID, LQR, MPC); actuators & motors; state estimation (Kalman, particle filters);
planning (C-space, RRT, A*, trajectory optimization); perception; imitation learning (BC, ACT,
Diffusion Policy); RL & sim-to-real; VLAs; SO-101 capstone.

Lessons already done or queued: {existing}

{topic_line}

Write ONE lesson spec in Markdown, following EXACTLY this template (it becomes a GitHub issue that a
coding agent implements, so be precise and concrete):

# Lesson NN: <title>
**Folder:** lessons/NN-<slug>/
## Hook
<2-3 sentences: real robot problem this solves>
## Narrated video (scene.py + narration.py)
<storyboard: 25-40 numbered beats, 8-12 minutes of narration in total (1,500-2,200 spoken words), inspired by 3Blue1Brown-style discovery: cold-open puzzle, the viewer invents the idea, at least 3 examples, 2 edge cases, mid and final recap. For EACH beat give (a) what
appears / transforms on screen and (b) the sentence the narrator says, in a warm, conversational tone with
contractions, symbols spelled out in words. Open with a concrete puzzle, show the naive attempt before the
fix, state the idea before its name. Colour code BLUE=robot/state YELLOW=target RED=error GREEN=correction>
## Simulation exercise (sim.py)
<what to simulate with MuJoCo (+ robot_descriptions model name if a robot is needed) or NumPy,
what to plot, what metrics to print, one stretch variation>
## lesson.md contents
<bullet list: plain-words explanation points, minimum equations, 2-3 check questions>
## Readings (only if math needed)
<book + exact chapter/section, why, time estimate>
## Takeaway
**<short phrase>** -- in robotics: ... / beyond robotics: ...
## Done when
- `python lib/build_lesson.py lessons/NN-<slug> --no-voice --draft` passes (layout check + render)
- `python lessons/NN-<slug>/sim.py --headless` exits 0 and prints the metrics
- takeaway appended to takeaways.md

Use the next lesson number: {next_num:02d}. Output ONLY the Markdown spec."""


def cmd_plan(topic=None):
    QUEUE.mkdir(parents=True, exist_ok=True)
    specs = sorted(QUEUE.glob("*.md"))
    existing = ", ".join(s.stem for s in specs) or "none"
    nums = [int(m.group(1)) for s in specs if (m := re.match(r"(\d+)", s.stem))]
    next_num = max(nums, default=0) + 1
    topic_line = f"Next topic requested: {topic}" if topic else "Pick the most logical next topic."
    prompt = PLAN_PROMPT.format(existing=existing, topic_line=topic_line, next_num=next_num)

    log(f"asking Claude ({CFG['planner_model']}) for lesson {next_num:02d}...")
    r = sh([exe("claude"), "-p", prompt, "--model", CFG["planner_model"],
            "--max-turns", "2", "--output-format", "text"], timeout=600)
    spec = r.stdout.strip()
    start = re.search(r"^#\s*Lesson\s*\d+", spec, re.M)  # drop any preamble the model wrote before the spec
    if not start:
        raise RuntimeError(f"planner did not return a lesson spec:\n{spec[:500]}")
    spec = spec[start.start():].strip()
    title = re.search(r"#\s*Lesson\s*\d+\s*:\s*(.+)", spec)
    slug = re.sub(r"[^a-z0-9]+", "-", (title.group(1) if title else "lesson").lower()).strip("-")[:40]
    out = QUEUE / f"{next_num:02d}-{slug}.md"
    out.write_text(spec + "\n", encoding="utf-8")
    log(f"wrote {out.relative_to(ROOT)} -- review/edit it, then `python orchestrator.py run`")


# ---------------------------------------------------------------- loop steps
def start_next(st):
    if any(l["status"] in ACTIVE for l in st["lessons"].values()):
        return  # one lesson at a time keeps it cheap and debuggable
    if not budget_ok(st):
        return  # daily Copilot budget used up; resumes tomorrow
    pending = [s for s in sorted(QUEUE.glob("*.md")) if s.name not in st["lessons"]]
    if not pending and CFG.get("auto_plan"):
        today = dt.date.today().isoformat()
        plans = st.setdefault("plans", {"date": today, "count": 0})
        if plans["date"] != today:
            plans.update(date=today, count=0)
        if plans["count"] < CFG.get("max_plans_per_day", 2):
            plans["count"] += 1
            try:
                cmd_plan()
            except Exception as e:
                log(f"auto-plan failed (is Claude Code installed and logged in?): {e}")
        pending = [s for s in sorted(QUEUE.glob("*.md")) if s.name not in st["lessons"]]
    if not pending:
        return
    spec = pending[0]
    text = spec.read_text(encoding="utf-8")
    m = re.search(r"#\s*(Lesson.+)", text)
    title = m.group(1).strip() if m else spec.stem
    url = gh("issue", "create", "--title", title, "--body-file", str(spec),
             "--label", "lesson").stdout.strip()
    issue = int(url.rstrip("/").split("/")[-1])
    lesson = {"spec": spec.name, "issue": issue, "pr": None, "status": "issue_created",
              "attempts": 0, "tested_sha": None, "started": dt.datetime.now().isoformat()}
    st["lessons"][spec.name] = lesson
    spend(st)
    r = gh("issue", "edit", str(issue), "--add-assignee", "@copilot", check=False)
    if r.returncode == 0:
        log(f"issue #{issue} created and assigned to Copilot: {url}")
    else:
        log(f"issue #{issue} created, but auto-assign failed ({tail(r.stderr, 2)}). "
            f"Assign Copilot by hand: {url}")
    lesson["status"] = "waiting_for_copilot"


def find_pr(issue):
    prs = gh_json("pr", "list", "--state", "open", "--limit", "50",
                  "--json", "number,body,title,isDraft,headRefOid")
    for pr in prs or []:
        if re.search(rf"#{issue}\b", (pr.get("body") or "") + " " + pr.get("title", "")):
            return pr
    return None


def copilot_done(pr_num, lesson):
    """Copilot is done when it has requested review, the head moved since our last test,
    and no new commit landed for `settle_minutes`."""
    info = gh_json("pr", "view", str(pr_num), "--json", "reviewRequests,headRefOid,commits,title")
    if info["headRefOid"] == lesson["tested_sha"]:
        return False, info
    if "[WIP]" in info.get("title", ""):
        return False, info
    commits = info.get("commits") or []
    if commits:
        last = commits[-1].get("committedDate", "").replace("Z", "+00:00")
        try:
            age = dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(last)
            if age < dt.timedelta(minutes=CFG["settle_minutes"]):
                return False, info
        except ValueError:
            pass
    # Settled, not marked [WIP], and has commits we haven't tested yet -> treat as finished.
    return bool(commits), info


def test_pr(pr_num):
    """Check out the PR locally and build each changed lesson with lib/build_lesson.py:
    sim -> voice (GPU) -> audio check -> layout inspect -> 1080p render -> preview frames."""
    git = exe("git")
    sh([git, "fetch", "origin", f"pull/{pr_num}/head"], cwd=TEST_DIR)
    sh([git, "checkout", "-f", "--detach", "FETCH_HEAD"], cwd=TEST_DIR)
    sh([git, "clean", "-fdx", "-e", ".orchestrator"], cwd=TEST_DIR, check=False)
    changed = gh("pr", "diff", str(pr_num), "--name-only").stdout.split()
    lessons = sorted({"/".join(Path(f).parts[:2]) for f in changed
                      if f.startswith("lessons/") and not f.startswith("lessons/queue")})
    if not lessons:
        return False, "The PR changes no lessons/NN-slug/ folder. The spec requires lessons/NN-slug/.", []
    videos = []
    for d in lessons:
        r = sh([sys.executable, str(ROOT / "lib" / "build_lesson.py"), d], cwd=TEST_DIR,
               check=False, timeout=CFG["render_timeout_s"])
        out = r.stdout + r.stderr
        if r.returncode != 0 or "RESULT: OK" not in out:
            return False, f"Local build of `{d}` failed:\n{tail(out, CFG['error_tail_lines'])}", []
        videos += list((TEST_DIR / d).glob("*.mp4"))
    return True, "", videos


def deliver(lesson, videos, changed_dirs):
    dest_root = Path(CFG["notes_dir"]).expanduser()
    for d in changed_dirs:
        src = TEST_DIR / d
        if src.is_dir():
            shutil.copytree(src, dest_root / d, dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns("__pycache__", "media", "storyboard"))
    vid_dir = dest_root / "videos"
    vid_dir.mkdir(parents=True, exist_ok=True)
    for v in videos:
        shutil.copy2(v, vid_dir / v.name)
    tk = TEST_DIR / "takeaways.md"
    if tk.exists():
        shutil.copy2(tk, dest_root / "takeaways.md")
    return dest_root


def check_lesson(st, lesson):
    if lesson["pr"] is None:
        pr = find_pr(lesson["issue"])
        if not pr:
            return
        lesson["pr"] = pr["number"]
        log(f"Copilot opened PR #{pr['number']} for issue #{lesson['issue']}")

    done, info = copilot_done(lesson["pr"], lesson)
    if not done:
        return

    log(f"testing PR #{lesson['pr']} (attempt {lesson['attempts'] + 1})")
    try:
        ok, err, videos = test_pr(lesson["pr"])
    except subprocess.TimeoutExpired as e:
        ok, err, videos = False, f"Timed out after {e.timeout}s: {e.cmd}", []
    lesson["tested_sha"] = info["headRefOid"]

    if ok:
        changed = gh("pr", "diff", str(lesson["pr"]), "--name-only").stdout.split()
        dirs = sorted({str(Path(f).parent) for f in changed if f.startswith("lessons/")
                       and not f.startswith("lessons/queue")})
        dest = deliver(lesson, videos, dirs)
        gh("pr", "comment", str(lesson["pr"]), "--body",
           f"Local check passed: video rendered and sim ran. Copied to `{dest}`.")
        if CFG["auto_merge"]:
            gh("pr", "ready", str(lesson["pr"]), check=False)
            gh("pr", "merge", str(lesson["pr"]), "--squash", "--delete-branch")
            sh([exe("git"), "pull", "--ff-only"], check=False)  # keep local copy in sync
            lesson["status"] = "done"
            log(f"PR #{lesson['pr']} merged. Lesson ready in {dest}")
        else:
            lesson["status"] = "awaiting_you"
            log(f"Lesson ready in {dest}. Watch the video, then merge PR #{lesson['pr']} yourself.")
        return

    lesson["attempts"] += 1
    if lesson["attempts"] > CFG["max_fix_attempts"] or not budget_ok(st):
        gh("pr", "edit", str(lesson["pr"]), "--add-label", "needs-human", check=False)
        gh("pr", "comment", str(lesson["pr"]), "--body",
           f"Orchestrator stopped after {lesson['attempts']} failed checks. Last error:\n```\n{err}\n```")
        lesson["status"] = "needs_human"
        log(f"PR #{lesson['pr']} needs you (gave up). Moving to the next lesson.")
        return

    # Feedback goes on the PR: Copilot does not read later comments on the issue.
    gh("pr", "comment", str(lesson["pr"]), "--body",
       f"@copilot The local check failed. Please fix it and make sure the 'Done when' "
       f"commands pass before finishing.\n\n```\n{err}\n```")
    spend(st)
    lesson["status"] = "fix_requested"
    log(f"sent error back to Copilot on PR #{lesson['pr']} (fix attempt {lesson['attempts']})")


def write_status_file(st):
    """Human-readable STATUS.md in the notes folder, so you never need a terminal."""
    try:
        notes = Path(CFG["notes_dir"]).expanduser()
        notes.mkdir(parents=True, exist_ok=True)
        icons = {"done": "✅", "awaiting_you": "👀", "needs_human": "⚠️",
                 "fix_requested": "🔧", "waiting_for_copilot": "⏳", "issue_created": "⏳"}
        rows = [f"| {icons.get(l['status'], '')} {n} | {l['status']} | #{l['issue']} | "
                f"{'#' + str(l['pr']) if l['pr'] else '-'} |" for n, l in st["lessons"].items()]
        b = st["budget"]
        (notes / "STATUS.md").write_text(
            f"# Robotics lab status\n\nUpdated {dt.datetime.now():%Y-%m-%d %H:%M}  ·  "
            f"Copilot sessions today: {b['copilot_sessions']}/{CFG['max_copilot_sessions_per_day']}\n\n"
            "| Lesson | Status | Issue | PR |\n|---|---|---|---|\n" + "\n".join(rows) +
            "\n\n✅ done (watch it in videos/) · ⚠️ needs you (open the PR) · ⏳/🔧 in progress\n",
            encoding="utf-8")
    except Exception as e:
        log(f"could not write STATUS.md: {e}")


def tick():
    st = load_state()
    try:
        for lesson in st["lessons"].values():
            if lesson["status"] in ACTIVE:
                check_lesson(st, lesson)
        start_next(st)
    finally:
        save_state(st)
        write_status_file(st)


def cmd_run():
    log(f"loop started (every {CFG['poll_seconds']}s). Ctrl+C to stop.")
    while True:
        try:
            tick()
        except KeyboardInterrupt:
            raise
        except Exception as e:  # keep looping; network blips etc.
            log(f"error (will retry next poll): {e}")
        time.sleep(CFG["poll_seconds"])


def cmd_status():
    st = load_state()
    b = st["budget"]
    print(f"Copilot sessions today: {b['copilot_sessions']}/{CFG['max_copilot_sessions_per_day']}")
    for name, l in st["lessons"].items():
        print(f"  {name:40s} {l['status']:20s} issue #{l['issue']}  PR #{l['pr']}  attempts {l['attempts']}")
    queued = [s.name for s in sorted(QUEUE.glob('*.md')) if s.name not in st["lessons"]]
    print(f"Queued: {', '.join(queued) or 'none'}")


if __name__ == "__main__":
    args = sys.argv[1:] or ["status"]
    commands = {"init": cmd_init, "once": tick, "run": cmd_run, "status": cmd_status,
                "plan": lambda: cmd_plan(" ".join(args[1:]) or None)}
    try:
        commands.get(args[0], lambda: print(__doc__))()
    except KeyboardInterrupt:
        log("stopped")
