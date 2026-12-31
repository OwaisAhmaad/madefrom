"""Procedural animations for "How Calendars Are Printed" + a reusable Subscribe/bell end card."""
from __future__ import annotations

import math

from automation.common import brand_font
from automation.visuals import motion
from automation.visuals.glass import C, label
from automation.visuals.motion import STEEL, STEEL_D, STEEL_L, clamp, ease, glow, lerp, rgba

CMYK = [(0, 174, 239), (236, 0, 140), (255, 230, 0), (35, 31, 32)]
PAPER = (246, 244, 238)
MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
PHOTO = [(70, 150, 220), (240, 150, 60), (90, 180, 110), (200, 80, 120), (120, 90, 200), (60, 170, 170)]


def cal_page(d, cam, x, y, w, h, month="JAN", year="2027", ink=1.0, rings=True, photo_col=None, alpha=1.0):
    """A wall-calendar page centred at (x, y). ink 0..1 reveals the printed content."""
    d.rectangle(cam.box(x - w / 2, y - h / 2, x + w / 2, y + h / 2), fill=rgba(PAPER, alpha), outline=rgba((180, 175, 165), alpha))
    if ink > 0:
        a = alpha * clamp(ink)
        pc = photo_col or PHOTO[MONTHS.index(month) % len(PHOTO)] if month in MONTHS else PHOTO[0]
        d.rectangle(cam.box(x - w * 0.44, y - h * 0.40, x + w * 0.44, y - h * 0.02), fill=rgba(pc, a))
        d.polygon(cam.pts([(x - w * 0.44, y - h * 0.02), (x - w * 0.1, y - h * 0.25), (x + w * 0.1, y - h * 0.1), (x + w * 0.3, y - h * 0.3),
                           (x + w * 0.44, y - h * 0.15), (x + w * 0.44, y - h * 0.02)]), fill=rgba(tuple(int(c * 0.7) for c in pc), a))
        f = brand_font(max(8, int(cam.r(h * 0.075))), 800)
        d.text(cam.p(x, y + h * 0.06), f"{month} {year}", font=f, anchor="mm", fill=rgba((40, 40, 40), a))
        for r in range(5):
            for c in range(7):
                cx, cy = x - w * 0.39 + c * w * 0.13, y + h * 0.17 + r * h * 0.065
                d.rectangle(cam.box(cx - w * 0.05, cy - h * 0.022, cx + w * 0.05, cy + h * 0.022),
                            fill=rgba((220, 60, 60) if c == 6 else (205, 200, 192), a))
    if rings:
        for k in range(12):
            rx = x - w * 0.42 + k * w * 0.077
            d.ellipse(cam.box(rx - 7, y - h / 2 - 14, rx + 7, y - h / 2 + 6), outline=rgba((90, 90, 95), alpha), width=max(1, int(cam.r(4))))
        d.arc(cam.box(x - 30, y - h / 2 - 60, x + 30, y - h / 2), 200, 340, fill=rgba((90, 90, 95), alpha), width=max(2, int(cam.r(5))))


# ---------------------------------------------------------------- scenes
def c_hook(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=1.1)
    glow(img, cam, 0, 0, 520, (255, 200, 120), 0.18)
    cal_page(d, cam, 0, 20, 560, 760, "JAN", "2027")
    if t < 0.55:  # the old December page flips up and away
        u = ease(clamp(t / 0.55))
        hh = 760 * (1 - u)
        if hh > 4:
            cal_page(d, cam, 0, 20 - 380 + hh / 2, 560, hh, "DEC", "2026", ink=1.0, rings=False, photo_col=(110, 120, 140))
    label(d, cam, 0, -465, "HAPPY NEW YEAR", 56, (255, 210, 120), clamp((t - 0.55) * 4))


def c_design(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=1.05)
    d.rounded_rectangle(cam.box(-520, -380, 520, 260), radius=cam.r(24), fill=(30, 32, 40), outline=STEEL)
    d.rectangle(cam.box(-480, -340, 480, 220), fill=(240, 242, 246))
    d.rectangle(cam.box(-60, 260, 60, 360), fill=STEEL_D)
    d.rounded_rectangle(cam.box(-220, 350, 220, 390), radius=cam.r(10), fill=STEEL_D)
    for k in range(3):  # month pages appearing in the layout
        a = clamp(t * 4 - k * 0.6)
        cal_page(d, cam, -300 + k * 300, -60, 230, 320, MONTHS[k], "2027", ink=a, rings=False)
    for k, col in enumerate(CMYK):  # CMYK swatches
        d.rectangle(cam.box(-460 + k * 60, 170, -420 + k * 60, 205), fill=col)
    label(d, cam, 0, -470, "DESIGNED ON A COMPUTER", 36, (255, 230, 180), clamp(t * 4))


