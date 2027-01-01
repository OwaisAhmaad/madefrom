"""How Pencils Are Made - long-form: AI factory clips + sourced animated infographics."""
import json, subprocess, sys
sys.path.insert(0, ".")
from automation.common import ROOT
from automation.visuals import calendar_anim, motion, pencil_anim  # noqa: F401
from automation.voice.tts import _kokoro

V, SP = "am_michael", 0.95
F = "production/footage/pencil-flow/"
# (visual, narration). visual = ("ai", [(clip, ss)...]) or ("anim", name)
SC = [
 (("ai", [("05", 0), ("01", 3.6)]), "There is not a single gram of lead in your pencil. There never was. So why do we call it lead? The answer involves a strange black rock, a war, and a famous diamond. Here's how pencils are really made."),
 (("anim", "p_rock"), "In 1564, people in Borrowdale, in the north of England, found a deposit of unusually pure, shiny black rock. It looked like lead, so that's what they called it. It was actually graphite, a form of pure carbon. And the name stuck."),
 (("anim", "p_war"), "Borrowdale graphite was so valuable that it was guarded, and even smuggled. Then, in the 1790s, France was at war with Britain and cut off from English graphite. So engineer Nicolas-Jacques Conté ground up lower quality graphite, mixed it with clay, shaped it into rods, and baked them. He patented the idea in 1795, and factories still use it today."),
 (("ai", [("02", 0), ("02", 4)]), "Here's how it works in a pencil factory now. Graphite powder and clay are mixed with water into a thick, black paste."),
 (("anim", "p_scale"), "The recipe decides the pencil. More clay makes a harder pencil with a lighter line. More graphite makes it softer and darker. That's what the letters on a pencil mean. H for hard, B for black, and HB sits right in the middle."),
 (("ai", [("03", 0), ("03", 4)]), "The paste is pushed through a small die into long, thin rods. The rods are dried, cut to length, and fired in a kiln at around one thousand degrees Celsius, which makes them strong."),
 (("ai", [("04", 0), ("04", 4)]), "Meanwhile, cedar wood is cut into thin slats, and a machine carves grooves into each one. The graphite cores are laid into the grooves, and a second slat is glued on top. It's a pencil sandwich."),
 (("ai", [("05", 0), ("05", 4)]), "Once the glue dries, each sandwich is shaped and sliced into individual pencils. Then they're painted, stamped, and fitted with a metal band and an eraser."),
 (("anim", "p_yellow"), "And why are so many pencils yellow? In the late eighteen hundreds, the company Koh-i-Noor launched a luxury pencil, coated in fourteen layers of yellow lacquer and named after a famous diamond. In China, where the finest graphite was believed to come from, yellow was the color of royalty. Buyers saw yellow as quality, so competitors copied it."),
 (("anim", "p_words"), "So how much can one pencil write? You may have heard forty-five thousand words. In 2007, a group in the United States put it to the test, copying out an entire novel with a single pencil. They wrote more than one hundred thousand words, and still had a stub left."),
 (("anim", "p_stats"), "Today, around fourteen billion pencils are made every year. Not bad for a tool named after a metal it never contained."),
 (("anim", "subscribe_end"), "If you enjoyed this, please subscribe to MadeFrom and hit the bell icon, so you never miss how things are made."),
]
k = _kokoro()
L = lambda txt: len(k.create(txt, voice=V, speed=SP, lang="en-us")[0]) / 24000
fdir = ROOT / "production/footage/pencil-long"; fdir.mkdir(parents=True, exist_ok=True)

def anim_clip(name, sec, out):
    if not out.exists():
        tmp = out.with_suffix(".v.mp4")
        motion.render(name, sec, 1920, 1080, 30, tmp, seed=5)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(tmp), "-f", "lavfi", "-t", f"{sec:.3f}", "-i",
                        "anoisesrc=color=brown:amplitude=0.25:r=48000,lowpass=f=420,highpass=f=40,volume=-16dB",
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-shortest", str(out)], check=True)
        tmp.unlink()
    return str(out.relative_to(ROOT))

