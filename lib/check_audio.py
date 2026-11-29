"""Round-trip check: transcribe each narration clip with Whisper and compare with the script.

  python check_audio.py videos/<slug> [--threshold 0.95]

Catches truncated or garbled TTS output without anyone listening. Writes audio/check.json
and prints the failing line ids; exit code 1 if any clip is below the threshold.
"""
import argparse
import difflib
import json
import re
import sys
import warnings
from pathlib import Path

import numpy as np
import soundfile as sf

warnings.filterwarnings("ignore")
ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
        "sixteen seventeen eighteen nineteen").split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def spell(n: int) -> str:
    """0-999 as words (Whisper writes numbers as digits; scripts mix both)."""
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    if n < 1000:
        return ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + spell(n % 100))
    return str(n)


def words(text: str) -> list[str]:
    text = text.lower().replace("-", " ").replace(",", "")
    text = re.sub(r"\d+", lambda m: spell(int(m.group())), text)
    return re.findall(r"[a-z']+", text)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("video_dir", type=Path)
    parser.add_argument("--threshold", type=float, default=0.95)
    args = parser.parse_args()
    video = args.video_dir.resolve()
    sys.path.insert(0, str(video))
    from narration import lines
    from faster_whisper import WhisperModel

    model = WhisperModel("small.en", device="cpu", compute_type="int8")
    results, failing = {}, []
    for ln in lines():
        wav = video / "audio" / f"{ln['id']}.wav"
        if not wav.exists():
            failing.append(ln["id"])
            results[ln["id"]] = {"match": 0.0, "heard": "(missing)"}
            continue
        audio, rate = sf.read(wav, dtype="float32")
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        audio = np.interp(np.arange(0, len(audio), rate / 16000), np.arange(len(audio)), audio).astype(np.float32)
        heard = " ".join(seg.text for seg in model.transcribe(audio, beam_size=5)[0]).strip()
        ratio = difflib.SequenceMatcher(None, words(ln["say"]), words(heard)).ratio()
        results[ln["id"]] = {"match": round(ratio, 3), "heard": heard}
        if ratio < args.threshold:
            failing.append(ln["id"])
            print(f"  {ln['id']:<6} {ratio:5.1%}  heard: {heard[:80]}")
    (video / "audio" / "check.json").write_text(json.dumps(results, indent=1))
    mean = sum(r["match"] for r in results.values()) / max(1, len(results))
    print(f"audio check: mean {mean:.1%}, {len(failing)} below {args.threshold:.0%}" +
          (f": {','.join(failing)}" if failing else ""))
    print("FAILING=" + ",".join(failing))
    return 1 if failing else 0


if __name__ == "__main__":
    sys.exit(main())
