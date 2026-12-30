"""How Glass Bottles Are Made: animated landscape video + Short, narration-timed."""
import json, subprocess, sys
sys.path.insert(0, ".")
from automation.common import ROOT
from automation.visuals import balloons, motion  # noqa: F401
from automation.voice.tts import _kokoro

V = "am_michael"
SC = [  # (animation, long narration, short narration)
 ("b_hook", "Ever wondered how a party balloon is made? It starts with a tree, and ends with a dip.", "This is how party balloons are made."),
 ("b_sap", "Most party balloons are made from natural latex, a milky sap collected from rubber trees by cutting thin grooves in the bark.", "It starts as milky sap from rubber trees."),
 ("b_mix", "At the factory, the latex is mixed with color, water and curing agents that will make it stretchy and strong.", "The latex is mixed with color,"),
 ("b_dip", "Rows of balloon-shaped forms are dipped first into a coagulant, which helps the latex stick, and then into the colored latex. A thin, even layer clings to every form.", "then balloon-shaped forms are dipped in it."),
 ("b_bead", "Next, spinning brushes roll the edge at the neck into a tight ring called the bead. That's the part you stretch over your lips to blow it up.", "Brushes roll the neck into a rim,"),
 ("b_cure", "The coated forms are washed in hot water, then cured in an oven at around 100 degrees Celsius for about twenty minutes. That turns soft latex into tough, elastic rubber.", "an oven cures the rubber,"),
 ("b_strip", "Finally, puffs of air and spinning brushes strip the finished balloons off the forms, and they drop into bins.", "and air pops them off the forms."),
 ("b_finale", "Samples are blown up to test for holes and strength. Then the balloons are packed, ready for your next party.", "Tested, packed, and ready to party!"),
]
k = _kokoro()
L = lambda txt, sp: len(k.create(txt, voice=V, speed=sp, lang="en-us")[0]) / 24000
fdir = ROOT / "production/footage/balloons"; fdir.mkdir(parents=True, exist_ok=True)

def clip(anim, sec, w, h, out):
    if not out.exists():
        tmp = out.with_suffix(".v.mp4")
        motion.render(anim, sec, w, h, 30, tmp, seed=3)
        # quiet furnace/factory room tone so the scene isn't silent under the voice
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(tmp), "-f", "lavfi", "-t", f"{sec:.3f}", "-i",
                        "anoisesrc=color=brown:amplitude=0.25:r=48000,lowpass=f=420,highpass=f=40,volume=-14dB",
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-shortest", str(out)], check=True)
        tmp.unlink()
    return str(out.relative_to(ROOT))

long_clips, short_clips = [], []
for i, (a, lt, st) in enumerate(SC):
    dl = max(5.0, 0.35 + L(lt, 0.95) + 0.8)
    ds = max(3.6, 0.25 + L(st, 1.0) + 0.5)
    long_clips.append({"file": clip(a, dl, 1920, 1080, fdir / f"L{i:02d}.mp4"), "narration": [[0.35, lt]]})
    short_clips.append({"file": clip(a, ds, 1080, 1920, fdir / f"S{i:02d}.mp4"), "narration": [[0.25, st]]})
    print(i, a, round(dl, 1), round(ds, 1), flush=True)
hl = ["latex", "rubber", "color", "dipped", "coagulant", "bead", "oven", "100", "strip", "party"]
base = {"visual_tag": "Animated illustration", "title": ["HOW PARTY BALLOONS", "ARE MADE"], "highlight": hl,
        "ambience_db": -8, "duck_ratio": 3, "music_offset_db": 1}
json.dump({**base, "format": "long", "crf": 20, "title_accent": "FROM TREE SAP TO PARTY", "title_y": 0.08, "title_until": 6.0,
           "clips": long_clips, "end_hold": {"seconds": 5.5, "narration": [[0.3, "From tree sap to a party balloon. That's how balloons are made."], [4.0, "Follow MadeFrom."]]}},
          open("content/scripts/balloons-video.plan.json", "w"), indent=1)
json.dump({**base, "format": "shorts", "crf": 20, "title_accent": "FROM TREE SAP TO PARTY", "clips": short_clips,
           "end_hold": {"seconds": 3.0, "narration": [[0.2, "Follow MadeFrom for more."]]}},
          open("content/scripts/balloons-short.plan.json", "w"), indent=1)
