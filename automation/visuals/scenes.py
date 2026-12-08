"""Turn each script scene into a normalized video clip.

Media per scene (script 'media' field):
  - .mp4/.mov/.webm  -> scaled/cropped to frame, trimmed or looped to duration
  - .png/.jpg        -> slow Ken Burns push-in
  - null             -> storyboard PLACEHOLDER card (blocks approval in QC)
Every clip gets the on-screen text overlay and a short fade in/out.
"""
from __future__ import annotations

import textwrap
from pathlib import Path

from PIL import Image, ImageDraw

from automation.common import ROOT, brand_font, get_logger, hex_to_rgb, load_config, rel, run
from automation.visuals.brand_assets import industrial_background

log = get_logger("visuals")
VIDEO_EXT = {".mp4", ".mov", ".webm", ".mkv"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp"}


def frame_size(script) -> tuple[int, int, int]:
    v = load_config("video")["shorts" if script.is_shorts else "long"]
    return v["width"], v["height"], v["fps"]


def text_overlay(text: str, w: int, h: int, path: Path, tag: str | None = None) -> Path:
    """Transparent PNG with the scene's on-screen text, plus an optional small
    disclosure tag (e.g. 'Animated illustration') in the top-left corner."""
    colors = load_config("brand")["colors"]
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if tag:
        dt = ImageDraw.Draw(img)
        tf = brand_font(int(min(w, h) * 0.022), 600)
        dt.text((int(w * 0.04), int(min(w, h) * 0.035)), tag.upper(), font=tf, fill=(255, 255, 255, 150))
    if text:
        d = ImageDraw.Draw(img)
        size = int(w * (0.075 if h > w else 0.045))
        f = brand_font(size, 800)
        lines = textwrap.wrap(text, width=18 if h > w else 32)
        y = int(h * (0.16 if h > w else 0.10))
        for line in lines:
            tw = d.textlength(line, font=f)
            x = (w - tw) / 2
            d.text((x, y), line, font=f, fill=hex_to_rgb(colors["text"]),
                   stroke_width=max(3, size // 14), stroke_fill=(0, 0, 0))
            y += int(size * 1.2)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return path


def placeholder_card(scene: dict, w: int, h: int, path: Path) -> Path:
    colors = load_config("brand")["colors"]
    img = industrial_background(w, h, seed=scene["n"] * 13).convert("RGBA")
    d = ImageDraw.Draw(img)
    s = min(w, h)
    tag = brand_font(int(s * 0.03), 700)
    d.rounded_rectangle([int(w * 0.06), int(h * 0.42), int(w * 0.06) + int(s * 0.46), int(h * 0.42) + int(s * 0.06)],
                        radius=12, fill=(200, 40, 40, 230))
    d.text((int(w * 0.06) + 16, int(h * 0.42) + int(s * 0.012)), "PLACEHOLDER - add clip", font=tag, fill=(255, 255, 255))
    size = int(s * 0.07)
    stage = brand_font(size, 800)
    while d.textlength(scene["stage"], font=stage) > w * 0.88 and size > 20:
        size -= 2
        stage = brand_font(size, 800)
    d.text((int(w * 0.06), int(h * 0.50)), scene["stage"], font=stage, fill=hex_to_rgb(colors["primary"]))
    body = brand_font(int(s * 0.034), 500)
    y = int(h * 0.50) + int(s * 0.10)
    for line in textwrap.wrap(scene["visual"], width=34 if h > w else 60):
        d.text((int(w * 0.06), y), line, font=body, fill=hex_to_rgb(colors["text_muted"]))
        y += int(s * 0.05)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(path)
    return path


def render_scene(script, scene: dict, duration: float, out: Path) -> dict:
    """Render one scene clip (video only). Returns info incl. whether it is a placeholder."""
    w, h, fps = frame_size(script)
    enc = load_config("video")["encode"]
    fade = min(0.25, duration / 4)
    work = ROOT / "production" / "scenes" / script.id
    tags = {"procedural": "Animated illustration", "ai_reconstruction": "AI reconstruction",
            "stock_illustrative": "Illustrative footage"}
    overlay = text_overlay(scene.get("on_screen", ""), w, h, work / f"text{scene['n']:02d}.png",
                           tags.get(scene.get("media_type")) if scene.get("role", "process") == "process" else None)
    media = scene.get("media")
    placeholder = False
    if media and media.startswith("procedural:"):
        from automation.visuals.motion import render as render_motion
        src = render_motion(media.split(":", 1)[1], duration, w, h, fps,
                            work / f"motion{scene['n']:02d}.mp4", seed=scene["n"])
        kind = "video"
    elif media:
        src = ROOT / media
        if not src.exists():
            raise FileNotFoundError(f"scene {scene['n']}: media not found: {media}")
        kind = "video" if src.suffix.lower() in VIDEO_EXT else "image" if src.suffix.lower() in IMAGE_EXT else None
        if not kind:
            raise ValueError(f"scene {scene['n']}: unsupported media type {src.suffix}")
    else:
        src = placeholder_card(scene, w, h, work / f"placeholder{scene['n']:02d}.png")
        kind, placeholder = "image", True

    frames = int(round(duration * fps))
    cover = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
    if kind == "video":
        inputs = ["-stream_loop", "-1", "-i", rel(src)]
        base = f"[0:v]{cover},fps={fps},setsar=1"
    else:
        inputs = ["-loop", "1", "-framerate", str(fps), "-i", rel(src)]
        # Ken Burns: upscale 2x then slow zoom to 1.12 over the scene
        base = (f"[0:v]scale={w * 2}:{h * 2}:force_original_aspect_ratio=increase,crop={w * 2}:{h * 2},"
                f"zoompan=z='min(1+0.12*on/{frames},1.12)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                f":d=1:s={w}x{h}:fps={fps},setsar=1")
    graph = (f"{base}[b];[b][1:v]overlay=0:0,"
             f"fade=t=in:st=0:d={fade},fade=t=out:st={duration - fade:.3f}:d={fade},format={enc['pix_fmt']}[v]")
    out.parent.mkdir(parents=True, exist_ok=True)
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-i", rel(overlay), "-filter_complex", graph,
         "-map", "[v]", "-t", f"{duration:.3f}", "-r", str(fps), "-c:v", enc["vcodec"],
         "-preset", enc["preset"], "-crf", str(enc["crf"]), "-an", rel(out)], log, cwd=ROOT)
    return {"scene": scene["n"], "file": out, "placeholder": placeholder, "media_type": scene.get("media_type")}
