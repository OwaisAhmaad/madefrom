"""Subtitles from the script itself (exact text, timing from real voice durations).

We know every scene's narration and its measured audio length, so captions are
split into short chunks and timed proportionally to word count inside each
scene. Optional: faster-whisper word timestamps for tighter sync (see align()).
"""
from __future__ import annotations

import re
from pathlib import Path

from automation.common import ROOT, ass_color, get_logger, load_config

log = get_logger("subs")


def _chunks(text: str, max_chars: int) -> list[str]:
    words = text.split()
    out, cur = [], ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if len(cand) > max_chars and cur:
            out.append(cur)
            cur = w
        else:
            cur = cand
        if re.search(r"[.!?,:;]$", w) and len(cur) > max_chars * 0.5:
            out.append(cur)
            cur = ""
    if cur:
        out.append(cur)
    return out


def build_cues(script, durations: list[float], speech: list[float | None]) -> list[tuple[float, float, str]]:
    """Return [(start, end, text)]. speech[i] is the measured narration length of scene i."""
    cfg = load_config("video")["subtitles"]
    cues, t = [], 0.0
    for s, dur, sp in zip(script.scenes, durations, speech):
        text = s.get("narration") or ""
        if text:
            span = min(sp or dur, dur)
            parts = _chunks(text, cfg["max_chars_per_line"])
            total_words = sum(len(p.split()) for p in parts)
            cur = t
            for p in parts:
                d = span * len(p.split()) / total_words
                cues.append((cur, cur + d, p))
                cur += d
        t += dur
    return cues


def _ts_srt(x: float) -> str:
    ms = int(round(x * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _ts_ass(x: float) -> str:
    cs = int(round(x * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def write_srt(cues, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for i, (a, b, txt) in enumerate(cues, 1):
        lines += [str(i), f"{_ts_srt(a)} --> {_ts_srt(b)}", txt, ""]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def write_ass(cues, path: Path, width: int, height: int, highlight_words: set[str] | None = None) -> Path:
    """Styled captions. Words in highlight_words are drawn in the brand orange."""
    cfg = load_config("video")["subtitles"]
    shorts = height > width
    size = cfg["size_shorts"] if shorts else cfg["size_long"]
    margin = cfg["margin_bottom_shorts"] if shorts else cfg["margin_bottom_long"]
    prim = ass_color(cfg["primary_color"])
    hi = ass_color(cfg["highlight_color"])
    highlight_words = {w.lower() for w in (highlight_words or set())}
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,{cfg['font']},{size},{prim},{prim},&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{cfg['outline_px']},1,2,80,80,{margin},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for a, b, txt in cues:
        words = []
        for w in txt.split():
            key = re.sub(r"[^\w-]", "", w).lower()
            words.append(f"{{\\c{hi}}}{w}{{\\c{prim}}}" if key in highlight_words else w)
        events.append(f"Dialogue: 0,{_ts_ass(a)},{_ts_ass(b)},Caption,,0,0,0,,{{\\fad(80,60)}}{' '.join(words)}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return path


def align(audio: Path, model_size: str = "base.en") -> list[tuple[float, float, str]]:
    """Optional: word timestamps with faster-whisper (downloads the model once,
    ~150 MB for base.en). Use to check sync on long-form narration."""
    from faster_whisper import WhisperModel

    model = WhisperModel(model_size, device="auto", compute_type="int8")
    segs, _ = model.transcribe(str(audio), word_timestamps=True)
    out = []
    for seg in segs:
        for w in seg.words or []:
            out.append((w.start, w.end, w.word.strip()))
    return out
