---
name: reg
description: "DealDock-only content and 4:5 single-post or carousel design. Generates original creator-economy content from research using explicitly selected saved styles or reverse-engineering supplied design references."
---

# REG — DealDock Content & Visual Design Skill

Create **DealDock-only** social content and **4:5 (`1080x1350`)** visual artwork using either **REG's saved house styles** (Mode A) or **reverse-engineering any supplied reference image** into a clean-room style spec (Mode B). All copy, claims, hooks, and visuals must obey DealDock's live pilot truth, voice, and anti-AI-slop standards.

## DealDock-Only Context (Read Before Any Copy)

1. Read **[DealDock knowledge index](references/dealdock/README.md)**, **[offer & live claims](references/dealdock/offer-and-claims.md)**, **[brand voice](references/dealdock/brand-voice.md)**, and **[rejected & preferences](references/dealdock/rejected-and-preferences.md)** (newest dated rule wins).
2. Read **[pillars](references/dealdock/pillars.md)**, **[audience](references/dealdock/audience.md)**, **[anti-ai-slop](references/dealdock/anti-ai-slop.md)**, and **[viral-human-playbook](references/dealdock/viral-human-playbook.md)** before writing hooks, carousels, or captions.
3. For sourced creator-economy facts, payment lag stats, rate-card benchmarks, and scam red flags, cite only verified entries from **[Obsidian research](references/dealdock/obsidian/)** (`Instagram-Research-Digest.md`, `05-voice-of-customer.md`, `15-stat-bank-and-topic-demand.md`, `fake-brand-collab-scams.md`). Entries marked unverified, inaccessible or search-summary-only need verification before use. Generate original copy; inherited sample wording is not a content bank.
4. For carousel requests or carousel-reference intake, read **[carousel design workflow](references/carousel-design.md)**. The dedicated `$reg-carousel` entrypoint lives in sibling `skills/reg-carousel/` and uses this same knowledge pack and planner.

### Non-Negotiable DealDock Rules

- **What DealDock is:** A revenue recovery inbox for Instagram-first & email commerce creators (IN + US). Sorts DMs/emails by estimated monetary value, separates spam, routes uncertain items to Review, drafts replies in the creator's voice, requires human approval before every send, and logs confirmed deals in a Revenue Ledger.
- **Live pilot claims only:** Claim only Instagram DMs + email (`"Instagram, email and more"`). **Never claim or show** invoices, payment reminders, follow-up nudges, or scam warnings as live yet; **never claim** `"scam detection"` (say `"pause and check"`), `"coming soon"`, self-serve signup, open US signup, or auto-send/autopilot.
- **No prices in content:** Never print ₹4,000 / \$49 / \$99 / \$179 in posts or captions. Use `"Comment PILOT"` or a free template CTA.
- **Content mix:** ~90% high-trust creator education (`craft-tools-psychology`, `fast-news`, `money-brand-deals`), ~10% `dealdock-build`. Cap DM/inbox-only topics at 1 in 12 ideas. Always pass `anti-ai-slop.md` (zero em-dashes, arrows, emoji bullets, `"unlock"`, `"game-changer"`, `"delve"`, etc.).
- **Product vs non-product palette:** DealDock orange `#FF7A1A` is allowed **only** on product/feature posts (`is_product_post: true`), never on craft/news/money posts. Never use yellow `#F9D84A`.
- **Unbranded & faceless:** Omit `DealDock` wordmarks, advertiser logos, handles, watermarks, floating `Example` labels, founder faces, hands, and the Manta Scout character from artwork. Disclose `"Example"` or `"AI-generated scene"` in captions/source notes when applicable.

## Dual Visual Modes

- **Mode A — Saved REG Styles:** Use a saved whole-design style only when the owner explicitly selects or requests it. Read [the style catalogue](references/styles.json), [original recipes](references/style-recipes.md), or [added owner recipes](references/owner-design-recipes.md). New posts otherwise get fresh directions. The catalogue contains single-image references and coordinated layout boards; a board is not a verified swipe sequence.
- **Mode B — Reverse-Engineer Any Supplied Style:** Given any reference image, run [the reverse-engineering protocol](references/reverse-engineering-protocol.md) (`analyze_reference.py` -> clean-room `style-spec.json` -> `prepare_plan.py` -> ImageGen -> `--compare`).

