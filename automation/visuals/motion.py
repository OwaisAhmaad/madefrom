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
        # landscape: wider "establishing" framing so tall machines fit the 16:9 frame
        self.s = min(w, h) / 1080 * zoom * (0.84 if h > w else 0.60)
        self.cx = w / 2 + dx * self.s
        self.cy = h * (0.455 if h > w else 0.47) + dy * self.s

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
        x = -620 + i * 190 - 420 + sec * speed
        x = (x + 760) % 1520 - 760
        d.rectangle(cam.box(x - 80, belt_y - 110, x + 80, belt_y), fill=(205, 210, 216))
        d.rectangle(cam.box(x - 62, belt_y - 92, x + 62, belt_y - 14), fill=(150, 158, 166))
        fill = clamp((x + 40) / 120)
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


# ANIMATIONS registry is defined at the end of the module (after all scenes).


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
    R["clean_beans"] = [(rnd.uniform(-14, 4), rnd.random()) for _ in range(46)]
    R["debris"] = [(rnd.uniform(-560, 260), rnd.random(), rnd.random() < 0.6) for _ in range(16)]
    R["dust"] = [(rnd.uniform(-260, 60), rnd.random()) for _ in range(30)]
    R["flakes"] = [(rnd.uniform(-20, 40), rnd.random()) for _ in range(40)]
    R["air"] = [(rnd.uniform(-360, 300), rnd.random()) for _ in range(40)]
    return R


def parse(spec: str) -> tuple[str, float, float]:
    """'conche@0.5-1' -> ('conche', 0.5, 1.0). Plays only that slice of the animation."""
    if "@" in spec:
        name, win = spec.split("@", 1)
        a, b = (float(x) for x in win.split("-"))
        return name, a, b
    return spec, 0.0, 1.0


def render(spec: str, duration: float, w: int, h: int, fps: int, out: Path, seed: int = 1) -> Path:
    """Render one animation (optionally a time slice, 'name@a-b') to an MP4 (video only)."""
    name, wa, wb = parse(spec)
    if name not in ANIMATIONS:
        raise ValueError(f"unknown animation '{name}'. Available: {sorted(ANIMATIONS)}")
    require_tool("ffmpeg")
    fn = ANIMATIONS[name]
    enc = load_config("video")["encode"]
    bg = industrial_background(w, h, seed=seed * 7 + 3).convert("RGB")
    full = duration / max(0.05, wb - wa)  # the whole animation's length at this pace
    R = _resources(name, full, seed)
    frames = max(1, int(round(duration * fps)))
    out.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps),
         "-i", "-", "-c:v", enc["vcodec"], "-preset", enc["preset"], "-crf", str(enc["crf"]),
         "-pix_fmt", enc["pix_fmt"], str(out)], stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for i in range(frames):
            t = wa + (wb - wa) * i / max(1, frames - 1)
            sec = t * full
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


# ---------------------------------------------------------------- factory stages (added for the full process)
SACK, SACK_D = (176, 140, 92), (138, 104, 64)
WRAP, WRAP_D = (226, 120, 34), (150, 70, 20)
BOX, BOX_D = (176, 132, 82), (130, 92, 54)
ICE = (150, 200, 235)


def _sack(d, cam, x, y, sc=1.0, label=True):
    d.rounded_rectangle(cam.box(x - 70 * sc, y - 42 * sc, x + 70 * sc, y + 42 * sc), radius=cam.r(22 * sc), fill=SACK)
    d.line(cam.pts([(x - 60 * sc, y - 30 * sc), (x + 60 * sc, y - 30 * sc)]), fill=SACK_D, width=max(1, int(cam.r(3))))
    for k in range(-3, 4):
        d.line(cam.pts([(x + k * 18 * sc, y - 36 * sc), (x + k * 18 * sc + 4, y + 36 * sc)]), fill=rgba(SACK_D, 0.45), width=1)
    if label:
        d.rectangle(cam.box(x - 30 * sc, y - 8 * sc, x + 30 * sc, y + 10 * sc), fill=rgba(SACK_D, 0.8))


