"""One job file -> a finished long video + Shorts + thumbnails + SEO, with no hand editing.

  python -m automation.editing.auto_video jobs/<id>.json

Job file (jobs/<id>.json):
{
  "id": "ice-cream", "topic": "How Ice Cream Is Made", "voice": "am_michael",
  "thumb": {"left": "MILK", "right": "ICE CREAM", "scenes": [0, 12]},
  "seo": {"title": "...", "intro": "...", "tags": [...], "sources": ["..."]},
  "scenes": [
    {"text": "narration for the long video", "short": "shorter line for Shorts (optional)",
     "query": "stock search words", "alt": ["fallback search"], "chapter": "Mixing",
     "file": "production/footage/x/clip.mp4", "ai": true}          # file/ai only for own/AI clips
  ],
  "shorts": [{"accent": "PART 1 · MILK TO MIX", "scenes": [0, 1, 2, 3]}],
  "publish": false, "privacy": "public"
}
Scene length follows its narration, so the video is as long as the script (aim 5-6 min = ~22 scenes).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from automation.common import ROOT, duration, get_logger, rel, run

log = get_logger("auto")
W, H, FPS = 1920, 1080, 30


def _tts_len(k, text: str, voice: str, speed: float) -> float:
    a, sr = k.create(text, voice=voice, speed=speed, lang="en-gb" if voice.startswith("b") else "en-us")
    return len(a) / sr


def _cut_scene(sources: list[Path], need: float, out: Path) -> Path:
    """Join source clips (cover-cropped to 1920x1080@30) to exactly `need` seconds; stretch if short."""
    segs, have = [], 0.0
    for s in sources:
        d = duration(s)
        start = 0.4 if d > 6 else 0.0
        take = min(d - start, need - have, 9.0)
        if take <= 0.5:
            continue
        segs.append((s, start, take))
        have += take
        if have >= need - 0.05:
            break
    stretch = max(1.0, need / max(have, 0.1))  # >1 = slow down to fill
    if stretch > 1.8:
        log.warning("%s: footage covers only %.1fs of %.1fs; slowing %.2fx", out.name, have, need, stretch)
    inputs, fc = [], []
    for i, (s, st, tk) in enumerate(segs):
        inputs += ["-ss", f"{st:.2f}", "-t", f"{tk:.3f}", "-i", rel(s)]
        fc.append(f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},"
                  f"fps={FPS},setsar=1,format=yuv420p[v{i}]")
    fc.append("".join(f"[v{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=0,"
              f"setpts=PTS*{stretch:.4f},fps={FPS},trim=0:{need:.3f}[vo]")
    inputs += ["-f", "lavfi", "-t", f"{need:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(fc),
         "-map", "[vo]", "-map", f"{len(segs)}:a", "-t", f"{need:.3f}",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac", rel(out)], log, cwd=ROOT)
    return out


def _thumb(job: dict, scene_files: list[Path], out_dir: Path) -> dict:
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
    from automation.common import brand_font

    t = job.get("thumb", {})
    a, b = t.get("scenes", [0, len(scene_files) - 1])
    frames = []
    for i in (a, b):
        p = out_dir / f"tf{i}.png"
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{duration(scene_files[i]) / 2:.2f}", "-i", rel(scene_files[i]),
             "-frames:v", "1", rel(p)], log, cwd=ROOT)
        frames.append(ImageEnhance.Color(Image.open(p).convert("RGB")).enhance(1.2))

    def fit(im, w, h):
        r = max(w / im.width, h / im.height)
        im = im.resize((int(im.width * r) + 1, int(im.height * r) + 1), Image.LANCZOS)
        x, y = (im.width - w) // 2, (im.height - h) // 2
        return im.crop((x, y, x + w, y + h))

    def text(d, xy, s, size, fill, maxw):
        f = brand_font(size, 800)
        while d.textlength(s, font=f) > maxw and size > 24:
            size -= 2
            f = brand_font(size, 800)
        d.text(xy, s, font=f, fill=fill, anchor="mm", stroke_width=max(3, size // 14), stroke_fill=(0, 0, 0))

    def arrow(d, cx, cy, s):
        d.polygon([(cx - s, cy - s * .45), (cx + s * .2, cy - s * .45), (cx + s * .2, cy - s), (cx + s, cy),
                   (cx + s * .2, cy + s), (cx + s * .2, cy + s * .45), (cx - s, cy + s * .45)],
                  fill=(242, 140, 40), outline=(0, 0, 0), width=6)

    left, right = t.get("left", "RAW"), t.get("right", "PRODUCT")
    # landscape 1280x720
    im = Image.new("RGB", (1280, 720))
    im.paste(fit(frames[0], 640, 720), (0, 0)); im.paste(fit(frames[1], 640, 720), (640, 0))
    shade = Image.new("L", (1280, 720), 0)
    ImageDraw.Draw(shade).rectangle([0, 470, 1280, 720], fill=200)
    im.paste(Image.new("RGB", im.size), (0, 0), shade.filter(ImageFilter.GaussianBlur(50)))
    d = ImageDraw.Draw(im)
    d.rectangle([636, 0, 644, 720], fill=(0, 0, 0)); arrow(d, 640, 300, 70)
    text(d, (640, 575), f"{left} → {right}", 110, (255, 255, 255), 1200)
    text(d, (640, 670), t.get("tag", "INSIDE THE FACTORY"), 44, (242, 140, 40), 1100)
    out = {"long": out_dir / f"{job['id']}-thumb.png"}
    im.save(out["long"])
    # one cover per Short (1080x1920), top/bottom halves from that Short's first and last scene
    for n, s in enumerate(job.get("shorts", []), 1):
        f1, f2 = out_dir / f"sf{n}a.png", out_dir / f"sf{n}b.png"
        for src, dst in ((scene_files[s["scenes"][0]], f1), (scene_files[s["scenes"][-1]], f2)):
            run(["ffmpeg", "-y", "-v", "error", "-ss", f"{duration(src) / 2:.2f}", "-i", rel(src), "-frames:v", "1", rel(dst)],
                log, cwd=ROOT)
        im = Image.new("RGB", (1080, 1920))
        im.paste(fit(Image.open(f1).convert("RGB"), 1080, 960), (0, 0))
        im.paste(fit(Image.open(f2).convert("RGB"), 1080, 960), (0, 960))
        shade = Image.new("L", im.size, 0)
        ImageDraw.Draw(shade).rectangle([0, 0, 1080, 560], fill=150)
        im.paste(Image.new("RGB", im.size), (0, 0), shade.filter(ImageFilter.GaussianBlur(40)))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 955, 1080, 965], fill=(0, 0, 0)); arrow(d, 540, 960, 90)
        words = job["topic"].upper().split()
        mid = (len(words) + 1) // 2
        text(d, (540, 200), " ".join(words[:mid]), 112, (255, 255, 255), 1000)
        text(d, (540, 330), " ".join(words[mid:]), 112, (255, 255, 255), 1000)
        text(d, (540, 455), s["accent"], 60, (242, 140, 40), 1000)
        out[f"short{n}"] = out_dir / f"{job['id']}-part{n}-cover.png"
        im.save(out[f"short{n}"])
    return out


def _clock(t: float) -> str:
    t = int(t)
    return f"{t // 60}:{t % 60:02d}"


def build(job_path: str) -> dict:
    from automation.editing.footage_short import build as render
    from automation.footage import stock
    from automation.voice.tts import _kokoro

    job = json.loads(Path(job_path).read_text(encoding="utf-8"))
    jid, voice = job["id"], job.get("voice", "am_michael")
    sp_long, sp_short = job.get("speed_long", 0.95), job.get("speed_short", 1.0)
    k = _kokoro()
    fdir = ROOT / "production" / "footage" / jid
    fdir.mkdir(parents=True, exist_ok=True)
    out_dir = ROOT / "output" / "jobs" / jid
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. narration length decides each scene's length
    lens = [_tts_len(k, s["text"], voice, sp_long) for s in job["scenes"]]
    need = [max(4.5, 0.35 + d + 0.75) for d in lens]

    # 2. footage per scene (own/AI file, else licensed stock), cut to exact length
    used, licenses, scene_files, any_ai = set(), [], [], False
    for i, (s, n) in enumerate(zip(job["scenes"], need)):
        if s.get("file"):
            srcs = [ROOT / s["file"]]
            any_ai |= bool(s.get("ai"))
        else:
            got = stock.fetch(jid, [s["query"], *s.get("alt", [])], n, used)
            srcs = [p for p, _ in got]
            licenses += [{**meta, "scene": i} for _, meta in got]
        scene_files.append(_cut_scene(srcs, n, fdir / f"scene_{i:02d}.mp4"))
        log.info("scene %d/%d ready (%.1fs)", i + 1, len(need), n)
    if licenses:
        stock.record_licenses(jid, licenses)
    tag = "Includes AI-generated visuals" if any_ai else ("Stock footage" if licenses else "")

    # 3. long video plan -> render
    t, chapters = 0.0, []
    for s, n in zip(job["scenes"], need):
        if s.get("chapter"):
            chapters.append((t, s["chapter"]))
        t += n
    long_id = f"{jid}-video"
    plan = {"format": "long", "visual_tag": tag, "crf": 22, "title": job["topic"].upper().split(" ARE ")[0:1] or [job["topic"]],
            "title_until": 6.5, "title_y": 0.12, "highlight": job.get("highlight", []),
            "clips": [{"file": rel(f), "narration": [[0.35, s["text"]]]} for f, s in zip(scene_files, job["scenes"])],
            "end_hold": {"seconds": 5.0, "narration": [[0.3, job.get("outro", "Follow MadeFrom for more.")]]}}
    plan["title"] = _split_title(job["topic"])
    plan["title_accent"] = job.get("title_accent", "")
    _save_plan(long_id, plan)
    files = {"long": render(long_id, voice, sp_long)}

    # 4. Shorts: same scenes, shorter lines, full frame over blurred fill
    for n, sh in enumerate(job.get("shorts", []), 1):
        clips, total = [], 0.0
        for i in sh["scenes"]:
            line = job["scenes"][i].get("short", job["scenes"][i]["text"])
            d = min(need[i], max(3.5, 0.25 + _tts_len(k, line, voice, sp_short) + 0.45))
            clips.append({"file": rel(scene_files[i]), "seconds": round(d, 3), "narration": [[0.25, line]]})
            total += d
        if total > 57:
            log.warning("short %d is %.1fs; YouTube Shorts work best under 60s", n, total)
        sid = f"{jid}-part{n}"
        _save_plan(sid, {"format": "shorts", "frame": "fit_blur", "fit_y": 0.31, "visual_tag": tag, "crf": 21,
                         "title": _split_title(job["topic"]), "title_accent": sh["accent"],
                         "highlight": job.get("highlight", []), "clips": clips,
                         "end_hold": {"seconds": 3.0, "narration": [[0.2, sh.get("outro", "Follow MadeFrom for more.")]]}})
        files[f"short{n}"] = render(sid, voice, sp_short)

    # 5. thumbnails + SEO
    thumbs = _thumb(job, scene_files, out_dir)
    seo = job["seo"]
    credits = sorted({f"{l['author']} ({l['source'].capitalize()})" for l in licenses})
    disclosure = ("About these visuals: some scenes are AI-generated illustrations of the real steps, not footage from a "
                  "real factory. " if any_ai else "") + "Narration is an AI voice (Kokoro). Factory setups vary; numbers are typical values from the sources."
    chap_txt = "\n".join(f"{_clock(c)} {name}" for c, name in chapters) if len(chapters) >= 3 else ""
    footage_txt = ("Stock footage: " + ", ".join(credits) + " via Pexels / Pixabay (free licenses).") if credits else ""
    src_txt = "Sources:\n" + "\n".join(f"- {s}" for s in seo.get("sources", []))
    long_desc = "\n\n".join(x for x in [seo["intro"], "Chapters:\n" + chap_txt if chap_txt else "", disclosure, footage_txt,
                                         src_txt, "MadeFrom: everything has a beginning. Subscribe for more.\n#HowItsMade #MadeFrom"] if x)
    meta = {"long": {"file": rel(files["long"]), "thumb": rel(thumbs["long"]), "title": seo["title"],
                     "description": long_desc.replace("<", "").replace(">", ""), "tags": seo["tags"]}}
    for n, sh in enumerate(job.get("shorts", []), 1):
        d = "\n\n".join(x for x in [sh.get("intro", seo["intro"]), disclosure, footage_txt, src_txt, "#shorts #HowItsMade"] if x)
        meta[f"short{n}"] = {"file": rel(files[f"short{n}"]), "thumb": rel(thumbs[f"short{n}"]),
                             "title": sh.get("title", f"{job['topic']} · Part {n} #shorts")[:100],
                             "description": d.replace("<", "").replace(">", ""), "tags": seo["tags"]}
    result = {"id": jid, "ai_visuals": any_ai, "privacy": job.get("privacy", "public"), "publish": bool(job.get("publish")),
              "videos": meta, "durations": {k2: round(duration(ROOT / v["file"]), 1) for k2, v in meta.items()}}
    (out_dir / "result.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    log.info("job %s done: %s", jid, result["durations"])
    return result


def _split_title(topic: str) -> list[str]:
    w = topic.upper().split()
    mid = (len(w) + 1) // 2
    return [" ".join(w[:mid]), " ".join(w[mid:])]


def _save_plan(pid: str, plan: dict) -> None:
    p = ROOT / "content" / "scripts" / f"{pid}.plan.json"
    p.write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    build(sys.argv[1])
