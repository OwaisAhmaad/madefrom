"""Generate the MadeFrom brand kit: logo (SVG + PNG), profile picture, banner,
watermark, social cover and an intro/outro card. Pure Pillow, no paid tools.

Run:  python -m automation.visuals.brand_assets
"""
from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from automation.common import ROOT, brand_font, get_logger, hex_to_rgb, load_config

OUT = ROOT / "assets" / "branding"
log = get_logger("brand")


def _c(name: str, alpha: int = 255) -> tuple[int, int, int, int]:
    return (*hex_to_rgb(load_config("brand")["colors"][name]), alpha)


# ---------------------------------------------------------------- backgrounds
def industrial_background(w: int, h: int, seed: int = 7, glow_xy: tuple[float, float] = (0.5, 0.55)) -> Image.Image:
    """Dark cinematic backdrop: warm furnace glow, blueprint grid, gear outlines, film grain."""
    rnd = random.Random(seed)
    img = Image.new("RGB", (w, h), _c("background")[:3])
    # warm radial glow
    glow = Image.new("L", (w, h), 0)
    gd = ImageDraw.Draw(glow)
    cx, cy = int(w * glow_xy[0]), int(h * glow_xy[1])
    r = int(max(w, h) * 0.55)
    for i in range(40, 0, -1):
        rr = int(r * i / 40)
        gd.ellipse([cx - rr, cy - rr * 0.6, cx + rr, cy + rr * 0.6], fill=int(150 * (1 - i / 40) ** 1.6))
    glow = glow.filter(ImageFilter.GaussianBlur(max(w, h) // 30))
    warm = Image.new("RGB", (w, h), _c("primary_dark")[:3])
    img = Image.composite(warm, img, glow)

    over = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(over)
    step = max(40, w // 40)
    for x in range(0, w, step):
        od.line([(x, 0), (x, h)], fill=(255, 255, 255, 10), width=1)
    for y in range(0, h, step):
        od.line([(0, y), (w, y)], fill=(255, 255, 255, 10), width=1)
    # gear outlines
    for _ in range(5):
        gx, gy = rnd.randint(0, w), rnd.randint(0, h)
        gr = rnd.randint(min(w, h) // 10, min(w, h) // 4)
        _gear(od, gx, gy, gr, teeth=rnd.randint(10, 18), fill=(255, 255, 255, 18), width=max(2, w // 900))
    img = Image.alpha_composite(img.convert("RGBA"), over)

    # vignette
    import numpy as np
    yy, xx = np.mgrid[0:h, 0:w]
    dist = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    vig = Image.fromarray((np.clip(1.35 - dist * 0.75, 0, 1) * 255).astype("uint8"), "L")
    black = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    img = Image.composite(img, black, vig)

    # grain
    noise = Image.effect_noise((w, h), 18).convert("RGBA")
    noise.putalpha(14)
    img = Image.alpha_composite(img, noise)
    return img.convert("RGB")


def _gear(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int, teeth: int, fill, width: int) -> None:
    pts = []
    for i in range(teeth * 4):
        ang = 2 * math.pi * i / (teeth * 4)
        rr = r if (i % 4) in (0, 1) else r * 0.86
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    pts.append(pts[0])
    d.line(pts, fill=fill, width=width)
    d.ellipse([cx - r * 0.35, cy - r * 0.35, cx + r * 0.35, cy + r * 0.35], outline=fill, width=width)


# ---------------------------------------------------------------- logo pieces
def monogram(size: int, transparent: bool = True) -> Image.Image:
    """Rounded-square icon: 'MF' with an orange origin dot, works at 48px."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0) if transparent else _c("background"))
    d = ImageDraw.Draw(img)
    pad = int(size * 0.06)
    d.rounded_rectangle([pad, pad, size - pad, size - pad], radius=int(size * 0.22), fill=_c("background"),
                        outline=_c("primary"), width=max(2, size // 40))
    f = brand_font(int(size * 0.40), 900)
    text = "MF"
    bb = d.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x = (size - tw) / 2 - bb[0]
    y = (size - th) / 2 - bb[1] - size * 0.03
    d.text((x, y), "M", font=f, fill=_c("text"))
    mw = d.textlength("M", font=f)
    d.text((x + mw, y), "F", font=f, fill=_c("primary"))
    dot = size * 0.055
    dx, dy = size / 2, size * 0.76
    d.ellipse([dx - dot, dy - dot, dx + dot, dy + dot], fill=_c("primary"))
    d.line([(dx + dot * 1.8, dy), (size * 0.70, dy)], fill=_c("text_muted"), width=max(2, size // 70))
    d.line([(size * 0.30, dy), (dx - dot * 1.8, dy)], fill=_c("text_muted", 120), width=max(2, size // 70))
    return img


def wordmark(height: int, on_dark: bool = True) -> Image.Image:
    f = brand_font(height, 800)
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    w1 = tmp.textlength("Made", font=f)
    w2 = tmp.textlength("From", font=f)
    bb = tmp.textbbox((0, 0), "MadeFrom", font=f)
    w, h = int(w1 + w2 + height * 0.6), int(bb[3] + height * 0.3)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((0, 0), "Made", font=f, fill=_c("text") if on_dark else _c("background"))
    d.text((w1, 0), "From", font=f, fill=_c("primary"))
    return img.crop(img.getbbox())


def full_logo(height: int) -> Image.Image:
    icon = monogram(height)
    wm = wordmark(int(height * 0.48))
    gap = int(height * 0.18)
    img = Image.new("RGBA", (icon.width + gap + wm.width + int(height * 0.06), height), (0, 0, 0, 0))
    img.paste(icon, (0, 0), icon)
    img.paste(wm, (icon.width + gap, (height - wm.height) // 2), wm)
    return img


def logo_svg() -> str:
    b = load_config("brand")["colors"]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="300" viewBox="0 0 1200 300">
  <title>MadeFrom logo</title>
  <g id="icon">
    <rect x="18" y="18" width="264" height="264" rx="66" fill="{b['background']}" stroke="{b['primary']}" stroke-width="8"/>
    <text x="150" y="172" text-anchor="middle" font-family="Montserrat, Arial, sans-serif" font-weight="900" font-size="120">
      <tspan fill="{b['text']}">M</tspan><tspan fill="{b['primary']}">F</tspan>
    </text>
    <line x1="90" y1="228" x2="132" y2="228" stroke="{b['text_muted']}" stroke-opacity="0.5" stroke-width="5"/>
    <circle cx="150" cy="228" r="16" fill="{b['primary']}"/>
    <line x1="168" y1="228" x2="210" y2="228" stroke="{b['text_muted']}" stroke-width="5"/>
  </g>
  <text id="wordmark" x="330" y="190" font-family="Montserrat, Arial, sans-serif" font-weight="800" font-size="140">
    <tspan fill="{b['text']}">Made</tspan><tspan fill="{b['primary']}">From</tspan>
  </text>
</svg>
"""


# ---------------------------------------------------------------- composites
def banner() -> Image.Image:
    """YouTube banner 2560x1440; everything important inside the 1546x423 safe area."""
    w, h = 2560, 1440
    img = industrial_background(w, h, seed=11).convert("RGBA")
    safe_w, safe_h = 1546, 423
    sx, sy = (w - safe_w) // 2, (h - safe_h) // 2
    logo = full_logo(230)
    img.alpha_composite(logo, (sx + (safe_w - logo.width) // 2, sy + 40))
    d = ImageDraw.Draw(img)
    tag = load_config("brand")["tagline"]
    f = brand_font(54, 500)
    tw = d.textlength(tag, font=f)
    d.text((sx + (safe_w - tw) / 2, sy + 300), tag, font=f, fill=_c("text_muted"))
    return img.convert("RGB")


def profile_picture() -> Image.Image:
    size = 800
    bg = industrial_background(size, size, seed=3, glow_xy=(0.5, 0.5)).convert("RGBA")
    icon = monogram(560)
    bg.alpha_composite(icon, ((size - 560) // 2, (size - 560) // 2))
    return bg.convert("RGB")


def watermark() -> Image.Image:
    wm = wordmark(56)
    alpha = wm.getchannel("A").point(lambda a: int(a * 0.9))
    wm.putalpha(alpha)
    return wm


def social_cover(w: int, h: int, seed: int) -> Image.Image:
    img = industrial_background(w, h, seed=seed).convert("RGBA")
    logo = full_logo(int(h * 0.30))
    img.alpha_composite(logo, ((w - logo.width) // 2, int(h * 0.30)))
    d = ImageDraw.Draw(img)
    tag = load_config("brand")["tagline"]
    f = brand_font(int(h * 0.07), 500)
    tw = d.textlength(tag, font=f)
    d.text(((w - tw) / 2, h * 0.68), tag, font=f, fill=_c("text_muted"))
    return img.convert("RGB")


def end_card(w: int, h: int, next_title: str = "Next: How glass is made") -> Image.Image:
    img = industrial_background(w, h, seed=21).convert("RGBA")
    logo = full_logo(int(min(w, h) * 0.18))
    img.alpha_composite(logo, ((w - logo.width) // 2, int(h * 0.36)))
    d = ImageDraw.Draw(img)
    f = brand_font(int(min(w, h) * 0.055), 700)
    tw = d.textlength(next_title, font=f)
    d.text(((w - tw) / 2, h * 0.36 + logo.height + min(w, h) * 0.08), next_title, font=f, fill=_c("primary"))
    return img.convert("RGB")


def build_all() -> list[Path]:
    OUT.mkdir(parents=True, exist_ok=True)
    made: list[Path] = []

    def save(img: Image.Image, name: str) -> None:
        p = OUT / name
        img.save(p, optimize=True)
        made.append(p)
        log.info("wrote %s (%sx%s)", name, img.width, img.height)

    (OUT / "logo.svg").write_text(logo_svg(), encoding="utf-8")
    made.append(OUT / "logo.svg")
    save(full_logo(600), "logo_full_transparent.png")
    save(wordmark(240), "wordmark_transparent.png")
    save(monogram(1024), "icon_1024_transparent.png")
    save(monogram(512, transparent=False), "icon_512.png")
    save(profile_picture(), "profile_800.png")
    save(banner(), "youtube_banner_2560x1440.png")
    save(watermark(), "watermark.png")
    save(social_cover(1500, 500, 5), "x_cover_1500x500.png")
    save(social_cover(1640, 624, 6), "facebook_cover_1640x624.png")
    save(end_card(1080, 1920), "endcard_shorts_1080x1920.png")
    save(end_card(1920, 1080), "endcard_long_1920x1080.png")
    return made


if __name__ == "__main__":
    build_all()
