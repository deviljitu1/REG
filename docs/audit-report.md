# REG audit: `$reg`, `$content-calendar`, `$reels`

Audited at commit `9e7a8f5`, December 2026. No skill code was changed.

**Verdict:** planning, brand rules and file safety are solid. Video and code rendering are not ready for client work. The code route fails on any path with a space, photo Reels come out wrong, and the eight video styles look almost the same.

How each finding was established:

- **Tested**: reproduced by running it on a throwaway copy with the example brands.
- **Read**: found in the code, not reproduced.

## What works well

- **Brand gate and copy lint.** Profiles, palettes, prices and banned claims are checked before anything is made.
- **Versioned approvals.** New versions never overwrite old ones, and calendars are not replaced without `--replace`.
- **Brand privacy.** `BRANDS/` is git-ignored and has never appeared in the git history.
- **Footage Reels.** `clean-footage-cut` with real video clips renders at the right size.
- **Review tools.** The safe-zone sheet, sound check and reference breakdown all work.
- **Code health.** All three test suites pass: 143 for `$reg` (1 skipped), 26 for `$content-calendar`, 5 for `$reels`. The TypeScript has no type errors. That check used Remotion 4.0.543, not the pinned 4.0.550.

The tests pass despite the problems below because they do not cover them.

## Broken: fix first

| # | Problem | Where | Basis |
|---|---|---|---|
| 1 | **The renderer crashes when the project path contains a space.** The path keeps `%20`, so files are not found. This blocks code stills and Remotion Reels. | `render-video.mjs:9`, `render-stills.mjs:9` | Tested on video; stills have the same line |
| 2 | **The renderer fails if port 3000 is busy.** It opens whatever is already running there. | Both render scripts pass no port | Tested |
| 3 | **Photo clips break FFmpeg Reels.** The first photo runs for the whole video and later scenes never appear. Photos that are not 9:16 are stretched. | `reels.py:600-606` | Tested |
| 4 | **Hybrid Reels silently drop video clips.** Only images are passed to Remotion, and `RegReel` cannot play video. | `reels.py:418-422`, `RegReel.tsx` | Tested |
| 5 | **Bad briefs pass the check.** A mistyped mode or style, a 0.1 s clip and a missing duration all pass. The missing duration then crashes the render. | `reels.py:191-275` | Tested |
| 6 | **Clips that run past the end of the source are not caught.** A 3 s request gave a 1 s video that was still reported as 3 s. | `reels.py`, FFmpeg route | Tested |
| 7 | **Original-photo slides crash the planner.** A slide with no headline passes the check, then fails on `slide['headline']`. | `prepare_plan.py:258`, `:487` | Tested |

## Conflicts between the skills

- **Feed roles restart each week.** Two weeks planned before the first is approved got the same roles (`A L D D A` twice). Roles continue from approved posts only, while pillars continue from saved calendars (`content_calendar.py:183` and `:197`). *Tested.*
- **Photo mix and feed pattern ignore each other.** Photo slots in the pattern can be given graphics, and photo days replace planned colour roles. *Tested.*
- **Mixed photo and graphic carousels do not work on the code route.** It has no original-photo support, and it renders every slide as a new version, including one already made with `crop-photo`. *Version number tested, approval result read.*
- **The original-photo plan still asks for a generated image.** With a headline added, the prompt still says to create original art, so a real photo could be replaced by an AI one. *Read.*
- **Calendar entries have no topic or hook.** They hold pillar, format, style and role, so each post still needs its idea worked out later. *Tested.*
- **Schemas are behind the scripts.** *Read.*
  - The Reel schema requires `source` and `start` even for text-only scenes.
  - The still brief schema lacks `original_photo`, `image_source` and `visual_type`.
  - The brand schema lacks `posting_frequency`.
- **Docs disagree.** *Read.*
  - `craft-guide.md:41` recommends the "Not X, It's Y" hook that `quality-rules.md:38` bans. In one test, `copy_lint.py` did not catch that pattern either.
  - `CONTEXT.md` does not cover `$reels`.
  - `pyproject.toml` lists only Pillow, but the Reel tools also need numpy and scipy.
- **Claude Code and Codex are not equal.** Without a built-in image generator, Claude Code relies on the code route. That has 2 still templates against 23 ImageGen styles, and problem 1 can stop it completely.

