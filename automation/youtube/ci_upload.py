"""Upload a finished job (output/jobs/<id>/result.json) from GitHub Actions.

Credentials come only from environment variables set as GitHub repository secrets:
  YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN   (create once with scripts/get_youtube_token.py)
Nothing is uploaded unless the job file says "publish": true (set only after Owais approves the review build).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from automation.common import ROOT, get_logger

log = get_logger("ci-upload")


def service():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
                        client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token",
                        scopes=["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube"])
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def upload_job(job_id: str) -> dict:
    from googleapiclient.http import MediaFileUpload

    res = json.loads((ROOT / "output" / "jobs" / job_id / "result.json").read_text(encoding="utf-8"))
    if not res.get("publish"):
        log.info("%s: publish is false; review build only, nothing uploaded", job_id)
        return {}
    yt, links = service(), {}
    for key, v in res["videos"].items():
        body = {"snippet": {"title": v["title"], "description": v["description"], "tags": v["tags"], "categoryId": "27",
                            "defaultLanguage": "en", "defaultAudioLanguage": "en"},
                "status": {"privacyStatus": res.get("privacy", "public"), "selfDeclaredMadeForKids": False,
                           "containsSyntheticMedia": bool(res.get("ai_visuals"))}}
        req = yt.videos().insert(part="snippet,status", body=body,
                                 media_body=MediaFileUpload(str(ROOT / v["file"]), chunksize=8 << 20, resumable=True))
        resp = None
        while resp is None:
            _, resp = req.next_chunk()
        vid = resp["id"]
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(ROOT / v["thumb"]))).execute()
        except Exception as e:  # noqa: BLE001 - custom thumbnails need a verified channel; the upload still counts
            log.warning("thumbnail for %s not set: %s", vid, e)
        links[key] = f"https://youtu.be/{vid}" if key == "long" else f"https://youtube.com/shorts/{vid}"
        log.info("uploaded %s -> %s", key, links[key])
    out = ROOT / "content" / "published" / f"{job_id}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(links, indent=1), encoding="utf-8")
    return links


if __name__ == "__main__":
    print(json.dumps(upload_job(sys.argv[1]), indent=1))
