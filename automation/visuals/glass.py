"""Procedural animations for "How Glass Bottles Are Made" (original illustrations, not footage).

Registered into motion.ANIMATIONS on import, so they render with motion.render(spec, ...).
Design units follow motion.Cam: frame centre is (0, 0); keep |x| <= 620 and |y| <= 560 so the same
animation frames well in both 16:9 and 9:16.
"""
from __future__ import annotations

import math
import random

from PIL import ImageDraw

from automation.common import brand_font
from automation.visuals import motion
from automation.visuals.motion import Cam, STEEL, STEEL_D, STEEL_L, clamp, ease, glow, lerp, rgba

HOT_W, HOT_Y, HOT_O, HOT_R = (255, 240, 200), (255, 196, 90), (255, 128, 36), (200, 60, 24)
GLASS = (150, 205, 190)
BRICK, BRICK_D = (92, 54, 44), (60, 34, 28)


def heat_col(h: float):
    """0 = cold clear glass, 0.4 = dull red, 0.7 = orange, 1 = yellow-white."""
    if h <= 0.4:
        return lerp(GLASS, HOT_R, h / 0.4)
    if h <= 0.7:
        return lerp(HOT_R, HOT_O, (h - 0.4) / 0.3)
    return lerp(HOT_O, HOT_W, (h - 0.7) / 0.3)


def bottle_pts(cx, base, H=300, W=110, inflate=1.0, flip=False):
    """Bottle outline. inflate<1 squeezes the body towards a parison tube."""
    bw = W / 2 * lerp(0.42, 1.0, inflate)
    nw = W * 0.17
    sh = H * lerp(0.75, 0.55, inflate)
    pts = [(-bw, 0), (bw, 0), (bw, -sh)]
    for k in range(1, 7):                       # shoulder curve
        a = k / 6
        pts.append((lerp(bw, nw, a), -sh - (H * 0.8 - sh) * math.sin(a * math.pi / 2)))
    pts += [(nw, -H * 0.92), (nw * 1.35, -H * 0.93), (nw * 1.35, -H), (-nw * 1.35, -H), (-nw * 1.35, -H * 0.93),
            (-nw, -H * 0.92)]
    for k in range(6, 0, -1):
        a = k / 6
        pts.append((-lerp(bw, nw, a), -sh - (H * 0.8 - sh) * math.sin(a * math.pi / 2)))
    pts.append((-bw, -sh))
    if flip:
        return [(cx + x, base - H - y) for x, y in pts]
    return [(cx + x, base + y) for x, y in pts]


def draw_bottle(img, d, cam, cx, base, heat, H=300, W=110, inflate=1.0, flip=False, alpha=1.0, crack=False):
    pts = bottle_pts(cx, base, H, W, inflate, flip)
    c = heat_col(heat)
    if heat > 0.35:
        glow(img, cam, cx, base + (H / 2 if flip else -H / 2), H * 0.55, c, 0.28 * heat * alpha)
    d.polygon(cam.pts(pts), fill=rgba(c, (0.55 + 0.4 * heat) * alpha),
              outline=rgba(lerp((70, 120, 110), HOT_Y, heat), alpha))
    hx = cx - W * 0.22
    y0, y1 = (base + H * 0.35, base + H * 0.85) if flip else (base - H * 0.12, base - H * 0.5)
    d.line(cam.pts([(hx, y0), (hx, y1)]), fill=rgba((255, 255, 255), 0.45 * alpha * (1 - 0.6 * heat)),
           width=max(1, int(cam.r(W * 0.07))))
    if crack:
        d.line(cam.pts([(cx + 10, base - H * 0.2), (cx - 12, base - H * 0.32), (cx + 8, base - H * 0.42)]),
               fill=(40, 40, 40), width=max(2, int(cam.r(5))))


def C(w, h, zoom=1.0, **kw):
    """Glass scenes are drawn compact; enlarge them in 16:9 so they fill the frame."""
    return Cam(w, h, zoom=zoom * (1.42 if w > h else 1.0), **kw)


