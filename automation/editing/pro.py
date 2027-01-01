"""Professional finishing tools for MadeFrom videos (all free / open source).

- voice_fx():   broadcast voice chain (Spotify pedalboard): gate, de-mud, presence, air, compressor, limiter
- ensure_lut(): generates cinematic .cube LUTs (teal-orange, warm, punchy) - no paid LUT packs needed
- grade_vf():   ffmpeg colour grade string: LUT + contrast-adaptive sharpen + vignette + fine film grain
- stabilize():  two-pass vidstab (needs the FFmpeg build in /opt/ffpro, see scripts/setup_pro_tools.sh)
- beats():      music beat times (librosa) for cutting on the beat
- scenes():     shot boundaries in raw footage (PySceneDetect)
- denoise():    spectral noise reduction for recorded audio (noisereduce)
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
LUT_DIR = ROOT / "assets" / "luts"
FFPRO = Path("/opt/ffpro/ffmpeg")


def ffmpeg_pro() -> str:
    """Newer FFmpeg (vidstab, libplacebo) if installed, else system ffmpeg."""
    return str(FFPRO) if FFPRO.exists() else (shutil.which("ffmpeg") or "ffmpeg")


# ---------------------------------------------------------------- audio
def voice_fx(wav: Path, out: Path | None = None) -> Path:
    import soundfile as sf
    from pedalboard import (Compressor, HighpassFilter, HighShelfFilter, Limiter, NoiseGate,
                            Pedalboard, PeakFilter)
    audio, sr = sf.read(str(wav), dtype="float32", always_2d=True)
    board = Pedalboard([
        NoiseGate(threshold_db=-50, ratio=4, release_ms=120),
        HighpassFilter(cutoff_frequency_hz=80),
        PeakFilter(cutoff_frequency_hz=250, gain_db=-2.5, q=1.0),     # remove boxiness / mud
        PeakFilter(cutoff_frequency_hz=3200, gain_db=3.0, q=1.2),     # presence, clarity on phones
        HighShelfFilter(cutoff_frequency_hz=9000, gain_db=2.0),       # air
        Compressor(threshold_db=-20, ratio=3.0, attack_ms=6, release_ms=120),
        Limiter(threshold_db=-1.5, release_ms=80),
    ])
    y = board(audio.T, sr).T
    out = out or wav
    sf.write(str(out), y, sr)
    return out


def denoise(wav: Path, out: Path) -> Path:
    import noisereduce as nr
    import soundfile as sf
    y, sr = sf.read(str(wav), dtype="float32")
    sf.write(str(out), nr.reduce_noise(y=y.T if y.ndim > 1 else y, sr=sr, prop_decrease=0.8).T, sr)
    return out


def beats(audio: Path) -> list[float]:
    import librosa
    y, sr = librosa.load(str(audio), sr=22050, mono=True)
    _, frames = librosa.beat.beat_track(y=y, sr=sr)
    return [round(float(t), 3) for t in librosa.frames_to_time(frames, sr=sr)]


# ---------------------------------------------------------------- picture
def _write_cube(path: Path, fn, n: int = 33) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    g = np.linspace(0, 1, n)
    lines = [f'TITLE "{path.stem}"', f"LUT_3D_SIZE {n}", ""]
    for b in g:            # .cube order: red changes fastest
        for gg in g:
            for r in g:
                o = np.clip(fn(np.array([r, gg, b])), 0, 1)
                lines.append(f"{o[0]:.6f} {o[1]:.6f} {o[2]:.6f}")
    path.write_text("\n".join(lines) + "\n", encoding="ascii")
    return path


def _scurve(x, k):
    return x + k * (x - 0.5) * (1 - np.abs(2 * x - 1))   # gentle filmic contrast


def _teal_orange(c):
    lum = c @ np.array([0.2126, 0.7152, 0.0722])
    c = _scurve(c, 0.35)
    sh = np.array([-0.03, 0.01, 0.045]) * (1 - lum) ** 2   # teal shadows
    hi = np.array([0.045, 0.015, -0.035]) * lum ** 2        # warm highlights
    c = c + sh + hi
    return lum + (c - lum) * 1.12                            # +12% saturation


def _warm(c):
    lum = c @ np.array([0.2126, 0.7152, 0.0722])
    c = _scurve(c, 0.25) + np.array([0.03, 0.012, -0.025]) * lum
    return lum + (c - lum) * 1.08


def _punchy(c):
    lum = c @ np.array([0.2126, 0.7152, 0.0722])
    return lum + (_scurve(c, 0.45) - lum) * 1.22


STYLES = {"teal_orange": _teal_orange, "warm": _warm, "punchy": _punchy}


def ensure_lut(style: str = "teal_orange") -> Path:
    p = LUT_DIR / f"madefrom_{style}.cube"
    if not p.exists():
        _write_cube(p, STYLES[style])
    return p


def grade_vf(style: str = "teal_orange", grain: int = 4, vignette: bool = True, strength: float = 1.0) -> str:
    """ffmpeg filter chain to append after scaling. strength 0..1 blends the LUT with the original."""
    lut = ensure_lut(style).relative_to(ROOT).as_posix()
    if strength >= 0.999:
        g = f"lut3d=file={lut}:interp=tetrahedral"
    else:
        g = (f"split=2[o][l];[l]lut3d=file={lut}:interp=tetrahedral[lg];"
             f"[o][lg]blend=all_mode=normal:all_opacity={strength:.2f}")
    chain = [g, "cas=strength=0.45"]
    if vignette:
        chain.append("vignette=angle=PI/5.5")
    if grain:
        chain.append(f"noise=alls={grain}:allf=t")
    return ",".join(chain)


def stabilize(src: Path, out: Path, shakiness: int = 5, smoothing: int = 20) -> Path:
    ff = ffmpeg_pro()
    trf = out.with_suffix(".trf")
    subprocess.run([ff, "-y", "-v", "error", "-i", str(src), "-vf",
                    f"vidstabdetect=shakiness={shakiness}:accuracy=15:result={trf}", "-f", "null", "-"], check=True)
    subprocess.run([ff, "-y", "-v", "error", "-i", str(src), "-vf",
                    f"vidstabtransform=input={trf}:smoothing={smoothing}:zoom=2,unsharp=5:5:0.5",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-c:a", "copy", str(out)], check=True)
    return out


def scenes(video: Path, threshold: float = 27.0) -> list[tuple[float, float]]:
    from scenedetect import ContentDetector, detect
    return [(s.get_seconds(), e.get_seconds()) for s, e in detect(str(video), ContentDetector(threshold=threshold))]
