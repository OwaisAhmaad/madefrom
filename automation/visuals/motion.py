"""Procedural motion graphics: animated, original illustrations of each
manufacturing step, rendered frame by frame with Pillow and piped to FFmpeg.

These are labelled media_type "procedural" (illustration, not real footage).
Use in a script scene:  "media": "procedural:<animation>"

Animations: hook_snap, pod_tree, pod_open, ferment, drying, roasting,
            winnow_grind, conche, mold_pour
"""
from __future__ import annotations

import math
import random
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from automation.common import ROOT, get_logger, load_config, rel, require_tool
from automation.visuals.brand_assets import industrial_background

log = get_logger("motion")

# palette
CH_D, CH, CH_L, CH_MILK = (48, 27, 16), (88, 50, 30), (128, 78, 46), (120, 74, 44)
GLOSS = (255, 236, 214)
POD, POD_D, POD_L = (233, 162, 59), (190, 106, 32), (250, 196, 96)
LEAF, LEAF_D = (66, 128, 60), (38, 88, 40)
PULP = (244, 236, 222)
BEAN_RAW, BEAN_WET, BEAN_DRY = (126, 62, 78), (104, 58, 52), (92, 54, 34)
WOOD, WOOD_D, WOOD_L = (128, 84, 48), (88, 56, 32), (160, 110, 66)
STEEL, STEEL_D, STEEL_L = (124, 136, 150), (62, 70, 82), (190, 200, 210)
ORANGE, FLAME, SHELL = (242, 140, 40), (255, 128, 36), (196, 150, 104)


def ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def clamp(x: float, a: float = 0.0, b: float = 1.0) -> float:
    return max(a, min(b, x))


def lerp(a, b, t):
    if isinstance(a, tuple):
        return tuple(int(x + (y - x) * t) for x, y in zip(a, b))
    return a + (b - a) * t


def rgba(c, a: float = 1.0):
    return (*c[:3], int(255 * clamp(a)))


class Cam:
    """Maps design units (1080-wide frame, origin at graphic centre) to pixels."""

    def __init__(self, w: int, h: int, zoom: float = 1.0, dx: float = 0, dy: float = 0):
        # vertical: keep graphics between the on-screen title (top) and captions (lower third)
        self.s = min(w, h) / 1080 * zoom * (0.84 if h > w else 0.85)
        self.cx = w / 2 + dx * self.s
        self.cy = h * (0.455 if h > w else 0.52) + dy * self.s

    def p(self, x, y):
        return (self.cx + x * self.s, self.cy + y * self.s)

    def pts(self, pts):
        return [self.p(x, y) for x, y in pts]

    def r(self, v):
        return v * self.s

    def box(self, x0, y0, x1, y1):
        (a, b), (c, d) = self.p(x0, y0), self.p(x1, y1)
        return [min(a, c), min(b, d), max(a, c), max(b, d)]


def rot(points, cx, cy, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(cx + (x - cx) * ca - (y - cy) * sa, cy + (x - cx) * sa + (y - cy) * ca) for x, y in points]


def ellipse_pts(cx, cy, rx, ry, ang=0.0, n=18):
    pts = [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]
    return rot(pts, cx, cy, ang) if ang else pts


def pod_pts(cx, cy, L, W, ang=0.0, n=40, half=None):
    """Lemon-shaped cocoa pod. half='top'/'bottom' gives one half."""
    pts = []
    rng = range(n + 1) if half else range(n)
    for i in rng:
        th = (math.pi * i / n) if half else (2 * math.pi * i / n)
        if half == "bottom":
            th = -th
        c, s_ = math.cos(th), math.sin(th)
        x = L * c * (1 + 0.12 * c ** 6)
        y = W * s_ * (1 - 0.35 * c ** 4)
        pts.append((cx + x, cy - y))
    return rot(pts, cx, cy, ang) if ang else pts


