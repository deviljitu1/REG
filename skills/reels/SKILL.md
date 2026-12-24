---
name: reels
description: "Make on-brand 9:16 Reels and short videos for any business under REG brand folder hygiene: FFmpeg footage editing, Remotion code motion, copy-a-reference style cloning, story shorts, pre-render photo checks, sound/LUFS checks, safe-zone verification, and 4:5 profile grid covers."
---

# Reels & Short Video: Brand-Organised Video Production

Builds **9:16 (`1080x1920`) Instagram Reels & vertical shorts** plus matching **4:5 (`1080x1350`) profile grid covers** for any brand in `BRANDS/<SLUG>/`, using **local deterministic tools first** (FFmpeg, FFprobe, Pillow, numpy/scipy, and optionally the bundled Remotion renderer in `../reg/renderer/`). Every project follows the same **dateless `Building/<reel-slug>/` -> approved `Output/<reel-slug>/`** folder hygiene used for REG images and carousels.

`<skill>` is this folder; `<reg>` is the `reg` skill folder beside it. Run commands from the owner's workspace (the folder holding `BRANDS/`).

## 1. Brand Gate & Rules (Every Video)

1. **Load brand:** `python <reg>/scripts/brand.py show <brand>`. Run REG [brand setup](../reg/references/brand-setup.md) first if missing.
2. **Copy & fact check:** Every scene `headline`, `subtext`, `cover` text, script, and caption must pass `<reg>/scripts/copy_lint.py` (no banned claims, no unapproved prices, no `!` on video/cover art, no em dashes, no Title Case headlines) and REG [fact-check](../reg/references/fact-check.md).
3. **Calendar, style rotation & feed role:** If started from a calendar (`content_calendar.py new-post <brand> <slot> "<title>"`), `reels.py check-brief` reads that slot automatically; otherwise pick `feed_theme.py next <brand>` for the matching `4:5` profile grid cover, and pick the next unused style in [video styles](references/video-styles.md) (`BRANDS/<SLUG>/Strategy/video-style-rotation.md`).
4. **Clean-room & rights honesty:** Never repost third-party reels, watermarks, or competing brand logos. Store raw clips, reference study clips (`Research/media/reference-reels/`), and licensed music/SFX (`Research/media/audio/`) strictly under `BRANDS/<SLUG>/Research/media/`, logging licences in `stock-licenses.md` and `credits.md`. Never draw a brand logo with AI — composite `Brand/logos/` directly.

## 2. Production Modes

