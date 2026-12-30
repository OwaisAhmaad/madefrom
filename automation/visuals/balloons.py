"""Procedural animations for "How Party Balloons Are Made" (original illustrations, not footage)."""
from __future__ import annotations

import math

from automation.visuals import motion
from automation.visuals.glass import C, label
from automation.visuals.motion import STEEL, STEEL_D, STEEL_L, clamp, ease, glow, lerp, rgba

PAL = [(235, 64, 72), (255, 170, 40), (255, 222, 70), (70, 190, 110), (60, 150, 240), (170, 90, 220), (255, 120, 180)]
LATEX = (244, 238, 222)


def balloon(img, d, cam, x, y, r, col, alpha=1.0, string=True, sec=0.0):
    """Inflated balloon centred at (x, y) with knot and string."""
    if string:
        pts = [(x + 8 * math.sin(sec * 2 + k * 0.5), y + r * 1.15 + k * r * 0.35) for k in range(7)]
        d.line(cam.pts(pts), fill=rgba((230, 230, 230), 0.7 * alpha), width=max(1, int(cam.r(3))))
    d.polygon(cam.pts([(x, y + r * 1.12), (x - r * 0.13, y + r * 1.27), (x + r * 0.13, y + r * 1.27)]), fill=rgba(col, alpha))
    d.ellipse(cam.box(x - r * 0.88, y - r, x + r * 0.88, y + r * 1.15), fill=rgba(col, alpha))
    d.ellipse(cam.box(x - r * 0.5, y - r * 0.72, x - r * 0.18, y - r * 0.2), fill=rgba((255, 255, 255), 0.45 * alpha))


def form(d, cam, x, top, h=230, w=120, coat=None, coat_level=0.0, bead=0.0):
    """Balloon-shaped dipping form hanging neck-up from a rail at y=top. coat_level 0..1 from the bottom."""
    neck_h = h * 0.32
    d.rectangle(cam.box(x - 10, top - 30, x + 10, top), fill=STEEL)
    d.rounded_rectangle(cam.box(x - w * 0.14, top, x + w * 0.14, top + neck_h), radius=cam.r(8), fill=(222, 214, 200))
    d.ellipse(cam.box(x - w / 2, top + neck_h - 10, x + w / 2, top + h), fill=(222, 214, 200), outline=(160, 150, 140))
    if coat and coat_level > 0:
        cy = top + h - (h - 10) * coat_level
        c = rgba(coat, 0.95)
        d.ellipse(cam.box(x - w / 2 - 3, max(top + neck_h - 13, cy - 40), x + w / 2 + 3, top + h + 3), fill=c)
        if coat_level > 0.75:
            d.rounded_rectangle(cam.box(x - w * 0.16, top + neck_h * (1.0 - (coat_level - 0.75) * 3), x + w * 0.16, top + neck_h + 20),
                                radius=cam.r(8), fill=c)
        d.ellipse(cam.box(x - w * 0.3, top + h * 0.5, x - w * 0.1, top + h * 0.75), fill=rgba((255, 255, 255), 0.35))
    if bead > 0:
        by = top + neck_h * 0.15
        d.rounded_rectangle(cam.box(x - w * 0.2, by - 10 * bead, x + w * 0.2, by + 10 * bead), radius=cam.r(10), fill=coat or LATEX)


def tank(d, cam, x0, x1, y0, y1, col, sec, label_txt=None):
    d.rectangle(cam.box(x0, y0, x1, y1), fill=STEEL_D, outline=STEEL, width=max(2, int(cam.r(5))))
    surf = [(x, y0 + 30 + 6 * math.sin(x / 40 + sec * 3)) for x in range(int(x0) + 8, int(x1) - 7, 20)]
    d.polygon(cam.pts(surf + [(x1 - 8, y1 - 8), (x0 + 8, y1 - 8)]), fill=rgba(col, 0.92))
    if label_txt:
        label(d, cam, (x0 + x1) / 2, y1 + 50, label_txt, 34, (255, 230, 180))


# ---------------------------------------------------------------- scenes
def b_hook(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=1.0)
    for k in range(14):
        x = -580 + (k * 97) % 1160
        y = 600 - ((sec * (55 + k * 7) + k * 140) % 1400)
        balloon(img, d, cam, x, y, 48 + (k % 3) * 10, PAL[k % 7], 0.75, sec=sec + k)
    r = lerp(40, 200, ease(clamp(t / 0.55)))
    glow(img, cam, 0, 0, r * 1.8, PAL[0], 0.25)
    balloon(img, d, cam, 0, -40 + 6 * math.sin(sec * 2), r, PAL[0], sec=sec)


