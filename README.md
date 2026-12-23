# REG: on-brand posts, carousels and Reels for any business

REG is a skill suite for **OpenAI Codex** and **Claude Code** (`$reg`, `$content-calendar`, `$reels`) that builds **single-image posts, 4:5 (`1080x1350`) graphic & real-photo carousels, and 9:16 (`1080x1920`) Reels** for any business. It sets up a brand profile on first use, checks every post's copy and claims against that profile, keeps an Instagram feed theme, and generates artwork or video in the route the owner chooses. Its design method adapts the evidence-first, clean-room approach of [Reverse Engineer Anything (REA)](https://github.com/NabilRFG12/Reverse-Engineer-anything) to social media.

## What it does

1. **Brand setup on first use** ([brand setup](skills/reg/references/brand-setup.md)). REG asks for existing brand material first (files, website or Instagram link), researches only what the owner gives, then asks only for what is missing: five basics, look and voice, industry, house styles, feed theme and safety rules. `scripts/brand.py save` writes the profile from fixed templates, so even a weaker model cannot invent brand rules.
2. **Industry guides** for tech/SaaS, cafe/restaurant and gym/fitness ([industries](skills/reg/references/industries/industries.json)): a style shortlist, look, post types, carousel ideas, cautions and starter rules the owner confirms.
3. **Copy and claim checks** (`scripts/copy_lint.py`): universal [quality rules](skills/reg/references/quality-rules.md) plus each brand's `never_claim`, `banned_words`, price policy, banned amounts, name-on-art rule and colour bans. Factual claims go through [fact-check](skills/reg/references/fact-check.md).
4. **Design routes:** 23 saved styles with their reference images in `skills/reg/assets/design-references/` (Mode A, with brand-adaptive creative freedom), a new owner reference measured and registered first (Mode B, shared or per brand), clean real-photo cropping (`post_folders.py crop-photo`), or an original design on explicit owner choice (Mode C).
5. **Instagram feed themes:** 2, 3 or 4 colours and one of 20 grid patterns ([feed patterns](skills/reg/references/feed-patterns.json)), previewed as SVG in the brand's colours. Each post takes the next role in the pattern, so the grid stays clean without flooding it with brand colour.
6. **Tidy brand folders:** everything about a brand lives in one capitalised folder, and REG recreates missing folders and reports stray files.

## Brand folders

```
BRANDS/<SLUG>/          e.g. BRANDS/COPPER-KETTLE-CAFE/ (always capitals)
  brand.json            the profile every post is checked against
  CLIENT.md             one-page summary
  Brand/                logo, fonts, styles.json, style-library/, feed/
  Strategy/             audience, brand-voice, offer-and-claims, rejected-and-preferences
  Research/             research and fact-check notes with sources
  Building/<post>/      brief, plan, drafts v1, v2 ..., review notes
  Output/<post>/        approved slides and caption only, plus feed-log.json
```

A post is made in `Building/` and copied to `Output/` with `scripts/post_folders.py approve` only after the owner approves it. `Building/` and `Output/` are not committed to git.

The repository ships no real brand. Your brands live in your own `BRANDS/` folder, which git ignores, so they stay on your machine. Two fictional brands in `examples/BRANDS/` are used for tests and examples: Tallybird (SaaS) and Copper Kettle Cafe.

## Install

Keep this repository on disk and link all three skills (`skills/reg`, `skills/content-calendar`, and `skills/reels`) into your agent's skills folder. `content-calendar` and `reels` share `reg`'s scripts and renderer.

**Codex**, Windows PowerShell, from the repository root:

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.codex\skills" | Out-Null
foreach ($s in 'reg', 'content-calendar', 'reels') { New-Item -ItemType Junction -Path "$env:USERPROFILE\.codex\skills\$s" -Target "$PWD\skills\$s" }
```

macOS/Linux:

```sh
mkdir -p "$HOME/.codex/skills"
ln -s "$PWD/skills/reg" "$HOME/.codex/skills/reg"
ln -s "$PWD/skills/content-calendar" "$HOME/.codex/skills/content-calendar"
ln -s "$PWD/skills/reels" "$HOME/.codex/skills/reels"
```

**Claude Code**, Windows PowerShell, from the repository root:

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.claude\skills" | Out-Null
foreach ($s in 'reg', 'content-calendar', 'reels') { New-Item -ItemType Junction -Path "$env:USERPROFILE\.claude\skills\$s" -Target "$PWD\skills\$s" }
```

