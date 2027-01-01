"""Animated infographics for "How Pencils Are Made" (history + data scenes between the AI factory clips).

Every number shown here is sourced in content/seo/pencil-video.json.
"""
from __future__ import annotations

import math

from automation.visuals import motion
from automation.visuals.glass import C, label
from automation.visuals.motion import clamp, ease, glow, lerp, rgba

YEL = (247, 190, 30)
WOOD = (222, 178, 122)
WOOD_D = (170, 120, 70)
GRAPH = (48, 50, 56)
FERR = (196, 200, 206)
PINK = (236, 128, 150)
ORANGE = (242, 140, 40)
RED = (226, 54, 54)
WHITE = (255, 255, 255)


def pencil(d, cam, x, y, L=560, W=64, body=YEL, alpha=1.0, ang=0.0, tip=True):
    """Side view of a pencil centred at (x, y), pointing right."""
    def R(pts):
        ca, sa = math.cos(ang), math.sin(ang)
        return cam.pts([(x + px * ca - py * sa, y + px * sa + py * ca) for px, py in pts])
    h = W / 2
    er, fe, body_end, cone = -L / 2, -L / 2 + 54, L / 2 - 110, L / 2
    d.polygon(R([(er, -h), (er + 54, -h), (er + 54, h), (er, h)]), fill=rgba(PINK, alpha))
    d.polygon(R([(er + 54, -h - 2), (fe + 46, -h - 2), (fe + 46, h + 2), (er + 54, h + 2)]), fill=rgba(FERR, alpha))
    for k in range(3):
        xx = er + 64 + k * 12
        d.line(R([(xx, -h - 2), (xx, h + 2)]), fill=rgba((150, 154, 160), alpha), width=max(1, int(cam.r(3))))
    d.polygon(R([(fe + 46, -h), (body_end, -h), (body_end, h), (fe + 46, h)]), fill=rgba(body, alpha))
    d.polygon(R([(fe + 46, -h * 0.34), (body_end, -h * 0.34), (body_end, -h * 0.12), (fe + 46, -h * 0.12)]),
              fill=rgba(tuple(min(255, c + 28) for c in body), alpha))
    d.polygon(R([(body_end, -h), (cone - 34, -h * 0.28), (cone - 34, h * 0.28), (body_end, h)]), fill=rgba(WOOD, alpha))
    if tip:
        d.polygon(R([(cone - 34, -h * 0.28), (cone, 0), (cone - 34, h * 0.28)]), fill=rgba(GRAPH, alpha))


def p_rock(img, d, t, sec, w, h, R):
    """1564: a black rock they called 'lead' -> it was graphite."""
    cam = C(w, h, 1.45)
    a = ease(clamp(t * 3))
    glow(img, cam, 0, 20, 300, (255, 170, 80), 0.35 * a)
    rock = [(-170, 40), (-120, -60), (-30, -110), (70, -90), (160, -30), (175, 50), (90, 105), (-60, 110)]
    bob = math.sin(sec * 1.6) * 6
    d.polygon(cam.pts([(x, y + bob) for x, y in rock]), fill=rgba((38, 40, 46), a))
    for sx, sy in [(-60, -40), (30, -55), (90, 10), (-100, 30), (10, 40)]:  # metallic sheen
        s = 0.5 + 0.5 * math.sin(sec * 3 + sx)
        d.ellipse(cam.box(sx - 10, sy - 5 + bob, sx + 10, sy + 5 + bob), fill=rgba((150, 156, 170), 0.55 * a * s))
    label(d, cam, 0, -300, "1564 · BORROWDALE, ENGLAND", 48, ORANGE, a)
    b = ease(clamp((t - 0.35) * 4))
    label(d, cam, -170, 230, "THEY CALLED IT", 60, WHITE, b)
    label(d, cam, 290, 230, "LEAD", 66, (170, 176, 190), b)
    c = ease(clamp((t - 0.62) * 5))
    if c > 0:
        x0, x1 = cam.p(205, 230), cam.p(205 + 170 * c, 230)
        d.line([x0, x1], fill=rgba(RED, 1), width=max(3, int(cam.r(10))))
    e = ease(clamp((t - 0.72) * 5))
    label(d, cam, 0, 320, "IT WAS GRAPHITE (PURE CARBON)", 52, YEL, e)


