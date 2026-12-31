"""How Glass Bottles Are Made: animated landscape video + Short, narration-timed."""
import json, subprocess, sys
sys.path.insert(0, ".")
from automation.common import ROOT
from automation.visuals import calendar_anim, motion  # noqa: F401
from automation.voice.tts import _kokoro

V = "am_michael"
SC = [  # (animation, long narration, short narration)
 ("c_hook", "Out with the old, in with the new. Here's how the calendar on your wall gets printed.", "This is how calendars are printed."),
 ("c_design", "It starts on a computer. Designers lay out a cover and twelve months, with photos, dates and holidays, all in four ink colors called CMYK.", "Designed on a computer in four inks,"),
 ("c_plates", "For offset printing, a laser creates one printing plate for each ink: cyan, magenta, yellow and black.", "a laser makes one plate per color,"),
 ("c_press", "On the press, each plate prints its color onto big sheets of paper, one after another. Together, those four inks make every color in the photos.", "and the press prints them on paper."),
 ("c_cut", "The printed sheets are stacked and cut to the exact calendar size with a powerful guillotine cutter.", "The sheets are cut to size,"),
 ("c_collate", "Then the pages are gathered in order: the cover, then January through December. Thirteen pages in all.", "gathered into thirteen pages,"),
 ("c_bind", "A machine punches a row of holes along the top, and a double-loop wire called Wire-O binds the pages, so every month can flip all the way over.", "and bound with wire."),
 ("c_pack", "Finally, the calendars are wrapped and boxed, ready for the new year.", "Ready for 2027!"),
 ("subscribe_end", "If you enjoyed this, please subscribe to MadeFrom and hit the bell icon, so you never miss how things are made. Happy New Year!", "Subscribe and hit the bell for more!"),
]
k = _kokoro()
L = lambda txt, sp: len(k.create(txt, voice=V, speed=sp, lang="en-us")[0]) / 24000
fdir = ROOT / "production/footage/calendar"; fdir.mkdir(parents=True, exist_ok=True)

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
hl = ["computer", "CMYK", "plate", "press", "cut", "Thirteen", "Wire-O", "subscribe", "bell", "2027"]
base = {"visual_tag": "Animated illustration", "title": ["HOW CALENDARS", "ARE PRINTED"], "highlight": hl,
        "ambience_db": -8, "duck_ratio": 3, "music_offset_db": 1}
json.dump({**base, "format": "long", "crf": 20, "title_accent": "HAPPY NEW YEAR 2027", "title_y": 0.06, "title_until": 0.0,
           "clips": long_clips, "end_hold": {"seconds": 0.8, "narration": []}},
          open("content/scripts/calendar-video.plan.json", "w"), indent=1)
json.dump({**base, "format": "shorts", "crf": 20, "title_accent": "HAPPY NEW YEAR 2027", "clips": short_clips,
           "end_hold": {"seconds": 0.6, "narration": []}},
          open("content/scripts/calendar-short.plan.json", "w"), indent=1)