macOS/Linux:

```sh
mkdir -p "$HOME/.claude/skills"
ln -s "$PWD/skills/reg" "$HOME/.claude/skills/reg"
ln -s "$PWD/skills/content-calendar" "$HOME/.claude/skills/content-calendar"
ln -s "$PWD/skills/reels" "$HOME/.claude/skills/reels"
```

**Repo-local Codex:** `.agents/skills/reg`, `.agents/skills/content-calendar`, and `.agents/skills/reels` point to the same folders (`.agents/` is git-ignored).

Run REG from the folder that holds (or should hold) `BRANDS/`, or set `REG_BRANDS_DIR`. The first request for a new brand starts brand setup.

REG has two design libraries ([build routes](skills/reg/references/build-routes.md)). With a built-in image generator (Codex), artwork comes from the **ImageGen library**: 23 saved styles plus each brand's own. Without one (Claude Code), REG uses the **code library**: styles built in code and rendered with exact text through a bundled Remotion renderer (2 styles so far). With both, the owner picks per post. The code route needs Node 20+ and a one-time `cd skills/reg/renderer && npm install`. An ImageGen style is never redrawn in code; the feed previews are layout diagrams, not posts.

## Structure

- `skills/reg/SKILL.md`: the core REG skill entrypoint (`$reg`); `skills/reg/agents/openai.yaml`: Codex UI metadata.
- `skills/content-calendar/SKILL.md`: companion skill (`$content-calendar`) that asks **Monthly, Weekly, or Daily content**, enforces a mixed single/carousel cadence (with `--include-reels`), runs the Timing, Date & Day Research Agent + optional trend/news remix (with Skip) + Monthly/next-week Instagram Insights feedback loop, exports `--write` schedules, and renders real 3-column grid previews (`scripts/grid_preview.py`).
- `skills/reels/SKILL.md`: companion skill (`$reels`) for zero-API `9:16` Reels (`1080x1920`) and `4:5` profile grid covers using local FFmpeg/FFprobe raw/stock footage editing, Pillow/Remotion code motion, `-14 LUFS` loudness normalization, and Instagram UI safe-zone checks (`scripts/reels.py`).
- `skills/reg/references/`: brand setup, fact-check, quality rules, industry guides, note templates, schemas, style catalogue and recipes, carousel design, feed patterns, visual checks, reverse-engineering protocol.
- `skills/reg/scripts/`: `brand.py`, `post_folders.py`, `prepare_plan.py`, `copy_lint.py`, `feed_theme.py`, `feed_preview.py`, `calendar_slots.py`, `analyze_reference.py`, `catalogue_style.py`, `check_export.py`, and their tests.
- `skills/reg/assets/design-references/`: 22 registered owner-supplied references ([gallery](skills/reg/assets/design-references/GALLERY.md)); `assets/feed-patterns/`: neutral feed previews for 2, 3 and 4 colours; `assets/font-references/`: typography screenshots (not font files).
- `examples/`: the fictional example brands and a finished example carousel.

## Tests

From the repository root (Python 3.11+, Pillow):

```sh
python -m unittest discover -s skills/reg/scripts -t skills/reg/scripts
python -m unittest discover -s skills/content-calendar/scripts -t skills/content-calendar/scripts
python -m unittest discover -s skills/reels/scripts -t skills/reels/scripts
```

## Review a finished carousel

The [usage rights example](examples/usage-rights/README.md) holds approved copy, final PNGs and review notes for the fictional Tallybird brand. Prepare its plan and check the exports:

```sh
python skills/reg/scripts/prepare_plan.py examples/usage-rights/brief.json --out usage-rights-plan.json --brands-dir examples/BRANDS
python skills/reg/scripts/check_export.py usage-rights-plan.json examples/usage-rights
```

Review the images in order against the approved text at phone size. Treat missing, mismatched or unreadable exports as previews.
