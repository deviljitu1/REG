---
name: reg
description: "Create original DealDock content and 4:5 single posts or carousels using only the saved REG design catalogue and its actual reference images. Add new owner references to REG before using their style."
---

# REG — DealDock Content & Visual Design Skill

Create **DealDock-only** social content and **4:5 (`1080x1350`)** visual artwork using **only saved REG catalogue styles and their actual reference images**. Reference intake can add a new owner-supplied design to REG before generation. All copy, claims, hooks, and visuals must obey DealDock's live pilot truth, voice, and anti-AI-slop standards.

## Strict design-source rule

**Always use the owner's existing REG design styles. No outside designs and no designs invented independently.** Choose only registered styles backed by the owner's images in `private-references/designs/` or `private-references/designs/carousel/`, inspect the actual image, and attach it during generation. This applies to every cover option, single post, carousel interior and revision.

Do not independently browse for, import, blend in or substitute external templates, repository styles, generic layouts or prompt-only directions. Do not treat the earlier fresh cover previews as approved references. Adapt original copy, content-relevant subjects and the permitted palette within the saved style; do not replace its visual grammar with a newly invented look. Add a new style only from a new reference the owner supplies for REG. If the required reference is missing, report its exact path and stop artwork generation instead of making up a replacement.

## DealDock-Only Context (Read Before Any Copy)

1. Read **[DealDock knowledge index](references/dealdock/README.md)**, **[offer & live claims](references/dealdock/offer-and-claims.md)**, **[brand voice](references/dealdock/brand-voice.md)**, and **[rejected & preferences](references/dealdock/rejected-and-preferences.md)** (newest dated rule wins).
2. Read **[pillars](references/dealdock/pillars.md)**, **[audience](references/dealdock/audience.md)**, **[anti-ai-slop](references/dealdock/anti-ai-slop.md)**, and **[viral-human-playbook](references/dealdock/viral-human-playbook.md)** before writing hooks, carousels, or captions.
3. For sourced creator-economy facts, payment lag stats, rate-card benchmarks, and scam red flags, cite only verified entries from **[Obsidian research](references/dealdock/obsidian/)** (`Instagram-Research-Digest.md`, `05-voice-of-customer.md`, `15-stat-bank-and-topic-demand.md`, `fake-brand-collab-scams.md`). Entries marked unverified, inaccessible or search-summary-only need verification before use. Generate original copy; inherited sample wording is not a content bank.
4. For carousel requests or carousel-reference intake, read **[carousel design workflow](references/carousel-design.md)**. The dedicated `$reg-carousel` entrypoint lives in sibling `skills/reg-carousel/` and uses this same knowledge pack and planner.

### Non-Negotiable DealDock Rules

- **REG designs only (latest owner rule, 14 Dec 2026):** Every DealDock design uses a style registered in `references/styles.json` and its actual inspected reference image. If the owner does not name a style, select a suitable REG entry by content. Cover alternatives must also come from REG entries. Never generate a fresh/unregistered direction or treat following REG's brand rules as equivalent to using a REG design. A new supplied design must be inspected and catalogued before use. This overrides the older fresh-direction fallback and explicit-only reuse restriction; do not claim an unselected option is liked. Applies to images, carousel covers/interiors and the visual direction of other DealDock assets; this does not add a motion-rendering capability to REG.
- **Carousel length (owner update, 14 Dec 2026):** Default to **4–5 slides total**, including the cover and close. Use four when the content fits; five when needed. Generate more than five slides or slide-content sections only when the user explicitly requests more, recorded as `more_slides_requested: true`. This applies at the content-only stage too. Do not expand automatically because a topic is complex or a reference contains more panels. Honor an explicit shorter request.
- **What DealDock is:** A revenue recovery inbox for Instagram-first & email commerce creators (IN + US). Sorts DMs/emails by estimated monetary value, separates spam, routes uncertain items to Review, drafts replies in the creator's voice, requires human approval before every send, and logs confirmed deals in a Revenue Ledger.
- **Live pilot claims only:** Claim only Instagram DMs + email (`"Instagram, email and more"`). **Never claim or show** invoices, payment reminders, follow-up nudges, or scam warnings as live yet; **never claim** `"scam detection"` (say `"pause and check"`), `"coming soon"`, self-serve signup, open US signup, or auto-send/autopilot.
- **No prices in content:** Never print ₹4,000 / \$49 / \$99 / \$179 in posts or captions. Use `"Comment PILOT"` or a free template CTA.
- **Content mix:** ~90% high-trust creator education (`craft-tools-psychology`, `fast-news`, `money-brand-deals`), ~10% `dealdock-build`. Cap DM/inbox-only topics at 1 in 12 ideas. Always pass `anti-ai-slop.md` (zero em-dashes, arrows, emoji bullets, `"unlock"`, `"game-changer"`, `"delve"`, etc.).
- **Subtle brand palette (owner update, 14 Dec 2026):** Use DealDock orange `#FF7A1A` as a restrained accent or pale peach tint across product and educational posts, blended with neutrals and the chosen design language. Keep the brand connection without flooding the artwork with saturated orange or applying a heavy warm cast. Other colors may lead when they suit the design: blue, green, plum, red and other coordinated palettes are allowed. Brand orange is optional, not mandatory on every slide. Preserve a recognizable overall tone and series consistency; do not force a fixed color percentage. Never use yellow `#F9D84A`. This supersedes the older product-only orange rule.
- **Sources off artwork (owner update, 14 Dec 2026):** Never print source names, citations, source URLs, attribution footers or research credits on any image or carousel slide. Keep verified sources in captions and research notes. A regulator/platform can still be named when it is the actual subject, not an attribution footer.
- **Unbranded & faceless:** Omit `DealDock` wordmarks, advertiser logos, handles, watermarks, floating `Example` labels, founder faces, hands, and the Manta Scout character from artwork. Disclose `"Example"` or `"AI-generated scene"` in captions/source notes when applicable.