## Creative freedom by brand

| Route | Verdict | Evidence |
|---|---|---|
| ImageGen stills and carousels | Good, but repetitive by default | In a month for the example cafe, all 14 posts got one style, because the calendar rotates only the brand's `house_styles` |
| Code stills and carousels | Too narrow | In the same month, 7 of 7 carousels used `minimal-creator-editorial` |
| Photo carousels | Not usable on the code route | See the conflicts above |
| Remotion Reels | One layout, light or dark | All 8 styles were rendered. They share one top-left headline and an empty lower frame, with no collage, wipes or morphs |
| Reel covers | One layout for every brand | Centred headline over a fixed box, `reels.py:360` |

Other limits:

- **Brand fonts are ignored** on the code route, which hard-codes Manrope, Inter and Poppins. ImageGen prompts do not mention brand fonts. *Read.*
- **Brand photos look faded.** Images sit at 42% opacity, `RegReel.tsx:119`. *Tested.*
- **The accent colour is always the last one in the palette**, not one chosen for the post. *Read.*
- **One style hard-codes a colour.** `minimal-creator-editorial` asks for "a small orange stroke" for every brand. *Read.*

## Reels: video, sound and workflow

**Video**

- Frame 0 has no headline, which breaks the project's own first-frame hook rule. *Tested.*
- The cover repeats the on-screen text, because its frame is taken after captions are added. *Tested.*
- Rendering can run out of memory on a small machine. One render failed while another was running, then worked alone. *Tested.*
- `remotion-job.json` points to a deleted temporary folder, so it cannot be re-run. *Read.*
- There is no HDR conversion for iPhone clips, and landscape clips are always cropped to the centre. *Read.*

**Sound**

- `audio.volume` does nothing. Volumes of 0.1 and 0.9 gave identical audio. *Tested.*
- Sound effects are ignored unless there is a voice-over. *Tested.*
- A Reel with no audio always fails the sound check. *Tested.*
- Original clip sound is always removed, so there is no natural pour, sizzle or room sound. *Read.*
- A voice-over longer than the video is cut off without a warning. *Read.*
- Music under a voice-over may be too quiet. It measured about 38 dB below the voice, but with synthetic test audio, so check it with real tracks.

**Missing steps**

- No subtitle file or burned-in captions. `reference_breakdown.py` already produces word timings that could be reused.
- No publish pack with caption, cover, alt text, time and checklist together.
- No Stories route.
- `approve` does not require the sound or safe-zone checks to have passed. *Read.*

## What to do next, in order of value

1. **Make the renderer run anywhere.** Use `fileURLToPath`, pick a free port, limit memory use and explain failures clearly. *Unlocks the whole code route.*
2. **Fix Reels from photos and mixed media.** Crop to fill, hold each photo for its own duration, play video clips in Remotion, show photos at full strength and put the headline on frame 0. *Most small brands have photos and phone clips.*
3. **Reject bad briefs early.** Check mode, style, duration and clip length before rendering, and bring the schemas in line. Add a test for every problem in the first table.
4. **Fix the sound mix.** Keep natural clip sound when wanted, make volume work, allow effects without a voice-over and warn when a voice-over is too long.
5. **Finish original photos on both routes.** Use the real file, never a generated one, and allow photo and graphic slides in one carousel.
6. **Make styles really different.** Build 3 or 4 distinct Reel scenes first, such as full-bleed footage, colour-block explainer, collage and editorial. Then add 4 to 6 code still templates and use brand fonts everywhere.
7. **Make the calendar plan ideas.** Add topic and hook fields, continue roles from saved calendars, match photo days to the pattern and rotate beyond `house_styles`.
8. **Add captions and a publish pack.** Create `.srt` files, optional burned-in captions, a clean cover and one folder ready to post.
9. **Add Stories.** Reuse the 9:16 renderer from steps 1 and 2.
10. **Tidy up.** Fix the docs conflicts, dependencies and older Pyrefly warnings.

Steps 1 to 3 come first because everything after them needs a renderer that works and errors that are visible.

## Not tested

- Code stills from start to finish after the path fix
- The pinned Remotion 4.0.550 install
- HDR phone footage
- Real voice-over and music tracks
- Pyrefly