def bean(d: ImageDraw.ImageDraw, cam: Cam, x, y, color, size=1.0, ang=0.0, gloss=True):
    d.polygon(cam.pts(ellipse_pts(x, y, 17 * size, 11 * size, ang, 12)), fill=color)
    if gloss:
        d.line(cam.pts([(x - 8 * size, y - 4 * size), (x + 2 * size, y - 7 * size)]),
               fill=rgba(GLOSS, 0.35), width=max(1, int(cam.r(2.5 * size))))


def chocolate_bar(d, cam, cx, cy, w, h, ang=0.0, alpha=1.0, cols=3, rows=4):
    outer = [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]
    d.polygon(cam.pts(rot(outer, cx, cy, ang)), fill=rgba(CH_D, alpha))
    gw, gh, pad = w / cols, h / rows, 10
    for i in range(cols):
        for j in range(rows):
            x0, y0 = cx - w / 2 + i * gw + pad, cy - h / 2 + j * gh + pad
            seg = [(x0, y0), (x0 + gw - 2 * pad, y0), (x0 + gw - 2 * pad, y0 + gh - 2 * pad), (x0, y0 + gh - 2 * pad)]
            d.polygon(cam.pts(rot(seg, cx, cy, ang)), fill=rgba(CH, alpha))
            hl = [(x0 + 6, y0 + 6), (x0 + gw - 2 * pad - 6, y0 + 6)]
            d.line(cam.pts(rot(hl, cx, cy, ang)), fill=rgba(GLOSS, 0.45 * alpha), width=max(1, int(cam.r(4))))
            hl2 = [(x0 + 6, y0 + 6), (x0 + 6, y0 + gh - 2 * pad - 6)]
            d.line(cam.pts(rot(hl2, cx, cy, ang)), fill=rgba(CH_L, 0.8 * alpha), width=max(1, int(cam.r(3))))


