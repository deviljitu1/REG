# Reel Workflow: 9:16 Specs, Safe Zones & Modes

## 1. Technical Output Targets

- **Video:** `1080x1920` (`9:16` vertical), `30 fps`, H.264 (`yuv420p`, `libx264`), AAC audio (`48 kHz`), MP4 with `+faststart`.
- **Audio loudness:** Normalized around `-14 LUFS` (`TP -1.5`, `LRA 11`) with `0.4s` fade-in and `0.6s` fade-out so playback never clips on phone speakers.
- **Profile Grid Cover:** `1080x1350` (`4:5`) PNG saved as `cover-v1.png` (`cover.png` / `slide-01.png` on approve) matching the brand's `feed_theme` role so the 3-column Instagram grid stays cohesive.

## 2. Instagram Reels Safe-Zone Rules (Mandatory)

On mobile `1080x1920` playback, Instagram overlays UI chrome over the edges:
- **Top `14%` (`0px` to `268px`):** Covered by camera/Reels header — keep headlines and logos below `y = 290px`.
- **Bottom `32%` (`1305px` to `1920px`):** Covered by handle, caption, audio pill, and CTA bar — keep all vital captions, prices, and logos above `y = 1280px`.
- **Right `12%` (`950px` to `1080px`):** Covered by Like / Comment / Share / More buttons — keep text centered or inside `x = 72px .. 930px`.

`reels.py render` places kinetic text banners inside `x: 72..930, y: 290..1240`, and `reels.py check-export` draws red/amber safe-zone rectangles onto `safe-zone-review.jpg` for visual verification.

## 3. Recommended Pacing (Short-Form Discovery vs Walkthrough)

- **Quick Discovery / Dish Reel (`7–12s`):** `1.5s–2.0s` visual hook + short bold claim -> `3–4` brisk cuts (`1.3s–1.8s` each) showing plating/pour/steam/ambience -> `2.0s` clean logo/visit close.
- **Story / Menu / Product Walkthrough (`15–25s`):** `2.0s` problem or craving hook -> `4–6` clean product shots (`2.2s–3.0s` each) with exact verified price/detail -> `2.5s` location/CTA close.

## 4. Build Modes (Local Tools First)

1. **`footage-edit` (Default when real/stock clips exist):** Uses `ffmpeg` + `Pillow` transparent brand overlays (`reels.py render`). Fast, sharp, runs completely offline.
2. **`code-motion` / `hybrid` (When no footage exists or animated overlays sit on footage):** Uses Remotion (`../reg/renderer/render-video.mjs` & `../reg/code-styles/RegReel.tsx`) in `1080x1920` at `30fps` to animate kinetic typography, blur-whips, two-tone flips, and product cards locally (automatically falling back to FFmpeg kinetic scenes + `remotion-job.json` when Node `node_modules` are not installed). Pass `audio.vo_path` + `music_path` + `sfx_path` in `reel-brief.json` for automatic `-12 dB` sidechain music ducking and `-14 LUFS` mastering.
3. **`copy-a-reference`:** Measures a user-provided reference reel via `reference_breakdown.py`, maps its shot durations, typography hierarchy, and transitions strictly into the brand's colors/copy/media, verifies `photo_check.py`, and compares pacing side-by-side (`--compare`). See [copy a reference](copy-a-reference.md).
4. **`story-short`:** Illustrated or character-driven short (`12–30s`) built voice-first (`Problem -> Solution -> Action`) with pre-render `photo_check.py` review. See [story short workflow](story-short-workflow.md).

## 5. Folder Hygiene Inside `BRANDS/<SLUG>/`

Every video mirrors the exact dateless `Building/<post-slug>/ -> Output/<post-slug>/` hygiene used by REG graphics and carousels:

- `Research/media/` — raw footage, stock clips, licensed audio/SFX, `reference-reels/`, `stock-licenses.md`
- `Strategy/` — `video-style-rotation.md`, calendar JSON & markdown plans
- `Building/<reel-slug>/` — dateless draft workspace:
  - `reel-brief.json`, `caption.txt`, `credits.md`, `review.md`
  - Optional planning files: `script.md`, `sfx-cues.md`, `sound-script.md`, `stems/` (`vo.wav`, `music.wav`, `sfx.wav`), `reference/` (`style-spec.md`, `sheets/`, `shots/`), `compare/`
  - Generated previews & checks: `photo-check.png`, `safe-zone-review.jpg`, `sound-check.json`, `reel-v1.mp4`, `cover-v1.png`
- `Output/<reel-slug>/` — promoted ONLY after owner approval (`reels.py approve <brand> <reel-slug>`):
  - Final `reel.mp4`, `cover.png`, `slide-01.png` (for feed grid continuity), `caption.txt`, plus `credits.md`, `sound-check.json`, and `*.srt` when present.