def label(d, cam, x, y, text, size=46, color=(255, 255, 255), alpha=1.0):
    if alpha <= 0:
        return
    f = brand_font(max(10, int(cam.r(size))), 800)
    px, py = cam.p(x, y)
    half, fw = d.textlength(text, font=f) / 2, cam.cx * 2
    px = min(max(px, half + fw * 0.04), fw * 0.96 - half)  # keep labels inside the frame
    d.text((px, py), text, font=f, anchor="mm", fill=rgba(color, alpha), stroke_width=max(2, int(cam.r(5))),
           stroke_fill=rgba((0, 0, 0), alpha))


def belt(d, cam, y, sec, x0=-640, x1=640, speed=140):
    motion._belt(d, cam, y, sec, x0, x1, speed)


# ---------------------------------------------------------------- scenes
def g_hook(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=1.05 + 0.1 * t)
    if t < 0.32:  # a glowing gob falls in
        y = -560 + 640 * ease(t / 0.32)
        glow(img, cam, 0, y, 190, HOT_O, 0.5)
        d.ellipse(cam.box(-55, y - 85, 55, y + 85), fill=HOT_Y, outline=HOT_W)
    else:
        u = ease((t - 0.32) / 0.4)
        heat = lerp(1.0, 0.0, clamp((t - 0.5) / 0.32))
        draw_bottle(img, d, cam, 0, 260, heat, H=lerp(170, 520, u), W=lerp(110, 190, u), inflate=u)
        if t > 0.85:
            for k in range(3):  # sparkle on the finished glass
                a = sec * 3 + k * 2.1
                glow(img, cam, -50 + 30 * math.cos(a), -60 + 140 * k, 26, (255, 255, 255), 0.35)


def g_batch(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=0.92, dy=90)
    mats = [("SAND", (222, 196, 140)), ("SODA ASH", (240, 240, 236)), ("LIMESTONE", (186, 186, 176)),
            ("CULLET", (110, 170, 140))]
    belt_y = 260
    belt(d, cam, belt_y, sec, speed=120)
    for i, (name, col) in enumerate(mats):
        x = -450 + i * 300
        d.polygon(cam.pts([(x - 110, -470), (x + 110, -470), (x + 34, -300), (x - 34, -300)]), fill=STEEL_D,
                  outline=STEEL)
        d.rectangle(cam.box(x - 110, -500, x + 110, -470), fill=STEEL)
        label(d, cam, x, -545 - (55 if i % 2 else 0), name, 27, (255, 210, 150))
        if i == 3:
            label(d, cam, x, -650, "(recycled glass)", 22, (200, 230, 210), clamp(t * 4))
        on = clamp((t - i * 0.08) * 6)
        for k, (dx, ph) in enumerate(R["g_fall"][i]):
            p = (sec * 0.9 + ph) % 1
            y = -300 + p * (belt_y + 260 - 20)
            if y < belt_y - 6 and on > 0:
                if i == 3:
                    d.polygon(cam.pts([(x + dx, y - 9), (x + dx + 9, y + 5), (x + dx - 7, y + 7)]), fill=rgba(col, on))
                else:
                    d.ellipse(cam.box(x + dx - 6, y - 6, x + dx + 6, y + 6), fill=rgba(col, on))
    # mixed batch heaps riding the belt to the right
    for k in range(8):
        x = -640 + ((k * 190 + sec * 120) % 1400)
        if x > 620:
            continue
        for j, col in enumerate([m[1] for m in mats]):
            d.pieslice(cam.box(x - 60 + j * 8, belt_y - 52 + j * 6, x + 60 - j * 8, belt_y + 30), 180, 360,
                       fill=rgba(col, 0.9 * clamp(t * 3)))


