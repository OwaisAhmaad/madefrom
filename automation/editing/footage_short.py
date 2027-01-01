"""Assemble a video from real or AI-generated footage clips (e.g. Canva, Flow,
licensed stock) with one narrator voice, timed subtitles, ducked ambience,
a music bed, watermark and a disclosure tag.

Plan file (content/scripts/<id>.plan.json):
{
  "format": "shorts" | "long",
  "visual_tag": "AI-generated visuals",
  "clips": [{"file": "production/footage/<id>/clip1.mp4", "seconds": 15,
             "narration": [[start_s, "line"], ...]}, ...],
  "end_hold": {"seconds": 3.0, "narration": [[0.2, "Follow MadeFrom..."]]}
}
Run:  python -m automation.editing.footage_short <id> [--voice af_heart]
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import soundfile as sf

from automation.common import ROOT, duration, get_logger, load_config, rel, run
from automation.subtitles.subs import _chunks, write_ass, write_srt
from automation.visuals.scenes import text_overlay

log = get_logger("footage")


def _title_png(plan: dict, W: int, H: int, out: Path) -> Path:
    """Big headline lines (+ optional accent line) on a transparent full-frame PNG."""
    from PIL import Image, ImageDraw, ImageFilter
    from automation.common import brand_font

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d, sd = ImageDraw.Draw(img), ImageDraw.Draw(shadow)
    shorts = H > W
    size = int(W * (0.088 if shorts else 0.05))
    y = int(H * plan.get("title_y", 0.115 if shorts else 0.70))
    rows = [(t, size, (255, 255, 255, 255)) for t in plan["title"]]
    if plan.get("title_accent"):
        rows.append((plan["title_accent"], int(size * 0.62), (242, 140, 40, 255)))
    for text, sz, col in rows:
        f = brand_font(sz, 800)
        while d.textlength(text, font=f) > W * 0.9 and sz > 20:
            sz -= 2
            f = brand_font(sz, 800)
        w = d.textlength(text, font=f)
        x = (W - w) / 2 if shorts else int(W * 0.06)
        sd.text((x + 4, y + 5), text, font=f, fill=(0, 0, 0, 200))
        d.text((x, y), text, font=f, fill=col, stroke_width=max(2, sz // 22), stroke_fill=(0, 0, 0, 255))
        y += int(sz * 1.18)
    shadow = shadow.filter(ImageFilter.GaussianBlur(6))
    shadow.alpha_composite(img)
    shadow.save(out)
    return out


def _card_png(card: dict, W: int, H: int, out: Path) -> Path:
    """Fact card: big value + small label on a dark rounded panel with a brand-orange accent bar."""
    from PIL import Image, ImageDraw, ImageFilter
    from automation.common import brand_font

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    big, small = card["text"], card.get("sub", "")
    U = min(W, 1080) * (0.62 if W > H else 1.0)
    fb, fs = brand_font(int(U * 0.095), 800), brand_font(int(U * (0.058 if W > H else 0.040)), 700)
    while d.textlength(big, font=fb) > min(W, 1080) * 0.78:
        fb = brand_font(fb.size - 4, 800)
    while small and d.textlength(small, font=fs) > W * 0.78:
        fs = brand_font(fs.size - 2, 700)
    bw = max(d.textlength(big, font=fb), d.textlength(small, font=fs) if small else 0) + min(W, 1080) * 0.10
    bh = fb.size * 1.25 + (fs.size * 1.5 if small else 0) + W * 0.05
    x0, y0 = (W - bw) / 2, H * card.get("y", 0.17)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x0 + 8, y0 + 12, x0 + bw + 8, y0 + bh + 12], radius=34, fill=(0, 0, 0, 150))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=34, fill=(14, 14, 18, 225), outline=(242, 140, 40, 255), width=5)
    d.rounded_rectangle([x0 + 26, y0 + 22, x0 + 40, y0 + bh - 22], radius=7, fill=(242, 140, 40, 255))
    cy = y0 + W * 0.025
    d.text((W / 2, cy), big, font=fb, fill=(255, 255, 255, 255), anchor="ma")
    if small:
        d.text((W / 2, cy + fb.size * 1.2), small, font=fs, fill=(242, 140, 40, 255), anchor="ma")
    img.save(out)
    return out


def _whoosh(out: Path) -> Path:
    """Short filtered-noise swoosh used on cuts (generated, no licensing needed)."""
    if not out.exists():
        run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anoisesrc=d=0.5:c=pink:a=0.6:r=48000",
             "-af", "highpass=f=300,lowpass=f=5000,afade=t=in:d=0.18,afade=t=out:st=0.2:d=0.3,volume=0.8",
             rel(out)], log, cwd=ROOT)
    return out


def build(plan_id: str, voice: str = "af_heart", speed: float = 1.0) -> Path:
    from automation.voice.tts import _kokoro

    plan = json.loads((ROOT / "content" / "scripts" / f"{plan_id}.plan.json").read_text(encoding="utf-8"))
    shorts = plan.get("format", "shorts") == "shorts"
    vcfg = load_config("video")
    spec = vcfg["shorts" if shorts else "long"]
    W, H, fps = spec["width"], spec["height"], spec["fps"]
    enc, a = vcfg["encode"], vcfg["audio"]
    work = ROOT / "production" / "renders" / plan_id
    work.mkdir(parents=True, exist_ok=True)

    # 1. timeline: clip offsets + narration lines at absolute times
    t0, lines, clips = 0.0, [], []
    for c in plan["clips"]:
        f = ROOT / c["file"]
        if not f.exists():
            raise FileNotFoundError(f"missing clip {c['file']}")
        sp = c.get("speed", 1.0)  # <1 = slow motion (frames interpolated)
        ss = c.get("ss", 0.0)    # start offset inside the source clip (split one clip into several shots)
        dur = min(duration(f) - ss, c.get("seconds", 999)) / sp
        clips.append((f, dur, sp))
        lines += [(t0 + s, txt) for s, txt in c["narration"]]
        t0 += dur
    hold = plan.get("end_hold", {})
    hold_s = hold.get("seconds", 0.0)
    lines += [(t0 + s, txt) for s, txt in hold.get("narration", [])]
    total = t0 + hold_s

    # 2. voice: one narrator for every line
    k = _kokoro()
    vdir = ROOT / "production" / "audio" / plan_id
    vdir.mkdir(parents=True, exist_ok=True)
    voiced = []
    for i, (start, txt) in enumerate(lines):
        audio, sr = k.create(txt, voice=voice, speed=speed, lang="en-gb" if voice.startswith("b") else "en-us")
        p = vdir / f"line{i:02d}_{voice}.wav"
        sf.write(p, audio, sr)
        if plan.get("pro", True):
            from automation.editing.pro import voice_fx
            voice_fx(p)
        voiced.append((start, txt, p, len(audio) / sr))
    for (s1, t1, _, d1), (s2, _, _, _) in zip(voiced, voiced[1:]):
        if s1 + d1 > s2 + 0.05:
            log.warning("line overlaps the next by %.2fs: %s", s1 + d1 - s2, t1)

    # 3. picture: scale each clip to the frame (cover), light sharpen, concat, hold the last frame
    parts = []
    grade = ""
    if plan.get("pro", True) and plan.get("grade", "teal_orange"):
        from automation.editing.pro import grade_vf
        grade = "," + grade_vf(plan.get("grade", "teal_orange"), plan.get("grain", 4), strength=plan.get("grade_strength", 0.8))
    for i, (f, dur, sp) in enumerate(clips):
        g = "" if (plan["clips"][i].get("no_grade") or Path(f).name.startswith("end")) else grade
        cc = plan["clips"][i]
        ss = cc.get("ss", 0.0)
        zm = ""
        if cc.get("zoom"):  # [z_start, z_end] slow push-in / pull-out (punch-in feel on a cut)
            z0, z1 = cc["zoom"]
            nf = max(1, int(dur * fps))
            sw, sh = (int(v) for v in subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                      "stream=width,height", "-of", "csv=p=0", str(ROOT / f)], capture_output=True, text=True).stdout.strip().split(",")[:2])
            zm = (f"fps={fps},scale={sw * 2}:{sh * 2}:flags=lanczos,zoompan=z='{z0}+({z1}-{z0})*on/{nf}':d=1:"
                  f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={sw}x{sh}:fps={fps},")
        out = work / f"part{i}.mp4"
        slow = "" if sp == 1.0 else f"setpts=PTS/{sp},minterpolate=fps={fps}:mi_mode=mci:mc_mode=aobmc:vsbmc=1,"
        slow = slow + zm
        atempo = [] if sp == 1.0 else ["-af", f"atempo={sp}"]
        if plan["clips"][i].get("frame", plan.get("frame")) == "fit_blur":
            # whole landscape shot, sharp, centred over a blurred, darkened copy of itself
            fy = int(H * plan.get("fit_y", 0.31))
            vf = (f"{slow}split=2[bg][fg];"
                  f"[bg]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3,eq=brightness=-0.12:saturation=0.9[b];"
                  f"[fg]scale={int(W * plan.get('fit_scale', 1.0)) // 2 * 2}:-2:flags=lanczos,crop={W}:ih,unsharp=5:5:0.6[f];[b][f]overlay=0:{fy}{g},fps={fps},format={enc['pix_fmt']}")
        else:
            vf = (f"{slow}scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},"
                  f"unsharp=5:5:0.6{g},fps={fps},format={enc['pix_fmt']}")
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{ss:.3f}", "-i", rel(f), *atempo, "-t", f"{dur:.3f}",
             "-filter_complex" if ("split" in vf or "[" in vf) else "-vf", vf,
             "-c:v", enc["vcodec"], "-preset", enc["preset"], "-crf", "18",
             "-c:a", "aac", "-ar", str(enc["audio_rate"]), "-ac", "2", rel(out)], log, cwd=ROOT)
        parts.append(out)
    lst = work / "parts.txt"
    lst.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in parts), encoding="utf-8")
    joined = work / "joined.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", rel(lst), "-c", "copy", rel(joined)], log, cwd=ROOT)

    # 4. subtitles from the exact narration and measured line lengths
    cues = []
    for start, txt, _, d in voiced:
        chunks = _chunks(txt, vcfg["subtitles"]["max_chars_per_line"])
        words = sum(len(c.split()) for c in chunks)
        cur = start
        for c in chunks:
            dd = d * len(c.split()) / words
            cues.append((cur, cur + dd, c))
            cur += dd
    srt = write_srt(cues, ROOT / "production" / "subtitles" / f"{plan_id}.srt")
    ass = write_ass(cues, ROOT / "production" / "subtitles" / f"{plan_id}.ass", W, H,
                    set(plan.get("highlight", [])))

    # 5. overlay: optional on-screen tag (top-left, off by default: AI disclosure is done via YouTube's
    #    "altered content" setting + the description) + brand watermark
    if plan.get("show_visual_tag"):
        tag = text_overlay("", W, H, work / "tag.png", plan.get("visual_tag", "AI-generated visuals"))
    else:
        from PIL import Image
        tag = work / "tag.png"
        Image.new("RGBA", (W, H), (0, 0, 0, 0)).save(tag)
    brand = load_config("brand")
    wm = ROOT / brand["watermark"]["file"]
    wm_w = int(W * (0.26 if shorts else 0.14))
    music = ROOT / "assets" / "music" / "madefrom_ambient_bed.wav"
    title_png = _title_png(plan, W, H, work / "title.png") if plan.get("title") else None

    # 6. audio: narration (voice chain) + clip ambience ducked under it + music bed, loudness-normalised
    inputs = ["-i", rel(joined), "-i", rel(tag), "-i", rel(wm), "-stream_loop", "-1", "-i", rel(music)]
    fc, vlabels = [], []
    for i, (start, _, p, _) in enumerate(voiced):
        inputs += ["-i", rel(p)]
        ms = int(start * 1000)
        fc.append(f"[{4 + i}:a]aresample=48000,aformat=channel_layouts=mono,adelay={ms}|{ms}[v{i}]")
        vlabels.append(f"[v{i}]")
    fc.append(f"{''.join(vlabels)}amix=inputs={len(vlabels)}:normalize=0,apad=whole_dur={total:.3f},"
              + ("aecho=0.85:0.6:35:0.05," if plan.get("pro", True) else
                 "highpass=f=75,equalizer=f=3500:t=q:w=1.5:g=2,"
                 "acompressor=threshold=-20dB:ratio=3:attack=8:release=150:makeup=3,aecho=0.85:0.6:40:0.07,")
              + "asplit=2[voice][vkey]")
    fc.append(f"[0:a]aresample=48000,aformat=channel_layouts=mono,apad=whole_dur={total:.3f},volume={plan.get('ambience_db', -6)}dB[amb]")
    fc.append("[vkey]asplit=2[k1][k2]")
    fc.append(f"[amb][k1]sidechaincompress=threshold=0.02:ratio={plan.get('duck_ratio', 6)}:attack=15:release=350[ambd]")
    fc.append(f"[3:a]aresample=48000,aformat=channel_layouts=mono,atrim=0:{total:.3f},volume={a['music_volume_db'] - 2 + plan.get('music_offset_db', 0)}dB,"
              f"afade=t=in:d=1,afade=t=out:st={max(0, total - 2):.3f}:d=2[mus]")
    fc.append("[mus][k2]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=400[musd]")
    mix_in, n_mix = "[voice][ambd][musd]", 3
    if plan.get("sfx_cuts", plan.get("pro", True)) and len(clips) > 1:
        (ROOT / "assets" / "sfx").mkdir(parents=True, exist_ok=True)
        wh = _whoosh(ROOT / "assets" / "sfx" / "whoosh.wav")
        cuts, acc = [], 0.0
        for _, d_, _ in clips[:-1]:
            acc += d_
            cuts.append(acc)
        base = sum(1 for t in inputs if t == "-i")
        for j, tc in enumerate(cuts):
            inputs += ["-i", rel(wh)]
            ms = max(0, int((tc - 0.22) * 1000))
            fc.append(f"[{base + j}:a]aresample=48000,aformat=channel_layouts=mono,adelay={ms}|{ms},volume={plan.get('sfx_db', -17)}dB[sx{j}]")
        fc.append("".join(f"[sx{j}]" for j in range(len(cuts))) + f"amix=inputs={len(cuts)}:normalize=0[sfx]")
        mix_in, n_mix = mix_in + "[sfx]", 4
    fc.append(f"{mix_in}amix=inputs={n_mix}:normalize=0:duration=first,"
              f"loudnorm=I={a['target_lufs']}:TP={a['true_peak']}:LRA=11,aresample=48000[aout]")
    # picture: hold last frame for the end card, overlays, burned subtitles
    fc.append(f"[0:v]tpad=stop_mode=clone:stop_duration={hold_s:.3f}[vh]")
    fc.append(f"[2:v]scale={wm_w}:-1,format=rgba,colorchannelmixer=aa={brand['watermark']['opacity']}[wm]")
    fc.append(f"[vh][1:v]overlay=0:0[vt];[vt][wm]overlay=W-w-{brand['watermark']['margin_px']}:{brand['watermark']['margin_px']}[vw]")
    if title_png:
        ti = sum(1 for t in inputs if t == "-i")
        inputs += ["-i", rel(title_png)]
        until = plan.get("title_until")
        en = "" if until is None else f":enable='lte(t,{until})'"
        fc.append(f"[vw][{ti}:v]overlay=0:0{en}[vw2]")
        vw = "vw2"
    else:
        vw = "vw"
    for j, card in enumerate(plan.get("cards", [])):
        png = _card_png(card, W, H, work / f"card{j}.png")
        ci = sum(1 for t in inputs if t == "-i")
        inputs += ["-loop", "1", "-t", f"{total:.3f}", "-i", rel(png)]
        a0, a1 = card["t"], card["t"] + card.get("d", 3.0)
        fc.append(f"[{ci}:v]format=rgba,fade=t=in:st={a0}:d=0.18:alpha=1,fade=t=out:st={a1 - 0.2:.2f}:d=0.2:alpha=1[cd{j}]")
        fc.append(f"[{vw}][cd{j}]overlay=0:0:enable='between(t,{a0},{a1})'[vc{j}]")
        vw = f"vc{j}"
    fc.append(f"[{vw}]subtitles={rel(ass)}:fontsdir=assets/fonts,format={enc['pix_fmt']}[vout]")
    out_dir = ROOT / "output" / ("shorts" if shorts else "long-form")
    out_dir.mkdir(parents=True, exist_ok=True)
    final = out_dir / f"{plan_id}.mp4"
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(fc),
         "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.3f}", "-r", str(fps),
         "-c:v", enc["vcodec"], "-preset", enc["preset"], "-crf", str(plan.get("crf", 18)), "-pix_fmt", enc["pix_fmt"],
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", rel(final)], log, cwd=ROOT)
    manifest = {"id": plan_id, "final": rel(final), "duration": duration(final), "voice": f"kokoro:{voice}",
                "clips": [rel(f) for f, _, _ in clips], "srt": rel(srt), "lines": [(round(s, 2), t) for s, t, _, _ in voiced]}
    (work / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    log.info("footage video: %s (%.1fs)", rel(final), manifest["duration"])
    return final


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--voice", default="af_heart")
    ap.add_argument("--speed", type=float, default=1.0)
    x = ap.parse_args()
    build(x.plan, x.voice, x.speed)
