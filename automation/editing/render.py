"""Assemble scenes + voice + sfx + music + subtitles + watermark into the final MP4."""
from __future__ import annotations

import json
from pathlib import Path

from automation.common import ROOT, duration as media_duration, get_logger, load_config, rel, run
from automation.subtitles.subs import build_cues, write_ass, write_srt
from automation.visuals.scenes import frame_size, render_scene
from automation.voice.tts import voice_scenes, wav_seconds

log = get_logger("render")
SFX_DIR = ROOT / "assets" / "sound-effects"
MUSIC_DIR = ROOT / "assets" / "music"


def _find_sfx(name: str | None) -> Path | None:
    if not name:
        return None
    for ext in (".wav", ".mp3", ".ogg", ".flac"):
        p = SFX_DIR / f"{name}{ext}"
        if p.exists():
            return p
    return None


def build_audio(script, voice: dict, durations: list[float], out: Path, music: Path | None) -> dict:
    """Narration per scene padded to scene length, then sfx and ducked music, loudness-normalized."""
    vcfg = load_config("video")
    a = vcfg["audio"]
    rate = vcfg["encode"]["audio_rate"]
    inputs, filters, labels = [], [], []
    for i, (wav, dur) in enumerate(zip(voice["files"], durations)):
        if wav:
            inputs += ["-i", rel(wav)]
        else:
            inputs += ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", f"anullsrc=r={rate}:cl=mono"]
        filters.append(f"[{i}:a]aresample={rate},aformat=channel_layouts=mono,apad,atrim=0:{dur:.3f}[n{i}]")
        labels.append(f"[n{i}]")
    n = len(labels)
    # Cinematic narrator chain: clean lows, gentle compression, presence lift, short room tail.
    filters.append(f"{''.join(labels)}concat=n={n}:v=0:a=1,"
                   "highpass=f=75,equalizer=f=180:t=q:w=1:g=2,equalizer=f=3500:t=q:w=1.5:g=2.5,"
                   "acompressor=threshold=-20dB:ratio=3:attack=8:release=150:makeup=3,"
                   "aecho=0.85:0.6:45|85:0.10|0.06[voice]")
    mix_inputs = ["[voice]"]
    idx = n
    sfx_used, t = [], 0.0
    for s, dur in zip(script.scenes, durations):
        f = _find_sfx(s.get("sfx"))
        if f:
            inputs += ["-i", rel(f)]
            ms = int(t * 1000)
            filters.append(f"[{idx}:a]aresample={rate},aformat=channel_layouts=mono,atrim=0:{dur:.3f},"
                           f"volume={a['sfx_volume_db']}dB,adelay={ms}|{ms}[s{idx}]")
            mix_inputs.append(f"[s{idx}]")
            sfx_used.append(rel(f))
            idx += 1
        elif s.get("sfx"):
            log.warning("scene %s: sfx '%s' not in assets/sound-effects (skipped, logged)", s["n"], s["sfx"])
        t += dur
    total = sum(durations)
    if music:
        inputs += ["-stream_loop", "-1", "-i", rel(music)]
        filters.append(f"[{idx}:a]aresample={rate},aformat=channel_layouts=mono,atrim=0:{total:.3f},"
                       f"volume={a['music_volume_db']}dB,afade=t=out:st={max(0, total - 1.5):.3f}:d=1.5[mus]")
        filters.append("[voice]asplit=2[voice][vkey]")
        filters.append("[mus][vkey]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300[musd]")
        mix_inputs.append("[musd]")
    filters.append(f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:normalize=0:duration=first,"
                   f"loudnorm=I={a['target_lufs']}:TP={a['true_peak']}:LRA=11,aresample={rate}[out]")
    out.parent.mkdir(parents=True, exist_ok=True)
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(filters),
         "-map", "[out]", "-t", f"{total:.3f}", "-ac", "2", "-ar", str(rate), rel(out)], log, cwd=ROOT)
    return {"file": out, "sfx": sfx_used, "music": rel(music) if music else None}


def render(script, music: Path | None = None, engine: str | None = None) -> dict:
    w, h, fps = frame_size(script)
    enc = load_config("video")["encode"]
    brand = load_config("brand")
    work = ROOT / "production" / "renders" / script.id
    work.mkdir(parents=True, exist_ok=True)

    voice = voice_scenes(script, engine)
    durations = voice["durations"]
    speech = [wav_seconds(f) if f else None for f in voice["files"]]

    clips = []
    for s, dur in zip(script.scenes, durations):
        clips.append(render_scene(script, s, dur, ROOT / "production" / "scenes" / script.id / f"scene{s['n']:02d}.mp4"))
        log.info("scene %s rendered (%.2fs)%s", s["n"], dur, " [PLACEHOLDER]" if clips[-1]["placeholder"] else "")

    concat_list = work / "concat.txt"
    concat_list.write_text("".join(f"file '{c['file'].resolve().as_posix()}'\n" for c in clips), encoding="utf-8")
    video_only = work / "video_only.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", rel(concat_list),
         "-c", "copy", rel(video_only)], log, cwd=ROOT)

    if music is None:
        candidates = sorted(MUSIC_DIR.glob("*.mp3")) + sorted(MUSIC_DIR.glob("*.wav"))
        music = candidates[0] if candidates else None
    audio = build_audio(script, voice, durations, work / "mix.wav", music)

    cues = build_cues(script, durations, speech)
    srt = write_srt(cues, ROOT / "production" / "subtitles" / f"{script.id}.srt")
    hi = {w_.lower() for s in script.scenes for w_ in s.get("on_screen", "").split() if len(w_) > 3}
    ass = write_ass(cues, ROOT / "production" / "subtitles" / f"{script.id}.ass", w, h, hi)

    wm = ROOT / brand["watermark"]["file"]
    margin = brand["watermark"]["margin_px"]
    out_dir = ROOT / "output" / ("shorts" if script.is_shorts else "long-form")
    final = out_dir / f"{script.id}.mp4"
    out_dir.mkdir(parents=True, exist_ok=True)
    wm_w = int(w * (0.26 if script.is_shorts else 0.14))
    graph = (f"[2:v]scale={wm_w}:-1,format=rgba,colorchannelmixer=aa={brand['watermark']['opacity']}[wm];"
             f"[0:v][wm]overlay=W-w-{margin}:{margin}[vw];"
             f"[vw]subtitles={rel(ass)}:fontsdir=assets/fonts,format={enc['pix_fmt']}[v]")
    run(["ffmpeg", "-y", "-v", "error", "-i", rel(video_only), "-i", rel(audio["file"]), "-i", rel(wm),
         "-filter_complex", graph, "-map", "[v]", "-map", "1:a",
         "-c:v", enc["vcodec"], "-preset", enc["preset"], "-crf", str(enc["crf"]), "-r", str(fps),
         "-c:a", enc["acodec"], "-b:a", enc["audio_bitrate"], "-movflags", "+faststart",
         "-shortest", rel(final)], log, cwd=ROOT)

    manifest = {
        "id": script.id, "final": rel(final), "duration": media_duration(final),
        "voice_engine": voice["engine"], "scene_durations": durations,
        "placeholders": [c["scene"] for c in clips if c["placeholder"]],
        "media_types": sorted({c["media_type"] for c in clips if c["media_type"]}),
        "sfx": audio["sfx"], "music": audio["music"], "srt": rel(srt), "ass": rel(ass),
    }
    (work / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    log.info("final render: %s (%.1fs)", final, manifest["duration"])
    return manifest