def _belt(d, cam, y, sec, x0=-760, x1=760, speed=160):
    d.rectangle(cam.box(x0, y, x1, y + 34), fill=STEEL_D)
    for k in range(40):
        x = x0 + ((k * 60 + sec * speed) % (x1 - x0))
        d.line(cam.pts([(x, y + 6), (x, y + 28)]), fill=rgba(STEEL, 0.55), width=max(1, int(cam.r(3))))
    for x in (x0 + 30, x1 - 30):
        d.ellipse(cam.box(x - 34, y, x + 34, y + 68), fill=STEEL)


def _bar_side(d, cam, x, y, w=150, h=26, color=CH, alpha=1.0, broken=False):
    pts = [(x - w / 2, y - h), (x + w / 2, y - h), (x + w / 2, y), (x - w / 2, y)]
    if broken:
        pts = [(x - w / 2, y - h), (x + w / 6, y - h), (x - w / 12, y - h / 2), (x + w / 4, y), (x - w / 2, y)]
    d.polygon(cam.pts(pts), fill=rgba(color, alpha))
    if not broken:
        for k in (-1, 0, 1):
            d.line(cam.pts([(x + k * w / 3.2, y - h + 4), (x + k * w / 3.2, y - 4)]), fill=rgba(CH_D, alpha), width=max(1, int(cam.r(3))))
        d.line(cam.pts([(x - w / 2 + 6, y - h + 5), (x + w / 2 - 6, y - h + 5)]), fill=rgba(GLOSS, 0.35 * alpha), width=max(1, int(cam.r(3))))


def _wrapped(d, cam, x, y, w=160, h=34, closed=1.0):
    d.rectangle(cam.box(x - w / 2, y - h, x + w / 2, y), fill=WRAP)
    d.rectangle(cam.box(x - w / 2 + 30, y - h, x + w / 2 - 30, y - h + 12), fill=rgba(CH_D, 0.9))
    for ex in (x - w / 2, x + w / 2 - 14):
        d.rectangle(cam.box(ex, y - h - 4, ex + 14, y + 4), fill=WRAP_D)
        for k in range(4):
            d.line(cam.pts([(ex + 3 * k + 2, y - h - 4), (ex + 3 * k + 2, y + 4)]), fill=rgba((0, 0, 0), 0.25), width=1)


