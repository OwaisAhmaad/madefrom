"""Job runner: runs the production steps for one script, records progress in
production/renders/<id>/job.json, retries failed steps, and resumes after an
interruption. A failed step stops the job loudly; nothing is skipped silently.
"""
from __future__ import annotations

import json
import time
import traceback
from datetime import datetime

from automation.common import ROOT, get_logger, load_config

log = get_logger("pipeline")
STEPS = ["validate", "render", "thumbnails", "seo", "qc"]


def _job_path(vid: str):
    p = ROOT / "production" / "renders" / vid / "job.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def load_job(vid: str) -> dict:
    p = _job_path(vid)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"id": vid, "steps": {s: {"status": "pending"} for s in STEPS}, "created": datetime.now().isoformat()}


def save_job(job: dict) -> None:
    job["updated"] = datetime.now().isoformat(timespec="seconds")
    _job_path(job["id"]).write_text(json.dumps(job, indent=2, default=str), encoding="utf-8")


def run_job(script_id: str, force: bool = False, engine: str | None = None) -> dict:
    from automation.editing import qc as qc_mod
    from automation.editing.render import render
    from automation.scripts.schema import load_script
    from automation.seo import seo as seo_mod
    from automation.thumbnails import thumb

    retries = load_config("automation")["max_retries_per_step"]
    script = load_script(script_id)
    job = load_job(script.id)
    if force:
        job["steps"] = {s: {"status": "pending"} for s in STEPS}
    ctx: dict = {}
    manifest_p = ROOT / "production" / "renders" / script.id / "manifest.json"
    if manifest_p.exists():
        ctx["manifest"] = json.loads(manifest_p.read_text())

    def step_validate():
        return {"warnings": script.warnings}

    def step_render():
        ctx["manifest"] = render(script, engine=engine)
        return ctx["manifest"]

    def step_thumbs():
        product = script.data["topic"].lower().replace("how ", "").split(" is ")[0].split(" are ")[0]
        files = thumb.generate(script, script.data.get("raw_material", "raw material"), product)
        return {"files": [str(f) for f in files]}

    def step_seo():
        return seo_mod.generate(script, ctx.get("manifest", {}).get("scene_durations"))

    def step_qc():
        return qc_mod.check(script, ctx["manifest"])

    fns = {"validate": step_validate, "render": step_render, "thumbnails": step_thumbs, "seo": step_seo, "qc": step_qc}
    for name in STEPS:
        st = job["steps"][name]
        if st["status"] == "done" and name != "qc":
            log.info("step %s already done, skipping (use --force to redo)", name)
            continue
        for attempt in range(1, retries + 2):
            st.update(status="running", attempt=attempt, started=datetime.now().isoformat(timespec="seconds"))
            save_job(job)
            t0 = time.time()
            try:
                out = fns[name]()
                st.update(status="done", seconds=round(time.time() - t0, 1))
                if name == "qc":
                    st["passed"] = out["passed"]
                if name == "validate":
                    st["warnings"] = out["warnings"]
                save_job(job)
                break
            except Exception as e:  # noqa: BLE001
                st.update(status="failed", error=str(e), trace=traceback.format_exc()[-2000:])
                save_job(job)
                log.error("step %s failed (attempt %s): %s", name, attempt, e)
                if attempt > retries:
                    raise RuntimeError(f"step '{name}' failed after {attempt} attempts: {e}") from e
    job["ready_for_review"] = job["steps"]["qc"].get("passed", False)
    save_job(job)
    return job