def b_sap(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=1.0)
    d.rectangle(cam.box(-170, -600, 170, 600), fill=(96, 70, 50))
    for k in range(8):
        d.line(cam.pts([(-170 + k * 45, -600), (-150 + k * 45, 600)]), fill=(80, 58, 42), width=int(cam.r(6)))
    for k in range(4):  # spiral tapping cuts
        y = -260 + k * 70
        d.line(cam.pts([(-170, y), (170, y + 120)]), fill=(60, 40, 28), width=int(cam.r(10)))
        d.line(cam.pts([(-168, y + 4), (168, y + 122)]), fill=rgba(LATEX, 0.9), width=int(cam.r(4)))
    d.line(cam.pts([(165, 30), (190, 60)]), fill=STEEL_L, width=int(cam.r(8)))  # spout
    d.rounded_rectangle(cam.box(150, 140, 300, 260), radius=cam.r(20), fill=(140, 110, 80), outline=(90, 70, 50))
    lvl = lerp(250, 175, clamp(t))
    d.rectangle(cam.box(160, lvl, 290, 250), fill=LATEX)
    for k in range(3):
        p = (sec * 1.3 + k / 3) % 1
        yy = 70 + p * (lvl - 80)
        d.ellipse(cam.box(186, yy - 9, 202, yy + 9), fill=LATEX)
    label(d, cam, -330, -420, "RUBBER TREE", 46, (150, 220, 140), clamp(t * 4))
    label(d, cam, 380, 330, "NATURAL LATEX", 46, LATEX, clamp(t * 4 - 0.5))


def b_mix(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=1.12 if w > h else 0.95)
    cols = [PAL[0], PAL[4], PAL[2], PAL[3]]
    for i, col in enumerate(cols):
        x = -450 + i * 300
        mixc = lerp(LATEX, col, ease(clamp((t - 0.1 - i * 0.08) / 0.5)))
        tank(d, cam, x - 120, x + 120, -120, 330, mixc, sec + i)
        a = sec * 4 + i  # stirring paddle
        d.line(cam.pts([(x, -260), (x, 200)]), fill=STEEL_L, width=int(cam.r(10)))
        d.line(cam.pts([(x - 70 * math.cos(a), 200), (x + 70 * math.cos(a), 200)]), fill=STEEL_L, width=int(cam.r(14)))
        if t < 0.6:  # color poured in
            d.line(cam.pts([(x + 60, -300), (x + 60, -90)]), fill=rgba(col, 0.9), width=int(cam.r(14)))
    label(d, cam, 0, -500, "LATEX + COLOR", 44, (255, 230, 180), clamp(t * 3))
    label(d, cam, 0, -415, "+ CURING AGENTS", 34, (255, 230, 180), clamp(t * 3))


def b_dip(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=1.15 if w > h else 0.9)
    col = PAL[int(sec / 3) % 7]
    tank(d, cam, -560, -80, 120, 520, (200, 220, 235), sec)
    label(d, cam, -320, 230, "COAGULANT", 34, (40, 40, 50))
    tank(d, cam, 80, 560, 120, 520, col, sec)
    label(d, cam, 320, 230, "COLORED LATEX", 34, (255, 255, 255))
    d.rectangle(cam.box(-640, -470, 640, -452), fill=STEEL)
    period = 4.0
    for k in range(6):
        x = -600 + ((k * 230 + sec * 230 / period * 2) % 1380)
        if x > 660:
            continue
        over_c = -560 < x < -80
        over_l = 80 < x < 560
        dip = 0.0
        if over_c or over_l:
            u = (x - (-560 if over_c else 80)) / 480
            dip = math.sin(u * math.pi)
        top = -450 + 300 * dip
        coat = col if x > 320 else None
        lvl = clamp((x - 200) / 200) if coat else 0
        form(d, cam, x, top, coat=coat, coat_level=lvl)