1. **`footage-edit` (FFmpeg + Pillow overlays):** Trims and crops brand `.MOV`/`.mp4` footage from `Research/media/` to `1080x1920`, applies optional `.cube` color grading, adds brand-font caption overlays inside Instagram safe zones, mixes normalized audio (`-14 LUFS`), and appends a clean brand outro (logo, call to action, and the brand name only when `name_on_art` allows it). Photos work as clips too: they are cropped to fill the frame.
2. **`code-motion` / `hybrid` (Remotion + FFmpeg):** Builds kinetic typography, blur-whips, match-morphs, color-block explainers, or product cutouts at `1080x1920` via `../reg/renderer/`. A scene with a video `source` plays that footage full frame from its `start`, with the text on a dark panel; a scene without one is text on brand colour. Follow [craft guide](references/craft-guide.md) and [video styles](references/video-styles.md).
3. **`copy-a-reference` (Clone style in the brand's own clothes):** When the owner gives a reference video or link, measure shots, timing, colors, sound hits, and motion with `reference_breakdown.py`, map strictly into the target brand's palette/copy/assets, approve key stills, and verify side-by-side (`--compare`). See [copy a reference](references/copy-a-reference.md).
4. **`story-short` (Character / story reel, `12–30s`):** Lock voice stems first, break `Problem -> Solution -> Action` across separate shots, inspect key stills with `photo_check.py`, and animate to the audio beats. See [story short workflow](references/story-short-workflow.md). For any moving person, hand or arm, use the built-in rig in [character motion](references/character-motion.md).

## 3. End-to-End Workflow

1. **Create a tidy dateless folder (if not already started from `content_calendar.py`):**
   ```sh
   python <skill>/scripts/reels.py new <brand> "<reel-title>" [--reference]
   ```
   Creates `BRANDS/<SLUG>/Building/<reel-slug>/` (`stems/`, plus `reference/` when `--reference` is passed) — never put dates in folder names.
2. **Inspect local footage & audio first (never guess clip contents):**
   ```sh
   python <skill>/scripts/reels.py inspect-footage <brand>
   ```
   Outputs `Research/footage-contact-sheet.jpg` and `Research/footage-audit.md`.
3. **If copying a reference video, measure it first:**
   ```sh
   python <skill>/scripts/reference_breakdown.py "<video-or-url>" --out "BRANDS/<SLUG>/Building/<reel-slug>/reference" --brand "<Brand Name>"
   ```
   Fill every `?` in `style-spec.md` before building. See [copy a reference](references/copy-a-reference.md).
4. **Research hooks, voice pace & sound contrast:** See [footage and research](references/footage-and-research.md) and [film sound & voice](references/film-sound-and-voice.md). Keep research notes in `Research/` and `sfx-cues.md` / `sound-script.md` inside `Building/<reel-slug>/`.
5. **Pre-render visual check (for multi-scene / art / character builds):**
   ```sh
   python <skill>/scripts/photo_check.py BRANDS/<SLUG>/Building/<reel-slug>/photo-check.png "<Brand> — <Title>" --pictures ... --scenes ...
   ```
   Inspect key visuals (`P1, P2...`) and scene stills (`1, 2...`) visually before running a full video render.
6. **Validate brief & render (`1080x1920` MP4 + `1080x1350` grid `cover-v1.png`):**
   Write `BRANDS/<SLUG>/Building/<reel-slug>/reel-brief.json` matching [reel brief schema](references/reel-brief-schema.json), plus `caption.txt`, `credits.md`, and `review.md`:
   ```sh
   python <skill>/scripts/reels.py check-brief BRANDS/<SLUG>/Building/<reel-slug>/reel-brief.json
   python <skill>/scripts/reels.py render BRANDS/<SLUG>/Building/<reel-slug>/reel-brief.json
   ```
7. **Inspect Safe Zones, Sound Mix & Reference Pace Before Approval:**
   ```sh
   python <skill>/scripts/reels.py check-export BRANDS/<SLUG>/Building/<reel-slug>/reel-v1.mp4
   python <skill>/scripts/sound_check.py BRANDS/<SLUG>/Building/<reel-slug>/reel-v1.mp4 [--vo ...] [--music ...] [--sfx ...]
   ```
   - Visually inspect `safe-zone-review.jpg` (top `14%`, bottom `32%`, right `12%` stay clear) and `cover-v1.png`.
   - Fix any `FAIL` in [sound check](references/sound-check.md) (`-14 LUFS`, `TP <= -1.0 dBTP`, `0` clips, `VO >= 10 dB` over music, `VO >= 15 dB` over SFX, first sound `<= 0.3s`, no internal silence `> 0.6s`).
   - If built from a reference, run `reference_breakdown.py --compare <ref.mp4> <reel-v1.mp4> --out BRANDS/<SLUG>/Building/<reel-slug>/compare`.
8. **Approve (only after owner confirms):**
   ```sh
   python <skill>/scripts/reels.py approve <brand> <reel-slug>
   python <reg>/scripts/brand.py check <brand>
   ```
   Refuses an unreadable video or cover, a missing or rule-breaking `caption.txt`, and a reel with audio that fails the sound check.
   Promotes final `reel.mp4`, `cover.png`, `slide-01.png`, `caption.txt`, `credits.md`, `sound-check.json`, and any `.srt` subtitles to `BRANDS/<SLUG>/Output/<reel-slug>/` and updates `Output/feed-log.json`.

## 4. Folder Hygiene & Git Privacy

- Everything stays cleanly organized under `BRANDS/<SLUG>/` (`Research/media/`, `Strategy/`, `Building/<reel-slug>/`, `Output/<reel-slug>/`) — matching REG images and carousels.
- **Keep owner brands local:** Never copy client videos, logos, scripts, or `BRANDS/` data into `skills/`, and never stage or push `BRANDS/` to GitHub.
