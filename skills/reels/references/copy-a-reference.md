# Copy a Reference Video in a Brand's Own Style

Use this when the owner supplies a reference video (local file or URL) and asks for a new Reel/short for `<brand>` matching its pacing, layout, camera motion, transitions, and sound rhythm — **strictly rewritten and rebuilt with the target brand's own colors, typography, footage/photos, logo, voice, and verified claims.**

| Copy closely from reference | Always replaced with the brand's own assets |
|---|---|
| Shot order, beat durations, and cut timings | Topic, script, hooks, and every word on screen |
| Frame composition, text scale, whitespace, polarity flips | Real brand footage, photography, cutouts, and logos |
| Typography feel (using brand fonts from `Brand/fonts/`), texture, motion easing | Clean-room licensed music, SFX, and brand-appropriate voice |

If the owner owns the reference video (an earlier clip from the same brand), its own raw footage and stems may be reused directly.

---

## 1. Store & Index Locally

1. Save any user-supplied reference file under `BRANDS/<SLUG>/Research/media/reference-reels/` (or let `reference_breakdown.py` download a URL into `Research/media/reference-reels/` strictly for local study — never repost third-party clips).
2. Work inside `BRANDS/<SLUG>/Building/<reel-slug>/reference/` so each project folder stays self-contained and dateless.

## 2. Measure the Reference

```sh
python <skill>/scripts/reference_breakdown.py "<video-or-url>" --out "BRANDS/<SLUG>/Building/<reel-slug>/reference" --brand "<Brand Name>"
```

This writes:
- `breakdown.json` & `energy.json`: pixel dimensions, fps, duration, cut timestamps, shot lengths, motion intensity scores, dominant palette hexes, sound hit peaks, silences, and optional transcript/OCR metrics.
- `sheets/sheet-NN.jpg`: `4 fps` timestamped contact sheets.
- `shots/shot-NN.jpg`: first / middle / last frame strip for every shot.
- `style-spec.md`: measured tables with `?` markers for human eye review.

Then refine visually before designing:
1. Open every `sheets/sheet-NN.jpg` in order and correct any missed soft transitions (wipes, blur-whips, dissolves).
2. Inspect tight signature transitions frame-by-frame (`--frames <from> <to>`, max `3s`):
   ```sh
   python <skill>/scripts/reference_breakdown.py "<video>" --out "BRANDS/<SLUG>/Building/<reel-slug>/reference" --frames 1.8 2.8
   ```
3. Fill every `?` in `style-spec.md` (no `?` left before building).

## 3. Map Into the Brand (`Our brand version`)

- **Palette map:** Match light/dark balance using the brand's `feed_theme` / `palette` in `brand.json`. Respect `avoid_full_canvas` and `never_use`.
- **Copy rhythm:** Fit verified brand copy (`copy_lint.py` clean, `owner_supplied_amounts` verified) to the reference's words-per-screen and seconds-per-beat without shrinking text below mobile legibility or violating Instagram safe zones.
- **No leaked brand marks:** Never keep competitor handles, watermarks, UI badges, or unapproved people/faces if `art_bans` disallows them.

## 4. Prove Key Stills Before Full Render

Before exporting a long render, generate 3 key stills (opening hook, mid beat, end card) or assemble key visuals + scene stills with [photo_check.py](../scripts/photo_check.py):

```sh
python <skill>/scripts/photo_check.py BRANDS/<SLUG>/Building/<reel-slug>/photo-check.png "<Brand> — <Title>" --pictures ... --scenes ...
```

Inspect visually and confirm layout, margins, and brand readability before rendering the full cut.

## 5. Build, Compare Side-by-Side & Check Mix

1. Render inside `BRANDS/<SLUG>/Building/<reel-slug>/reel-v1.mp4` + `cover-v1.png` (`4:5`).
2. Compare pacing and motion numerically + visually side-by-side against the reference:
   ```sh
   python <skill>/scripts/reference_breakdown.py --compare "<reference.mp4>" "BRANDS/<SLUG>/Building/<reel-slug>/reel-v1.mp4" --out "BRANDS/<SLUG>/Building/<reel-slug>/compare"
   ```
3. Run safe-zone verification (`reels.py check-export`) and loudness/stem verification (`sound_check.py` when audio stems/tracks exist).
4. Once approved by the owner, promote via `reels.py approve <brand> <reel-slug>` to move final deliverables into `BRANDS/<SLUG>/Output/<reel-slug>/`.
