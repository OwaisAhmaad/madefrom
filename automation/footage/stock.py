"""Free licensed stock footage: Pexels and Pixabay video APIs (both free, commercial use allowed).

Keys come from environment variables (never from files in the repo):
  PEXELS_API_KEY   https://www.pexels.com/api/   (free account -> "Your API key")
  PIXABAY_API_KEY  https://pixabay.com/api/docs/ (free account -> key shown on the docs page)

Every downloaded clip is written to content/licenses/<job>.json (source, author, page URL, license),
so the description can credit it and the licenses register stays complete.
"""
from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

from automation.common import ROOT, get_logger

log = get_logger("stock")
UA = {"User-Agent": "MadeFrom/1.0 (+https://github.com/OwaisAhmaad/madefrom)"}


def _get(url: str, headers: dict | None = None) -> dict:
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def _download(url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r, open(dest, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    return dest


def _pexels(query: str, orientation: str) -> list[dict]:
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        return []
    q = urllib.parse.urlencode({"query": query, "orientation": orientation, "per_page": 20, "size": "medium"})
    out = []
    for v in _get(f"https://api.pexels.com/videos/search?{q}", {"Authorization": key}).get("videos", []):
        files = [f for f in v["video_files"] if f.get("file_type") == "video/mp4" and f.get("width")]
        # prefer 1920 wide, else the closest >= 1280, never above 1920 (saves bandwidth, same final quality)
        files.sort(key=lambda f: (abs(min(f["width"], f["height"]) - 1080), -f["width"]))
        if not files or min(files[0]["width"], files[0]["height"]) < 720:
            continue
        out.append({"source": "pexels", "id": f"pexels-{v['id']}", "url": files[0]["link"], "duration": v["duration"],
                    "page": v["url"], "author": v["user"]["name"], "license": "Pexels License (free to use)"})
    return out


def _pixabay(query: str, orientation: str) -> list[dict]:
    key = os.environ.get("PIXABAY_API_KEY")
    if not key:
        return []
    q = urllib.parse.urlencode({"key": key, "q": query, "per_page": 30, "safesearch": "true"})
    out = []
    for h in _get(f"https://pixabay.com/api/videos/?{q}").get("hits", []):
        v = h["videos"].get("large") or h["videos"].get("medium")
        if not v or not v.get("url") or v.get("height", 0) < 720:
            continue
        if orientation == "landscape" and v["width"] < v["height"]:
            continue
        out.append({"source": "pixabay", "id": f"pixabay-{h['id']}", "url": v["url"], "duration": h["duration"],
                    "page": h["pageURL"], "author": h["user"], "license": "Pixabay Content License (free to use)"})
    return out


def fetch(job_id: str, queries: list[str], need_seconds: float, used: set[str],
          orientation: str = "landscape", max_clips: int = 3) -> list[tuple[Path, dict]]:
    """Download clips for one scene until they cover need_seconds (or max_clips). Skips clips already used."""
    got, total = [], 0.0
    for q in queries:
        for search in (_pexels, _pixabay):
            try:
                hits = search(q, orientation)
            except Exception as e:  # noqa: BLE001 - one provider failing must not stop the job
                log.warning("%s search failed for %r: %s", search.__name__, q, e)
                continue
            for h in hits:
                if h["id"] in used or h["duration"] < 4:
                    continue
                dest = ROOT / "production" / "footage" / job_id / "stock" / f"{h['id']}.mp4"
                if not dest.exists():
                    _download(h["url"], dest)
                used.add(h["id"])
                got.append((dest, {**h, "query": q}))
                total += min(h["duration"], 12)
                if total >= need_seconds or len(got) >= max_clips:
                    return got
    if not got:
        raise RuntimeError(f"no stock footage found for {queries} (are PEXELS_API_KEY / PIXABAY_API_KEY set?)")
    return got


def record_licenses(job_id: str, items: list[dict]) -> Path:
    p = ROOT / "content" / "licenses" / f"{job_id}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(items, indent=1), encoding="utf-8")
    return p
