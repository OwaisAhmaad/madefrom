"""MadeFrom Studio dashboard (local). Run:  streamlit run dashboard/app.py"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from automation.common import load_config  # noqa: E402
from automation.scripts.schema import ScriptError, load_script  # noqa: E402

st.set_page_config(page_title="MadeFrom Studio", page_icon="🏭", layout="wide")
brand = load_config("brand")


def scripts() -> list[Path]:
    return sorted((ROOT / "content" / "scripts").glob("*.json"))


def read_json(p: Path) -> dict | None:
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def folder_mb(p: Path) -> float:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) / 1e6


PAGES = ["Home", "Content Calendar", "Script Editor", "Voice", "Visual Library", "Produce Video",
         "Thumbnails", "SEO", "Preview & QC", "Publishing Approval", "YouTube Upload", "Analytics",
         "Settings", "Logs"]
page = st.sidebar.radio("MadeFrom Studio", PAGES)
st.sidebar.caption(brand["tagline"])
st.sidebar.metric("External spending", f"${load_config('automation')['external_spend_usd']}")

if page == "Home":
    st.title("MadeFrom Studio")
    rows = []
    for p in scripts():
        d = read_json(p)
        job = read_json(ROOT / "production" / "renders" / d["id"] / "job.json") or {}
        qc = read_json(ROOT / "production" / "renders" / d["id"] / "qc.json") or {}
        appr = read_json(ROOT / "content" / "approvals" / f"{d['id']}.json") or {}
        rows.append({"id": d["id"], "topic": d["topic"], "format": d["format"], "script": d.get("status"),
                     "render": job.get("steps", {}).get("render", {}).get("status", "pending"),
                     "qc": "passed" if qc.get("passed") else ("failed" if qc else "-"),
                     "approved": bool(appr.get("approved"))})
    st.dataframe(rows, width="stretch")
    c1, c2, c3 = st.columns(3)
    c1.metric("Scripts", len(rows))
    c2.metric("QC passed", sum(r["qc"] == "passed" for r in rows))
    c3.metric("Disk used by production/ + output/",
              f"{folder_mb(ROOT / 'production') + folder_mb(ROOT / 'output'):.0f} MB")
    st.caption(f"Free disk: {shutil.disk_usage(ROOT).free / 1e9:.1f} GB")

elif page == "Content Calendar":
    cal = ROOT / "content" / "calendar" / "calendar_30_days.csv"
    if cal.exists():
        import csv
        st.dataframe(list(csv.DictReader(cal.open(encoding="utf-8"))), width="stretch")
    road = ROOT / "content" / "calendar" / "roadmap_90_days.md"
    if road.exists():
        st.markdown(road.read_text(encoding="utf-8"))

elif page == "Script Editor":
    files = scripts()
    sel = st.selectbox("Script", files, format_func=lambda p: p.stem)
    if sel:
        raw = st.text_area("JSON", sel.read_text(encoding="utf-8"), height=500)
        if st.button("Validate & save"):
            try:
                json.loads(raw)
                sel.write_text(raw, encoding="utf-8")
                s = load_script(sel)
                st.success("Saved. " + (f"{len(s.warnings)} warnings" if s.warnings else "No warnings"))
                for w in s.warnings:
                    st.warning(w)
            except (json.JSONDecodeError, ScriptError) as e:
                st.error(str(e))

elif page == "Voice":
    from automation.voice.tts import VoiceUnavailable, available_engine, synthesize
    try:
        eng = available_engine()
        st.info(f"Active engine: {eng}" + (" (test quality only)" if eng == "espeak-ng" else ""))
    except VoiceUnavailable as e:
        st.error(str(e))
        eng = None
    txt = st.text_area("Text", "Each pod holds around thirty to forty beans.")
    if eng and st.button("Speak"):
        out = synthesize(txt, ROOT / "production" / "audio" / "dashboard_test.wav")
        st.audio(str(out))

elif page == "Visual Library":
    st.write("Put Flow clips / licensed stock in production/images/<script-id>/ and set each scene's "
             "`media` path in the Script Editor. Record every stock file in docs/ASSET_LICENSES.md.")
    for p in sorted((ROOT / "production" / "images").rglob("*")):
        if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg"}:
            st.image(str(p), caption=str(p.relative_to(ROOT)), width=220)
        elif p.is_file() and p.suffix.lower() in {".mp4", ".mov", ".webm"}:
            st.video(str(p))

elif page == "Produce Video":
    st.subheader("Create a video")
    topics = sorted({p.stem.rsplit("-", 1)[0] for p in scripts() if p.stem.endswith(("-short", "-documentary"))})
    topic = st.selectbox("Topic", topics)
    c1, c2 = st.columns(2)
    from automation.pipeline import run_job

    def produce(sid: str):
        if not (ROOT / "content" / "scripts" / f"{sid}.json").exists():
            st.error(f"{sid}.json not found in content/scripts")
            return
        with st.spinner(f"Rendering {sid}... (a documentary can take 10+ minutes)"):
            try:
                job = run_job(sid, force=True)
                st.json({k: v["status"] for k, v in job["steps"].items()})
                st.success("Ready for review" if job.get("ready_for_review") else "QC failed - see Preview & QC")
            except Exception as e:  # noqa: BLE001
                st.error(f"Failed: {e}")

    with c1:
        st.markdown("**YouTube Short**  \n9:16 · 1080x1920 · 30-60 s · key stages")
        if st.button("Create YouTube Short", type="primary") and topic:
            produce(f"{topic}-short")
    with c2:
        st.markdown("**YouTube Documentary**  \n16:9 · 1920x1080 · 5-10 min · every stage")
        if st.button("Create YouTube Documentary", type="primary") and topic:
            produce(f"{topic}-documentary")
    st.caption("Both formats come from the same research file (research/topics/<topic>.json) and continuity "
               "bible, with separate scripts, framing, pacing and narration.")

elif page == "Thumbnails":
    sel = st.selectbox("Script", scripts(), format_func=lambda p: p.stem)
    tdir = ROOT / "production" / "thumbnails" / sel.stem if sel else None
    meta = read_json(tdir / "thumbnails.json") if tdir else None
    if meta:
        cols = st.columns(3)
        for c, f in zip(cols, meta["concepts"]):
            c.image(str(ROOT / f))
            if c.button(f"Use {Path(f).stem}", key=f):
                meta["chosen"] = f
                (tdir / "thumbnails.json").write_text(json.dumps(meta, indent=2))
                st.success(f"Chosen {f}")

elif page == "SEO":
    sel = st.selectbox("Script", scripts(), format_func=lambda p: p.stem)
    sp = ROOT / "content" / "seo" / f"{sel.stem}.json" if sel else None
    if sp and sp.exists():
        raw = st.text_area("Metadata JSON", sp.read_text(encoding="utf-8"), height=500)
        if st.button("Save metadata"):
            json.loads(raw)
            sp.write_text(raw, encoding="utf-8")
            st.success("Saved")

elif page == "Preview & QC":
    sel = st.selectbox("Script", scripts(), format_func=lambda p: p.stem)
    man = read_json(ROOT / "production" / "renders" / sel.stem / "manifest.json") if sel else None
    if man:
        st.video(str(ROOT / man["final"]))
        qc = read_json(ROOT / "production" / "renders" / sel.stem / "qc.json")
        if qc:
            st.subheader("QC: " + ("PASSED" if qc["passed"] else "FAILED"))
            st.dataframe(qc["results"], width="stretch")

elif page == "Publishing Approval":
    from automation.youtube.upload import NotApproved, approve
    sel = st.selectbox("Script", scripts(), format_func=lambda p: p.stem)
    who = st.text_input("Approved by")
    when = st.text_input("Publish at (local, YYYY-MM-DD HH:MM) - blank = upload as private")
    privacy = st.selectbox("Privacy", ["private", "unlisted", "public"])
    st.warning("Approving lets the Upload page send this video to YouTube.")
    if st.button("I reviewed this video - approve") and who:
        try:
            st.success(str(approve(sel.stem, who, when or None, privacy)))
        except NotApproved as e:
            st.error(str(e))

elif page == "YouTube Upload":
    from automation.youtube.upload import NotApproved, upload
    sel = st.selectbox("Script", scripts(), format_func=lambda p: p.stem)
    st.caption("Uses the official YouTube Data API (free quota ~6 uploads/day). Needs secrets/client_secret.json.")
    if st.button("Upload approved video"):
        try:
            st.json(upload(sel.stem))
        except (NotApproved, FileNotFoundError) as e:
            st.error(str(e))

elif page == "Analytics":
    reports = sorted((ROOT / "docs" / "reports").glob("weekly_*.md")) if (ROOT / "docs" / "reports").exists() else []
    if st.button("Fetch this week's report (YouTube Analytics API)"):
        from automation.analytics.report import weekly
        try:
            weekly()
            st.success("Done")
        except Exception as e:  # noqa: BLE001
            st.error(str(e))
    for r in reversed(reports):
        st.markdown(r.read_text(encoding="utf-8"))

elif page == "Settings":
    for name in ["brand", "voice", "video", "automation"]:
        with st.expander(name):
            st.json(load_config(name))

elif page == "Logs":
    log = ROOT / "logs" / "madefrom.log"
    if log.exists():
        st.code("\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-300:]))