def c_plates(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=1.0)
    names = ["C", "M", "Y", "K"]
    for k in range(4):
        x = -450 + k * 300
        d.rectangle(cam.box(x - 120, -240, x + 120, 200), fill=(196, 200, 208), outline=STEEL)
        prog = clamp(t * 1.4 - k * 0.15)
        y = -240 + 440 * prog
        if prog > 0:  # exposed image area
            d.rectangle(cam.box(x - 100, -220, x + 100, min(y, 180)), fill=rgba(CMYK[k], 0.55))
        if 0 < prog < 1:  # laser head
            d.rectangle(cam.box(x - 130, y - 12, x + 130, y + 12), fill=STEEL_D)
            glow(img, cam, x, y + 14, 60, (120, 255, 160), 0.6)
        label(d, cam, x, 260, names[k], 60, CMYK[k] if k < 3 else (230, 230, 230))
    label(d, cam, 0, -360, "ONE PLATE PER INK", 44, (255, 230, 180), clamp(t * 4))
    label(d, cam, 0, 380, "CYAN · MAGENTA · YELLOW · BLACK", 26, (255, 255, 255), clamp(t * 4 - 0.5))


def c_press(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=0.95)
    belt_y = 220
    motion._belt(d, cam, belt_y + 20, sec, -640, 640, 160)
    for k in range(4):  # four printing units
        x = -450 + k * 300
        d.rounded_rectangle(cam.box(x - 130, -360, x + 130, belt_y - 10), radius=cam.r(20), fill=STEEL_D, outline=STEEL)
        for j, (r, yy) in enumerate([(60, -230), (70, -80), (70, 80)]):
            a = sec * 4 * (1 if j % 2 else -1)
            col = CMYK[k] if j == 0 else (STEEL_L if j == 1 else (120, 120, 130))
            d.ellipse(cam.box(x - r, yy - r, x + r, yy + r), fill=col, outline=STEEL)
            d.line(cam.pts([(x, yy), (x + r * math.cos(a), yy + r * math.sin(a))]), fill=(255, 255, 255), width=max(1, int(cam.r(3))))
        d.text(cam.p(x, -320), "CMYK"[k], font=brand_font(int(cam.r(40)), 800), anchor="mm", fill=CMYK[k] if k < 3 else (230, 230, 230))
    for s in range(6):  # sheets gain each colour as they pass a unit
        x = -640 + ((s * 260 + sec * 160) % 1560)
        if x > 660:
            continue
        sw = 200
        d.rectangle(cam.box(x - sw / 2, belt_y - 6, x + sw / 2, belt_y + 14), fill=PAPER)
        for k in range(4):
            if x > -450 + k * 300:
                d.rectangle(cam.box(x - sw / 2 + 10 + k * 46, belt_y - 4, x - sw / 2 + 50 + k * 46, belt_y + 12), fill=CMYK[k])
    label(d, cam, 0, 400, "OFFSET PRESS", 50, (255, 230, 180), clamp(t * 4))


def c_cut(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=1.05)
    d.rectangle(cam.box(-500, 200, 500, 300), fill=STEEL_D)
    for k in range(14):  # stack of printed sheets
        y = 190 - k * 14
        d.rectangle(cam.box(-380, y - 12, 380, y), fill=PAPER, outline=(190, 185, 175))
        d.rectangle(cam.box(-360, y - 10, -80, y - 2), fill=CMYK[k % 3])
    period = 2.2
    ph = (sec % period) / period
    drop = ease(clamp(1 - abs(ph - 0.5) / 0.25))
    by = lerp(-420, -10, drop)
    d.rectangle(cam.box(-520, -560, -460, 220), fill=STEEL)
    d.rectangle(cam.box(460, -560, 520, 220), fill=STEEL)
    d.polygon(cam.pts([(-460, by - 80), (460, by - 80), (460, by), (-460, by + 30)]), fill=STEEL_L, outline=STEEL_D)
    if drop > 0.9:
        glow(img, cam, 0, -10, 300, (255, 255, 255), 0.15)
    label(d, cam, 0, 400, "CUT TO SIZE", 50, (255, 230, 180), clamp(t * 4))


def c_collate(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=1.0)
    n = int(clamp(t / 0.85) * 13)
    for i in range(n):  # cover + 12 months drop onto the pile in order
        m = "2027" if i == 0 else MONTHS[i - 1]
        off = i * 5
        cal_page(d, cam, off * 0.5, 40 - off, 420, 560, m if i else "JAN", "2027", ink=1.0, rings=False,
                 photo_col=(30, 60, 110) if i == 0 else None)
    if n < 13:
        q = (t / 0.85 * 13) % 1
        m = MONTHS[n - 1] if n > 0 else "JAN"
        cal_page(d, cam, 0, lerp(-700, 40 - n * 5, ease(q)), 420, 560, m, "2027", ink=1.0, rings=False)
    label(d, cam, 0, -470, f"{min(n, 13)} / 13 PAGES", 48, (255, 230, 180), clamp(t * 4))


