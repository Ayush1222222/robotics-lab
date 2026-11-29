"""Base class for narrated lesson videos (vendored from the studychops studio).

A lesson folder (lessons/NN-slug/) holds narration.py with `lines()`; its scene.py subclasses
NarratedScene as `Video` and implements `build()`. NarratedScene plays one audio clip per narration
line, shows the caption, and holds until the clip ends. With no audio/ folder (e.g. in Copilot's
cloud) it paces itself from the word count, so the same scene works silent or voiced.
"""
import inspect
import json
import sys
from pathlib import Path

import manimgx as m

CAPTION_Y = -3.55
TITLE_Y = 3.55


class NarratedScene(m.Scene):
    """Subclass, set `title`, implement `build()`, and narrate with `self.line(id, *animations)`."""

    title = "Untitled"

    def construct(self) -> None:
        self.video_dir = Path(inspect.getfile(type(self))).resolve().parent
        sys.path.insert(0, str(self.video_dir))
        narration = __import__("narration")  # the lesson folder's narration.py
        self.script = {ln["id"]: ln for ln in narration.lines()}
        manifest = self.video_dir / "audio" / "manifest.json"
        self.seconds = json.loads(manifest.read_text())["seconds"] if manifest.exists() else {}
        self.marks: list[tuple[str, float, int]] = []
        self.events: dict[str, float] = {}
        self.cap = None

        self.title_mob = m.Text(self.title, font_size=34).move_to([0, TITLE_Y, 0])
        self.play(m.Write(self.title_mob), run_time=1.5)
        self.wait(0.5)
        self.build()
        if self.cap is not None:
            self.play(m.FadeOut(self.cap), run_time=0.6)

    def build(self) -> None:
        raise NotImplementedError("implement build() in the video's scene.py")

    # ── narration ──────────────────────────────────────────────────────────────
    def line(self, lid: str, *anims, hold: float = 0.3) -> None:
        """Speak line `lid`: start its clip, swap the caption, play `anims`, wait for the clip to end."""
        ln = self.script[lid]
        self.mark(ln["op"], ln.get("prompt", 0))
        dur = self.seconds.get(lid, len(ln["say"].split()) / 2.6)  # no audio yet: estimate
        wav = self.video_dir / "audio" / f"{lid}.wav"
        if wav.exists():
            self.add_sound(str(wav))
        cap = m.Text(ln["cap"], font_size=24).move_to([0, CAPTION_Y, 0])
        if cap.width > 13.4:
            cap.scale(13.4 / cap.width)
        start = self.time
        swap = [m.FadeOut(self.cap)] if self.cap else []
        self.play(*swap, m.FadeIn(cap), *anims, run_time=max(0.6, min(dur, 2.0)) if anims else 0.4)
        self.cap = cap
        left = dur - (self.time - start)
        if left > 0:
            self.wait(left)
        self.wait(hold)

    def mark(self, op: str, prompt: int = 0) -> None:
        """Start a new codebook segment unless the current one already has this operator."""
        if not self.marks or self.marks[-1][0] != op or prompt:
            self.marks.append((op, self.time, prompt))

    def event(self, name: str) -> None:
        """Record a reveal event (t_concrete_s, t_invariant_s, t_formal_name_s, t_bigO_s) the first time."""
        self.events.setdefault(name, self.time)

    def clear(self, keep=()) -> None:
        """Fade out everything except the title, the caption and `keep`."""
        keep_ids = {id(self.title_mob), id(self.cap), *map(id, keep)}
        fading = [m.FadeOut(mob) for mob in self.mobjects if id(mob) not in keep_ids]
        if fading:
            self.play(*fading, run_time=0.6)
