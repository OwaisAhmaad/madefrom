"""Load and validate a MadeFrom script file (content/scripts/<id>.json)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from automation.common import ROOT

REQUIRED_TOP = ["id", "topic", "format", "hook", "scenes", "sources"]
REQUIRED_SCENE = ["n", "duration", "narration", "on_screen", "stage", "visual", "camera",
                  "lighting", "motion", "transition", "source"]
MEDIA_TYPES = {"actual_footage", "stock_illustrative", "ai_reconstruction", "procedural"}


class ScriptError(ValueError):
    pass


@dataclass
class Script:
    data: dict[str, Any]
    path: Path
    warnings: list[str] = field(default_factory=list)

    @property
    def id(self) -> str:
        return self.data["id"]

    @property
    def is_shorts(self) -> bool:
        return self.data["format"] == "shorts"

    @property
    def scenes(self) -> list[dict[str, Any]]:
        return self.data["scenes"]

    @property
    def narration_text(self) -> str:
        return " ".join(s["narration"] for s in self.scenes if s.get("narration"))

    def save(self) -> None:
        self.path.write_text(json.dumps(self.data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def load_script(path_or_id: str | Path) -> Script:
    p = Path(path_or_id)
    if not p.suffix:
        p = ROOT / "content" / "scripts" / f"{path_or_id}.json"
    if not p.is_absolute():
        p = ROOT / p
    data = json.loads(p.read_text(encoding="utf-8"))
    script = Script(data, p)
    validate(script)
    return script


def validate(script: Script) -> None:
    d = script.data
    missing = [k for k in REQUIRED_TOP if k not in d]
    if missing:
        raise ScriptError(f"{script.path.name}: missing fields {missing}")
    if d["format"] not in ("shorts", "long"):
        raise ScriptError("format must be 'shorts' or 'long'")
    if not d["scenes"]:
        raise ScriptError("script has no scenes")
    source_ids = {s["id"] for s in d["sources"]}
    seen = set()
    for s in d["scenes"]:
        miss = [k for k in REQUIRED_SCENE if k not in s]
        if miss:
            raise ScriptError(f"scene {s.get('n')}: missing {miss}")
        if s["n"] in seen:
            raise ScriptError(f"duplicate scene number {s['n']}")
        seen.add(s["n"])
        if s["duration"] <= 0:
            raise ScriptError(f"scene {s['n']}: duration must be > 0")
        mt = s.get("media_type", "ai_reconstruction")
        if mt not in MEDIA_TYPES:
            raise ScriptError(f"scene {s['n']}: media_type must be one of {sorted(MEDIA_TYPES)}")
        src = s["source"]
        if src not in source_ids and src not in ("hook", "brand"):
            raise ScriptError(f"scene {s['n']}: source '{src}' not in sources list")
        if s.get("media", "") and s["media"].startswith("procedural:"):
            from automation.visuals.motion import ANIMATIONS
            if s["media"].split(":", 1)[1] not in ANIMATIONS:
                raise ScriptError(f"scene {s['n']}: unknown animation {s['media']}")
        elif s.get("media") and not (ROOT / s["media"]).exists():
            script.warnings.append(f"scene {s['n']}: media file not found: {s['media']}")
        if not s.get("media"):
            script.warnings.append(f"scene {s['n']}: no media yet - a placeholder card will be rendered")
    total = sum(s["duration"] for s in d["scenes"])
    if d["format"] == "shorts" and total > 60:
        raise ScriptError(f"Shorts script is {total:.1f}s; must be 60s or less")
    for note in d.get("needs_verification", []):
        script.warnings.append(f"VERIFY: {note}")
