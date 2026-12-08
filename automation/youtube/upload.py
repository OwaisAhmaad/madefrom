"""Official YouTube Data API v3 upload with an approval gate.

Setup (free): Google Cloud project -> enable "YouTube Data API v3" -> OAuth
client ID (Desktop app) -> save as secrets/client_secret.json. Default quota is
10,000 units/day; one upload costs ~1,600 units, so about 6 uploads a day.

Nothing is uploaded unless content/approvals/<id>.json says approved: true.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from automation.common import ROOT, get_logger, load_config

log = get_logger("youtube")
SECRETS = ROOT / "secrets"
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]
APPROVALS = ROOT / "content" / "approvals"


class NotApproved(PermissionError):
    pass


def approve(video_id: str, approver: str, publish_at_local: str | None = None, privacy: str | None = None) -> Path:
    """Record an explicit human approval. publish_at_local like '2026-12-10 06:00'."""
    qc = ROOT / "production" / "renders" / video_id / "qc.json"
    if not qc.exists() or not json.loads(qc.read_text())["passed"]:
        raise NotApproved(f"{video_id}: QC has not passed; fix the failures in {qc} first")
    APPROVALS.mkdir(parents=True, exist_ok=True)
    rec = {"id": video_id, "approved": True, "by": approver,
           "at": datetime.now().isoformat(timespec="seconds"),
           "publish_at_local": publish_at_local, "privacy": privacy or load_config("automation")["default_privacy"]}
    p = APPROVALS / f"{video_id}.json"
    p.write_text(json.dumps(rec, indent=2), encoding="utf-8")
    log.info("approved %s by %s", video_id, approver)
    return p


def _require_approval(video_id: str) -> dict:
    p = APPROVALS / f"{video_id}.json"
    if not p.exists():
        raise NotApproved(f"{video_id} has no approval record. Approve it in the dashboard first.")
    rec = json.loads(p.read_text())
    if not rec.get("approved"):
        raise NotApproved(f"{video_id} approval is not set to true")
    return rec


def get_service(api: str = "youtube", version: str = "v3"):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    SECRETS.mkdir(exist_ok=True)
    token = SECRETS / "token.json"
    creds = Credentials.from_authorized_user_file(str(token), SCOPES) if token.exists() else None
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            client = SECRETS / "client_secret.json"
            if not client.exists():
                raise FileNotFoundError("secrets/client_secret.json missing - see docs/YOUTUBE_API_SETUP.md")
            creds = InstalledAppFlow.from_client_secrets_file(str(client), SCOPES).run_local_server(port=0)
        token.write_text(creds.to_json(), encoding="utf-8")
    return build(api, version, credentials=creds)


def upload(video_id: str) -> dict:
    rec = _require_approval(video_id)
    from googleapiclient.http import MediaFileUpload

    auto = load_config("automation")
    meta = json.loads((ROOT / "content" / "seo" / f"{video_id}.json").read_text(encoding="utf-8"))
    manifest = json.loads((ROOT / "production" / "renders" / video_id / "manifest.json").read_text())
    video_file = ROOT / manifest["final"]
    status = {"privacyStatus": rec["privacy"], "selfDeclaredMadeForKids": auto["made_for_kids"],
              # realistic AI reconstructions need YouTube's altered/synthetic disclosure
              "containsSyntheticMedia": bool(meta.get("ai_disclosure", auto["contains_synthetic_media"]))}
    if rec.get("publish_at_local"):
        local = datetime.strptime(rec["publish_at_local"], "%Y-%m-%d %H:%M").replace(
            tzinfo=ZoneInfo(auto["publish_timezone"]))
        status["privacyStatus"] = "private"  # required for scheduled publishing
        status["publishAt"] = local.astimezone(ZoneInfo("UTC")).isoformat().replace("+00:00", "Z")
    body = {
        "snippet": {"title": meta["title"], "description": meta["description"], "tags": meta["tags"],
                    "categoryId": auto["youtube_category_id"], "defaultLanguage": "en",
                    "defaultAudioLanguage": "en"},
        "status": status,
    }
    yt = get_service()
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(video_file), chunksize=8 * 1024 * 1024, resumable=True))
    resp = None
    while resp is None:
        st, resp = req.next_chunk()
        if st:
            log.info("upload %s: %d%%", video_id, int(st.progress() * 100))
    yt_id = resp["id"]
    log.info("uploaded %s -> https://youtu.be/%s", video_id, yt_id)
    thumbs = sorted((ROOT / "production" / "thumbnails" / video_id).glob("thumb_*.*"))
    chosen = json.loads((ROOT / "production" / "thumbnails" / video_id / "thumbnails.json").read_text()).get("chosen") \
        if (ROOT / "production" / "thumbnails" / video_id / "thumbnails.json").exists() else None
    thumb = ROOT / chosen if chosen else next((t for t in thumbs if t.suffix in (".png", ".jpg")), None)
    if thumb and not manifest["final"].startswith("output/shorts"):
        yt.thumbnails().set(videoId=yt_id, media_body=MediaFileUpload(str(thumb))).execute()
    if meta.get("playlist"):
        _add_to_playlist(yt, yt_id, meta["playlist"])
    result = {"local_id": video_id, "youtube_id": yt_id, "url": f"https://youtu.be/{yt_id}", "status": status}
    (ROOT / "logs" / f"upload_{video_id}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def _add_to_playlist(yt, yt_id: str, title: str) -> None:
    pid = None
    page = yt.playlists().list(part="snippet", mine=True, maxResults=50).execute()
    for pl in page.get("items", []):
        if pl["snippet"]["title"] == title:
            pid = pl["id"]
    if not pid:
        pid = yt.playlists().insert(part="snippet,status", body={
            "snippet": {"title": title}, "status": {"privacyStatus": "public"}}).execute()["id"]
    yt.playlistItems().insert(part="snippet", body={"snippet": {
        "playlistId": pid, "resourceId": {"kind": "youtube#video", "videoId": yt_id}}}).execute()


def upload_status(youtube_id: str) -> dict:
    yt = get_service()
    r = yt.videos().list(part="status,processingDetails", id=youtube_id).execute()
    return r["items"][0] if r.get("items") else {}
