"""MadeFrom command line.

  python -m automation.cli brand              build logo/banner/brand kit
  python -m automation.cli sfx                generate original sound effects + music bed
  python -m automation.cli voice-download     download Piper voice (run on your PC)
  python -m automation.cli voice-test         render 3 sample narrations to compare voices
  python -m automation.cli produce day01-chocolate [--force] [--engine espeak-ng]
  python -m automation.cli approve day01-chocolate --by Owais [--at "2026-12-10 06:00"]
  python -m automation.cli upload day01-chocolate
  python -m automation.cli report             weekly analytics (needs YouTube API)
"""
from __future__ import annotations

import argparse
import json
import sys

from automation.common import ROOT


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="madefrom")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("brand")
    sub.add_parser("sfx")
    dv = sub.add_parser("voice-download")
    dv.add_argument("--voice", default="en_US-ryan-high")
    sub.add_parser("voice-test")
    pr = sub.add_parser("produce")
    pr.add_argument("script")
    pr.add_argument("--force", action="store_true")
    pr.add_argument("--engine", choices=["piper", "espeak-ng"])
    apv = sub.add_parser("approve")
    apv.add_argument("script")
    apv.add_argument("--by", required=True)
    apv.add_argument("--at", help="publish time, local, 'YYYY-MM-DD HH:MM'")
    apv.add_argument("--privacy", choices=["private", "unlisted", "public"])
    up = sub.add_parser("upload")
    up.add_argument("script")
    sub.add_parser("report")
    a = ap.parse_args(argv)

    if a.cmd == "brand":
        from automation.visuals.brand_assets import build_all
        build_all()
    elif a.cmd == "sfx":
        from automation.editing.sfx_gen import generate
        generate()
    elif a.cmd == "voice-download":
        from automation.voice.tts import download_voice
        print(download_voice(a.voice))
    elif a.cmd == "voice-test":
        from automation.voice.tts import VOICE_PATHS, synthesize, wav_seconds, available_engine
        import shutil
        from automation.common import load_config
        text = ("Each pod holds around thirty to forty beans, wrapped in sweet white pulp. "
                "The beans ferment under banana leaves for several days.")
        out = ROOT / "production" / "audio" / "voice-test"
        cfg = load_config("voice")
        tried = 0
        for name in VOICE_PATHS:
            model = ROOT / "models" / "piper" / f"{name}.onnx"
            if model.exists():
                cfg_model = cfg["piper"]["model"]
                cfg["piper"]["model"] = f"models/piper/{name}.onnx"
                (ROOT / "config" / "voice.json").write_text(json.dumps(cfg, indent=2))
                f = synthesize(text, out / f"{name}.wav", "piper")
                print(f"{name}: {f} ({wav_seconds(f):.1f}s)")
                cfg["piper"]["model"] = cfg_model
                (ROOT / "config" / "voice.json").write_text(json.dumps(cfg, indent=2))
                tried += 1
        if shutil.which("espeak-ng"):
            f = synthesize(text, out / "espeak-ng.wav", "espeak-ng")
            print(f"espeak-ng (test only): {f}")
        if not tried:
            print("No Piper voices downloaded yet. Run: python -m automation.cli voice-download --voice <name>")
    elif a.cmd == "produce":
        from automation.pipeline import run_job
        job = run_job(a.script, force=a.force, engine=a.engine)
        print(json.dumps({k: v.get("status") for k, v in job["steps"].items()}, indent=2))
        print("READY FOR REVIEW" if job.get("ready_for_review") else "NOT READY - see qc.json")
    elif a.cmd == "approve":
        from automation.youtube.upload import approve
        print(approve(a.script, a.by, a.at, a.privacy))
    elif a.cmd == "upload":
        from automation.youtube.upload import upload
        print(json.dumps(upload(a.script), indent=2))
    elif a.cmd == "report":
        from automation.analytics.report import weekly
        weekly()
    return 0


if __name__ == "__main__":
    sys.exit(main())