def transport(img, d, t, sec, w, h, R):
    cam = Cam(w, h, zoom=0.92)
    # sea + ship hull at right
    d.rectangle(cam.box(-900, 260, 900, 700), fill=(22, 40, 58))
    for k in range(8):
        x = -900 + ((k * 260 + sec * 40) % 1800)
        d.line(cam.pts([(x, 300 + k % 3 * 40), (x + 90, 300 + k % 3 * 40)]), fill=rgba((120, 160, 190), 0.35), width=int(cam.r(3)))
    bob = 6 * math.sin(sec * 1.4)
    d.polygon(cam.pts([(140, 120 + bob), (900, 120 + bob), (860, 300 + bob), (190, 300 + bob)]), fill=(60, 66, 76))
    d.rectangle(cam.box(140, 104 + bob, 900, 124 + bob), fill=(170, 60, 40))
    # cargo already loaded on ship
    loaded = int(ease((t - 0.25) / 0.6) * 6)
    for k in range(loaded):
        _sack(d, cam, 300 + (k % 3) * 150, 60 + bob - (k // 3) * 84, 1.0)
    # dock + truck
    d.rectangle(cam.box(-900, 200, 120, 300), fill=(52, 48, 46))
    tx = -1100 + 900 * ease(t / 0.3)
    d.rectangle(cam.box(tx - 260, 40, tx + 120, 170), fill=(70, 78, 90))
    d.rectangle(cam.box(tx + 120, 70, tx + 240, 170), fill=(200, 110, 40))
    d.rectangle(cam.box(tx + 150, 86, tx + 220, 124), fill=(150, 200, 230))
    for k in range(3 - min(3, max(0, loaded - 3))):
        _sack(d, cam, tx - 170 + k * 130, 0, 0.9)
    for wx in (tx - 180, tx + 170):
        d.ellipse(cam.box(wx - 34, 150, wx + 34, 218), fill=(30, 30, 32))
        a = sec * 6
        d.line(cam.pts([(wx, 184), (wx + 26 * math.cos(a), 184 + 26 * math.sin(a))]), fill=STEEL, width=int(cam.r(5)))
    # crane swinging one sack from truck to ship
    d.rectangle(cam.box(40, -620, 70, 200), fill=(230, 160, 40))
    d.rectangle(cam.box(-300, -620, 700, -590), fill=(230, 160, 40))
    phase = (sec * 0.5) % 1 if 0.3 < t < 0.9 else 0
    hx = lerp(-150, 450, ease(phase))
    hy = -300 + 200 * math.sin(math.pi * phase) * -0.5
    d.line(cam.pts([(hx, -590), (hx, hy - 40)]), fill=STEEL_L, width=int(cam.r(3)))
    if phase > 0:
        _sack(d, cam, hx, hy, 0.9)


def cleaning(img, d, t, sec, w, h, R):
    cam = Cam(w, h, zoom=0.95)
    shake = 5 * math.sin(sec * 38)
    # inclined sieve deck
    d.polygon(cam.pts([(-640, -150 + shake), (520, 40 + shake), (520, 70 + shake), (-640, -120 + shake)]), fill=STEEL)
    for k in range(30):
        x = -620 + k * 38
        y = -150 + (x + 640) * 190 / 1160 + shake
        d.line(cam.pts([(x, y + 4), (x, y + 26)]), fill=STEEL_D, width=1)
    # legs + springs
    for x in (-560, 420):
        y = -100 + (x + 640) * 190 / 1160
        d.rectangle(cam.box(x - 12, y + 40, x + 12, 420), fill=STEEL_D)
    # beans travelling down the deck
    for i, (u, ph) in enumerate(R["clean_beans"]):
        p = (sec * 0.25 + ph) % 1
        x = -620 + p * 1140
        y = -170 + (x + 640) * 190 / 1160 + shake + u
        bean(d, cam, x, y, BEAN_DRY, ang=i + p * 6)
    # debris falling through into the bin
    for i, (x0, ph, kind) in enumerate(R["debris"]):
        p = (sec * 0.6 + ph) % 1
        y = (-120 + (x0 + 640) * 190 / 1160) + p * 420
        col = (120, 120, 116) if kind else (150, 120, 70)
        if kind:
            d.ellipse(cam.box(x0 - 7, y - 6, x0 + 7, y + 6), fill=col)
        else:
            d.line(cam.pts([(x0 - 14, y), (x0 + 14, y + 6)]), fill=col, width=int(cam.r(4)))
    d.rectangle(cam.box(-520, 320, 300, 430), fill=(54, 58, 66))
    # dust extraction hood
    d.polygon(cam.pts([(-300, -520), (100, -520), (60, -400), (-260, -400)]), fill=STEEL_D)
    for i, (x0, ph) in enumerate(R["dust"]):
        p = (sec * 0.5 + ph) % 1
        d.ellipse(cam.box(x0 - 5, -100 - p * 300, x0 + 5, -90 - p * 300), fill=rgba((200, 190, 170), 0.4 * (1 - p)))
    # clean beans out on a belt
    _belt(d, cam, 120, sec, 520, 900)


def mixing(img, d, t, sec, w, h, R):
    cam = Cam(w, h, zoom=0.95)
    paste = lerp((60, 34, 22), CH_MILK, ease(t) * 0.7)
    # hoppers
    for i, (x, col, lab) in enumerate(((-300, (58, 32, 20), "liquor"), (-100, (248, 248, 244), "sugar"),
                                        (100, (238, 214, 160), "butter"), (300, (246, 240, 226), "milk"))):
        d.polygon(cam.pts([(x - 80, -720), (x + 80, -720), (x + 26, -560), (x - 26, -560)]), fill=STEEL)
        start = 0.08 + i * 0.16
        on = start < t < start + 0.32
        if on:
            if i in (1, 3):
                for k in range(14):
                    yy = -550 + ((sec * 500 + k * 37) % 420)
                    d.rectangle(cam.box(x - 10 + (k % 3) * 8, yy, x - 4 + (k % 3) * 8, yy + 6), fill=col)
            else:
                d.rectangle(cam.box(x - 10, -560, x + 10, -120), fill=col)
    # bowl
    d.pieslice(cam.box(-460, -420, 460, 380), 0, 180, fill=STEEL_D)
    level = -40 - 60 * ease(t)
    d.chord(cam.box(-430, level - 420 - level, 430, 360), 0, 180, fill=paste)
    surf = [(x, level + 10 * math.sin(x / 50 + sec * 4)) for x in range(-420, 421, 20)]
    d.line(cam.pts(surf), fill=rgba(GLOSS, 0.3), width=int(cam.r(5)))
    # rotating paddle
    a = sec * 2.4
    for k in range(2):
        aa = a + k * math.pi
        d.line(cam.pts([(0, -260), (240 * math.cos(aa), 120 + 60 * math.sin(aa))]), fill=STEEL_L, width=int(cam.r(18)))
    d.rectangle(cam.box(-16, -560, 16, -40), fill=STEEL)
    d.arc(cam.box(-460, -420, 460, 380), 0, 180, fill=STEEL, width=int(cam.r(16)))


def refining(img, d, t, sec, w, h, R):
    cam = Cam(w, h, zoom=0.95)
    rolls = [(-300, 300), (-150, 150), (0, 0), (150, -150), (300, -300)]
    for i, (x, y) in enumerate(rolls):
        a = sec * (3 + i) * (1 if i % 2 else -1)
        d.ellipse(cam.box(x - 105, y - 105, x + 105, y + 105), fill=STEEL)
        d.ellipse(cam.box(x - 105, y - 105, x + 105, y + 105), outline=STEEL_L, width=int(cam.r(4)))
        film = 10 + i * 4
        d.arc(cam.box(x - 105 - film / 2, y - 105 - film / 2, x + 105 + film / 2, y + 105 + film / 2),
              math.degrees(a) % 360, (math.degrees(a) + 200) % 360, fill=lerp(CH_MILK, (150, 100, 66), i / 4),
              width=int(cam.r(film)))
        d.line(cam.pts([(x, y), (x + 90 * math.cos(a), y + 90 * math.sin(a))]), fill=STEEL_D, width=int(cam.r(6)))
    # paste entering at bottom roll, fine flakes leaving from top roll scraper
    d.polygon(cam.pts([(-520, 420), (-360, 420), (-300, 400), (-440, 470)]), fill=CH_MILK)
    d.polygon(cam.pts([(390, -370), (470, -300), (460, -290), (380, -355)]), fill=STEEL_L)
    for i, (dx, ph) in enumerate(R["flakes"]):
        p = (sec * 0.7 + ph) % 1
        x, y = 440 + dx + p * 120, -300 + p * 620
        d.polygon(cam.pts(ellipse_pts(x, y, 9, 4, i + p * 5, 5)), fill=(150, 100, 66))


def tempering(img, d, t, sec, w, h, R):
    cam = Cam(w, h, zoom=0.95)
    # tank
    d.rounded_rectangle(cam.box(-520, -260, 20, 360), radius=cam.r(40), fill=STEEL_D)
    surf = [(x, -150 + 10 * math.sin(x / 40 + sec * 3)) for x in range(-500, 1, 20)]
    d.polygon(cam.pts(surf + [(0, 340), (-500, 340)]), fill=CH)
    a = sec * 2
    d.line(cam.pts([(-250, -300), (-250 + 140 * math.cos(a), 140 + 40 * math.sin(a))]), fill=STEEL_L, width=int(cam.r(14)))
    d.rounded_rectangle(cam.box(-520, -260, 20, 360), radius=cam.r(40), outline=STEEL, width=int(cam.r(12)))
    # temperature curve panel: 45 C -> 27 C -> 31 C (dark chocolate example)
    px0, py0, pw, ph_ = 90, -320, 460, 380
    d.rounded_rectangle(cam.box(px0, py0, px0 + pw, py0 + ph_), radius=cam.r(20), fill=(26, 30, 36))
    temps = [(0.0, 45), (0.45, 27), (0.75, 31), (1.0, 31)]

    def T(u):
        for (a0, t0), (a1, t1) in zip(temps, temps[1:]):
            if u <= a1:
                return t0 + (t1 - t0) * ease((u - a0) / (a1 - a0))
        return temps[-1][1]

    def py(temp):
        return py0 + ph_ - 40 - (temp - 24) / 24 * (ph_ - 80)

    pts = [(px0 + 30 + u * (pw - 60), py(T(u))) for u in [k / 40 for k in range(41)] if u <= t]
    if len(pts) > 1:
        d.line(cam.pts(pts), fill=ORANGE, width=int(cam.r(6)))
        x, y = pts[-1]
        d.ellipse(cam.box(x - 12, y - 12, x + 12, y + 12), fill=(255, 220, 160))
    from automation.common import brand_font
    f = brand_font(max(10, int(cam.r(34))), 800)
    cur = T(t)
    d.text(cam.p(px0 + 30, py0 + 18), f"{cur:0.0f}°C", font=f, fill=(255, 255, 255))
    # tempered stream out
    d.rectangle(cam.box(-60, 360, -40, 560), fill=CH)


def cooling(img, d, t, sec, w, h, R):
    cam = Cam(w, h, zoom=0.95)
    belt_y = 200
    _belt(d, cam, belt_y, sec)
    speed = 150
    for i in range(9):
        x = -760 + ((i * 200 + sec * speed) % 1520)
        inside = -360 < x < 360
        depth = clamp((x + 360) / 720)
        col = lerp((100, 60, 38), (70, 40, 24), depth)
        d.rectangle(cam.box(x - 80, belt_y - 70, x + 80, belt_y), fill=(205, 210, 216))
        d.rectangle(cam.box(x - 64, belt_y - 56, x + 64, belt_y - 12), fill=col)
        if depth < 0.3:
            d.line(cam.pts([(x - 50, belt_y - 50), (x + 30, belt_y - 50)]), fill=rgba(GLOSS, 0.35), width=int(cam.r(4)))
    # tunnel housing (semi transparent front)
    d.rectangle(cam.box(-380, -160, 380, belt_y + 60), fill=rgba((40, 70, 100), 0.55))
    d.rectangle(cam.box(-380, -160, 380, belt_y + 60), outline=STEEL, width=int(cam.r(10)))
    for zx in (-260, 0, 260):
        d.rectangle(cam.box(zx - 60, -150, zx + 60, -110), fill=(30, 50, 70))
    # cold air
    for i, (x0, ph) in enumerate(R["air"]):
        p = (sec * 0.8 + ph) % 1
        x = x0 + p * 60
        y = -100 + p * 260
        d.line(cam.pts([(x, y), (x + 30, y + 14)]), fill=rgba(ICE, 0.55 * (1 - p)), width=int(cam.r(3)))


def demold(img, d, t, sec, w, h, R):
    cam = Cam(w, h, zoom=0.95)
    belt_y = 320
    _belt(d, cam, belt_y, sec)
    cyc = (sec * 0.45) % 1
    flip = ease(cyc / 0.4) * math.pi
    tap = 6 * math.sin(sec * 40) if 0.4 < cyc < 0.5 else 0
    # mold above the belt, flipping over
    mx, my = 0, -160 + tap
    tray = [(-260, -40), (260, -40), (260, 40), (-260, 40)]
    d.polygon(cam.pts(rot([(mx + x, my + y) for x, y in tray], mx, my, flip)), fill=(205, 210, 216))
    for k in (-1, 0, 1):
        cav = [(mx + k * 170 - 70, my - 30), (mx + k * 170 + 70, my - 30), (mx + k * 170 + 70, my + 20), (mx + k * 170 - 70, my + 20)]
        if cyc < 0.45:
            d.polygon(cam.pts(rot(cav, mx, my, flip)), fill=(70, 40, 24))
    # bars dropping out after the flip, then carried right on the belt
    if cyc >= 0.45:
        q = (cyc - 0.45) / 0.55
        for k in (-1, 0, 1):
            fall = min(1.0, q * 3)
            bx = k * 170 + q * 260
            by = lerp(my + 40, belt_y, fall * fall)
            _bar_side(d, cam, bx, by, 140, 30, (70, 40, 24))
    for k in range(4):
        bx = 260 + k * 200 + (sec * 160) % 200
        _bar_side(d, cam, bx, belt_y, 140, 30, (70, 40, 24))


def inspection(img, d, t, sec, w, h, R):
    cam = Cam(w, h, zoom=0.95)
    belt_y = 260
    _belt(d, cam, belt_y, sec)
    speed = 170
    for i in range(8):
        x = -760 + ((i * 190 + sec * speed) % 1520)
        bad = i == 3
        if bad and x > 60:
            push = ease((x - 60) / 120)
            _bar_side(d, cam, x, belt_y + 220 * push, 140, 30, (70, 40, 24), broken=True)
        else:
            _bar_side(d, cam, x, belt_y, 140, 30, (70, 40, 24), broken=bad)
    # scanner gate
    d.rectangle(cam.box(-150, -220, -120, belt_y + 40), fill=STEEL)
    d.rectangle(cam.box(120, -220, 150, belt_y + 40), fill=STEEL)
    d.rectangle(cam.box(-150, -250, 150, -200), fill=STEEL_D)
    sweep = math.sin(sec * 5)
    d.line(cam.pts([(-110, belt_y - 40 + sweep * 30), (110, belt_y - 40 + sweep * 30)]), fill=rgba((90, 230, 140), 0.9), width=int(cam.r(5)))
    glow(img, cam, 0, belt_y - 40, 120, (90, 230, 140), 0.25)
    # pusher + reject bin
    d.rectangle(cam.box(150, belt_y - 140, 230, belt_y - 110), fill=STEEL_L)
    d.rectangle(cam.box(80, belt_y + 200, 360, belt_y + 320), fill=(54, 58, 66))
    # status light
    ok = (sec % 1.2) < 0.9
    d.ellipse(cam.box(-30, -330, 30, -270), fill=(90, 230, 140) if ok else (230, 80, 60))


def packaging(img, d, t, sec, w, h, R):
    cam = Cam(w, h, zoom=0.95)
    belt_y = 240
    _belt(d, cam, belt_y, sec)
    # film roll feeding the wrapper
    a = sec * 3
    d.ellipse(cam.box(-120, -520, 120, -280), fill=WRAP)
    d.ellipse(cam.box(-40, -440, 40, -360), fill=STEEL_D)
    d.line(cam.pts([(0, -400), (60 * math.cos(a), -400 + 60 * math.sin(a))]), fill=WRAP_D, width=int(cam.r(6)))
    d.polygon(cam.pts([(100, -330), (120, -320), (30, belt_y - 60), (10, belt_y - 70)]), fill=rgba(WRAP, 0.8))
    # wrapper body
    d.rectangle(cam.box(-140, belt_y - 140, 140, belt_y - 50), fill=STEEL_D)
    jaw = 18 * abs(math.sin(sec * 6))
    d.rectangle(cam.box(160, belt_y - 120 - jaw, 200, belt_y - 80 - jaw), fill=STEEL_L)
    d.rectangle(cam.box(160, belt_y - 40 + jaw, 200, belt_y + jaw), fill=STEEL_L)
    for i in range(8):
        x = -760 + ((i * 190 + sec * 170) % 1520)
        if x < -140:
            _bar_side(d, cam, x, belt_y, 140, 30, (70, 40, 24))
        elif x > 140:
            _wrapped(d, cam, x, belt_y)


def boxing(img, d, t, sec, w, h, R):
    cam = Cam(w, h, zoom=0.95)
    belt_y = 300
    _belt(d, cam, belt_y, sec, speed=110)
    # chute of wrapped bars dropping into the open box under it
    fill_cyc = (sec * 0.35) % 1
    for k in range(5):
        p = (fill_cyc * 5 - k)
        if 0 < p < 1:
            _wrapped(d, cam, -40, lerp(-500, belt_y - 40 - k * 14, ease(p)))
    # boxes moving right; the one under the chute fills up
    for i in range(5):
        x = -700 + ((i * 360 + sec * 110) % 1800) - 160
        d.rectangle(cam.box(x - 140, belt_y - 160, x + 140, belt_y), fill=BOX)
        d.line(cam.pts([(x - 140, belt_y - 120), (x + 140, belt_y - 120)]), fill=BOX_D, width=int(cam.r(4)))
        d.polygon(cam.pts([(x - 140, belt_y - 160), (x - 180, belt_y - 210), (x - 40, belt_y - 210), (x, belt_y - 160)]), fill=BOX_D)
        if x > 60:
            d.rectangle(cam.box(x - 140, belt_y - 175, x + 140, belt_y - 160), fill=BOX_D)
            d.rectangle(cam.box(x - 30, belt_y - 175, x + 30, belt_y), fill=rgba((230, 220, 200), 0.7))
    d.rectangle(cam.box(-110, -640, 30, -480), fill=STEEL)


ANIMATIONS = {f.__name__: f for f in
              (hook_snap, pod_tree, pod_open, ferment, drying, transport, cleaning, roasting, winnow_grind,
               mixing, refining, conche, tempering, mold_pour, cooling, demold, inspection, packaging, boxing)}
