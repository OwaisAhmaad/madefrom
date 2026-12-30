"""How Glass Bottles Are Made: animated landscape video + Short, narration-timed."""
import json, subprocess, sys
sys.path.insert(0, ".")
from automation.common import ROOT
from automation.visuals import glass, motion  # noqa: F401  (registers g_* animations)
from automation.voice.tts import _kokoro

V = "am_michael"
SC = [  # (animation, long narration, short narration)
 ("g_hook", "This glowing drop of molten glass will become a bottle in just a few seconds. Here's how glass bottles are made.", "This glowing drop will become a glass bottle."),
 ("g_batch", "It starts with simple raw materials: sand, soda ash and limestone. Factories also add crushed recycled glass, called cullet, because it melts more easily and saves energy.", "Sand, soda ash, limestone and recycled glass"),
 ("g_furnace", "The mix is fed into a huge gas-fired furnace that runs at around 1,500 degrees Celsius. Slowly, the grains melt into one glowing liquid.", "melt in a furnace at about 1,500 degrees."),
 ("g_gob", "The molten glass flows out through a channel called a feeder. At the end, a blade shears the stream into equal drops called gobs, each one exactly the weight of one bottle.", "A blade cuts the molten glass into gobs."),
 ("g_blank", "Each gob drops into the first mold of an individual section machine, the blank mold. Air or a metal plunger shapes it into a thick, upside-down preform called a parison.", "The first mold shapes each gob into a parison,"),
 ("g_blow", "The parison moves into a second mold, the blow mold. Compressed air inflates it against the mold walls, and in seconds it takes its final bottle shape.", "then air blows it into a bottle."),
 ("g_lehr", "The new bottles are still very hot, and cooling them too fast would leave hidden stress in the glass. So they pass through a long oven called an annealing lehr, reheated to around 550 degrees, then cooled slowly.", "An oven cools it slowly so it won't crack,"),
 ("g_inspect", "At the cold end, the bottles get a thin protective coating, and cameras check them for cracks, bubbles and wrong shapes. Faulty bottles are pushed off the line, and their glass can be melted again.", "cameras check for cracks,"),
 ("g_pack", "Finally, the good bottles are stacked on pallets, wrapped and shipped to drink makers, ready to be filled.", "and they're packed for shipping."),
]
k = _kokoro()
L = lambda txt, sp: len(k.create(txt, voice=V, speed=sp, lang="en-us")[0]) / 24000
fdir = ROOT / "production/footage/glass"; fdir.mkdir(parents=True, exist_ok=True)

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
hl = ["sand", "cullet", "furnace", "gobs", "parison", "blow", "annealing", "cameras", "pallets", "1,500", "550"]
base = {"visual_tag": "Animated illustration", "title": ["HOW GLASS BOTTLES", "ARE MADE"], "highlight": hl,
        "ambience_db": -4, "duck_ratio": 3, "music_offset_db": -2}
json.dump({**base, "format": "long", "crf": 20, "title_accent": "FROM SAND TO BOTTLE", "title_y": 0.08, "title_until": 6.0,
           "clips": long_clips, "end_hold": {"seconds": 5.5, "narration": [[0.3, "From sand to a bottle. That's how glass bottles are made."], [4.0, "Follow MadeFrom."]]}},
          open("content/scripts/glass-video.plan.json", "w"), indent=1)
json.dump({**base, "format": "shorts", "crf": 20, "title_accent": "FROM SAND TO BOTTLE", "clips": short_clips,
           "end_hold": {"seconds": 3.0, "narration": [[0.2, "Follow MadeFrom for more."]]}},
          open("content/scripts/glass-short.plan.json", "w"), indent=1)
