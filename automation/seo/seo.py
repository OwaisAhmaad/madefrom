"""Metadata generator. Deterministic templates built from the script itself:
no paid API, no invented search volumes. Edit the JSON before approving.
"""
from __future__ import annotations

import json
import re

from automation.common import ROOT, get_logger, load_config

log = get_logger("seo")

PLAYLISTS = {
    "How Food Is Made": "How Food Is Made",
    "How Electronics Are Made": "How Electronics Are Made",
    "How Everyday Products Are Made": "Everyday Products",
    "Inside Modern Factories": "Inside Modern Factories",
    "From Raw Materials to Finished Products": "Raw to Real",
    "Amazing Industrial Processes": "Amazing Industrial Processes",
}


def _product(topic: str) -> str:
    m = re.match(r"how (.+?) (?:is|are) (?:made|manufactured|processed|packaged)", topic, re.I)
    return (m.group(1) if m else topic).strip()


def _fmt_t(x: float) -> str:
    x = int(x)
    return f"{x // 60}:{x % 60:02d}"


def _disclosure(script) -> str:
    types = {s.get("media_type") for s in script.scenes if s.get("role", "process") == "process"}
    parts = []
    if "procedural" in types:
        parts.append("Visuals are animated illustrations of each step, not real factory footage.")
    if "ai_reconstruction" in types:
        parts.append("Some visuals are AI-generated reconstructions (labelled as altered or synthetic content on YouTube).")
    if "stock_illustrative" in types:
        parts.append("Some shots are illustrative stock footage, not the exact factory described.")
    if script.is_shorts and script.data.get("research"):
        parts.append("This Short shows key stages only; the full process is in our documentary.")
    parts.append("Facts are checked against the sources below.")
    return " ".join(parts) + "\n\n"


def generate(script, durations: list[float] | None = None) -> dict:
    d = script.data
    brand = load_config("brand")
    product = _product(d["topic"])
    p_low = product.lower()
    stages = [s["stage"] for s in script.scenes
              if s.get("role", "process") == "process" and s["stage"] not in ("Hook - finished product", "CTA")]
    raw = d.get("raw_material") or ""
    title = f"{d['topic']} {'🍫' if 'chocolate' in p_low else ''}".strip()
    if script.is_shorts:
        alts = [
            f"{product.capitalize()}: from {raw or 'raw material'} to finished product",
            f"This is how {p_low} is really made",
            f"You eat {p_low} every day. Here's how it's made" if "food" in d.get("pillar", "").lower()
            else f"You use {p_low} every day. Here's how it's made",
        ]
    else:
        alts = [
            f"{d['topic']} | Full Process From Start to Finish",
            f"Inside the Factory: How {product.capitalize()} Is Made",
            f"From {raw or 'Raw Material'} to {product.capitalize()}: The Full Process",
        ]
    base_tags = ["how it's made", "how is it made", "manufacturing process", "factory process",
                 "satisfying", "MadeFrom", f"how {p_low} is made", f"{p_low} factory", f"{p_low} process",
                 f"making {p_low}"]
    stage_tags = [s.lower() for s in stages][:6]
    tags, seen = [], set()
    for t in base_tags + stage_tags:
        if t not in seen and len(",".join(tags + [t])) < 480:
            tags.append(t)
            seen.add(t)
    slug = re.sub(r"[^a-z0-9]", "", p_low)
    hashtags = ["#howitsmade", f"#{slug}", "#manufacturing", "#madefrom"] + (["#shorts"] if script.is_shorts else [])
    chapters = []
    if not script.is_shorts and durations:
        t = 0.0
        for s, dur in zip(script.scenes, durations):
            if not chapters or chapters[-1][1] != s["stage"]:
                chapters.append((_fmt_t(t), s["stage"]))
            t += dur
        chapters[0] = ("0:00", chapters[0][1])
    steps = " > ".join(stages)
    src_lines = "\n".join(f"- {s['title']}: {s['url']}" for s in d["sources"])
    desc = (f"{brand['promise']}\n\n{d.get('research_summary', '')}\n\n"
            f"Steps: {steps}\n\n"
            + ("Chapters:\n" + "\n".join(f"{a} {b}" for a, b in chapters) + "\n\n" if chapters else "")
            + _disclosure(script)
            + f"Sources:\n{src_lines}\n\n{brand['name']} - {brand['tagline']}\n\n{' '.join(hashtags[:3])}")
    meta = {
        "id": script.id,
        "format": d["format"],
        "title": title[:100],
        "alt_titles": [a[:100] for a in alts],
        "description": desc[:4900],
        "tags": tags,
        "hashtags": hashtags,
        "keywords": {"primary": f"how {p_low} is made", "secondary": [f"{p_low} manufacturing", f"{p_low} factory"]},
        "chapters": [f"{a} {b}" for a, b in chapters],
        "thumbnail_text": "FROM THIS?",
        "pinned_comment": f"What should we make next after {p_low}? Drop a product below and we'll show how it's made.",
        "playlist": PLAYLISTS.get(d.get("pillar", ""), "Everyday Products"),
        "related_ideas": d.get("related_ideas", []),
        "end_screen": "Best-performing video in the same playlist + subscribe element",
        "social": {
            "tiktok": f"How {p_low} is made, start to finish. {' '.join(hashtags[:4])} #learnontiktok",
            "instagram": f"{d['hook']}\n\nFull process: {steps}.\n\n{' '.join(hashtags[:4])}",
            "facebook": f"{d['hook']} Here's the whole process, step by step.",
        },
        "ai_disclosure": any(s.get("media_type") == "ai_reconstruction" for s in script.scenes),
    }
    out = ROOT / "content" / "seo" / f"{script.id}.json"
    out.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    log.info("SEO metadata: %s", out.name)
    return meta
