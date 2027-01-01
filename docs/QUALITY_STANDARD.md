# MadeFrom quality standard (every video + Short)

## 1. Research first (trust)
- Every factual claim (temperatures, speeds, steps, numbers) backed by at least 2 reputable sources:
  manufacturer sites, universities, government/standards bodies, Britannica, peer-reviewed or trade publications.
- No invented numbers. If sources disagree, say "about" / give a range.
- Sources listed in the description ("Sources:"), with names of real pages actually read.
- AI visuals disclosed via YouTube's "altered content" setting (when realistic) + one line in the description.
  No on-screen "AI-generated" tag (owner's choice); set `"show_visual_tag": true` in a plan only if ever needed.

## 2. Script for retention
- Hook in the first 3 seconds: the most surprising fact or the finished product ("This started as sand.").
- Open a question early, answer it near the end (curiosity loop).
- One real fact with a number every 10-15 s, shown on screen as a fact card.
- No filler intros. End: subscribe + bell card (mandatory).

## 3. Editing (pro pipeline: automation/editing/pro.py, on by default)
- Broadcast voice chain, cinematic grade (LUT + sharpen + vignette + grain), loudness -14 to -16 LUFS.
- Pattern interrupt every 5-8 s: cut, zoom punch-in, fact card, or angle change.
- Burned-in highlighted subtitles, safe margins for Shorts UI.
- Stabilize shaky footage (vidstab); music under voice with ducking.
- Long videos: chapters (each >= 10 s). Shorts: 30-58 s, loop-friendly ending.

## 4. Packaging
- Title < 60 chars, keyword early, curiosity/outcome, no false claims.
- Thumbnail: one big subject, 2-3 big words, high contrast, readable on a phone.
- Description: keyword in first line, facts summary, disclosure, sources, subscribe line, 2-3 hashtags.
- Add to the right playlist(s) (content/playlists.json).

## 5. After upload
- Check visibility is Public (Studio Draft quirk).
- After 48-72 h check CTR/retention; swap thumbnail/title if CTR < 4%.