## Core Workflow (Content + REA-for-Images)

1. **Brief & Topic Validation:** Confirm DealDock pillar, target market (India/US/both), approved copy (checked against `anti-ai-slop.md` and `offer-and-claims.md`), slide count, and visual mode (`style_id` for Mode A, or target image path for Mode B). **Always default to 4:5 (`1080x1350`)**—only change aspect ratio if explicitly requested (`custom_size_requested: true`). For carousels, use `carousel-design.md` for the selected design system and content-driven slide roles, and `viral-human-playbook.md` for dated editorial research. A type-only slide can have its own distinct typographic visual.
2. **Scout & Evidence Deconstruction:** Run read-only `scripts/analyze_reference.py <image>` on the chosen reference image and inspect it visually.
   - For Mode A, read its recipe in [style recipes](references/style-recipes.md).
   - For Mode B, run `scripts/analyze_reference.py <image> --scaffold <style-spec.json> --id <id> --name "<Name>"`, complete all `TODO:` fields with observed hierarchy, typography anatomy, medium/texture, layout anchors, and an explicit `do_not_copy` clean-room list. For multi-panel boards, isolate one panel only.
3. **Prepare & Lint Prompts:** Resolve scripts relative to this skill directory (`scripts/`). Run `scripts/prepare_plan.py <brief.json> --out <prompts.json>` — this automatically runs `dealdock_lint.py` (blocking AI slop, forbidden claims, prices, DealDock on-art text, non-product orange/yellow, non-4:5 ratios, and duplicate slide imagery).
4. **Generate via Built-in ImageGen:** Invoke the **built-in ImageGen tool** with the prepared prompt and attached reference image (plus approved cover once selected). If no ImageGen tool is active in the session, output the validated prompt plan and stop—**never** substitute HTML/CSS/SVG/canvas/Pillow artwork or paid APIs.
5. **Cover Options vs. Full Build:** For new cover choices, generate 4 distinct cover directions + 1 numbered preview board; an owner pick or explicit full-build request proceeds without re-asking. Keep option numbers off final images.
6. **Verify & Visual Diff Loop:** Run `scripts/analyze_reference.py <reference> --compare <generated>` and inspect every raster against [visual checks](references/visual-checks.md). A board-wide comparison does not verify a chosen panel or target slide ratio. Verify exact copy, zero clean-room leakage, native dimensions, and DealDock compliance. Revise concrete mismatches via ImageGen while preserving prior versions.
7. **Catalogue & Archive:** To save a reverse-engineered style permanently, run `scripts/catalogue_style.py <style-spec.json>`. Archive `design-brief.json`, any `style-spec.json`, prompts, references, versions, and `quality-review.md`. Never approve or publish on the owner's behalf.

## Supporting Resources

- [DealDock knowledge pack](references/dealdock/README.md): brand, claims truth, voice, audience, anti-AI-slop, carousel playbook, and Obsidian research (`obsidian/`) + app specs (`product/`).
- [Reverse-engineering protocol](references/reverse-engineering-protocol.md), [Style spec schema](references/style-spec-schema.json), [Brief schema](references/brief-schema.json).
- [Style catalogue](references/styles.json), [Style recipes](references/style-recipes.md), [Typography](references/typography.md), [Visual checks](references/visual-checks.md), [Sources](references/sources.json), [Architecture study](references/architecture-study.md).
- [Carousel design](references/carousel-design.md), [Added owner recipes](references/owner-design-recipes.md), [Reference rename index](references/design-reference-index.json), and full measured specs under `references/style-specs/`.
- `scripts/analyze_reference.py`, `scripts/prepare_plan.py`, `scripts/dealdock_lint.py`, `scripts/catalogue_style.py`.
- `references/examples/`: [Mode A brief example](references/examples/house-brief.example.json), [Mode B spec example](references/examples/reverse-engineered-spec.example.json).
