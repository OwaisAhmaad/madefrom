"""Local, offline text-to-speech.

Engines, best first:
  kokoro    Kokoro-82M via kokoro-onnx (Apache-2.0 weights). Natural, documentary-grade. Default.
  piper     Piper voices (check each voice's MODEL_CARD license).
  espeak-ng Robotic. Pipeline tests only; QC blocks publishing with it.

Each scene's narration becomes its own WAV so scene timing follows real speech.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import wave
from pathlib import Path

from automation.common import ROOT, get_logger, load_config, run

log = get_logger("voice")


class VoiceUnavailable(RuntimeError):
    pass


def available_engine(prefer: str | None = None) -> str:
    cfg = load_config("voice")
    order = [prefer or cfg["engine"], cfg["fallback_engine"], "espeak-ng"]
    for eng in order:
        if eng == "kokoro" and _kokoro_ready(cfg):
            return "kokoro"
        if eng == "piper" and _piper_ready(cfg):
            return "piper"
        if eng == "espeak-ng" and (shutil.which("espeak-ng") or shutil.which("espeak")):
            return "espeak-ng"
    raise VoiceUnavailable(
        "No TTS engine ready. Install Piper (pip install piper-tts) and download a voice with "
        "'python -m automation.cli voice-download', or install espeak-ng for tests."
    )


def _kokoro_ready(cfg: dict) -> bool:
    try:
        import kokoro_onnx  # noqa: F401
    except ImportError:
        return False
    k = cfg.get("kokoro", {})
    return bool(k) and (ROOT / k["model"]).exists() and (ROOT / k["voices"]).exists()


_KOKORO = None


def _kokoro():
    global _KOKORO
    if _KOKORO is None:
        from kokoro_onnx import Kokoro
        k = load_config("voice")["kokoro"]
        _KOKORO = Kokoro(str(ROOT / k["model"]), str(ROOT / k["voices"]))
    return _KOKORO


def _piper_ready(cfg: dict) -> bool:
    try:
        import piper  # noqa: F401
    except ImportError:
        return False
    model = ROOT / cfg["piper"]["model"]
    return model.exists() and model.with_suffix(".onnx.json").exists()


def synthesize(text: str, out_wav: Path, engine: str | None = None, voice: str | None = None,
               speed: float | None = None) -> Path:
    cfg = load_config("voice")
    engine = engine or available_engine()
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    if engine == "kokoro":
        import soundfile as sf
        k = cfg["kokoro"]
        v = voice or k["voice"]
        lang = k["candidates"].get(v, k["lang"])
        audio, sr = _kokoro().create(text, voice=v, speed=speed or k["speed"], lang=lang)
        sf.write(str(out_wav), audio, sr)
    elif engine == "piper":
        model = ROOT / cfg["piper"]["model"]
        cmd = [sys.executable, "-m", "piper", "-m", str(model), "-f", str(out_wav),
               "--length-scale", str(cfg["piper"]["length_scale"]),
               "--sentence-silence", str(cfg["piper"]["sentence_silence"])]
        proc = subprocess.run(cmd, input=text, capture_output=True, text=True, encoding="utf-8")
        if proc.returncode != 0:
            raise RuntimeError(f"piper failed: {proc.stderr[-800:]}")
    elif engine == "espeak-ng":
        exe = shutil.which("espeak-ng") or shutil.which("espeak")
        e = cfg["espeak-ng"]
        run([exe, "-v", e["voice"], "-s", str(e["speed_wpm"]), "-w", str(out_wav), text], log)
    else:
        raise VoiceUnavailable(f"unknown engine {engine}")
    if not out_wav.exists() or out_wav.stat().st_size < 1000:
        raise RuntimeError(f"TTS produced no audio for: {text[:60]}")
    return out_wav


def wav_seconds(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def voice_scenes(script, engine: str | None = None) -> dict:
    """Synthesize every scene. Scene duration is stretched to fit speech + padding.
    Returns {'engine', 'files': [...], 'durations': [...]}"""
    cfg = load_config("voice")
    engine = engine or available_engine()
    out_dir = ROOT / "production" / "audio" / script.id
    files, durations = [], []
    for s in script.scenes:
        wav = out_dir / f"scene{s['n']:02d}.wav"
        if s.get("narration"):
            speed = None if script.is_shorts else cfg.get("kokoro", {}).get("speed_long")
            synthesize(s["narration"], wav, engine, speed=speed)
            speech = wav_seconds(wav)
            pad = cfg["pad_seconds_after_scene"] if script.is_shorts else cfg.get("pad_seconds_long", 1.4)
            need = speech + pad
            if need > s["duration"]:
                log.info("scene %s: duration %.2fs -> %.2fs to fit narration", s["n"], s["duration"], need)
                s["duration"] = round(need, 2)
            files.append(wav)
        else:
            files.append(None)
        durations.append(s["duration"])
    log.info("voiced %s scenes with %s", len(files), engine)
    return {"engine": engine, "files": files, "durations": durations}


PIPER_BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main"
VOICE_PATHS = {
    "en_US-ryan-high": "en/en_US/ryan/high/en_US-ryan-high",
    "en_US-lessac-high": "en/en_US/lessac/high/en_US-lessac-high",
    "en_GB-alan-medium": "en/en_GB/alan/medium/en_GB-alan-medium",
}


def download_kokoro() -> Path:
    """Download Kokoro model (~325 MB) + voices (~28 MB) from GitHub into models/kokoro/."""
    import urllib.request

    k = load_config("voice")["kokoro"]
    for key in ("model", "voices"):
        target = ROOT / k[key]
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            log.info("downloading %s", k["download"][key])
            urllib.request.urlretrieve(k["download"][key], target)
    return ROOT / k["model"]


def download_voice(name: str = "en_US-ryan-high") -> Path:
    """Download a Piper voice (~60-120 MB) into models/piper/. Run on your own PC."""
    import urllib.request

    if name not in VOICE_PATHS:
        raise ValueError(f"unknown voice {name}; choose from {list(VOICE_PATHS)}")
    dest = ROOT / "models" / "piper"
    dest.mkdir(parents=True, exist_ok=True)
    for ext in (".onnx", ".onnx.json", "MODEL_CARD"):
        if ext == "MODEL_CARD":
            url = f"{PIPER_BASE}/{VOICE_PATHS[name].rsplit('/', 1)[0]}/MODEL_CARD"
            target = dest / f"{name}.MODEL_CARD.txt"
        else:
            url = f"{PIPER_BASE}/{VOICE_PATHS[name]}{ext}"
            target = dest / f"{name}{ext}"
        if target.exists():
            continue
        log.info("downloading %s", url)
        urllib.request.urlretrieve(url, target)
    log.info("voice ready in %s. Read %s.MODEL_CARD.txt for the voice license before publishing.", dest, name)
    return dest / f"{name}.onnx"
