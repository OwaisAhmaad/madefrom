"""Animated infographics for "How Money Is Made". Every number is sourced in content/seo/money-video.json."""
from __future__ import annotations

import math

from automation.visuals import motion
from automation.visuals.glass import C, label
from automation.visuals.motion import clamp, ease, lerp, rgba

GREEN = (86, 150, 96)
GREEN_D = (40, 92, 56)
CREAM = (236, 232, 214)
ORANGE = (242, 140, 40)
YEL = (247, 190, 30)
RED = (226, 54, 54)
BLUE = (70, 120, 230)
WHITE = (255, 255, 255)


def note(d, cam, x, y, w=420, h=180, alpha=1.0, fill=GREEN, ang=0.0):
    """Generic, unbranded banknote (no real design)."""
    ca, sa = math.cos(ang), math.sin(ang)
    def R(pts):
        return cam.pts([(x + px * ca - py * sa, y + px * sa + py * ca) for px, py in pts])
    hw, hh = w / 2, h / 2
    d.polygon(R([(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]), fill=rgba(fill, alpha))
    d.polygon(R([(-hw + 14, -hh + 14), (hw - 14, -hh + 14), (hw - 14, hh - 14), (-hw + 14, hh - 14)]),
              outline=rgba(GREEN_D, alpha), fill=None)
    d.polygon(R([(-hh * 0.55, -hh * 0.55), (hh * 0.55, -hh * 0.55), (hh * 0.55, hh * 0.55), (-hh * 0.55, hh * 0.55)]),
              fill=rgba(GREEN_D, alpha * 0.6))


def m_recipe(img, d, t, sec, w, h, R):
    """Not paper: 75% cotton + 25% linen, with red and blue fibres."""
    cam = C(w, h, 1.45)
    a = ease(clamp(t * 4))
    label(d, cam, 0, -320, "WHAT IS A BANKNOTE MADE OF?", 50, ORANGE, a)
    p = ease(clamp((t - 0.1) / 0.5))
    cx, cy, r = -230, 30, 190
    d.ellipse(cam.box(cx - r, cy - r, cx + r, cy + r), fill=rgba((60, 64, 72), a))
    if p > 0:  # 75% cotton wedge then 25% linen
        cot = 270 * min(p, 1.0)
        d.pieslice(cam.box(cx - r, cy - r, cx + r, cy + r), -90, -90 + cot, fill=rgba(CREAM, 1))
        if p > 0.75:
            lin = 90 * clamp((p - 0.75) / 0.25)
            d.pieslice(cam.box(cx - r, cy - r, cx + r, cy + r), 180, 180 + lin, fill=rgba((196, 170, 120), 1))
    b = ease(clamp((t - 0.35) * 4))
    label(d, cam, 200, -60, "75% COTTON", 64, WHITE, b)
    label(d, cam, 200, 40, "25% LINEN", 64, (214, 190, 140), ease(clamp((t - 0.5) * 4)))
    c = ease(clamp((t - 0.65) * 4))
    if c > 0:
        for k in range(14):  # red & blue security fibres
            fx, fy = 60 + (k * 37) % 300, 110 + (k * 53) % 60
            col = RED if k % 2 else BLUE
            d.line([cam.p(fx, fy), cam.p(fx + 22, fy + 8 * math.sin(k + sec))], fill=rgba(col, c), width=max(2, int(cam.r(5))))
        label(d, cam, 200, 230, "+ RED & BLUE FIBRES", 44, YEL, c)
    e = ease(clamp((t - 0.82) * 6))
    label(d, cam, 0, 320, "NO WOOD PULP. NO TREES.", 46, WHITE, e)


def m_sheet(img, d, t, sec, w, h, R):
    """Printed in big sheets: 32 or 50 notes per sheet, ~10,000 sheets an hour."""
    cam = C(w, h, 1.45)
    a = ease(clamp(t * 4))
    label(d, cam, 0, -330, "PRINTED IN BIG SHEETS", 52, ORANGE, a)
    cols, rows = 4, 8
    d.rounded_rectangle(cam.box(-300, -260, 300, 250), radius=int(cam.r(10)), fill=rgba(CREAM, a))
    for r in range(rows):
        for c in range(cols):
            k = r * cols + c
            gi = ease(clamp((t - 0.08 - k * 0.012) * 8))
            if gi > 0:
                note(d, cam, -225 + c * 150, -228 + r * 60, w=136, h=52, alpha=gi)
    label(d, cam, 0, 300, f"{min(32, int(clamp((t - 0.08) / 0.4) * 32 + 0.5))} NOTES PER SHEET", 48, WHITE, a)
    b = ease(clamp((t - 0.6) * 4))
    label(d, cam, 520, -60, "UP TO", 40, WHITE, b)
    label(d, cam, 520, 10, "10,000", 76, YEL, b)
    label(d, cam, 520, 80, "SHEETS / HOUR", 36, WHITE, b)


def m_intaglio(img, d, t, sec, w, h, R):
    """Intaglio: ink pulled from engraved grooves -> raised ink you can feel."""
    cam = C(w, h, 1.45)
    a = ease(clamp(t * 4))
    label(d, cam, 0, -320, "WHY NEW MONEY FEELS ROUGH", 50, ORANGE, a)
    # cross-section of an engraved steel plate
    d.rectangle(cam.box(-420, 40, 420, 140), fill=rgba((150, 156, 166), a))
    grooves = [-300, -180, -60, 60, 180, 300]
    fill_p = ease(clamp((t - 0.15) * 3))
    for gx in grooves:
        d.rectangle(cam.box(gx - 22, 40, gx + 22, 95), fill=rgba((40, 42, 48), a))
        if fill_p > 0:
            d.rectangle(cam.box(gx - 22, 95 - 55 * fill_p, gx + 22, 95), fill=rgba(GREEN_D, 1))
    label(d, cam, 0, 190, "ENGRAVED STEEL PLATE", 38, WHITE, a)
    pr = ease(clamp((t - 0.42) * 3))  # paper pressed down then lifted with ink ridges
    py = lerp(-200, 20, pr) if t < 0.7 else lerp(20, -70, ease(clamp((t - 0.7) * 4)))
    d.rectangle(cam.box(-440, py - 20, 440, py + 10), fill=rgba(CREAM, ease(clamp((t - 0.35) * 5))))
    if t > 0.72:
        rid = ease(clamp((t - 0.72) * 5))
        for gx in grooves:
            d.rectangle(cam.box(gx - 20, py - 20 - 22 * rid, gx + 20, py - 20), fill=rgba(GREEN_D, 1))
        label(d, cam, 0, -230, "RAISED INK · FEELS LIKE FINE SANDPAPER", 40, YEL, rid)


def m_cost(img, d, t, sec, w, h, R):
    """Cost to print (Federal Reserve, 2025): $1 = 4.1 cents, $100 = 11.3 cents."""
    cam = C(w, h, 1.45)
    a = ease(clamp(t * 4))
    label(d, cam, 0, -320, "WHAT IT COSTS TO PRINT ONE NOTE", 48, ORANGE, a)
    for i, (x, face, cost) in enumerate([(-280, "$1 NOTE", 4.1), (280, "$100 NOTE", 11.3)]):
        gi = ease(clamp((t - 0.1 - i * 0.2) * 4))
        note(d, cam, x, -100, w=400, h=170, alpha=gi, fill=GREEN if i == 0 else (120, 160, 110))
        label(d, cam, x, -100, face, 44, WHITE, gi)
        u = clamp((t - 0.25 - i * 0.2) / 0.35)
        label(d, cam, x, 90, f"{cost * u:.1f}¢", 96, YEL, gi)
    label(d, cam, 0, 270, "FEDERAL RESERVE, 2025 PRINTING COST", 34, WHITE, ease(clamp((t - 0.8) * 6)))


def m_life(img, d, t, sec, w, h, R):
    """How long notes last (Federal Reserve, May 2025)."""
    cam = C(w, h, 1.45)
    a = ease(clamp(t * 4))
    label(d, cam, 0, -320, "HOW LONG A NOTE LASTS", 52, ORANGE, a)
    data = [("$1", 7.2), ("$5", 5.8), ("$10", 5.7), ("$20", 11.1), ("$50", 14.9), ("$100", 24.0)]
    for i, (lab, yrs) in enumerate(data):
        y = -210 + i * 80
        gi = ease(clamp((t - 0.1 - i * 0.07) * 3))
        label(d, cam, -400, y, lab, 44, WHITE, a)
        bw = 640 * (yrs / 24.0) * gi
        d.rounded_rectangle(cam.box(-330, y - 24, -330 + max(6, bw), y + 24), radius=int(cam.r(10)),
                            fill=rgba(YEL if lab == "$100" else GREEN, 1))
        label(d, cam, -330 + bw + 90, y, f"{yrs:g} YRS", 38, WHITE, gi)
    label(d, cam, 0, 300, "ESTIMATED AVERAGE LIFESPAN · FEDERAL RESERVE", 32, WHITE, ease(clamp((t - 0.75) * 6)))


def m_polymer(img, d, t, sec, w, h, R):
    """1988: Australia issued the world's first polymer (plastic) banknote."""
    cam = C(w, h, 1.45)
    a = ease(clamp(t * 4))
    label(d, cam, 0, -320, "SOME MONEY IS PLASTIC", 52, ORANGE, a)
    f = ease(clamp((t - 0.15) * 3))
    wob = math.sin(sec * 2.2) * 0.08
    note(d, cam, 0, -60, w=520, h=220, alpha=f, fill=(110, 170, 190), ang=wob)
    if f > 0:  # transparent window
        d.ellipse(cam.box(150, -120, 230, -40), fill=rgba((220, 240, 250), 0.55 * f))
    label(d, cam, 0, 140, "1988 · AUSTRALIA", 60, YEL, ease(clamp((t - 0.4) * 4)))
    label(d, cam, 0, 230, "THE WORLD'S FIRST POLYMER BANKNOTE", 42, WHITE, ease(clamp((t - 0.55) * 4)))


def m_fold(img, d, t, sec, w, h, R):
    """~4,000 double folds before a note tears; a note weighs about 1 gram (BEP)."""
    cam = C(w, h, 1.45)
    a = ease(clamp(t * 4))
    label(d, cam, 0, -320, "HOW TOUGH IS A BANKNOTE?", 52, ORANGE, a)
    fold = math.sin(sec * 7) * 0.9 * clamp((t - 0.08) * 5)
    hw = 230
    for sgn in (-1, 1):  # two halves folding about the centre crease
        x2 = sgn * hw * math.cos(fold)
        y2 = -abs(hw * math.sin(fold)) * 0.35
        d.polygon(cam.pts([(0, -150), (x2, -150 + y2), (x2, 30 + y2), (0, 30)]), fill=rgba(GREEN if sgn < 0 else (74, 136, 86), a))
    d.line([cam.p(0, -150), cam.p(0, 30)], fill=rgba(GREEN_D, a), width=max(2, int(cam.r(5))))
    n = int(4000 * clamp((t - 0.1) / 0.55))
    label(d, cam, 0, 140, f"{n:,} DOUBLE FOLDS", 74, YEL, ease(clamp((t - 0.1) * 5)))
    label(d, cam, 0, 225, "BEFORE IT TEARS", 44, WHITE, ease(clamp((t - 0.6) * 5)))
    label(d, cam, 0, 310, "AND EACH NOTE WEIGHS ABOUT 1 GRAM", 38, WHITE, ease(clamp((t - 0.8) * 6)))


def m_green(img, d, t, sec, w, h, R):
    """Why US money stayed green in 1929: three reasons (BEP)."""
    cam = C(w, h, 1.45)
    a = ease(clamp(t * 4))
    label(d, cam, 0, -320, "WHY IS THE DOLLAR GREEN?", 52, ORANGE, a)
    label(d, cam, 0, -235, "1929 · THREE REASONS", 42, YEL, ease(clamp((t - 0.08) * 5)))
    rs = ["GREEN PIGMENT WAS EASY TO GET", "IT RESISTS FADING & CHEMICALS", "PEOPLE LINKED IT WITH STABILITY"]
    for i, txt in enumerate(rs):
        gi = ease(clamp((t - 0.2 - i * 0.2) * 5))
        y = -110 + i * 120
        d.ellipse(cam.box(-470, y - 38, -394, y + 38), fill=rgba(GREEN, gi))
        label(d, cam, -432, y, str(i + 1), 46, WHITE, gi)
        label(d, cam, 60, y, txt, 44, WHITE, gi)


motion.ANIMATIONS.update({f.__name__: f for f in (m_recipe, m_sheet, m_intaglio, m_cost, m_life, m_polymer, m_fold, m_green)})
