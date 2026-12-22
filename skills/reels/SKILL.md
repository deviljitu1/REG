---
name: reels
description: "Make on-brand 9:16 Reels for any business with zero paid APIs using local FFmpeg/FFprobe raw or stock footage editing, code motion overlays, Instagram safe-zone checks, and 4:5 grid covers."
---

# Reels: Local No-API Video Editing & Code Motion Reels

Builds **9:16 (`1080x1920`, 30 fps) Instagram Reels** plus matching **4:5 (`1080x1350`) profile grid covers** for any brand in `BRANDS/<SLUG>/` using **100% local deterministic tools** (FFmpeg, FFprobe, Python + Pillow overlays, and optionally the bundled Remotion renderer in `../reg/renderer/`). **No external or paid video/audio APIs are used.**

`<skill>` is this folder; `<reg>` is the `reg` skill folder beside it. Run commands from the owner's workspace (the folder holding `BRANDS/`).

## 1. Brand Gate & Rules (Every Reel)

1. **Load brand:** `python <reg>/scripts/brand.py show <brand>`. Run REG [brand setup](../reg/references/brand-setup.md) first if missing.
2. **Copy & fact check:** Every clip `headline`, `subtext`, `cover` text, and Instagram `caption` passes `<reg>/scripts/copy_lint.py` (no banned claims, no unapproved amounts, no `!` on video/cover art, no em dashes, no Title Case headlines) and REG [fact-check](../reg/references/fact-check.md).
3. **Calendar & feed role alignment:** If started from a calendar slot (`content_calendar.py new-post <brand> <slot> "<title>"`), `reels.py check-brief` reads that slot automatically; otherwise pick `feed_theme.py next <brand>` for the matching `4:5` profile grid cover.
4. **Clean-room & footage honesty:** Never steal third-party watermarked reels/celebrity clips. Use the brand's own `Research/media/` footage first, or commercial-safe local stock clips/audio with licenses logged in `Research/media/stock-licenses.md`. Never draw the logo with AI — composite `Brand/logos/` directly.

## 2. Two Zero-API Modes (Pick Before Editing)

1. **Footage Edit (`footage-edit`, FFmpeg + Pillow overlays):** Trims and crops real `.MOV`/`.mp4` footage from `BRANDS/<SLUG>/Research/media/` to `1080x1920`, applies optional `.cube` color grading, adds brand-font text overlays strictly inside **Instagram UI safe zones**, mixes loudness-normalized local music (`-14 LUFS`), and appends a clean brand-logo end-card.
2. **Code Motion / Hybrid (`code-motion` / `hybrid`, Remotion + FFmpeg):** Renders kinetic typography, product photos, or UI slides programmatically in `9:16` using the local Remotion renderer (`../reg/renderer/`) when a brand lacks video footage or needs motion overlays on top of edited footage. See [reel workflow](references/reel-workflow.md).

## 3. Workflow

1. **Inspect local footage first (do not guess clip contents):**
   ```sh
   python <skill>/scripts/reels.py inspect-footage <brand>
   ```
   Reviews resolutions, durations, fps, rotation, and audio in `BRANDS/<SLUG>/Research/media/` and builds `BRANDS/<SLUG>/Research/footage-contact-sheet.jpg` + `Research/footage-audit.md`.
2. **Research hooks & licensing:** See [footage and research](references/footage-and-research.md). Keep timing/trend research and license URLs in `Research/` — never on video frames.
3. **Create post folder & write brief:** Start with `content_calendar.py new-post` (if from a calendar) or `post_folders.py new <brand> "<reel-slug>"`, then write `BRANDS/<SLUG>/Building/<reel-slug>/reel-brief.json` matching [reel brief schema](references/reel-brief-schema.json), plus `caption.txt` and `review.md`.
4. **Lint & render locally (`1080x1920` `.mp4` + `1080x1350` grid `cover-v1.png`):**
   ```sh
   python <skill>/scripts/reels.py check-brief BRANDS/<SLUG>/Building/<reel-slug>/reel-brief.json
   python <skill>/scripts/reels.py render BRANDS/<SLUG>/Building/<reel-slug>/reel-brief.json
   ```
5. **Inspect Safe Zones & Output:**
   ```sh
   python <skill>/scripts/reels.py check-export BRANDS/<SLUG>/Building/<reel-slug>/reel-v1.mp4
   ```
   Inspect `safe-zone-review.jpg` visually at phone size (confirm top `14%`, bottom `32%`, and right `12%` Instagram UI zones stay clear of headlines, prices, and logos) and check `cover-v1.png`.
6. **Approve (only after owner confirms):**
   ```sh
   python <skill>/scripts/reels.py approve <brand> <reel-slug>
   python <reg>/scripts/brand.py check <brand>
   ```

## 4. Folder Hygiene & Git Privacy

- Everything stays strictly inside `BRANDS/<SLUG>/` (`Research/media/` for raw/stock clips and audio, `Building/<reel-slug>/` for briefs/renders/review sheets, `Output/<reel-slug>/` for approved finals + `feed-log.json`).
- **Keep owner brands local:** Never copy client videos, logos, or `BRANDS/` data into `skills/`, and never stage or push `BRANDS/` to GitHub.
