---
name: reg
description: "Make on-brand single-image posts and 4:5 carousels for any business. Sets up a brand profile on first use, fact-checks copy, then generates artwork in a chosen design route."
---

# REG: on-brand posts and carousels for any business

REG makes **single-image posts and carousels** (default **4:5, `1080x1350`**) for any business. Every post follows that brand's profile (`BRANDS/<SLUG>/brand.json`): its facts, claims rules, palette, art rules and Instagram feed theme. Artwork comes from the built-in image generator or, without one, the bundled code library ([build routes](references/build-routes.md)), in a design route the owner chooses.

## 1. Brand gate and cadence check (every request)

1. Work from the owner's workspace (the folder that holds, or will hold, `BRANDS/`), never from inside this skill's folder. `<skill>` below means this skill's folder (where this `SKILL.md` is). Scripts find the brands folder from `--brands-dir`, else the `REG_BRANDS_DIR` environment variable, else the nearest `BRANDS/` in the current folder or a parent; they refuse to save a brand inside the skill.
2. Load the brand: `python <skill>/scripts/brand.py show <brand>`. The brand id is lowercase with dashes (`copper-kettle-cafe`); its folder is the id in capitals (`BRANDS/COPPER-KETTLE-CAFE/`).
3. If the error lists other brands, check the spelling with the owner before anything else. **No profile yet, or the owner says "update brand":** run [brand setup](references/brand-setup.md) before any content. Never invent brand rules; setup saves only through `brand.py save`.
4. **Content cadence choice (`Monthly, Weekly, or Daily`):** Only when the user asks to plan content, build a calendar or make a batch of posts without specifying a horizon (`monthly`, `weekly`, or `daily`), ask once with reply buttons (plus free text): **"Do you want Monthly, Weekly, or Daily content?"** Never ask it for a single post or carousel: go straight to that post. Options: **Monthly** (4-week calendar via [content calendar](../content-calendar/SKILL.md)), **Weekly** (researched active days/week mixing single/original-photo posts, 4:5 graphics, Photo Carousels, and optional Reels via [content calendar](../content-calendar/SKILL.md)), or **Daily** (today's post, carousel, or Reel). For calendar plans and timely campaign posts, check if any widely followed trend or news in the brand's market fits cleanly ([trend and news research](../content-calendar/references/trend-and-news-research.md)) and let the maker **use or skip** it before creating artwork.
5. Run `python <skill>/scripts/brand.py check <brand>` and tell the owner what it reports (stray files, empty fields, facts still to confirm). When a plan reports `brand_notes_warnings`, offer to fold the newer notes into `brand.json` ("update brand") before making the post.

## 2. Where files go

```
BRANDS/<SLUG>/          brand folders are always in CAPITALS
  brand.json            the profile REG checks every post against
  CLIENT.md             one-page summary the owner confirmed
  Brand/                logo, fonts, styles.json, style-library/, feed/ (feed images, previews/)
  Strategy/             audience, brand-voice, offer-and-claims, rejected-and-preferences (+ other notes)
  Research/             setup research and fact-check notes with sources
  Building/<post>/      brief.json, plan.json, slide-01-v1.png, slide-01-v2.png ..., caption.txt, review.md
  Output/<post>/        approved slide-01.png ... and caption.txt only; feed-log.json
```

- Start every post with `python <skill>/scripts/post_folders.py new <brand> "<post title>"` (no dates in names; repeats get `-2`). A post from a content calendar starts with that skill's `new-post` command instead, which links it to its slot.
- Copy to `Output/` only with `python <skill>/scripts/post_folders.py approve <brand> <post>` and only after the owner says the post is approved. Never approve on the owner's behalf.
- **Keep owner brands local (never push `BRANDS/`):** Everything inside `BRANDS/<SLUG>/` (client files, guidelines, Insights, drafts, approved outputs) is private local data excluded by `.gitignore`. Never copy real brand data into `skills/`, and never `git add -f` or push `BRANDS/` folders to GitHub.
- Never save brand files, research or posts anywhere else. Before finishing, run `brand.py check <brand>` and fix or report what it lists. It reports stray files; it never moves them.

## 3. Universal rules (every brand)

- **Formats:** For static feed posts (`$reg`), single-image posts and carousels (default 4:5, `1080x1350`, or the brand's `default_canvas`; another size only on `custom_size_requested: true`), plus clean zero-text real-photo slides (`post_folders.py crop-photo <brand> <post> <photo>`). For vertical `9:16` video and Reels, hand off to [Reels](../reels/SKILL.md).
- **Creative freedom per brand:** Brand facts, `palette` bans, `art_bans`, and phone legibility stay locked; inside any chosen style, adapt framing, camera angle, focal scale, type rhythm, and layout asymmetry freshly to fit the brand's voice instead of repeating one rigid layout.
- **Carousel length:** **4-5 slides total**, including cover and close. More than five only on an explicit request (`more_slides_requested: true`), also for content-only drafts (`prepare_plan.validate_slide_count`). Honour an explicit shorter count.
- **Copy quality:** pass [quality rules](references/quality-rules.md): no AI-cliche words, no em dash, arrows or emoji bullets, no "It is not X. It is Y." pattern. `<skill>/scripts/copy_lint.py` enforces these plus the brand's own `never_claim`, `banned_words`, amounts and name rules.
- **Truth:** claims about the brand must be a confirmed fact in `brand.json` or given by the owner in this request. Outside facts go through [fact-check](references/fact-check.md). Prices follow `prices_policy`; owner-given amounts go in the brief's `owner_supplied_amounts`.
- **Off the artwork:** no disclaimers, source names, citations, URLs or credits on any image or slide. They go in the caption or research notes. Made-up example numbers or scenes are labelled "Example" in the caption, never on the artwork.
- **Brand on artwork:** follow `name_on_art`, `art_bans`, `palette.avoid_full_canvas` and `palette.never_use`. Brand colours are restrained accents or tints, not a flood. Never ask the generator to draw a logo.
- **Content picks the picture:** write a specific `image_description` for each post or slide's actual point. A reference supplies type, layout, medium and texture, never its people, props or subjects. Every carousel slide gets a distinct, relevant visual.

## 4. Copy and fact-check

Draft from the brand's `Strategy/` notes and confirmed facts. When the owner wants content first, record the approved headline, body, slide purpose and caption in a versioned brief in `BRANDS/<SLUG>/Building/<post>/`, and return substantive copy changes for approval. Run [fact-check](references/fact-check.md) on every factual claim and keep its pass/fail list in `BRANDS/<SLUG>/Building/<post>/review.md`.

## 5. Design route (before artwork)

First the build route ([build routes](references/build-routes.md)). Check whether this session has a built-in image generator. Only ImageGen: the ImageGen library ([styles.json](references/styles.json)). No ImageGen (for example Claude Code): the code library ([code-styles](code-styles/README.md)) only, and say so. Both: ask once per post, in the same question below, whether to use ImageGen, Code, or Code + ImageGen cutouts.

Follow [design choice](references/design-choice.md): ask once, with reply buttons and free text, whether to use a saved style, create an original design, or use a reference the owner will provide. Wait unless the request already chose. Order the saved-style options with `python <skill>/scripts/brand.py styles <brand>`: the brand's house styles, then its [industry guide](references/industries/industries.json) shortlist, then the rest.

- **Saved style (Mode A):** pick a `style_id` from the [shared catalogue](references/styles.json) or the brand's `Brand/styles.json`. Read its recipe ([style recipes](references/style-recipes.md), [owner recipes](references/owner-design-recipes.md), `references/style-specs/`), inspect the actual image and attach it. A layout board is not a verified swipe sequence.
- **New owner reference (Mode B):** inspect and measure it (`<skill>/scripts/analyze_reference.py <image> --scaffold <spec.json> --id <id> --name "<Name>"`), complete every `TODO:` with observed evidence and a `do_not_copy` list, then register it: for one brand `<skill>/scripts/catalogue_style.py <spec.json> --brand <brand>` (image in `Brand/style-library/`); for all brands, without `--brand`. Then use it as Mode A. See the [reverse-engineering protocol](references/reverse-engineering-protocol.md).
- **Original design (Mode C):** only after the owner explicitly chooses it for this creative: set `original_design` and `original_design_requested: true`. Never an automatic fallback, never with a pretend reference.

Do not browse for or import outside templates. Check bundled files (`assets/design-references/`, see the [gallery](assets/design-references/GALLERY.md)) before saying a reference is missing.

## 6. Feed theme (Instagram)

Setup lets the owner choose a feed theme: 2, 3 or 4 colours (never more) and one pattern from [feed patterns](references/feed-patterns.json), shown as `Brand/feed/previews/all-patterns.svg` in the brand's own colours (`python <skill>/scripts/feed_preview.py --brand <brand>`). Soft rotation is the default. It is saved as `feed_theme` in `brand.json`.

For every post of a brand with a feed theme: run `python <skill>/scripts/feed_theme.py next <brand>` and use that role for the cover. Set the brief's `feed_role`; a colour role (L, D, A, S) means the cover background is that role's hex. A post linked to a content calendar uses its slot's role instead, and the planner checks it against the calendar. Use `feed_override: true` only when the owner chooses to break the pattern. Approving a post adds it to `Output/feed-log.json`.

## 7. Single posts and carousels

- **Single post:** one slide in the brief. For a new cover, offer 4 cover options in the chosen route plus one numbered preview board; keep option numbers off final images.
- **Carousel:** use [carousel design](references/carousel-design.md) for slide roles, sequence, selected board panels and ordered review. Brief `format: "carousel"`, ordered `slides` with `role`/`reference_panel` where useful, `series_notes` for the constants, and `approved_cover_path` once the cover is picked so later slides keep its type, spacing and palette. Keep one design system through the carousel and its revisions; do not ask the route again during revisions.

## 8. Workflow

1. **Brand gate and post folder** (sections 1-2). Confirm topic, market, approved copy, slide count and design route.
2. **Reference evidence (Modes A and B):** run read-only `<skill>/scripts/analyze_reference.py <image>` and inspect the image. Mode C writes its direction without claiming image evidence.
3. **Plan:** write `BRANDS/<SLUG>/Building/<post>/brief.json` with `brand`, then `python <skill>/scripts/prepare_plan.py BRANDS/<SLUG>/Building/<post>/brief.json --out BRANDS/<SLUG>/Building/<post>/plan.json`. It checks copy, claims, amounts, name, colours, ratio, slide count, repeated images and the feed role, and writes the prompts. Read the prompts: the content-specific image must stay prominent and the reference stays a style guide. A linter cannot prove subject relevance or colour balance.
4. **Generate:** use the built-in image generator with the planned prompt and the plan's reference images (plus the approved cover). Save each version as `slide-01-v1.png`, `slide-01-v2.png` ... in `Building/<post>/`. **Code route** (no image generator, or the owner chose Code): skip step 3 and run `python <skill>/scripts/render_code_slides.py BRANDS/<SLUG>/Building/<post>/brief.json` with a code-library style; it runs the same brand checks and writes the same versioned names. Code artwork is allowed only through a code-library style: **never** redraw an ImageGen-library style with HTML, CSS, SVG, canvas or Pillow, and never use paid APIs.
5. **Verify:** for ImageGen reference routes, `<skill>/scripts/analyze_reference.py <reference> --compare <generated>`; check every image with [visual checks](references/visual-checks.md) at phone size: exact copy, no clipping, relevant subject, no copied reference subjects, dimensions, brand rules. Run `<skill>/scripts/check_export.py <plan.json> <folder>` on ImageGen files. Revise through the same route and keep earlier versions.
6. **Approve:** show the owner the final set. Only on their approval run `post_folders.py approve`. Then `brand.py check <brand>`.

## 9. Resources

- Brand: [brand setup](references/brand-setup.md), [brand profile schema](references/brand-profile-schema.json), [industry guides](references/industries/industries.json) ([saas](references/industries/saas.md), [cafe](references/industries/cafe.md), [gym](references/industries/gym.md)), note templates in `references/templates/`.
- Copy: [quality rules](references/quality-rules.md), [fact-check](references/fact-check.md).
- Design: [design choice](references/design-choice.md), [build routes](references/build-routes.md), [style catalogue](references/styles.json), [code library](code-styles/README.md) (templates in `code-styles/templates/`), [style recipes](references/style-recipes.md), [owner recipes](references/owner-design-recipes.md), [typography](references/typography.md), [visual checks](references/visual-checks.md), [carousel design](references/carousel-design.md), [feed patterns](references/feed-patterns.json), [reverse-engineering protocol](references/reverse-engineering-protocol.md), [style spec schema](references/style-spec-schema.json), [brief schema](references/brief-schema.json), [sources](references/sources.json), [reference index](references/design-reference-index.json).
- Scripts (`scripts/`): `brand.py`, `post_folders.py`, `prepare_plan.py`, `copy_lint.py`, `feed_theme.py`, `feed_preview.py`, `analyze_reference.py`, `catalogue_style.py`, `check_export.py`, `render_code_slides.py` (code route; renderer in `renderer/`).
- Examples: [saved-style brief](references/examples/house-brief.example.json), [reverse-engineered spec](references/examples/reverse-engineered-spec.example.json).
