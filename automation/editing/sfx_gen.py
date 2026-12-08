"""Generate original, license-free sound effects and an ambient music bed with
FFmpeg's synthesizers. Nothing is downloaded, so there is no license to track.

Run:  python -m automation.editing.sfx_gen
Swap in better recordings later (YouTube Audio Library, Pixabay) and log them
in docs/ASSET_LICENSES.md.
"""
from __future__ import annotations

from automation.common import ROOT, get_logger, run

log = get_logger("sfx")
SFX = ROOT / "assets" / "sound-effects"
MUSIC = ROOT / "assets" / "music"

# name -> (lavfi source, filter chain)
RECIPES = {
    "snap": ("anoisesrc=d=0.25:c=white:a=0.9", "highpass=f=1800,afade=t=out:st=0.01:d=0.2"),
    "chop": ("anoisesrc=d=0.4:c=pink:a=0.9", "lowpass=f=1200,afade=t=out:st=0.02:d=0.35"),
    "wet_crack": ("anoisesrc=d=0.6:c=brown:a=0.9", "bandpass=f=700:w=600,tremolo=f=18:d=0.7,afade=t=out:st=0.05:d=0.5"),
    "rustle": ("anoisesrc=d=1.5:c=pink:a=0.5", "highpass=f=2500,tremolo=f=6:d=0.8,afade=t=in:d=0.2,afade=t=out:st=1.0:d=0.5"),
    "rake": ("anoisesrc=d=2.0:c=brown:a=0.7", "bandpass=f=900:w=800,tremolo=f=3:d=0.9,afade=t=out:st=1.4:d=0.6"),
    "roast": ("anoisesrc=d=3.0:c=brown:a=0.6", "lowpass=f=500,tremolo=f=1.2:d=0.5,afade=t=in:d=0.3,afade=t=out:st=2.4:d=0.6"),
    "grind": ("anoisesrc=d=3.0:c=pink:a=0.6", "bandpass=f=350:w=300,tremolo=f=25:d=0.6,afade=t=in:d=0.2,afade=t=out:st=2.4:d=0.6"),
    "churn": ("anoisesrc=d=3.0:c=brown:a=0.7", "lowpass=f=300,tremolo=f=0.8:d=0.7,afade=t=in:d=0.4,afade=t=out:st=2.3:d=0.7"),
    "pour": ("anoisesrc=d=2.5:c=pink:a=0.5", "bandpass=f=1500:w=1200,tremolo=f=9:d=0.3,afade=t=in:d=0.2,afade=t=out:st=1.8:d=0.7"),
}


def generate() -> list:
    SFX.mkdir(parents=True, exist_ok=True)
    MUSIC.mkdir(parents=True, exist_ok=True)
    made = []
    for name, (src, chain) in RECIPES.items():
        out = SFX / f"{name}.wav"
        run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", src, "-af", chain, "-ar", "48000", str(out)], log)
        made.append(out)
    bed = MUSIC / "madefrom_ambient_bed.wav"
    # low drone chord + soft pulse, 60 s, loops cleanly
    src = ("sine=f=110:d=60[a];sine=f=164.81:d=60[b];sine=f=220:d=60[c];sine=f=55:d=60[d];"
           "[a][b][c][d]amix=inputs=4:normalize=1,tremolo=f=0.5:d=0.25,lowpass=f=900,"
           "afade=t=in:d=2,afade=t=out:st=58:d=2,volume=0.6")
    run(["ffmpeg", "-y", "-v", "error", "-filter_complex", src, "-ar", "48000", str(bed)], log)
    made.append(bed)
    log.info("generated %s audio files", len(made))
    return made


if __name__ == "__main__":
    generate()
