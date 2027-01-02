"""How Money Is Made - Short + long-form plans (AI clips + sourced infographics)."""
import json, math, subprocess, sys
sys.path.insert(0, ".")
from automation.common import ROOT
from automation.visuals import calendar_anim, money_anim, motion  # noqa: F401
from automation.voice.tts import _kokoro

F = "production/footage/money-flow/"
k = _kokoro()
def L(t, sp):
    return len(k.create(t, voice="am_michael", speed=sp, lang="en-us")[0]) / 24000

zooms = [[1.0, 1.1], [1.4, 1.28], [1.0, 1.08], [1.35, 1.22]]

def ai_shots(srcs, dur, first_narr, i0, maxshot):
    """Split a scene over its source clips into shots no longer than maxshot seconds."""
    n = max(len(srcs), math.ceil(dur / maxshot)); part = dur / n
    per = [n // len(srcs) + (1 if q < n % len(srcs) else 0) for q in range(len(srcs))]
    out, j = [], 0
    for q, (c, ss0) in enumerate(srcs):
        end = 8.0 if (q == len(srcs) - 1 or srcs[q + 1][0] != c) else srcs[q + 1][1]
        win = (end - ss0) / per[q]
        for m in range(per[q]):
            sp = min(1.0, round(win / part, 3))
            out.append({"file": F + f"money-flow-{c}.mp4", "ss": round(ss0 + m * win, 3), "seconds": round(part * sp, 3),
                        "speed": sp, "zoom": zooms[(i0 + j) % 4], "narration": first_narr if j == 0 else []})
            j += 1
    return out

# ------------------------------------------------------------------ SHORT
SP_S = 1.05
short_segs = [
    ([("01", 0)], ["Your money isn't made of paper."]),
    ([("01", 3), ("02", 0)], ["It's seventy-five percent cotton and twenty-five percent linen. No trees at all."]),
    ([("03", 0), ("03", 4)], ["The fibers become sheets, and giant presses print thirty-two notes at a time.",
                              "Special ink is pressed on so hard, you can feel it."]),
    ([("04", 0), ("04", 4)], ["Cameras check every sheet for flaws."]),
    ([("05", 0), ("05", 4)], ["Then guillotines slice them into single notes.", "And printing a one-dollar bill costs about four cents."]),
]
clips, t, seg_t = [], 0.0, []
for i, (srcs, lines) in enumerate(short_segs):
    ds = [L(x, SP_S) for x in lines]
    seglen = 0.25 + sum(ds) + 0.25 * (len(ds) - 1) + 0.2
    seg_t.append((round(t, 2), round(t + seglen, 2)))
    shots = ai_shots(srcs, seglen, [], i, 3.6)
    part = seglen / len(shots); rel = 0.25
    for x, d in zip(lines, ds):
        shots[min(len(shots) - 1, int(rel / part))]["narration"].append([round(rel - int(rel / part) * part, 2), x]); rel += d + 0.25
    if i == 0:
        shots[0]["zoom"] = [1.0, 1.15]
    clips += shots; t += seglen
clips.append({"file": "production/footage/pencil-flow/endS.mp4", "frame": "cover", "no_grade": True, "seconds": 3.0,
              "narration": [[0.2, "Subscribe and hit the bell!"]]})
S = seg_t
short = {"format": "shorts", "frame": "fit_blur", "fit_scale": 1.32, "fit_y": 0.30, "pro": True, "grade": "punchy", "grade_strength": 0.55,
         "sfx_cuts": True, "sfx_db": -19, "title": ["YOUR MONEY", "ISN'T PAPER"], "title_accent": "SO WHAT IS IT?", "title_y": 0.09,
         "title_until": S[0][1], "ambience_db": -8, "duck_ratio": 6, "music_offset_db": -2, "crf": 19,
         "highlight": ["paper", "cotton", "linen", "trees", "thirty-two", "feel", "cameras", "guillotines", "four", "subscribe", "bell"],
         "cards": [{"t": S[1][0] + 0.3, "d": round(S[1][1] - S[1][0] - 0.4, 2), "text": "75% COTTON", "sub": "+ 25% LINEN · NO WOOD PULP"},
                   {"t": S[2][0] + 0.4, "d": 3.6, "text": "32 NOTES", "sub": "PER PRINTED SHEET"},
                   {"t": round(S[2][1] - 3.3, 2), "d": 3.1, "text": "RAISED INK", "sub": "YOU CAN FEEL IT"},
                   {"t": round(S[4][1] - 3.4, 2), "d": 3.2, "text": "4.1¢", "sub": "TO PRINT ONE $1 NOTE (2025)"}],
         "clips": clips}
json.dump(short, open(ROOT / "content/scripts/money-short.plan.json", "w"), indent=1)
print("short", round(t + 3.0, 1), S)

# ------------------------------------------------------------------ LONG
SP = 0.95
fdir = ROOT / "production/footage/money-long"; fdir.mkdir(parents=True, exist_ok=True)
def anim_clip(name, sec, out):
    if not out.exists():
        tmp = out.with_suffix(".v.mp4")
        motion.render(name, sec, 1920, 1080, 30, tmp, seed=7)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(tmp), "-f", "lavfi", "-t", f"{sec:.3f}", "-i",
                        "anoisesrc=color=brown:amplitude=0.25:r=48000,lowpass=f=420,highpass=f=40,volume=-16dB",
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-shortest", str(out)], check=True)
        tmp.unlink()
    return str(out.relative_to(ROOT))

SC = [
 (("ai", [("01", 0), ("03", 0), ("05", 4)]), "Your money isn't made of paper. At least, not the kind you think. No trees are cut down to make it. So what is it made of, how is it printed, and how much does one note really cost? Let's find out."),
 (("anim", "m_recipe"), "Take a US dollar. According to the Bureau of Engraving and Printing, currency paper is seventy-five percent cotton and twenty-five percent linen, with tiny red and blue fibers scattered through it. That's closer to a T-shirt than a notebook, which is why bills often survive a trip through the washing machine."),
 (("anim", "m_fold"), "That blend is tough. According to the Bureau, it takes about four thousand double folds, forward and then backward, before a note will tear. And each note weighs about one gram."),
 (("ai", [("02", 0), ("02", 4)]), "It starts in a special paper mill. Cotton and linen fibers are turned into pulp, spread across a moving wire mesh, then pressed and dried into strong sheets."),
 (("ai", [("03", 0), ("03", 4)]), "The blank sheets go to huge printing presses. On many notes, the colorful background is printed first, on both sides at once."),
 (("anim", "m_sheet"), "And money isn't printed one note at a time. Each big sheet holds thirty-two or fifty notes, and the presses can print up to ten thousand sheets an hour."),
 (("anim", "m_intaglio"), "The most important step is called intaglio. Ink fills the grooves of an engraved steel plate. Under huge pressure, the paper is pushed into those grooves and pulls the ink out. The result is raised ink you can actually feel. When it dries, it feels like fine sandpaper."),
 (("ai", [("04", 0), ("04", 4)]), "The backs are printed first and left to dry for three days. Then camera systems inspect every sheet, checking each note for the tiniest flaw."),
 (("ai", [("05", 0), ("05", 4)]), "Good sheets get their serial numbers and seals. Then stacks of one hundred sheets go through guillotine cutters, first into pairs, then into single notes, which are banded into bundles and bricks."),
 (("anim", "m_cost"), "So what does all this cost? According to the Federal Reserve, printing a one-dollar note costs about four point one cents. A one-hundred-dollar note costs about eleven point three cents."),
 (("anim", "m_life"), "And notes don't last forever. A one-dollar bill lasts about seven years on average. A hundred-dollar bill, which changes hands far less often, lasts about twenty-four years."),
 (("anim", "m_green"), "Why green? No one knows exactly why the first greenbacks were green. But when today's smaller notes arrived in 1929, the Bureau kept green for three reasons. The pigment was easy to get in large amounts, it resisted chemical and physical changes, and people linked the color with the strong, stable credit of the government."),
 (("anim", "m_polymer"), "Some countries have left cotton behind completely. In 1988, Australia issued the world's first polymer banknote, made of plastic. By 1996, all of its notes were polymer."),
 (("anim", "subscribe_end"), "If you enjoyed this, please subscribe to MadeFrom and hit the bell icon, so you never miss how things are made."),
]
clips, t, scene_t = [], 0.0, []
for i, ((kind, what), text) in enumerate(SC):
    dur = max(4.0, 0.4 + L(text, SP) + 0.7)
    scene_t.append(round(t, 2))
    if kind == "anim":
        fa = anim_clip(what, dur, fdir / f"A{i:02d}_{what}.mp4")
        if dur > 12 and what != "subscribe_end":
            h1 = round(dur * 0.5, 3)
            clips.append({"file": fa, "seconds": h1, "zoom": [1.0, 1.06], "narration": [[0.4, text]]})
            clips.append({"file": fa, "ss": h1, "zoom": [1.14, 1.06], "narration": []})
        else:
            clips.append({"file": fa, "narration": [[0.4, text]], "no_grade": what == "subscribe_end"})
    else:
        clips += ai_shots(what, dur, [[0.4, text]], i, 4.5)
    t += dur
long = {"format": "long", "frame": "cover", "pro": True, "grade": "punchy", "grade_strength": 0.5, "sfx_cuts": True, "sfx_db": -21,
        "title": ["YOUR MONEY", "ISN'T PAPER"], "title_accent": "SO WHAT IS IT?", "title_y": 0.12, "title_until": 5.0,
        "highlight": ["paper", "trees", "cotton", "linen", "fibers", "thirty-two", "fifty", "intaglio", "feel", "sandpaper",
                      "cameras", "guillotine", "cents", "years", "polymer", "plastic", "subscribe", "bell"],
        "ambience_db": -6, "duck_ratio": 5, "music_offset_db": -3, "crf": 20, "end_hold": {"seconds": 0.5, "narration": []},
        "cards": [{"t": scene_t[3] + 1.0, "d": 4.5, "text": "COTTON + LINEN PULP", "sub": "NO WOOD FIBRE", "y": 0.08},
                  {"t": scene_t[7] + 1.0, "d": 4.5, "text": "3 DAYS", "sub": "DRYING TIME AFTER THE BACKS ARE PRINTED", "y": 0.08},
                  {"t": scene_t[8] + 4.0, "d": 4.5, "text": "100 SHEETS", "sub": "CUT AT ONCE BY GUILLOTINE", "y": 0.08}],
        "clips": clips}
json.dump(long, open(ROOT / "content/scripts/money-video.plan.json", "w"), indent=1)
names = ["Intro: your money isn't paper", "Cotton and linen, not wood", "4,000 folds before it tears", "The paper mill", "The printing presses",
         "32 or 50 notes per sheet", "Intaglio: ink you can feel", "Drying and camera inspection", "Numbering and cutting",
         "What one note costs to print", "How long notes last", "Why the dollar is green", "The first plastic money", "Subscribe"]
json.dump([[round(x, 1), n] for x, n in zip(scene_t, names)], open(ROOT / "content/scripts/money-video.chapters.json", "w"), indent=1)
print("long", round(t, 1), scene_t)
