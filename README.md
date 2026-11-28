# robotics-lab

A self-running robotics course: **Claude plans → Copilot builds → your PC checks → you learn.**

```
lessons/queue/NN-topic.md          (lesson spec, written by Claude or you)
        │  orchestrator.py creates a GitHub issue, assigns @copilot
        ▼
Copilot coding agent → PR with scene.py (Manim), sim.py (MuJoCo), lesson.md
        │  orchestrator.py checks out the PR on your PC
        ▼
render video + run sim locally ──fail──► comment "@copilot fix: <error>" on PR (max 3 tries)
        │ pass
        ▼
video + notes copied to ~/Documents/Robotics-Notes   (auto-merge optional)
```

## One-time setup (Windows, PowerShell)

1. **Install tools**
   ```powershell
   winget install GitHub.cli Git.Git Gyan.FFmpeg
   python -m pip install -r requirements.txt
   ```
   Check: `gh --version`, `ffmpeg -version`, `python -m manim --version`.

2. **Log in to GitHub CLI:** `gh auth login` (choose HTTPS, browser login).

3. **Create the repo and push this folder**
   ```powershell
   cd robotics-lab
   git init; git add .; git commit -m "robotics-lab starter"
   gh repo create robotics-lab --public --source . --push
   ```
   Public is recommended: GitHub Actions minutes are far more generous for public repos.

4. **Enable Copilot coding agent:** github.com/settings/copilot → make sure the coding agent (cloud agent) is enabled for this repo. Check your monthly premium-request allowance on the same page.

5. **Initialise the orchestrator:** `python orchestrator.py init`

6. **(Optional) Claude Code CLI for auto-planning:** install Claude Code, run `claude` once to log in. Then `python orchestrator.py plan` writes the next lesson spec using Sonnet (cheap).

## Daily use

```powershell
python orchestrator.py plan                  # Claude writes next lesson spec (review it!)
python orchestrator.py plan "Kalman filter"  # or ask for a topic
python orchestrator.py run                   # loop: issue → Copilot → test → fix → deliver
python orchestrator.py status                # what's happening
```
Leave `run` going in a terminal, or start it with Windows Task Scheduler at login.

When a lesson passes, open `Documents\Robotics-Notes\videos\` to watch it and `lessons\NN-...\lesson.md` to study. Then merge the PR on GitHub (or set `"auto_merge": true`).

## Loop safety (config.json)

| Setting | Default | What it does |
|---|---|---|
| `max_fix_attempts` | 3 | After 3 failed checks the PR gets a `needs-human` label and the loop moves on |
| `max_copilot_sessions_per_day` | 8 | Hard cap on Copilot sessions (each issue or fix comment ≈ 1 premium request) |
| `settle_minutes` | 3 | Waits until Copilot has stopped pushing commits before testing |
| `poll_seconds` | 120 | How often the loop checks GitHub |
| `auto_merge` | false | Keep false until you trust it; Copilot can't *watch* the video, only you can |

State lives in `.orchestrator/state.json`, the log in `.orchestrator/log.txt`. Delete a lesson's entry from state.json to retry it from scratch.

## Cost split (why this is cheap)
- **Claude (Sonnet):** ~1 call per lesson for planning. That's where the judgment goes.
- **Copilot:** ~1-3 premium requests per lesson (first build + fixes).
- **Rendering, testing, retries, copying:** plain Python on your PC = free.

## Troubleshooting
- *"auto-assign failed"*: update gh (`winget upgrade GitHub.cli`) or assign Copilot on the issue page by hand; the loop picks up the PR either way.
- *Manim errors about LaTeX*: Copilot used `MathTex`; the error is sent back automatically. The instructions forbid LaTeX.
- *Copilot can't install packages*: `.github/workflows/copilot-setup-steps.yml` pre-installs them; run it once from the Actions tab to check it passes.
