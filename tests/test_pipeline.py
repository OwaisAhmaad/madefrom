"""Run: python -m pytest -q"""
from __future__ import annotations

import json
import shutil

import pytest

from automation.common import ROOT
from automation.scripts.schema import ScriptError, Script, load_script, validate
from automation.subtitles.subs import _chunks, build_cues, write_ass, write_srt


def test_chocolate_script_valid():
    s = load_script("chocolate-short")
    assert s.is_shorts
    assert sum(sc["duration"] for sc in s.scenes) <= 60
    assert not any("VERIFY" in w for w in s.warnings), "all facts verified"


def test_bad_source_rejected(tmp_path):
    d = json.loads((ROOT / "content/scripts/chocolate-short.json").read_text())
    d["scenes"][1]["source"] = "S99"
    with pytest.raises(ScriptError):
        validate(Script(d, tmp_path / "x.json"))


def test_shorts_too_long_rejected(tmp_path):
    d = json.loads((ROOT / "content/scripts/chocolate-short.json").read_text())
    d["scenes"][0]["duration"] = 59
    with pytest.raises(ScriptError):
        validate(Script(d, tmp_path / "x.json"))


def test_chunks_respect_length():
    parts = _chunks("Machines crack them into nibs and blow the shells away completely.", 26)
    assert all(len(p) <= 30 for p in parts)
    assert " ".join(parts).split() == "Machines crack them into nibs and blow the shells away completely.".split()


def test_cues_and_files(tmp_path):
    s = load_script("chocolate-short")
    durs = [sc["duration"] for sc in s.scenes]
    cues = build_cues(s, durs, [d - 0.3 for d in durs])
    assert cues[0][0] == 0
    assert all(b > a for a, b, _ in cues)
    assert cues[-1][1] <= sum(durs)
    write_srt(cues, tmp_path / "a.srt")
    write_ass(cues, tmp_path / "a.ass", 1080, 1920, {"fruit"})
    assert "-->" in (tmp_path / "a.srt").read_text()
    assert "PlayResY: 1920" in (tmp_path / "a.ass").read_text()


def test_seo_generates(tmp_path):
    from automation.seo.seo import generate
    s = load_script("chocolate-short")
    m = generate(s)
    assert m["title"].startswith("How Chocolate Is Made")
    assert len(m["alt_titles"]) == 3
    assert "#shorts" in m["hashtags"]
    assert len(",".join(m["tags"])) < 500


def test_upload_blocked_without_approval():
    from automation.youtube.upload import NotApproved, _require_approval
    with pytest.raises(NotApproved):
        _require_approval("does-not-exist")


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_qc_on_existing_render():
    from automation.editing.qc import check
    man = ROOT / "production/renders/chocolate-short/manifest.json"
    if not man.exists():
        pytest.skip("run `python -m automation.cli produce day01-chocolate` first")
    rep = check(load_script("chocolate-short"), json.loads(man.read_text()))
    names = {r["check"]: r for r in rep["results"]}
    assert names["resolution"]["ok"] and names["has_audio"]["ok"]
    if json.loads(man.read_text())["placeholders"]:
        assert not rep["passed"], "placeholder renders must never pass QC"


def test_documentary_covers_every_stage_in_order():
    from automation.scripts.schema import check_continuity
    s = load_script("chocolate-documentary")
    assert not s.is_shorts
    c = check_continuity(s)
    assert c["skipped"] == [] and c["stages_shown"] == c["stages_total"]


def test_out_of_order_scene_rejected(tmp_path):
    d = json.loads((ROOT / "content/scripts/chocolate-documentary.json").read_text())
    d["scenes"][8], d["scenes"][9] = d["scenes"][9], d["scenes"][8]
    with pytest.raises(ScriptError):
        validate(Script(d, tmp_path / "x.json"))


def test_broken_material_chain_rejected(tmp_path):
    d = json.loads((ROOT / "content/scripts/chocolate-documentary.json").read_text())
    d["scenes"] = [sc for sc in d["scenes"] if sc["stage_id"] != "cleaning"]
    with pytest.raises(ScriptError):
        validate(Script(d, tmp_path / "x.json"))


def test_short_and_documentary_share_research():
    a, b = load_script("chocolate-short"), load_script("chocolate-documentary")
    assert a.data["research"] == b.data["research"]
    assert a.data["continuity_bible"] == b.data["continuity_bible"]


def test_all_animations_render_a_frame():
    from PIL import Image, ImageDraw
    from automation.visuals.motion import ANIMATIONS, _resources
    for w, h in ((1080, 1920), (1920, 1080)):
        for name, fn in ANIMATIONS.items():
            img = Image.new("RGB", (w, h))
            fn(img, ImageDraw.Draw(img, "RGBA"), 0.5, 2.0, w, h, _resources(name, 4.0, 1))