def g_furnace(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=0.92 + 0.06 * t)
    flick = 0.8 + 0.2 * math.sin(sec * 13) * math.sin(sec * 5.1)
    d.rounded_rectangle(cam.box(-620, -420, 620, 330), radius=cam.r(60), fill=BRICK_D)
    for row in range(10):  # brickwork
        yy = -400 + row * 72
        for col in range(12):
            xx = -600 + col * 104 + (52 if row % 2 else 0)
            if xx < 600:
                d.rectangle(cam.box(xx, yy, min(xx + 98, 600), yy + 66), outline=rgba(BRICK, 0.8), width=2)
    d.rounded_rectangle(cam.box(-540, -300, 540, 250), radius=cam.r(40), fill=(40, 16, 10))
    glow(img, cam, 0, 60, 520, HOT_O, 0.55 * flick)
    # molten pool with a moving surface
    surf = [(x, 60 + 14 * math.sin(x / 70 + sec * 2.2)) for x in range(-540, 541, 30)]
    d.polygon(cam.pts(surf + [(540, 250), (-540, 250)]), fill=lerp(HOT_O, HOT_Y, 0.3 + 0.2 * flick))
    # burner flames from both walls
    for side in (-1, 1):
        for k in range(3):
            y = -200 + k * 80
            L = 230 + 40 * math.sin(sec * 9 + k + side)
            d.polygon(cam.pts([(side * 540, y - 22), (side * 540, y + 22), (side * (540 - L), y)]),
                      fill=rgba(HOT_Y if k % 2 else HOT_O, 0.85))
    # batch floating in from the left and melting
    for k, (y0, ph) in enumerate(R["g_float"]):
        p = (sec * 0.18 + ph) % 1
        x = -520 + p * 700
        r = 26 * (1 - p)
        if r > 2:
            d.ellipse(cam.box(x - r, 58 + y0 - r * 0.6, x + r, 58 + y0 + r * 0.6), fill=rgba((210, 190, 150), 1 - p))
    label(d, cam, 0, -360, "≈ 1,500 °C", 62, HOT_Y, clamp(t * 4))


def g_gob(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=1.0)
    period = 1.3
    ph = (sec % period) / period
    # feeder channel
    d.rectangle(cam.box(-620, -520, 140, -380), fill=BRICK_D)
    d.rectangle(cam.box(-620, -480, 120, -420), fill=HOT_O)
    glow(img, cam, -200, -450, 300, HOT_O, 0.4)
    d.rectangle(cam.box(-40, -420, 40, -370), fill=STEEL_D)  # orifice ring
    # stream grows, shears close at ph 0.75, gob falls
    L = 60 + 220 * clamp(ph / 0.75)
    if ph < 0.75:
        d.rounded_rectangle(cam.box(-30, -370, 30, -370 + L), radius=cam.r(28), fill=HOT_Y, outline=HOT_W)
    else:
        q = (ph - 0.75) / 0.25
        d.rounded_rectangle(cam.box(-28, -370, 28, -330), radius=cam.r(20), fill=HOT_Y)
        y = -370 + 280 + q * q * 700
        d.ellipse(cam.box(-40, y - 110, 40, y + 110), fill=HOT_Y, outline=HOT_W)
        glow(img, cam, 0, y, 150, HOT_O, 0.5)
    # shears
    close = clamp(1 - abs(ph - 0.75) / 0.06)
    for s in (-1, 1):
        x = s * lerp(220, 8, close)
        d.polygon(cam.pts([(x, -95), (x + s * 230, -125), (x + s * 230, -65)]), fill=STEEL_L, outline=STEEL_D)
    # previous gob sliding down the delivery chute
    q = ph
    d.line(cam.pts([(0, 330), (520, 560)]), fill=STEEL, width=int(cam.r(30)))
    gx, gy = lerp(0, 520, q), lerp(300, 530, q)
    d.ellipse(cam.box(gx - 60, gy - 40, gx + 60, gy + 40), fill=HOT_O)
    label(d, cam, -330, 120, "GOB", 70, HOT_Y, clamp(t * 4))
    label(d, cam, -330, 200, "≈ 1,100 °C", 46, (255, 255, 255), clamp(t * 4 - 0.5))