def p_war(img, d, t, sec, w, h, R):
    """1794-95: France cut off from English graphite -> Conte mixes graphite + clay."""
    cam = C(w, h, 1.45)
    a = ease(clamp(t * 4))
    for x, name in [(-300, "BRITAIN"), (300, "FRANCE")]:
        d.rounded_rectangle(cam.box(x - 150, -260, x + 150, -160), radius=int(cam.r(18)), fill=rgba((30, 34, 44), a),
                            outline=rgba(ORANGE, a), width=max(2, int(cam.r(4))))
        label(d, cam, x, -210, name, 46, WHITE, a)
    p = ease(clamp((t - 0.12) * 3))
    if p > 0:  # graphite shipment arrow blocked halfway
        d.line([cam.p(-140, -210), cam.p(-140 + 200 * p, -210)], fill=rgba(GRAPH, 1), width=max(4, int(cam.r(14))))
    x_a = ease(clamp((t - 0.32) * 5))
    if x_a > 0:
        s = 40 * x_a
        for sg in (1, -1):
            d.line([cam.p(-20 - s, -210 - s * sg), cam.p(-20 + s, -210 + s * sg)], fill=rgba(RED, 1), width=max(4, int(cam.r(12))))
        label(d, cam, 0, -100, "WAR: NO MORE ENGLISH GRAPHITE", 40, RED, x_a)
    f = ease(clamp((t - 0.48) * 3.5))
    label(d, cam, 0, 20, "1795 · NICOLAS-JACQUES CONTÉ", 48, ORANGE, f)
    g = ease(clamp((t - 0.6) * 3))
    if g > 0:
        items = [(-330, "GRAPHITE", GRAPH), (-110, "+", None), (20, "CLAY", (170, 150, 130)), (170, "→", None), (320, "KILN", (240, 110, 40))]
        for i, (x, txt, col) in enumerate(items):
            gi = ease(clamp((g - i * 0.12) * 3))
            if col:
                d.rounded_rectangle(cam.box(x - 95, 100, x + 95, 200), radius=int(cam.r(16)), fill=rgba(col, gi))
            label(d, cam, x, 150, txt, 40 if col else 64, WHITE, gi)
    hh = ease(clamp((t - 0.85) * 6))
    label(d, cam, 0, 290, "STILL HOW PENCILS ARE MADE TODAY", 44, YEL, hh)


def p_scale(img, d, t, sec, w, h, R):
    """The HB scale: more clay = harder/lighter, more graphite = softer/darker."""
    cam = C(w, h, 1.45)
    grades = ["9H", "6H", "4H", "2H", "H", "F", "HB", "B", "2B", "4B", "6B", "9B"]
    n = len(grades)
    a = ease(clamp(t * 4))
    label(d, cam, 0, -320, "THE PENCIL HARDNESS SCALE", 50, ORANGE, a)
    d.rounded_rectangle(cam.box(-470, -240, 470, 240), radius=int(cam.r(20)), fill=rgba((244, 240, 230), a))
    for i, gname in enumerate(grades):
        gi = ease(clamp((t - 0.08 - i * 0.045) * 6))
        x = -420 + i * (840 / (n - 1))
        shade = int(lerp(205, 18, i / (n - 1)))
        if gi > 0:  # a stroke drawn by each grade
            y0, y1 = -170, -170 + 300 * gi
            d.line([cam.p(x, y0), cam.p(x + 10 * math.sin(y1 / 40), y1)], fill=(shade, shade, shade + 4),
                   width=max(3, int(cam.r(10 + i * 1.6))))
        from automation.common import brand_font
        f = brand_font(int(cam.r(36)), 800)
        d.text(cam.p(x, 190), gname, font=f, anchor="mm", fill=rgba((34, 34, 38) if gname != "HB" else RED, a))
    b = ease(clamp((t - 0.62) * 4))
    label(d, cam, -280, 310, "H = HARD (MORE CLAY)", 34, WHITE, b)
    label(d, cam, 290, 310, "B = BLACK (MORE GRAPHITE)", 34, YEL, b)