def glow(img: Image.Image, cam: Cam, x, y, r, color, alpha):
    """Soft additive-looking glow (blurred ellipse on a small layer)."""
    R = int(cam.r(r))
    if R < 4 or alpha <= 0:
        return
    layer = Image.new("RGBA", (R * 4, R * 4), (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse([R, R, R * 3, R * 3], fill=rgba(color, alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(R * 0.6))
    px, py = cam.p(x, y)
    img.paste(layer, (int(px - R * 2), int(py - R * 2)), layer)


# ---------------------------------------------------------------- scenes
def hook_snap(img, d, t, sec, w, h, R):
    cam = Cam(w, h, zoom=1 + 0.08 * t)
    glow(img, cam, 0, 0, 420, ORANGE, 0.18)
    snap = 0.38
    e = ease((t - snap) / 0.35)
    if t < snap:
        jit = math.sin(sec * 60) * 2 * (t / snap)
        chocolate_bar(d, cam, jit, 0, 380, 560)
        # sheen sweep
        sx = -300 + 900 * t / snap
        if -190 < sx - 110 < 190:
            d.line(cam.pts([(sx - 60, -280), (sx - 160, 280)]), fill=rgba(GLOSS, 0.08), width=int(cam.r(36)))
    else:
        chocolate_bar(d, cam, -10 * e, -140 * e, 380, 280, ang=-0.16 * e, rows=2)
        chocolate_bar(d, cam, 12 * e, 140 + 150 * e, 380, 280, ang=0.12 * e, rows=2)
        for c in R["crumbs"]:
            tt = sec - snap * R["dur"]
            x = c[0] + c[2] * tt * 60
            y = 0 + c[3] * tt * 60 + 0.5 * 900 * tt * tt
            if y < 900:
                d.polygon(cam.pts(ellipse_pts(x, y, c[4], c[4] * 0.8, c[5] + tt * 4, 6)), fill=CH_L if c[4] < 6 else CH)
        if t - snap < 0.08:
            glow(img, cam, 0, 0, 160, GLOSS, 0.5 * (1 - (t - snap) / 0.08))


def pod_tree(img, d, t, sec, w, h, R):
    cam = Cam(w, h, zoom=1.0 + 0.10 * t, dy=-40 * t)
    glow(img, cam, 200, -500, 520, (255, 210, 140), 0.16)
    # foliage
    for i, (lx, ly, L, ang) in enumerate(R["leaves"]):
        sway = 0.05 * math.sin(sec * 1.3 + i)
        pts = pod_pts(lx, ly, L, L * 0.32, ang + sway)
        d.polygon(cam.pts(pts), fill=LEAF if i % 2 else LEAF_D)
        d.line(cam.pts([pts[0], pts[len(pts) // 2]]), fill=rgba(LEAF_D, 0.8), width=int(cam.r(3)))
    # trunk
    d.polygon(cam.pts([(-110, -800), (-20, -800), (-10, 900), (-130, 900)]), fill=WOOD_D)
    for k in range(9):
        y = -760 + k * 190
        d.line(cam.pts([(-115, y), (-90, y + 70), (-110, y + 140)]), fill=rgba(WOOD, 0.9), width=int(cam.r(4)))
    pods = [(-5, -260, 0.35, 0), (-5, 60, 0.25, 1), (-130, 330, -0.45, 2)]
    chop, fall = 0.55, 0.62
    for x, y, a0, i in pods:
        sway = 0.06 * math.sin(sec * 1.6 + i * 1.7)
        L, W = 150, 78
        cx, cy = x + L * math.cos(a0 + 1.2), y + L * 0.9
        ang = a0 + sway
        if i == 1 and t > fall:
            tt = (t - fall) * R["dur"]
            cy += 0.5 * 1500 * tt * tt
            ang += tt * 2.5
        if not (i == 1 and t > fall):
            d.line(cam.pts([(x, y), (cx - 20, cy - L * 0.85)]), fill=WOOD_L, width=int(cam.r(8)))
        pts = pod_pts(cx, cy, L, W, ang + math.pi / 2)
        d.polygon(cam.pts(pts), fill=POD)
        for k in (-0.55, -0.2, 0.2, 0.55):
            ridge = pod_pts(cx, cy, L * 0.98, W * abs(k), ang + math.pi / 2, n=30, half="top" if k > 0 else "bottom")
            d.line(cam.pts(ridge), fill=rgba(POD_D, 0.9), width=int(cam.r(3)))
        d.polygon(cam.pts(pod_pts(cx - 18, cy - 10, L * 0.55, W * 0.25, ang + math.pi / 2)), fill=rgba(POD_L, 0.5))
    if chop < t < chop + 0.08:
        a = 1 - (t - chop) / 0.08
        d.line(cam.pts([(-160, -40), (160, 140)]), fill=rgba((255, 255, 255), a), width=int(cam.r(10)))
        glow(img, cam, 0, 50, 120, GLOSS, 0.4 * a)


def pod_open(img, d, t, sec, w, h, R):
    cam = Cam(w, h, zoom=1.05 + 0.12 * t)
    glow(img, cam, 0, 0, 450, (255, 220, 170), 0.14)
    e = ease((t - 0.12) / 0.4)
    L, W = 330, 165
    # inside: pulp + beans
    if e > 0:
        d.polygon(cam.pts(pod_pts(0, 0, L * 0.86, W * 0.75 * e, 0)), fill=PULP)
        for k, (bx, by, a) in enumerate(R["beans"]):
            appear = ease((t - 0.3 - k * 0.012) / 0.15)
            if appear > 0:
                bean(d, cam, bx, by * e, BEAN_RAW, size=1.15 * appear, ang=a)
                d.polygon(cam.pts(ellipse_pts(bx - 3, by * e - 3, 10 * appear, 5 * appear, a, 8)),
                          fill=rgba(PULP, 0.55))
    # halves
    top = pod_pts(0, -150 * e, L, W, -0.18 * e, half="top")
    bot = pod_pts(0, 150 * e, L, W, 0.14 * e, half="bottom")
    for pts, dark in ((top, POD_D), (bot, POD_D)):
        d.polygon(cam.pts(pts), fill=POD)
        d.line(cam.pts(pts), fill=dark, width=int(cam.r(5)))
    if e > 0.02:
        d.line(cam.pts([top[0], top[-1]]), fill=rgba((255, 240, 200), 0.9), width=int(cam.r(10)))
        d.line(cam.pts([bot[0], bot[-1]]), fill=rgba((255, 240, 200), 0.9), width=int(cam.r(10)))


def ferment(img, d, t, sec, w, h, R):
    cam = Cam(w, h, zoom=1.0 + 0.08 * t, dy=60)
    # pile
    for x, y, a, c in R["pile"]:
        bean(d, cam, x, y, c, size=1.25, ang=a)
    # box front
    d.rectangle(cam.box(-380, 0, 380, 300), fill=WOOD)
    for k in range(1, 4):
        d.line(cam.pts([(-380, k * 75), (380, k * 75)]), fill=WOOD_D, width=int(cam.r(5)))
    for x in (-360, 340):
        d.rectangle(cam.box(x, -10, x + 20, 310), fill=WOOD_D)
    # steam
    lift = ease((t - 0.35) / 0.3)
    for i in range(7):
        x0 = -260 + i * 85
        ph = (sec * 0.35 + i * 0.17) % 1
        pts = [(x0 + 18 * math.sin(k * 0.6 + sec * 2 + i), -70 - ph * 260 - k * 22) for k in range(12)]
        d.line(cam.pts(pts), fill=rgba((235, 235, 235), 0.22 * lift * (1 - ph)), width=int(cam.r(9)))
    # banana leaves sliding off
    e = ease((t - 0.18) / 0.4)
    for i, (lx, ly, L, a) in enumerate(R["blades"]):
        x = lx + e * (700 + i * 120)
        y = ly - e * (260 + i * 60)
        pts = pod_pts(x, y, L, 95, a + e * 0.5)
        d.polygon(cam.pts(pts), fill=LEAF if i % 2 else LEAF_D)
        d.line(cam.pts([pts[0], pts[len(pts) // 2]]), fill=rgba((150, 200, 120), 0.7), width=int(cam.r(4)))
        for k in range(-3, 4):
            mx = x + k * L / 4.5
            d.line(cam.pts(rot([(mx, y), (mx + 30, y - 70)], x, y, a + e * 0.5)), fill=rgba(LEAF_D, 0.6), width=int(cam.r(2)))


def drying(img, d, t, sec, w, h, R):
    cam = Cam(w, h, zoom=1.0 + 0.06 * t)
    d.rectangle(cam.box(-420, -470, 420, 470), fill=WOOD_D)
    d.rectangle(cam.box(-395, -445, 395, 445), fill=(70, 46, 28))
    for k in range(-8, 9):
        d.line(cam.pts([(-395, k * 52), (395, k * 52)]), fill=rgba(WOOD, 0.45), width=int(cam.r(3)))
    rake_x = -460 + 920 * ease(t * 1.05)
    for x, y, a in R["spread"]:
        dried = x < rake_x - 30
        c = BEAN_DRY if dried else BEAN_WET
        bean(d, cam, x + (6 if dried else 0), y, c, size=1.05, ang=a + (0.4 if dried else 0), gloss=not dried)
    # rake
    d.rectangle(cam.box(rake_x - 10, -480, rake_x + 10, 480), fill=WOOD_L)
    for k in range(-9, 10):
        d.line(cam.pts([(rake_x - 10, k * 50), (rake_x - 34, k * 50 + 8)]), fill=WOOD_L, width=int(cam.r(5)))
    d.line(cam.pts([(rake_x, 0), (rake_x + 300, -900)]), fill=WOOD_L, width=int(cam.r(14)))
    # sun rays
    for i in range(7):
        a = -0.2 + i * 0.12 + 0.03 * math.sin(sec + i)
        tip = (-600, -900)
        d.polygon(cam.pts([tip, (tip[0] + 1600 * math.cos(a), tip[1] + 1600 * math.sin(a + 0.9)),
                           (tip[0] + 1600 * math.cos(a + 0.05), tip[1] + 1600 * math.sin(a + 0.95))]),
                  fill=rgba((255, 220, 150), 0.05))
    glow(img, cam, -520, -820, 300, (255, 220, 150), 0.35)


def roasting(img, d, t, sec, w, h, R):
    cam = Cam(w, h, zoom=1.0 + 0.08 * t)
    # flames
    flick = 0.75 + 0.25 * math.sin(sec * 17) * math.sin(sec * 7.3)
    glow(img, cam, 0, 420, 380, FLAME, 0.45 * flick)
    for i in range(9):
        x = -240 + i * 60
        hgt = 90 + 40 * math.sin(sec * 9 + i * 1.3)
        d.polygon(cam.pts([(x - 24, 440), (x + 24, 440), (x + 6 * math.sin(sec * 11 + i), 440 - hgt)]),
                  fill=rgba(FLAME if i % 2 else ORANGE, 0.85))
    # drum
    d.ellipse(cam.box(-360, -400, 360, 320), fill=STEEL_D)
    d.ellipse(cam.box(-320, -360, 320, 280), fill=(34, 26, 22))
    ang = sec * 1.6
    for k in range(3):
        a = ang + k * 2 * math.pi / 3
        d.line(cam.pts([(0, -40), (300 * math.cos(a), -40 + 300 * math.sin(a))]), fill=rgba(STEEL, 0.7), width=int(cam.r(10)))
    # tumbling beans: ride up the wall, then fall back
    for i, (r, a0, ph) in enumerate(R["tumble"]):
        p = (sec * 0.45 + ph) % 1
        if p < 0.65:
            a = math.pi * 0.35 + (p / 0.65) * math.pi * 0.85 + a0
            x, y = r * math.cos(a), -40 + r * math.sin(a)
        else:
            q = (p - 0.65) / 0.35
            a = math.pi * 1.2 + a0
            x0, y0 = r * math.cos(a), -40 + r * math.sin(a)
            x, y = x0 * (1 - q), y0 + (260 - y0) * q * q
        bean(d, cam, x, y, lerp(BEAN_DRY, (70, 40, 24), t), size=1.0, ang=sec * 3 + i)
    d.ellipse(cam.box(-360, -400, 360, 320), outline=STEEL, width=int(cam.r(18)))
    for k in range(16):
        a = ang + k * 2 * math.pi / 16
        rx, ry = 0 + 350 * math.cos(a), -40 + 350 * math.sin(a)
        d.ellipse(cam.box(rx - 7, ry - 7, rx + 7, ry + 7), fill=STEEL_L)
    # smoke
    for i, (x0, ph) in enumerate(R["smoke"]):
        p = (sec * 0.3 + ph) % 1
        y = -420 - p * 500
        d.ellipse(cam.box(x0 - 40 - p * 60, y - 40 - p * 60, x0 + 40 + p * 60, y + 40 + p * 60),
                  fill=rgba((200, 200, 200), 0.10 * (1 - p)))


def winnow_grind(img, d, t, sec, w, h, R):
    cam = Cam(w, h, zoom=0.95, dy=260 - 420 * ease(t))
    # crusher
    d.rounded_rectangle(cam.box(-200, -700, 200, -480), radius=cam.r(24), fill=STEEL_D)
    for k, sx in enumerate((-70, 70)):
        a = sec * (5 if k else -5)
        d.ellipse(cam.box(sx - 60, -650, sx + 60, -530), fill=STEEL)
        for j in range(6):
            aa = a + j * math.pi / 3
            d.line(cam.pts([(sx, -590), (sx + 58 * math.cos(aa), -590 + 58 * math.sin(aa))]), fill=STEEL_D, width=int(cam.r(5)))
    # beans in, nibs out, shells blow right
    for i, (x0, ph) in enumerate(R["feed"]):
        p = (sec * 0.8 + ph) % 1
        bean(d, cam, x0 * 0.5, -1000 + p * 320, BEAN_DRY, ang=i)
    for i, (x0, ph, sz) in enumerate(R["nibs"]):
        p = (sec * 0.9 + ph) % 1
        y = -470 + p * 430
        d.polygon(cam.pts(ellipse_pts(x0, y, sz, sz * 0.7, i + sec * 3, 5)), fill=(60, 34, 20))
    for i, (y0, ph, sz) in enumerate(R["shells"]):
        p = (sec * 0.7 + ph) % 1
        x = 200 + p * 700
        y = -560 + y0 - p * 120 + 20 * math.sin(p * 9 + i)
        d.polygon(cam.pts(ellipse_pts(x, y, sz, sz * 0.4, i + sec * 4, 6)), fill=rgba(SHELL, 1 - p))
    # chute + grinder rollers
    d.polygon(cam.pts([(-220, -60), (220, -60), (90, 40), (-90, 40)]), fill=STEEL_D)
    for k, sx in enumerate((-95, 95)):
        a = sec * (4 if k else -4)
        d.ellipse(cam.box(sx - 95, 40, sx + 95, 230), fill=STEEL)
        d.ellipse(cam.box(sx - 95, 40, sx + 95, 230), outline=STEEL_L, width=int(cam.r(4)))
        d.line(cam.pts([(sx, 135), (sx + 90 * math.cos(a), 135 + 90 * math.sin(a))]), fill=STEEL_D, width=int(cam.r(8)))
    # liquor stream + pool
    pts_l, pts_r = [], []
    for k in range(20):
        y = 230 + k * 22
        wob = 10 * math.sin(y / 40 - sec * 8)
        pts_l.append((-26 + wob, y))
        pts_r.append((26 + wob * 0.7, y))
    d.polygon(cam.pts(pts_l + pts_r[::-1]), fill=CH)
    d.line(cam.pts([(p[0] + 12, p[1]) for p in pts_l]), fill=rgba(GLOSS, 0.35), width=int(cam.r(5)))
    pr = 120 + 230 * ease(t)
    d.ellipse(cam.box(-pr, 660, pr, 660 + pr * 0.28), fill=CH)
    d.arc(cam.box(-pr * 0.7, 668, pr * 0.7, 660 + pr * 0.2), 200, 330, fill=rgba(GLOSS, 0.5), width=int(cam.r(5)))


def conche(img, d, t, sec, w, h, R):
    cam = Cam(w, h, zoom=1.0 + 0.07 * t)
    mix = ease((t - 0.15) / 0.5)
    color = lerp(CH, CH_MILK, mix * 0.8)
    # tank
    d.rounded_rectangle(cam.box(-420, -180, 420, 380), radius=cam.r(40), fill=STEEL_D)
    roller_x = 260 * math.sin(sec * 1.3)
    surf = []
    for k in range(61):
        x = -390 + k * 13
        bump = 40 * math.exp(-((x - roller_x) / 90) ** 2)
        y = -40 + 16 * math.sin(x / 55 + sec * 3) + 9 * math.sin(x / 21 - sec * 2.2) - bump
        surf.append((x, y))
    d.polygon(cam.pts(surf + [(390, 350), (-390, 350)]), fill=color)
    d.line(cam.pts([(x, y + 8) for x, y in surf]), fill=rgba(GLOSS, 0.30), width=int(cam.r(5)))
    d.line(cam.pts([(x, y + 26) for x, y in surf[5:-5]]), fill=rgba(lerp(color, (0, 0, 0), 0.3), 0.6), width=int(cam.r(3)))
    # roller
    d.rounded_rectangle(cam.box(roller_x - 70, -120, roller_x + 70, 10), radius=cam.r(30), fill=STEEL)
    d.line(cam.pts([(roller_x - 50, -100), (roller_x + 50, -100)]), fill=STEEL_L, width=int(cam.r(6)))
    d.line(cam.pts([(roller_x, -120), (roller_x, -360)]), fill=STEEL, width=int(cam.r(16)))
    d.rounded_rectangle(cam.box(-420, -180, 420, 380), radius=cam.r(40), outline=STEEL, width=int(cam.r(14)))
    # sugar + milk falling in (first half)
    if t < 0.6:
        fade = 1 - ease((t - 0.45) / 0.15)
        for i, (x0, ph) in enumerate(R["sugar"]):
            p = (sec * 1.1 + ph) % 1
            y = -700 + p * 660
            d.rectangle(cam.box(x0, y, x0 + 7, y + 7), fill=rgba((250, 250, 245), 0.9 * fade))
        mx = 170
        d.polygon(cam.pts([(mx - 14, -720), (mx + 14, -720), (mx + 8 + 4 * math.sin(sec * 9), -40), (mx - 8, -40)]),
                  fill=rgba((248, 246, 240), 0.95 * fade))


def mold_pour(img, d, t, sec, w, h, R):
    cam = Cam(w, h, zoom=1.0 + 0.05 * t)
    belt_y = 260
    # conveyor
    d.rectangle(cam.box(-700, belt_y, 700, belt_y + 40), fill=STEEL_D)
    for k in range(30):
        x = -700 + ((k * 60 - sec * 160) % 1400)
        d.line(cam.pts([(x, belt_y + 6), (x, belt_y + 34)]), fill=rgba(STEEL, 0.6), width=int(cam.r(3)))
    for x in (-640, 640):
        d.ellipse(cam.box(x - 40, belt_y, x + 40, belt_y + 80), fill=STEEL)
    # moving mold cavities, filled when they pass under the nozzle at x=0
    speed = 160
    for i in range(10):
        x = -620 + i * 190 + 420 - sec * speed
        x = (x + 760) % 1520 - 760
        d.rectangle(cam.box(x - 80, belt_y - 110, x + 80, belt_y), fill=(205, 210, 216))
        d.rectangle(cam.box(x - 62, belt_y - 92, x + 62, belt_y - 14), fill=(150, 158, 166))
        fill = clamp((40 - x) / 120)
        if fill > 0:
            top = belt_y - 14 - 78 * fill
            d.rectangle(cam.box(x - 62, top, x + 62, belt_y - 14), fill=CH)
            d.line(cam.pts([(x - 50, top + 6), (x + 30, top + 6)]), fill=rgba(GLOSS, 0.35), width=int(cam.r(4)))
    # nozzle + stream
    d.polygon(cam.pts([(-90, -560), (90, -560), (30, -400), (-30, -400)]), fill=STEEL)
    d.rectangle(cam.box(-30, -400, 30, -360), fill=STEEL_D)
    wob = 4 * math.sin(sec * 12)
    if t < 0.62:
        d.polygon(cam.pts([(-14, -360), (14, -360), (10 + wob, belt_y - 100), (-10 + wob, belt_y - 100)]), fill=CH)
        d.line(cam.pts([(-4, -350), (-2 + wob, belt_y - 110)]), fill=rgba(GLOSS, 0.4), width=int(cam.r(4)))
    # finished bar reveal
    e = ease((t - 0.62) / 0.3)
    if e > 0:
        glow(img, cam, 0, -150, 330, ORANGE, 0.25 * e)
        chocolate_bar(d, cam, 0, -150 + 120 * (1 - e), 300 * (0.6 + 0.4 * e), 440 * (0.6 + 0.4 * e), alpha=e)


ANIMATIONS = {f.__name__: f for f in
              (hook_snap, pod_tree, pod_open, ferment, drying, roasting, winnow_grind, conche, mold_pour)}


def _resources(name: str, duration: float, seed: int) -> dict:
    rnd = random.Random(seed)
    R: dict = {"dur": duration}
    R["crumbs"] = [(rnd.uniform(-180, 180), 0, rnd.uniform(-1.5, 1.5), rnd.uniform(-2, 1), rnd.uniform(3, 9),
                    rnd.uniform(0, 6)) for _ in range(46)]
    R["leaves"] = [(rnd.uniform(-450, 350), rnd.uniform(-900, -560), rnd.uniform(170, 260), rnd.uniform(-0.8, 0.8))
                   for _ in range(9)]
    beans = []
    for row, yy in enumerate((-70, -24, 24, 70)):
        n = 7 if row in (1, 2) else 5
        for k in range(n):
            beans.append((-230 + k * (460 / (n - 1)) + (20 if row % 2 else 0) * 0, yy, rnd.uniform(-0.3, 0.3)))
    R["beans"] = beans
    pile = []
    for _ in range(170):
        x = rnd.uniform(-350, 350)
        ytop = -95 * (1 - (x / 380) ** 2)
        pile.append((x, rnd.uniform(ytop, 15), rnd.uniform(0, 3.14),
                     lerp(BEAN_RAW, BEAN_WET, rnd.random())))
    R["pile"] = sorted(pile, key=lambda b: b[1])
    R["blades"] = [(-150, -40, 300, -0.15), (120, -70, 280, 0.2), (0, -10, 320, 0.05)]
    R["spread"] = [(rnd.uniform(-370, 370), rnd.uniform(-420, 420), rnd.uniform(0, 3.14)) for _ in range(230)]
    R["tumble"] = [(rnd.uniform(170, 300), rnd.uniform(-0.2, 0.2), rnd.random()) for _ in range(70)]
    R["smoke"] = [(rnd.uniform(-160, 160), rnd.random()) for _ in range(9)]
    R["feed"] = [(rnd.uniform(-120, 120), rnd.random()) for _ in range(10)]
    R["nibs"] = [(rnd.uniform(-60, 60), rnd.random(), rnd.uniform(5, 10)) for _ in range(46)]
    R["shells"] = [(rnd.uniform(-40, 60), rnd.random(), rnd.uniform(7, 13)) for _ in range(24)]
    R["sugar"] = [(rnd.uniform(-300, 60), rnd.random()) for _ in range(60)]
    return R


def render(name: str, duration: float, w: int, h: int, fps: int, out: Path, seed: int = 1) -> Path:
    """Render one animation to an MP4 (video only)."""
    if name not in ANIMATIONS:
        raise ValueError(f"unknown animation '{name}'. Available: {sorted(ANIMATIONS)}")
    require_tool("ffmpeg")
    fn = ANIMATIONS[name]
    enc = load_config("video")["encode"]
    bg = industrial_background(w, h, seed=seed * 7 + 3).convert("RGB")
    R = _resources(name, duration, seed)
    frames = max(1, int(round(duration * fps)))
    out.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps),
         "-i", "-", "-c:v", enc["vcodec"], "-preset", enc["preset"], "-crf", str(enc["crf"]),
         "-pix_fmt", enc["pix_fmt"], str(out)], stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for i in range(frames):
            t = i / max(1, frames - 1)
            sec = i / fps
            img = bg.copy()
            d = ImageDraw.Draw(img, "RGBA")
            fn(img, d, t, sec, w, h, R)
            proc.stdin.write(img.tobytes())
        proc.stdin.close()
        err = proc.stderr.read().decode(errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg failed for animation {name}: {err[-600:]}")
    except BrokenPipeError as e:
        raise RuntimeError(f"ffmpeg closed early for {name}: {proc.stderr.read().decode(errors='replace')[-600:]}") from e
    log.info("animation %s: %d frames -> %s", name, frames, rel(out))
    return out


def preview_sheet(path: Path, w: int = 1080, h: int = 1920) -> Path:
    """Contact sheet: each animation at 25/60/90% progress (for checking)."""
    names = list(ANIMATIONS)
    tw, th = w // 4, h // 4
    sheet = Image.new("RGB", (tw * 3, th * len(names)), (0, 0, 0))
    bg = industrial_background(w, h, seed=10).convert("RGB")
    for r, n in enumerate(names):
        R = _resources(n, 4.0, 1)
        for c, t in enumerate((0.25, 0.6, 0.9)):
            img = bg.copy()
            ANIMATIONS[n](img, ImageDraw.Draw(img, "RGBA"), t, t * 4.0, w, h, R)
            sheet.paste(img.resize((tw, th)), (c * tw, r * th))
    sheet.save(path)
    return path