## Dual Visual Modes

- **Mode A — Generate with REG:** Choose an existing [catalogue](references/styles.json) entry, read its recipe/full spec, inspect its actual reference, and attach it to ImageGen. Read [original recipes](references/style-recipes.md) or [added owner recipes](references/owner-design-recipes.md). The catalogue contains single-image references and coordinated layout boards; a board is not a verified swipe sequence.
- **Mode B — Add a New Owner Reference:** Inspect and measure the supplied reference, complete its clean-room spec, and catalogue it first. Then generate through Mode A using its registered `style_id`. Never bypass the library with an uncatalogued spec or a prompt-only fresh style.

## Core Workflow (Content + REA-for-Images)

1. **Brief & Topic Validation:** Confirm DealDock pillar, target market (India/US/both), approved copy (checked against `anti-ai-slop.md` and `offer-and-claims.md`), carousel length (4–5 total by default), and visual mode (`style_id` for Mode A, or target image path for Mode B). **Always default to 4:5 (`1080x1350`)**—only change aspect ratio if explicitly requested (`custom_size_requested: true`). For carousels, use `carousel-design.md` for the selected design system and content-driven slide roles, and `viral-human-playbook.md` for dated editorial research. A type-only slide can have its own distinct typographic visual.
2. **Scout & Evidence Deconstruction:** Run read-only `scripts/analyze_reference.py <image>` on the chosen reference image and inspect it visually.
   - For Mode A, read its recipe in [style recipes](references/style-recipes.md).
   - For Mode B, run `scripts/analyze_reference.py <image> --scaffold <style-spec.json> --id <id> --name "<Name>"`, complete all `TODO:` fields with observed hierarchy, typography anatomy, medium/texture, layout anchors, and an explicit `do_not_copy` clean-room list. For multi-panel boards, isolate one panel only.
3. **Prepare & Lint Prompts:** Resolve scripts relative to this skill directory (`scripts/`). Run `scripts/prepare_plan.py <brief.json> --out <prompts.json>`. The planner checks copy, explicit attribution labels, full-canvas saturated orange/yellow, ratio and repeated image descriptions. Also inspect all actual artwork: a linter cannot prove subtle color balance or detect every bare source name.
4. **Generate via Built-in ImageGen:** Invoke the **built-in ImageGen tool** with the prepared prompt and attached reference image (plus approved cover once selected). If no ImageGen tool is active in the session, output the validated prompt plan and stop—**never** substitute HTML/CSS/SVG/canvas/Pillow artwork or paid APIs.
5. **Cover Options vs. Full Build:** For new cover choices, generate 4 cover alternatives from suitable saved REG styles + 1 numbered preview board. Attach each style's actual reference. An owner pick or explicit full-build request proceeds without re-asking. Keep option numbers off final images. Previously generated unregistered directions are not eligible choices under the latest rule.
6. **Verify & Visual Diff Loop:** Run `scripts/analyze_reference.py <reference> --compare <generated>` and inspect every raster against [visual checks](references/visual-checks.md). A board-wide comparison does not verify a chosen panel or target slide ratio. Verify exact copy, zero clean-room leakage, native dimensions, and DealDock compliance. Revise concrete mismatches via ImageGen while preserving prior versions.
7. **Catalogue & Archive:** To save a reverse-engineered style permanently, run `scripts/catalogue_style.py <style-spec.json>`. Archive `design-brief.json`, any `style-spec.json`, prompts, references, versions, and `quality-review.md`. Never approve or publish on the owner's behalf.

## Supporting Resources

- [DealDock knowledge pack](references/dealdock/README.md): brand, claims truth, voice, audience, anti-AI-slop, carousel playbook, and Obsidian research (`obsidian/`) + app specs (`product/`).
- [Reverse-engineering protocol](references/reverse-engineering-protocol.md), [Style spec schema](references/style-spec-schema.json), [Brief schema](references/brief-schema.json).
- [Style catalogue](references/styles.json), [Style recipes](references/style-recipes.md), [Typography](references/typography.md), [Visual checks](references/visual-checks.md), [Sources](references/sources.json), [Architecture study](references/architecture-study.md).
- [Carousel design](references/carousel-design.md), [Added owner recipes](references/owner-design-recipes.md), [Reference rename index](references/design-reference-index.json), and full measured specs under `references/style-specs/`.
- `scripts/analyze_reference.py`, `scripts/prepare_plan.py`, `scripts/dealdock_lint.py`, `scripts/catalogue_style.py`.
- `references/examples/`: [Mode A brief example](references/examples/house-brief.example.json), [Mode B spec example](references/examples/reverse-engineered-spec.example.json).

The local visual gallery of supplied originals is `private-references/designs/GALLERY.md`. The strict design-source rule above takes precedence over older design-selection notes.