def _mold(d, cam, cx, cy, Hm, Wm, open_, inner=None):
    gap = 180 * open_
    for s in (-1, 1):
        x0 = cx + s * gap
        d.rounded_rectangle(cam.box(x0 + (0 if s > 0 else -Wm / 2), cy - Hm, x0 + (Wm / 2 if s > 0 else 0), cy),
                            radius=cam.r(16), fill=rgba(STEEL_D, 0.45), outline=STEEL, width=max(2, int(cam.r(5))))
        for k in range(4):
            yy = cy - Hm + 40 + k * (Hm - 80) / 3
            d.line(cam.pts([(x0 + s * 30, yy), (x0 + s * (Wm / 2 - 30), yy)]), fill=rgba(STEEL, 0.6), width=3)


def g_blank(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=1.0)
    open_ = ease(clamp((t - 0.72) / 0.18))
    base = 360
    if t < 0.25:  # gob drops into the funnel
        y = -560 + (base - 420 + 560) * ease(t / 0.25)
        d.ellipse(cam.box(-50, y - 90, 50, y + 90), fill=HOT_Y, outline=HOT_W)
        glow(img, cam, 0, y, 140, HOT_O, 0.5)
    else:
        u = ease(clamp((t - 0.3) / 0.35))
        # parison forms upside down: finish at the bottom
        draw_bottle(img, d, cam, 0, base - 40, lerp(1.0, 0.85, u), H=lerp(250, 420, u), W=210, inflate=0.0, flip=True)
    _mold(d, cam, 0, base, 500, 300, open_)
    if 0.3 < t < 0.65:  # plunger / settle blow
        py = lerp(base + 120, base + 10, ease(clamp((t - 0.3) / 0.3)))
        d.rectangle(cam.box(-26, py, 26, py + 160), fill=STEEL_L)
        label(d, cam, 0, base + 200, "AIR / PLUNGER", 34, (180, 220, 255))
    label(d, cam, -380, -260, "BLANK MOLD", 50, (255, 210, 150), clamp(t * 4))
    label(d, cam, 380, -260, "→ PARISON", 50, HOT_Y, clamp((t - 0.6) * 4))


def g_blow(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=1.0)
    base = 330
    u = ease(clamp((t - 0.2) / 0.4))
    open_ = ease(clamp((t - 0.72) / 0.16))
    heat = lerp(0.85, 0.62, u)
    draw_bottle(img, d, cam, 0, base, heat, H=470, W=lerp(120, 230, u), inflate=u)
    _mold(d, cam, 0, base + 20, 540, 330, open_)
    if t < 0.7:  # blow head and air arrows
        d.rectangle(cam.box(-70, -300, 70, -230), fill=STEEL_L)
        for k in range(3):
            p = (sec * 1.6 + k / 3) % 1
            y = -220 + p * 300
            d.polygon(cam.pts([(0, y + 26), (-16, y), (16, y)]), fill=rgba((180, 220, 255), 1 - p))
    label(d, cam, -400, -300, "BLOW MOLD", 50, (255, 210, 150), clamp(t * 4))
    if open_ > 0.5:
        label(d, cam, 0, 450, "A BOTTLE IN SECONDS", 46, HOT_Y, clamp((open_ - 0.5) * 3))


def g_lehr(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=0.95)
    belt_y = 170
    belt(d, cam, belt_y, sec, speed=90)
    # tunnel with a heat gradient (hot left -> cool right)
    for k in range(32):
        x0 = -620 + k * 40
        c = lerp((120, 50, 30), (50, 60, 72), k / 31)
        d.rectangle(cam.box(x0, -330, x0 + 41, -280), fill=c)
        d.rectangle(cam.box(x0, -280, x0 + 41, belt_y), fill=rgba(lerp(HOT_O, (40, 50, 60), k / 31), 0.16))
    for i in range(9):
        x = -620 + ((i * 160 + sec * 90) % 1300)
        if x > 640:
            continue
        hh = lerp(0.52, 0.0, clamp((x + 620) / 1240))
        draw_bottle(img, d, cam, x, belt_y, hh, H=260, W=110)
    label(d, cam, -420, -420, "≈ 550 °C", 52, HOT_O, clamp(t * 4))
    label(d, cam, 420, -420, "COOLED SLOWLY", 42, (180, 220, 255), clamp(t * 4 - 0.3))
    label(d, cam, 0, 330, "ANNEALING LEHR", 48, (255, 255, 255), clamp(t * 4 - 0.6))


