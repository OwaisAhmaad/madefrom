# MadeFrom autopilot (free, runs on GitHub)

One job file = one long video + Shorts + thumbnails + description, rendered on GitHub Actions
(free and unlimited for this public repo). Your PC and Claude's browser are not needed.

## How a video is made
1. Claude writes `jobs/<id>.json` (narration per scene + stock-footage search words, or own/AI clip paths).
2. Pushing it to `jobs/` starts the `produce` workflow: stock clips are downloaded (Pexels/Pixabay),
   narration is voiced (Kokoro), scenes are cut to the narration, subtitles/music/thumbnails are added.
3. The files appear under **Releases → "Review: <id>"**. Watch them.
4. Approve → Claude sets `"publish": true` in the job and pushes → the workflow uploads to YouTube
   (with AI-content flag when AI clips are used) and writes the links to `content/published/<id>.json`.

Long videos: scene length follows the narration, so 25–30 scenes ≈ 5–6 minutes.

## One-time setup (about 15 minutes, all free)
Add these in GitHub → OwaisAhmaad/madefrom → Settings → Secrets and variables → Actions → New repository secret.
Never paste the values into a chat.

| Secret | Where to get it |
|---|---|
| `PEXELS_API_KEY` | pexels.com/api → sign up free → "Your API Key" |
| `PIXABAY_API_KEY` | pixabay.com/api/docs → sign up free → key shown on that page (optional backup source) |
| `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` | run `scripts/get_youtube_token.py` once on your PC (steps at the top of that file) |

Only the Pexels key is needed for review builds; the YouTube secrets are needed only for automatic upload.
YouTube API quota is free: ~1,600 units per upload of 10,000/day (about 6 uploads a day).
