"""Thumbnail generator: 1280x720, three concepts per video, PNG + editable SVG + metadata."""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from automation.common import ROOT, brand_font, get_logger, hex_to_rgb, load_config, rel
from automation.visuals.brand_assets import industrial_background, monogram

log = get_logger("thumb")
W, H = 1280, 720


def _subject(path: str | None, box: tuple[int, int]) -> Image.Image | None:
    if not path:
        return None
    p = ROOT / path
    if not p.exists() or p.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
        return None
    img = Image.open(p).convert("RGB")
    bw, bh = box
    scale = max(bw / img.width, bh / img.height)
    img = img.resize((int(img.width * scale), int(img.height * scale)))
    left, top = (img.width - bw) // 2, (img.height - bh) // 2
    return img.crop((left, top, left + bw, top + bh))


def concept(script, variant: str, raw_label: str, product_label: str, text: str,
            raw_img: str | None = None, product_img: str | None = None) -> Image.Image:
    c = load_config("brand")["colors"]
    img = industrial_background(W, H, seed=hash(script.id + variant) % 1000).convert("RGBA")
    d = ImageDraw.Draw(img)
    title_f = brand_font(92, 900)
    label_f = brand_font(40, 800)
    if variant == "a":  # raw -> product split
        for i, (lbl, pic) in enumerate([(raw_label, raw_img), (product_label, product_img)]):
            x0 = 60 + i * 640
            panel = _subject(pic, (520, 400))
            if panel:
                img.paste(panel, (x0, 200))
            else:
                d.rounded_rectangle([x0, 200, x0 + 520, 600], radius=28, outline=hex_to_rgb(c["text_muted"]), width=4)
            tw = d.textlength(lbl.upper(), font=label_f)
            d.text((x0 + (520 - tw) / 2, 620), lbl.upper(), font=label_f, fill=hex_to_rgb(c["text"]))
        d.polygon([(600, 360), (680, 400), (600, 440)], fill=hex_to_rgb(c["primary"]))
        tw = d.textlength(text, font=title_f)
        d.text(((W - tw) / 2, 50), text, font=title_f, fill=hex_to_rgb(c["primary"]),
               stroke_width=6, stroke_fill=(0, 0, 0))
    elif variant == "b":  # big product, question text left
        panel = _subject(product_img, (620, 720))
        if panel:
            img.paste(panel, (660, 0))
        else:
            d.rectangle([660, 0, W, H], fill=hex_to_rgb(c["surface"]))
            tw = d.textlength(product_label.upper(), font=label_f)
            d.text((660 + (620 - tw) / 2, 340), product_label.upper(), font=label_f, fill=hex_to_rgb(c["text_muted"]))
        y = 220
        for line in text.split(" ", 1):
            d.text((60, y), line, font=title_f, fill=hex_to_rgb(c["text"]), stroke_width=6, stroke_fill=(0, 0, 0))
            y += 110
        d.text((60, y + 10), f"from {raw_label}", font=label_f, fill=hex_to_rgb(c["primary"]))
    else:  # c: minimal, single bold word over glow
        tw = d.textlength(product_label.upper(), font=brand_font(150, 900))
        d.text(((W - tw) / 2, 250), product_label.upper(), font=brand_font(150, 900),
               fill=hex_to_rgb(c["text"]), stroke_width=8, stroke_fill=(0, 0, 0))
        sub = f"MADE FROM {raw_label.upper()}"
        tw = d.textlength(sub, font=label_f)
        d.text(((W - tw) / 2, 450), sub, font=label_f, fill=hex_to_rgb(c["primary"]))
    icon = monogram(110)
    img.alpha_composite(icon, (W - 140, H - 140))
    return img.convert("RGB")


def concept_svg(raw_label: str, product_label: str, text: str) -> str:
    c = load_config("brand")["colors"]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <rect width="{W}" height="{H}" fill="{c['background']}"/>
  <text x="640" y="140" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="92" fill="{c['primary']}" stroke="#000" stroke-width="6" paint-order="stroke">{text}</text>
  <rect x="60" y="200" width="520" height="400" rx="28" fill="none" stroke="{c['text_muted']}" stroke-width="4"/>
  <rect x="700" y="200" width="520" height="400" rx="28" fill="none" stroke="{c['text_muted']}" stroke-width="4"/>
  <polygon points="600,360 680,400 600,440" fill="{c['primary']}"/>
  <text x="320" y="660" text-anchor="middle" font-family="Montserrat" font-weight="800" font-size="40" fill="{c['text']}">{raw_label.upper()}</text>
  <text x="960" y="660" text-anchor="middle" font-family="Montserrat" font-weight="800" font-size="40" fill="{c['text']}">{product_label.upper()}</text>
</svg>
"""


def generate(script, raw_label: str, product_label: str, text: str = "FROM THIS?",
             raw_img: str | None = None, product_img: str | None = None) -> list[Path]:
    out = ROOT / "production" / "thumbnails" / script.id
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for v in ("a", "b", "c"):
        img = concept(script, v, raw_label, product_label, text, raw_img, product_img)
        p = out / f"thumb_{v}.png"
        img.save(p, optimize=True)
        if p.stat().st_size > 2_000_000:  # YouTube limit is 2 MB
            img.save(p.with_suffix(".jpg"), quality=90)
            p.unlink()
            p = p.with_suffix(".jpg")
        files.append(p)
    (out / "thumb_a.svg").write_text(concept_svg(raw_label, product_label, text), encoding="utf-8")
    meta = {"id": script.id, "concepts": [rel(f) for f in files], "text": text, "raw": raw_label,
            "product": product_label, "size": [W, H], "chosen": None}
    (out / "thumbnails.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    log.info("thumbnails: %s", ", ".join(rel(f) for f in files))
    return files