def g_inspect(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=1.0)
    belt_y = 220
    belt(d, cam, belt_y, sec, speed=120)
    # camera head and scan beam
    d.rounded_rectangle(cam.box(-90, -470, 90, -360), radius=cam.r(18), fill=STEEL_D, outline=STEEL)
    d.ellipse(cam.box(-34, -384, 34, -330), fill=(30, 30, 40), outline=(120, 200, 255))
    beam = 0.25 + 0.15 * math.sin(sec * 8)
    d.polygon(cam.pts([(-24, -340), (24, -340), (110, belt_y), (-110, belt_y)]), fill=rgba((120, 200, 255), beam))
    kick_x = 300
    for i in range(8):
        x = -640 + ((i * 175 + sec * 120) % 1400)
        bad = i == 3
        dy = 0
        if bad and x > kick_x:
            dy = -min(400, (x - kick_x) * 3)  # pushed off the line
        if x > 640:
            continue
        draw_bottle(img, d, cam, x, belt_y + (0 if not bad or x <= kick_x else min(160, (x - kick_x))), 0.0, H=240, W=100,
                    crack=bad, alpha=1.0 if dy > -380 else 0.3)
        if bad and -110 < x < 110:
            label(d, cam, x, -230, "CRACK!", 46, (255, 90, 80))
    d.rectangle(cam.box(kick_x - 20, belt_y - 160, kick_x + 20, belt_y - 120), fill=STEEL_L)
    label(d, cam, 0, 400, "EVERY BOTTLE CHECKED", 46, (255, 255, 255), clamp(t * 4))


def g_pack(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=0.9)
    d.rectangle(cam.box(-460, 380, 460, 440), fill=(140, 100, 60))  # pallet
    for k in range(5):
        d.rectangle(cam.box(-460 + k * 220, 440, -420 + k * 220, 480), fill=(110, 76, 44))
    rows, cols = 3, 8
    n = int(clamp(t / 0.8) * rows * cols)
    for i in range(n):
        r, c = divmod(i, cols)
        x = -400 + c * 114
        base = 380 - r * 250
        draw_bottle(img, d, cam, x, base, 0.0, H=230, W=96)
        if c == cols - 1:
            d.rectangle(cam.box(-460, base - 240, 460, base - 230), fill=rgba((230, 220, 200), 0.8))
    if t > 0.85:  # shrink-wrap sheen
        a = (t - 0.85) / 0.15
        d.rectangle(cam.box(-470, -400, 470, 440), fill=rgba((255, 255, 255), 0.10 * a), outline=rgba((255, 255, 255), 0.4 * a),
                    width=4)
    label(d, cam, 0, -480, "READY TO SHIP", 54, (255, 210, 150), clamp((t - 0.6) * 4))


def _extra_resources(R: dict, seed: int) -> dict:
    rnd = random.Random(seed + 11)
    R["g_fall"] = [[(rnd.uniform(-26, 26), rnd.random()) for _ in range(26)] for _ in range(4)]
    R["g_float"] = [(rnd.uniform(-10, 40), rnd.random()) for _ in range(14)]
    return R


_orig_resources = motion._resources


def _resources(name, duration, seed):
    return _extra_resources(_orig_resources(name, duration, seed), seed)


motion._resources = _resources
motion.ANIMATIONS.update({f.__name__: f for f in (g_hook, g_batch, g_furnace, g_gob, g_blank, g_blow, g_lehr, g_inspect,
                                                   g_pack)})