def c_bind(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=1.15)
    cal_page(d, cam, 0, 60, 640, 820, "JAN", "2027", ink=1.0, rings=False)
    holes = clamp(t / 0.35)
    for k in range(int(holes * 12)):  # punched holes
        rx = -270 + k * 49
        d.ellipse(cam.box(rx - 8, -332, rx + 8, -316), fill=(40, 40, 45))
    wire = clamp((t - 0.4) / 0.35)
    for k in range(int(wire * 12)):  # double-loop wire
        rx = -270 + k * 49
        d.ellipse(cam.box(rx - 12, -350, rx + 12, -300), outline=(70, 70, 76), width=max(2, int(cam.r(6))))
    if t > 0.8:
        d.arc(cam.box(-40, -420, 40, -330), 200, 340, fill=(70, 70, 76), width=max(3, int(cam.r(7))))
    label(d, cam, 0, -470, "PUNCHED · WIRE-O BOUND", 40, (255, 230, 180), clamp(t * 4))


def c_pack(img, d, t, sec, w, h, R):
    cam = C(w, h, zoom=1.0)
    for k in range(5):
        x = -400 + k * 200
        y = lerp(-700, 0, ease(clamp(t * 2 - k * 0.15)))
        cal_page(d, cam, x, y, 170, 240, MONTHS[k * 2], "2027", ink=1.0)
        if t > 0.6:
            d.rectangle(cam.box(x - 90, y - 130, x + 90, y + 125), fill=rgba((255, 255, 255), 0.12), outline=rgba((255, 255, 255), 0.4))
    d.rounded_rectangle(cam.box(-520, 180, 520, 420), radius=cam.r(16), fill=(170, 130, 80), outline=(120, 90, 50))
    label(d, cam, 0, -420, "READY FOR 2027", 60, (255, 210, 120), clamp((t - 0.45) * 4))


def subscribe_end(img, d, t, sec, w, h, R):
    """Reusable end card: subscribe button gets clicked, bell rings."""
    cam = C(w, h, zoom=1.3 if w > h else 1.45)
    pop = ease(clamp(t / 0.2))
    bw, bh = 520 * pop, 150 * pop
    clicked = t > 0.45
    col = (120, 120, 125) if clicked else (230, 33, 23)
    d.rounded_rectangle(cam.box(-bw / 2 - 90, -bh / 2, bw / 2 - 90, bh / 2), radius=cam.r(30), fill=col)
    if pop > 0.9:
        f = brand_font(int(cam.r(64)), 800)
        d.text(cam.p(-90, 0), "SUBSCRIBED" if clicked else "SUBSCRIBE", font=f, anchor="mm", fill=(255, 255, 255))
    # bell
    bx, by = 290, 0
    ring = math.sin(sec * 22) * 0.35 * clamp((t - 0.6) * 5) * (1 - clamp((t - 0.9) * 10))
    pts = []
    for k in range(13):
        a = math.pi + k * math.pi / 12
        pts.append((bx + 60 * math.cos(a), by - 30 + 60 * math.sin(a)))
    pts += [(bx + 70, by + 40), (bx - 70, by + 40)]
    rot = [(bx + (px - bx) * math.cos(ring) - (py - by) * math.sin(ring), by + (px - bx) * math.sin(ring) + (py - by) * math.cos(ring))
           for px, py in pts]
    if pop > 0.9:
        bell_col = (255, 205, 60) if t > 0.6 else (220, 220, 225)
        if t > 0.6:
            glow(img, cam, bx, by, 140, (255, 205, 60), 0.35)
        d.polygon(cam.pts(rot), fill=bell_col)
        d.ellipse(cam.box(bx - 16 + 40 * math.sin(ring), by + 40, bx + 16 + 40 * math.sin(ring), by + 70), fill=bell_col)
    # cursor click on the button
    if 0.25 < t < 0.75 and pop > 0.9:
        tx = 290 if t > 0.55 else -90
        cx = lerp(420, tx, ease(clamp((t - 0.25) / 0.2))) if t < 0.55 else lerp(-90, 290, ease(clamp((t - 0.55) / 0.08)))
        cy = 40
        d.polygon(cam.pts([(cx, cy), (cx, cy + 70), (cx + 18, cy + 52), (cx + 34, cy + 82), (cx + 44, cy + 76), (cx + 28, cy + 46), (cx + 52, cy + 46)]),
                  fill=(255, 255, 255), outline=(0, 0, 0))
    if w > h:  # in Shorts the title overlay already sits up there
        label(d, cam, 0, -230, "MadeFrom", 70, (255, 255, 255), pop)
    label(d, cam, 0, 230, "Everything has a beginning.", 32, (255, 200, 120), clamp((t - 0.3) * 4))


motion.ANIMATIONS.update({f.__name__: f for f in (c_hook, c_design, c_plates, c_press, c_cut, c_collate, c_bind, c_pack, subscribe_end)})