def b_bead(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=1.7)
    col = PAL[4]
    form(d, cam, 0, -260, h=420, w=230, coat=col, coat_level=1.0, bead=ease(clamp((t - 0.2) / 0.5)))
    for s in (-1, 1):  # revolving brushes at the neck
        cx, cy = s * 150, -230
        d.ellipse(cam.box(cx - 70, cy - 70, cx + 70, cy + 70), fill=(80, 70, 60), outline=(150, 130, 110))
        for k in range(10):
            a = sec * 6 * s + k * math.pi / 5
            d.line(cam.pts([(cx, cy), (cx + 70 * math.cos(a), cy + 70 * math.sin(a))]), fill=(190, 170, 140), width=int(cam.r(4)))
    label(d, cam, 0, 260, "ROLLING THE BEAD", 34, (255, 230, 180), clamp(t * 4))


def b_cure(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=1.15 if w > h else 0.9)
    d.rectangle(cam.box(-620, -40, -40, 420), fill=rgba((80, 160, 220), 0.35), outline=STEEL)
    for k in range(10):  # steam
        p = (sec * 0.6 + k / 10) % 1
        x = -580 + (k * 61) % 520
        d.ellipse(cam.box(x - 30, -60 - p * 300 - 30, x + 30, -60 - p * 300 + 30), fill=rgba((255, 255, 255), 0.25 * (1 - p)))
    d.rounded_rectangle(cam.box(40, -300, 620, 420), radius=cam.r(30), fill=(70, 30, 20), outline=STEEL)
    glow(img, cam, 330, 100, 360, (255, 120, 40), 0.35 + 0.1 * math.sin(sec * 4))
    d.rectangle(cam.box(-640, -470, 640, -452), fill=STEEL)
    for k in range(6):
        x = -620 + ((k * 230 + sec * 120) % 1380)
        if x < 660:
            form(d, cam, x, -450, coat=PAL[(k + 2) % 7], coat_level=1.0, bead=1.0)
    label(d, cam, -330, 120, "HOT WATER WASH", 34, (220, 240, 255), clamp(t * 4))
    label(d, cam, 330, 0, "OVEN ≈ 100 °C", 40, (255, 200, 130), clamp(t * 4 - 0.4))


def b_strip(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=1.12 if w > h else 0.95)
    d.rectangle(cam.box(-640, -470, 640, -452), fill=STEEL)
    d.rounded_rectangle(cam.box(-300, 300, 300, 560), radius=cam.r(30), fill=(60, 60, 70), outline=STEEL)
    for k in range(5):
        x = -480 + k * 240
        ph = (sec * 0.7 + k * 0.2) % 1
        col = PAL[k % 7]
        form(d, cam, x, -450, coat=None)
        d.polygon(cam.pts([(x + 90, -330), (x + 140, -360), (x + 140, -300)]), fill=STEEL_L)  # air nozzle
        if ph < 0.35:
            form(d, cam, x, -450, coat=col, coat_level=1.0, bead=1.0)
            for j in range(3):
                d.line(cam.pts([(x + 90 - j * 20, -330 + j * 8), (x + 40 - j * 20, -330 + j * 8)]), fill=rgba((200, 230, 255), 0.6))
        else:  # the empty, deflated balloon flies down into the bin
            q = (ph - 0.35) / 0.65
            bx, by = lerp(x, x * 0.3, q), lerp(-280, 420, q * q)
            d.rounded_rectangle(cam.box(bx - 30, by - 70, bx + 30, by + 70), radius=cam.r(30), fill=col)
    label(d, cam, 0, 170, "STRIPPED OFF THE FORMS", 40, (255, 230, 180), clamp(t * 4))


def b_finale(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=0.95)
    d.rounded_rectangle(cam.box(-40, 200, 40, 520), radius=cam.r(12), fill=STEEL_D)  # test inflation nozzle
    r = 40 + 180 * ease(clamp(t / 0.45))
    balloon(img, d, cam, 0, 200 - r * 1.27, r, PAL[1], string=False, sec=sec)
    if t > 0.5:
        for k in range(16):
            x = -600 + (k * 83) % 1200
            y = 650 - ((sec * (90 + k * 9) + k * 173) % 1500)
            balloon(img, d, cam, x, y, 50 + (k % 3) * 12, PAL[k % 7], clamp((t - 0.5) * 4), sec=sec + k)
    label(d, cam, 0, -520, "TESTED · PACKED · READY TO PARTY", 38, (255, 230, 180), clamp((t - 0.35) * 4))


motion.ANIMATIONS.update({f.__name__: f for f in (b_hook, b_sap, b_mix, b_dip, b_bead, b_cure, b_strip, b_finale)})
