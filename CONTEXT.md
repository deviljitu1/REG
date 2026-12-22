# REG: handoff for another AI

Updated 19 December 2026. Read this first, then `skills/reg/SKILL.md`, then the brand's `BRANDS/<SLUG>/CLIENT.md`.

## Owner goal

REG is one universal skill (`$reg` for Codex, also usable in Claude Code) that makes **single-image posts and 4:5 (`1080x1350`) carousels** for any business. The repository ships no real brand: owner brands live in `BRANDS/` (git-ignored, local only); `examples/BRANDS/` holds the fictional Tallybird (SaaS) and Copper Kettle Cafe used by tests and examples.

## How it works

1. **Brand gate.** Every request names a brand. REG loads `BRANDS/<SLUG>/brand.json` (`scripts/brand.py`); if it is missing, it runs `skills/reg/references/brand-setup.md`: existing material first (research only from the owner's links and files), five basics, look and voice, industry and house styles, feed theme, safety, then a summary the owner confirms. Setup saves only through `brand.py save`, which adds the industry's starter rules and writes the notes from fixed templates.
2. **Brand folder** (capitals): `brand.json`, `CLIENT.md`, `Brand/`, `Strategy/`, `Research/`, `Building/<post>/`, `Output/<post>/`. `post_folders.py new` starts a post; `post_folders.py approve` copies the newest versions to `Output/` only on the owner's approval and logs the post in `Output/feed-log.json`. `brand.py check` lists stray files and missing details.
3. **Copy and facts.** `copy_lint.py`: universal quality rules (`references/quality-rules.md`) plus the brand's `never_claim`, `banned_words`, `prices_policy`, `banned_amounts`, `name_on_art`/`aliases` and palette bans. Brand claims must be confirmed facts or owner-given; outside facts follow `references/fact-check.md`. Sources and disclaimers never go on artwork.
4. **Design route** (`references/design-choice.md`): saved style (shared `references/styles.json` or the brand's `Brand/styles.json`), a new owner reference registered first (`catalogue_style.py`, optionally `--brand`), or an original design only on explicit choice. Options are ordered by `brand.py styles`: house styles, industry shortlist, the rest.
5. **Feed theme:** `brand.json` `feed_theme` (2-4 colours, one of 20 patterns in `references/feed-patterns.json`). `feed_theme.py next <brand>` gives the next post's role; the planner checks the cover's `feed_role` and background unless `feed_override` is set. The companion skill `skills/content-calendar` plans several posts ahead; `content_calendar.py new-post` links a post to its slot in `Strategy/*schedule*.json`, and the planner (`calendar_slots.py`) then uses that slot's role.
6. **Plan and generate:** `prepare_plan.py` (brief must name `brand`) checks everything and writes prompts. Artwork from the built-in image generator (ImageGen library); without one (Claude Code), from the code library: `render_code_slides.py` renders a code-library style (`skills/reg/code-styles/`) through the bundled Remotion renderer (`skills/reg/renderer/`, `npm install` once) with the same brand checks. Rules: `skills/reg/references/build-routes.md`. Never an ImageGen style redrawn in code.

## Industries (v1)

`saas`, `cafe`, `gym` guides in `skills/reg/references/industries/` (style shortlist, look, post types, carousel ideas, cautions, starter rules). Other businesses use `other` with no starter rules.

## Example brands

`examples/BRANDS/TALLYBIRD/` (fictional SaaS: banned claims, banned prices, no name on art, an accent that never fills the canvas, a never-used colour) and `examples/BRANDS/COPPER-KETTLE-CAFE/` (fictional cafe) are test fixtures, not real businesses. The finished carousel in `examples/usage-rights/` uses Tallybird and still plans and passes the export check.

## Verification

- Calendar tests: `python -m unittest discover -s skills/content-calendar/scripts -t skills/content-calendar/scripts`.
- Tests: `python -m unittest discover -s skills/reg/scripts -t skills/reg/scripts` (brand profiles, copy checks, planner, catalogue, post folders, industries, feed themes, feed previews, repo hygiene incl. no brand names or brand colours inside the shared skill, no owner brands in git, and working Markdown links).
- `.gitignore` excludes `/BRANDS/` (owner brands stay local), `/docs/superpowers/` (planning notes), example `Building/` and `Output/`, `skills/reg/renderer/node_modules/`, `.agents/`, `private-references/`, `projects/` and caches.
- Git remote: `https://github.com/deviljitu1/REG.git`. It holds only the skill and fictional examples.