zooms = [[1.0, 1.1], [1.35, 1.22], [1.0, 1.08], [1.3, 1.18]]
clips, t, chapters, scene_t = [], 0.0, [], []
for i, ((kind, what), text) in enumerate(SC):
    dur = max(4.0, 0.4 + L(text) + 0.7)
    scene_t.append(round(t, 2))
    if kind == "anim":
        fa = anim_clip(what, dur, fdir / f"A{i:02d}_{what}.mp4")
        if dur > 12 and what != "subscribe_end":  # split long infographic scenes: slow push, then a punch-in
            h1 = round(dur * 0.5, 3)
            clips.append({"file": fa, "seconds": h1, "zoom": [1.0, 1.06], "narration": [[0.4, text]]})
            clips.append({"file": fa, "ss": h1, "zoom": [1.14, 1.06], "narration": []})
        else:
            clips.append({"file": fa, "narration": [[0.4, text]], "no_grade": what == "subscribe_end"})
    else:
        import math
        n = max(len(what), math.ceil(dur / 4.5)); part = dur / n
        per = [n // len(what) + (1 if q < n % len(what) else 0) for q in range(len(what))]
        j = 0
        for q, (c, ss0) in enumerate(what):
            end = 8.0 if (q == len(what) - 1 or what[q + 1][0] != c) else what[q + 1][1]
            win = (end - ss0) / per[q]
            for m in range(per[q]):
                sp = min(1.0, round(win / part, 3))
                clips.append({"file": F + f"pencil-flow-{c}.mp4", "ss": round(ss0 + m * win, 3), "seconds": round(part * sp, 3),
                              "speed": sp, "zoom": zooms[(i + j) % 4], "narration": [[0.4, text]] if j == 0 else []})
                j += 1
    t += dur
plan = {"format": "long", "frame": "cover", "pro": True, "grade": "warm", "grade_strength": 0.6, "sfx_cuts": True, "sfx_db": -21,
        "visual_tag": "AI-generated visuals + animation", "title": ["THERE'S NO LEAD", "IN YOUR PENCIL"], "title_accent": "SO WHAT IS IT?",
        "title_y": 0.12, "title_until": 5.0,
        "highlight": ["lead", "graphite", "1564", "1795", "clay", "harder", "darker", "hard", "black", "kiln", "cedar", "sandwich",
                      "yellow", "royalty", "diamond", "hundred", "billion", "subscribe", "bell"],
        "ambience_db": -6, "duck_ratio": 5, "music_offset_db": -3, "crf": 20, "end_hold": {"seconds": 0.5, "narration": []},
        "cards": [{"t": scene_t[3] + 1.0, "d": 4.5, "text": "GRAPHITE + CLAY + WATER", "sub": "THE CORE RECIPE", "y": 0.08},
                  {"t": scene_t[5] + 4.0, "d": 4.5, "text": "~1,000°C", "sub": "CORES FIRED IN A KILN", "y": 0.08},
                  {"t": scene_t[6] + 5.0, "d": 4.5, "text": "CEDAR SANDWICH", "sub": "2 SLATS + GRAPHITE CORES", "y": 0.08}],
        "clips": clips}
json.dump(plan, open(ROOT / "content/scripts/pencil-video.plan.json", "w"), indent=1)
names = ["Intro: there's no lead in your pencil", "1564: the black rock called lead", "1795: a war and a new recipe",
         "Mixing graphite and clay", "What H and B mean", "Extruding and firing the cores", "The cedar pencil sandwich",
         "Cutting, painting and erasers", "Why pencils are yellow", "How much can one pencil write?", "14 billion a year", "Subscribe"]
json.dump([[round(x, 1), n] for x, n in zip(scene_t, names)], open(ROOT / "content/scripts/pencil-video.chapters.json", "w"), indent=1)
print("total", round(t, 1), [round(x, 1) for x in scene_t])
