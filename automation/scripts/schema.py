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
        if src not in source_ids and src not in ("hook", "brand", "general"):
            raise ScriptError(f"scene {s['n']}: source '{src}' not in sources list")
        if s.get("media", "") and s["media"].startswith("procedural:"):
            from automation.visuals.motion import ANIMATIONS, parse
            if parse(s["media"].split(":", 1)[1])[0] not in ANIMATIONS:
                raise ScriptError(f"scene {s['n']}: unknown animation {s['media']}")
        elif s.get("media") and not (ROOT / s["media"]).exists():
            script.warnings.append(f"scene {s['n']}: media file not found: {s['media']}")
        if not s.get("media"):
            script.warnings.append(f"scene {s['n']}: no media yet - a placeholder card will be rendered")
    if d.get("research"):
        check_continuity(script)
    total = sum(s["duration"] for s in d["scenes"])
    if d["format"] == "shorts" and total > 60:
        raise ScriptError(f"Shorts script is {total:.1f}s; must be 60s or less")
    for note in d.get("needs_verification", []):
        script.warnings.append(f"VERIFY: {note}")


CONTINUITY_FIELDS = ["stage_id", "start_material", "action", "end_material", "footage_source", "accuracy_notes", "role"]


def load_research(script) -> dict:
    p = ROOT / script.data["research"]
    return json.loads(p.read_text(encoding="utf-8"))


def _ids(stage_id) -> list[str]:
    return stage_id if isinstance(stage_id, list) else [stage_id]


def check_continuity(script) -> dict:
    """Manufacturing-order and material-chain rules. Raises ScriptError on any break.
    Returns a summary used by QC."""
    research = load_research(script)
    stages = {st["id"]: st for st in research["stages"]}
    order = [st["id"] for st in research["stages"]]
    process = []
    for s in script.scenes:
        miss = [k for k in CONTINUITY_FIELDS if k not in s]
        if miss:
            raise ScriptError(f"scene {s['n']}: missing continuity fields {miss}")
        if s["role"] != "process":
            continue
        ids = _ids(s["stage_id"])
        for i in ids:
            if i not in stages:
                raise ScriptError(f"scene {s['n']}: unknown stage '{i}'")
        if s["start_material"] != stages[ids[0]]["start_material"]:
            raise ScriptError(f"scene {s['n']}: start_material '{s['start_material']}' does not match stage "
                              f"'{ids[0]}' ('{stages[ids[0]]['start_material']}')")
        if s["end_material"] != stages[ids[-1]]["end_material"]:
            raise ScriptError(f"scene {s['n']}: end_material '{s['end_material']}' does not match stage "
                              f"'{ids[-1]}' ('{stages[ids[-1]]['end_material']}')")
        process.append((s, [order.index(i) for i in ids]))
    last = -1
    for s, idx in process:
        if idx != sorted(idx) or idx[0] < last:
            raise ScriptError(f"scene {s['n']}: stage '{s['stage_id']}' is out of manufacturing order")
        last = idx[-1]
    covered = {i for s, _ in process for i in _ids(s["stage_id"])}
    missing = [st["id"] for st in research["stages"] if st.get("important") and st["id"] not in covered]
    if script.data["format"] == "long":
        if missing:
            raise ScriptError(f"documentary is missing important stages: {missing}")
        for (a, _), (b, _) in zip(process, process[1:]):
            if b["start_material"] != a["end_material"]:
                raise ScriptError(f"scene {b['n']} starts with '{b['start_material']}' but scene {a['n']} "
                                  f"ended with '{a['end_material']}'")
    return {"stages_shown": len(covered), "stages_total": len(order), "skipped": missing}
