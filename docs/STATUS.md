# Status, limitations and handover

Last updated: 2026-12-08. Built and tested in a Linux sandbox; not yet run on Owais's Windows PC.

## Tested and working (sandbox)

| Feature | Result |
| --- | --- |
| Brand kit (logo SVG/PNG, banner 2560x1440, profile 800x800, watermark, covers, end cards) | Generated and visually checked |
| Script schema + validation (sources, durations, media types, 60 s Shorts limit) | 8 pytest tests pass |
| Original SFX + ambient music bed (FFmpeg synthesis) | Generated |
| Scene rendering (video, image Ken Burns, placeholder cards, on-screen text) | Placeholder + image paths tested; video-clip path written, not yet tested with a real Flow clip |
| Voice per scene, scene length stretched to fit speech | Tested with espeak-ng only |
| Captions SRT + styled ASS, burned in with brand font | Tested |
| Audio mix: narration + sfx + ducked music, loudness normalised | Tested (-1.7 dB peak) |
| Final render 1080x1920 H.264/AAC 30 fps | Tested: 53.4 s sample |
| 3 thumbnail concepts + SVG + metadata | Tested (without subject photos) |
| SEO metadata + social captions | Tested |
| QC (18 checks) | Tested: correctly blocks the sample |
| Job runner with retries and resume | Tested |
| Dashboard | Starts and loads; pages that need YouTube credentials not tested |

## Written but not tested

- Piper voice: the sandbox cannot reach Hugging Face to download a voice. Run `voice-download` and `voice-test` on your PC.
- YouTube upload, scheduling, playlists, thumbnails and analytics: need your Google Cloud OAuth client (docs/YOUTUBE_API_SETUP.md).
- `pc_audit.ps1` and `setup_windows.ps1`: written for Windows 10/11, not yet run on your PC.
- faster-whisper alignment (optional).

## Why the sample video cannot be published

QC fails on purpose because it uses placeholder cards instead of real clips, the espeak-ng test voice instead of Piper, and two facts in the script still marked for verification.

## Honest limits of $0

- Free local tools cannot generate cinematic factory video. Your options: Google Flow's free daily credits (manual, about 1-2 good clips a day), your own phone footage, licensed free stock (Pexels/Pixabay), or procedural graphics. A local image model needs an NVIDIA GPU (see the PC audit).
- Piper sounds good for a free voice but is not a human narrator. Test it with `voice-test` before choosing.
- YouTube API free quota allows about 6 uploads per day (each upload costs ~1,600 of 10,000 daily units).
- TikTok, Instagram and Facebook posting APIs need app review; use the manual export (captions are in `content/seo/<id>.json`).
- Scripts are written by you with Claude in chat; the studio has no paid LLM API inside it.

## Next steps

1. Run `scripts\pc_audit.ps1` and share `docs\PC_AUDIT_REPORT.md`.
2. Run `scripts\setup_windows.ps1`, then `voice-test`, and pick a voice.
3. Make the 9 chocolate clips in Google Flow using the prompts in the script, set each `media` path, and re-run `produce`.
4. Set up the YouTube API (docs/YOUTUBE_API_SETUP.md), approve, and upload the first Short as private to check it.
