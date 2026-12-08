"""Weekly analytics report from the official YouTube Analytics API (real data only)."""
from __future__ import annotations

import json
from datetime import date, timedelta

from automation.common import ROOT, get_logger
from automation.youtube.upload import get_service

log = get_logger("analytics")
METRICS = "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,likes,comments,shares"


def weekly(days: int = 7) -> dict:
    yta = get_service("youtubeAnalytics", "v2")
    end = date.today()
    start = end - timedelta(days=days)
    common = dict(ids="channel==MINE", startDate=start.isoformat(), endDate=end.isoformat())
    totals = yta.reports().query(metrics=METRICS, **common).execute()
    top = yta.reports().query(metrics=METRICS, dimensions="video", sort="-views", maxResults=10, **common).execute()
    sources = yta.reports().query(metrics="views", dimensions="insightTrafficSourceType", sort="-views", **common).execute()
    report = {"period": [start.isoformat(), end.isoformat()], "totals": totals, "top_videos": top,
              "traffic_sources": sources}
    out = ROOT / "logs" / f"analytics_{end.isoformat()}.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    md = [f"# MadeFrom weekly report {start} to {end}", ""]
    hdr = [h["name"] for h in totals.get("columnHeaders", [])]
    for row in totals.get("rows", []):
        md += [f"- {k}: {v}" for k, v in zip(hdr, row)]
    md += ["", "## Top videos (by views)", ""]
    th = [h["name"] for h in top.get("columnHeaders", [])]
    md.append("| " + " | ".join(th) + " |")
    md.append("|" + "---|" * len(th))
    for row in top.get("rows", []):
        md.append("| " + " | ".join(str(x) for x in row) + " |")
    (ROOT / "docs" / "reports").mkdir(parents=True, exist_ok=True)
    (ROOT / "docs" / "reports" / f"weekly_{end.isoformat()}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    log.info("analytics report written")
    return report
