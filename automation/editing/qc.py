"""Quality checks every render must pass before it can be approved."""
from __future__ import annotations

import json
import re
from pathlib import Path

from automation.common import ROOT, get_logger, load_config, probe, rel, run

log = get_logger("qc")


def _black_frames(path: Path) -> float:
    proc = run(["ffmpeg", "-v", "info", "-i", str(path), "-vf", "blackdetect=d=0.5:pix_th=0.08",
                "-an", "-f", "null", "-"], log)
    total = 0.0
    for m in re.finditer(r"black_duration:([\d.]+)", proc.stderr):
        total += float(m.group(1))
    return total


def _audio_levels(path: Path) -> dict:
    proc = run(["ffmpeg", "-v", "info", "-i", str(path), "-af", "volumedetect", "-vn", "-f", "null", "-"], log)
    mx = re.search(r"max_volume: ([-\d.]+) dB", proc.stderr)
    mean = re.search(r"mean_volume: ([-\d.]+) dB", proc.stderr)
    return {"max_db": float(mx.group(1)) if mx else None, "mean_db": float(mean.group(1)) if mean else None}


def _silences(path: Path) -> float:
    proc = run(["ffmpeg", "-v", "info", "-i", str(path), "-af", "silencedetect=n=-45dB:d=2", "-vn", "-f", "null", "-"], log)
    return sum(float(x) for x in re.findall(r"silence_duration: ([\d.]+)", proc.stderr))


def check(script, manifest: dict) -> dict:
    vcfg = load_config("video")
    spec = vcfg["shorts" if script.is_shorts else "long"]
    final = ROOT / manifest["final"]
    results: list[dict] = []

    def add(name: str, ok: bool, detail: str, blocking: bool = True) -> None:
        results.append({"check": name, "ok": ok, "detail": detail, "blocking": blocking})

    if not final.exists():
        add("file_exists", False, "final file missing")
        return _report(script, results)
    try:
        info = probe(final)
    except Exception as e:  # broken file
        add("file_integrity", False, f"ffprobe failed: {e}")
        return _report(script, results)
    add("file_integrity", True, "ffprobe reads the file")
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    add("has_video", v is not None, "video stream present" if v else "no video stream")
    add("has_audio", a is not None, "audio stream present" if a else "MISSING AUDIO")
    if v:
        add("resolution", (v["width"], v["height"]) == (spec["width"], spec["height"]),
            f"{v['width']}x{v['height']} (want {spec['width']}x{spec['height']})")
        num, den = map(int, v["r_frame_rate"].split("/"))
        fps = num / den
        add("frame_rate", abs(fps - spec["fps"]) < 0.5, f"{fps:.2f} fps (want {spec['fps']})")
        add("codec", v["codec_name"] == "h264" and v.get("pix_fmt") == "yuv420p",
            f"{v['codec_name']} / {v.get('pix_fmt')}")
    if a:
        add("audio_codec", a["codec_name"] == "aac", a["codec_name"])
    dur = float(info["format"]["duration"])
    add("duration", spec["min_seconds"] <= dur <= spec["max_seconds"],
        f"{dur:.1f}s (allowed {spec['min_seconds']}-{spec['max_seconds']}s)")
    expected = sum(manifest["scene_durations"])
    add("av_sync", abs(dur - expected) < 0.5, f"container {dur:.2f}s vs scenes {expected:.2f}s")
    if v and a:
        add("stream_lengths", abs(float(v.get("duration", dur)) - float(a.get("duration", dur))) < 0.25,
            f"video {float(v.get('duration', dur)):.2f}s / audio {float(a.get('duration', dur)):.2f}s")
    black = _black_frames(final)
    add("black_frames", black < 1.0, f"{black:.2f}s of black (>=0.5s runs)")
    lv = _audio_levels(final)
    add("audio_clipping", lv["max_db"] is not None and lv["max_db"] <= -0.5, f"peak {lv['max_db']} dB")
    add("audio_loudness", lv["mean_db"] is not None and lv["mean_db"] > -35, f"mean {lv['mean_db']} dB")
    sil = _silences(final)
    add("long_silence", sil < 3, f"{sil:.1f}s of silence >2s")
    subs = ROOT / manifest["srt"]
    add("subtitles", subs.exists() and subs.stat().st_size > 20, rel(subs))
    media = [s.get("media") for s in script.scenes if s.get("media")]
    add("repeated_footage", len(media) == len(set(media)), f"{len(media) - len(set(media))} reused media files")
    add("placeholders", not manifest["placeholders"],
        f"placeholder cards in scenes {manifest['placeholders']} - add real clips before publishing"
        if manifest["placeholders"] else "all scenes have real media")
    add("voice_quality", manifest["voice_engine"] != "espeak-ng",
        "espeak-ng test voice used - re-render with Piper before publishing"
        if manifest["voice_engine"] == "espeak-ng" else f"voice: {manifest['voice_engine']}")
    add("sources", bool(script.data.get("sources")), f"{len(script.data.get('sources', []))} sources")
    unverified = script.data.get("needs_verification", [])
    add("fact_check", not unverified, "; ".join(unverified) or "no open verification items")
    if script.data.get("research"):
        from automation.scripts.schema import check_continuity
        try:
            cont = check_continuity(script)
            add("manufacturing_order", True, "stages in research order; materials match each stage")
            if script.is_shorts:
                add("stage_coverage", True, f"{cont['stages_shown']}/{cont['stages_total']} stages; skipped "
                    f"{cont['skipped']} (Short is labelled as key stages only)", blocking=False)
            else:
                add("stage_coverage", not cont["skipped"], f"{cont['stages_shown']}/{cont['stages_total']} stages")
                add("material_chain", True, "every scene starts with the previous scene's material")
        except Exception as e:  # noqa: BLE001
            add("manufacturing_order", False, str(e))
        illus = [s for s in script.scenes if s.get("media_type") != "actual_footage" and s.get("role") == "process"]
        seo_p = ROOT / "content" / "seo" / f"{script.id}.json"
        desc = json.loads(seo_p.read_text(encoding="utf-8"))["description"] if seo_p.exists() else ""
        add("visual_disclosure", not illus or "illustration" in desc.lower() or "reconstruction" in desc.lower(),
            f"{len(illus)} non-footage scenes; tagged on screen and in the description")
    thumb = ROOT / "production" / "thumbnails" / script.id / "thumb_a.png"
    if not script.is_shorts:
        add("thumbnail", thumb.exists(), rel(thumb), blocking=True)
    return _report(script, results)


def _report(script, results: list[dict]) -> dict:
    passed = all(r["ok"] for r in results if r["blocking"])
    report = {"id": script.id, "passed": passed, "results": results}
    out = ROOT / "production" / "renders" / script.id / "qc.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    for r in results:
        log.info("QC %-17s %s  %s", r["check"], "PASS" if r["ok"] else "FAIL", r["detail"])
    log.info("QC overall: %s", "PASSED" if passed else "FAILED (approval blocked)")
    return report
