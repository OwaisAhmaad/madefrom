# MadeFrom Studio

**Everything has a beginning.** A zero-budget production studio for MadeFrom, a YouTube channel about how everyday products are made.

It turns a researched script into a finished video: voiceover, scene clips, captions, sound, watermark, thumbnails, SEO metadata and quality checks. An upload only happens after you approve it.

![banner](assets/branding/youtube_banner_2560x1440.png)

## Quick start (Windows)

```powershell
git clone https://github.com/OwaisAhmaad/madefrom
cd madefrom
powershell -ExecutionPolicy Bypass -File scripts\pc_audit.ps1      # read-only report -> docs\PC_AUDIT_REPORT.md
powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1  # asks before installing each free tool
.\.venv\Scripts\python -m automation.cli produce day01-chocolate    # render the sample Short
.\.venv\Scripts\streamlit run dashboard\app.py                      # open the studio dashboard
```

Roman Urdu mein: pehle `pc_audit.ps1` chalao (ye kuch install nahi karta, sirf report banata hai). Phir `setup_windows.ps1` chalao, ye har tool install karne se pehle poochega. Phir dashboard kholo aur wahan se sab kaam karo.

## Two formats from one topic

| | YouTube Short | YouTube Documentary |
| --- | --- | --- |
| Command | `python -m automation.cli create-short chocolate` | `python -m automation.cli create-documentary chocolate` |
| Script | `content/scripts/chocolate-short.json` | `content/scripts/chocolate-documentary.json` |
| Frame | 9:16, 1080x1920, vertical compositions | 16:9, 1920x1080, wide framing |
| Length | 30-60 s | 5-10 min |
| Stages | Key stages, in order (labelled as key stages) | Every stage in `research/topics/chocolate.json` |

Both share one research file (stages, sources, accuracy notes) and one visual continuity bible. Each has its own timeline, narration, framing and pacing; nothing is cropped from the other format. `create-both chocolate` renders both.

Continuity rules are enforced before rendering: stages must follow the researched manufacturing order, each scene's start and end material must match its stage, and a documentary must show every important stage with each scene starting from the previous scene's material.

## How a video is made

```
script JSON -> voice (Piper) -> scene clips (your Flow clips / licensed stock / images)
  -> captions (from the script) -> sfx + music + loudness -> watermark -> final MP4
  -> 3 thumbnails -> SEO metadata -> QC -> YOUR APPROVAL -> YouTube API upload (scheduled)
```

| Command | What it does |
| --- | --- |
| `python -m automation.cli brand` | Rebuild logo, banner, profile picture, watermark, covers, end cards |
| `python -m automation.cli sfx` | Generate original sound effects and an ambient music bed (no licenses needed) |
| `python -m automation.cli voice-download` | Download the Piper voice to `models/piper/` |
| `python -m automation.cli voice-test` | Render the same line with every downloaded voice to compare |
| `python -m automation.cli produce <id>` | Full production run with retries and resume |
| `python -m automation.cli approve <id> --by Owais --at "2026-12-10 06:00"` | Record your approval (QC must pass) |
| `python -m automation.cli upload <id>` | Upload with the official API (only if approved) |
| `python -m automation.cli report` | Weekly analytics from the YouTube Analytics API |

## Adding real visuals to a script

Each scene in `content/scripts/<id>.json` has a `prompt` for Google Flow and a `media` field. Generate the clip, save it to `production/images/<id>/`, then set `media` to that path and `media_type` to one of `ai_reconstruction`, `stock_illustrative`, `actual_footage` or `procedural`. Use `procedural:<animation>` (hook_snap, pod_tree, pod_open, ferment, drying, roasting, winnow_grind, conche, mold_pour) for built-in animated graphics. Scenes without media render as red **PLACEHOLDER** cards, and QC will not pass until every scene has real media.

## Project map

| Folder | Contents |
| --- | --- |
| `config/` | brand, voice, video and automation settings |
| `assets/` | branding kit, fonts (Montserrat, OFL), sound effects, music |
| `content/` | scripts, 30-day calendar, 90-day roadmap, SEO metadata, approvals |
| `automation/` | pipeline code: voice, visuals, editing, subtitles, thumbnails, seo, youtube, analytics |
| `dashboard/` | Streamlit control panel |
| `production/`, `output/` | working files and final videos (not committed) |
| `docs/` | setup, workflow, licenses, status and limitations |

Read [docs/STATUS.md](docs/STATUS.md) for what is tested, what is not, and the honest limits of a $0 setup.