def p_yellow(img, d, t, sec, w, h, R):
    """Why pencils are yellow: Koh-i-Noor's luxury pencil, many coats of yellow lacquer."""
    cam = C(w, h, 1.45)
    a = ease(clamp(t * 4))
    coats = min(14, int(clamp((t - 0.15) / 0.55) * 14 + 0.001))
    body = lerp(WOOD, YEL, coats / 14)
    pencil(d, cam, 0, -40, L=720, W=90, body=body, alpha=a)
    label(d, cam, 0, -250, "WHY ARE PENCILS YELLOW?", 52, ORANGE, a)
    label(d, cam, 0, 90, f"COAT {coats} / 14" if coats else "PLAIN WOOD", 46, WHITE, ease(clamp((t - 0.12) * 5)))
    b = ease(clamp((t - 0.72) * 4))
    label(d, cam, 0, 200, "KOH-I-NOOR LUXURY PENCIL · LATE 1800s", 40, YEL, b)
    c = ease(clamp((t - 0.82) * 5))
    label(d, cam, 0, 280, "YELLOW = ROYALTY IN CHINA", 40, WHITE, c)


def p_words(img, d, t, sec, w, h, R):
    """Myth: 45,000 words. 2007 test: one pencil wrote a whole novel - 100,388 words."""
    cam = C(w, h, 1.45)
    a = ease(clamp(t * 4))
    label(d, cam, 0, -300, "HOW MUCH CAN ONE PENCIL WRITE?", 48, ORANGE, a)
    b = ease(clamp((t - 0.1) * 4))
    label(d, cam, 0, -190, "THE MYTH: 45,000 WORDS", 44, WHITE, b)
    c = ease(clamp((t - 0.3) * 6))
    if c > 0:
        d.line([cam.p(-280, -190), cam.p(-280 + 560 * c, -190)], fill=rgba(RED, 1), width=max(3, int(cam.r(9))))
    u = ease(clamp((t - 0.38) / 0.45))
    words = int(100388 * u)
    pencil(d, cam, lerp(-360, 330, u) - 250, 40, L=420, W=54, alpha=ease(clamp((t - 0.35) * 6)), ang=0.35)
    if u > 0:
        y = 95
        xs = [(-420 + k * 14, y + 12 * math.sin(k * 0.9 + sec)) for k in range(int(60 * u) + 1)]
        if len(xs) > 1:
            d.line(cam.pts(xs), fill=(60, 60, 66), width=max(2, int(cam.r(6))))
    label(d, cam, 0, 210, f"{words:,} WORDS", 78, YEL, ease(clamp((t - 0.38) * 6)))
    e = ease(clamp((t - 0.86) * 6))
    label(d, cam, 0, 310, "2007 TEST · ONE PENCIL · A WHOLE NOVEL", 36, WHITE, e)


def p_stats(img, d, t, sec, w, h, R):
    """~14 billion pencils a year."""
    cam = C(w, h, 1.45)
    a = ease(clamp(t * 4))
    cols, rows = 3, 4
    for r in range(rows):
        for c in range(cols):
            k = r * cols + c
            gi = ease(clamp((t - 0.05 - k * 0.02) * 6))
            if gi > 0:
                pencil(d, cam, -360 + c * 360 + (60 if r % 2 else 0), -300 + r * 72 + (1 - gi) * -40, L=310, W=40, alpha=gi)
    label(d, cam, 0, 90, "≈ 14 BILLION", 100, YEL, ease(clamp((t - 0.35) * 4)))
    label(d, cam, 0, 190, "PENCILS MADE EVERY YEAR (EST.)", 42, WHITE, ease(clamp((t - 0.45) * 4)))


motion.ANIMATIONS.update({f.__name__: f for f in (p_rock, p_war, p_scale, p_yellow, p_words, p_stats)})
