"""MadeFrom command line.

  python -m automation.cli brand              build logo/banner/brand kit
  python -m automation.cli sfx                generate original sound effects + music bed
  python -m automation.cli voice-download     download Piper voice (run on your PC)
  python -m automation.cli voice-test         render 3 sample narrations to compare voices
  python -m automation.cli create-short chocolate          9:16 Short from content/scripts/chocolate-short.json
  python -m automation.cli create-documentary chocolate    16:9 documentary from chocolate-documentary.json
  python -m automation.cli create-both chocolate
  python -m automation.cli produce <script-id> [--force] [--engine kokoro]
  python -m automation.cli approve chocolate-short --by Owais [--at "2026-12-10 06:00"]
  python -m automation.cli upload chocolate-short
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
    dv.add_argument("--voice", default="kokoro", help="'kokoro' (default) or a Piper voice name")
    sub.add_parser("voice-test")
    pr = sub.add_parser("produce")
    pr.add_argument("script")
    pr.add_argument("--force", action="store_true")
    pr.add_argument("--engine", choices=["kokoro", "piper", "espeak-ng"])
    cs = sub.add_parser("create-short", help="render <topic>-short (9:16, 1080x1920)")
    cs.add_argument("topic")
    cdoc = sub.add_parser("create-documentary", help="render <topic>-documentary (16:9, 1920x1080)")
    cdoc.add_argument("topic")
    cb = sub.add_parser("create-both", help="render both formats for one topic")
    cb.add_argument("topic")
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
        from automation.voice.tts import download_kokoro, download_voice
        print(download_kokoro() if a.voice == "kokoro" else download_voice(a.voice))
    elif a.cmd == "voice-test":
        from automation.common import load_config
        from automation.voice.tts import synthesize, wav_seconds
        text = ("This chocolate bar started as a fruit. It grows on the cocoa tree, inside a pod like this. "
                "Each pod holds around thirty to forty beans, wrapped in sweet white pulp.")
        out = ROOT / "production" / "audio" / "voice-test"
        for v in load_config("voice")["kokoro"]["candidates"]:
            f = synthesize(text, out / f"kokoro_{v}.wav", "kokoro", voice=v)
            print(f"kokoro {v}: {f} ({wav_seconds(f):.1f}s)")
        print("Listen, then set kokoro.voice in config/voice.json")
    elif a.cmd == "produce":
        from automation.pipeline import run_job
        job = run_job(a.script, force=a.force, engine=a.engine)
        print(json.dumps({k: v.get("status") for k, v in job["steps"].items()}, indent=2))
        print("READY FOR REVIEW" if job.get("ready_for_review") else "NOT READY - see qc.json")
    elif a.cmd in ("create-short", "create-documentary", "create-both"):
        from automation.pipeline import run_job
        kinds = {"create-short": ["short"], "create-documentary": ["documentary"],
                 "create-both": ["short", "documentary"]}[a.cmd]
        for k in kinds:
            job = run_job(f"{a.topic}-{k}", force=True)
            print(f"{a.topic}-{k}:", "READY FOR REVIEW" if job.get("ready_for_review") else "NOT READY - see qc.json")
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
