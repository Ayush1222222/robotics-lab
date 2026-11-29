"""Narration audio for a video folder, with open-source TTS (run in the audio venv).

  chatterbox  github.com/resemble-ai/chatterbox  (MIT; default, uses the GPU when available)
  kokoro      github.com/hexgrad/kokoro          (Apache-2.0; fast on CPU)

  python voice.py videos/<slug> [--engine chatterbox] [--exaggeration 0.5] [--only p1,t2] [--force]

Clips are cached by a hash of (text, engine settings): unchanged lines are not regenerated.
Writes <video>/audio/<id>.wav and audio/manifest.json ({"seconds": {...}, "hashes": {...}}).
"""
import argparse
import hashlib
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import soundfile as sf

warnings.filterwarnings("ignore")

parser = argparse.ArgumentParser()
parser.add_argument("video_dir", type=Path)
parser.add_argument("--engine", choices=["chatterbox", "kokoro"], default="chatterbox")
parser.add_argument("--voice", default="af_heart", help="kokoro voice id")
parser.add_argument("--speed", type=float, default=1.0, help="kokoro speed")
parser.add_argument("--exaggeration", type=float, default=0.5, help="chatterbox expressiveness (0.25-1.0)")
parser.add_argument("--cfg", type=float, default=0.5, help="chatterbox pacing weight")
parser.add_argument("--only", default="", help="comma-separated line ids")
parser.add_argument("--force", action="store_true", help="regenerate even if cached")
args = parser.parse_args()

video = args.video_dir.resolve()
sys.path.insert(0, str(video))
from narration import lines  # noqa: E402

out = video / "audio"
out.mkdir(exist_ok=True)
manifest_path = out / "manifest.json"
manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
seconds, hashes = manifest.get("seconds", {}), manifest.get("hashes", {})
settings = (f"kokoro:{args.voice}:{args.speed}" if args.engine == "kokoro"
            else f"chatterbox:{args.exaggeration}:{args.cfg}")

script = lines()
ids = {ln["id"] for ln in script}
only = set(filter(None, args.only.split(",")))
todo = []
for ln in script:
    h = hashlib.sha1(f"{settings}|{ln['say']}".encode()).hexdigest()[:12]
    cached = hashes.get(ln["id"]) == h and (out / f"{ln['id']}.wav").exists()
    if (only and ln["id"] in only) or (not only and (args.force or not cached)):
        todo.append((ln, h))

if todo:
    if args.engine == "kokoro":
        from kokoro import KPipeline

        pipeline = KPipeline(lang_code=args.voice[0])
        rate = 24000

        def speak(text: str) -> np.ndarray:
            return np.concatenate([np.asarray(a) for _, _, a in pipeline(text, voice=args.voice, speed=args.speed)])
    else:
        import torch
        from chatterbox.tts import ChatterboxTTS

        model = ChatterboxTTS.from_pretrained(device="cuda" if torch.cuda.is_available() else "cpu")
        rate = model.sr

        def speak(text: str) -> np.ndarray:
            return model.generate(text, exaggeration=args.exaggeration, cfg_weight=args.cfg).squeeze(0).cpu().numpy()

    for ln, h in todo:
        audio = speak(ln["say"])
        sf.write(out / f"{ln['id']}.wav", audio, rate)
        seconds[ln["id"]], hashes[ln["id"]] = round(len(audio) / rate, 3), h
        print(f"  {ln['id']:<6} {seconds[ln['id']]:5.1f}s  {ln['say'][:60]}")

# drop clips for lines that no longer exist
for stale in set(seconds) - ids:
    seconds.pop(stale, None), hashes.pop(stale, None)
    (out / f"{stale}.wav").unlink(missing_ok=True)
manifest_path.write_text(json.dumps({"engine": args.engine, "settings": settings,
                                     "seconds": seconds, "hashes": hashes}, indent=1))
print(f"voice: {len(todo)} generated, {len(script) - len(todo)} cached, {sum(seconds.values()):.0f}s total ({settings})")
