# REG: handoff for another AI

Updated 14 December 2026, Asia/Calcutta. Read this first, then `skills/reg/SKILL.md` and `skills/reg/references/dealdock/README.md`.

## Owner goal

Build **REG (Reverse Engineer Graphics)** as a **DealDock-only** content and **4:5 (`1080x1350`)** visual design skill for **OpenAI Codex (`$reg`)**, adapting [Reverse Engineer Anything (REA)](https://github.com/NabilRFG12/Reverse-Engineer-anything) for images.

REG combines:
1. **DealDock-only content & truth rules (`skills/reg/references/dealdock/`):** Copied directly from `C:\Users\Nahush Patel\Desktop\DEALDOCK CONTENT MANAGER`, `D:\Documents\ChatGPT\DealDock APP\dealdock-app`, and the Obsidian vault `D:\Documents\DeltaResearch\Delta Research`.
2. **Mode A — Saved REG styles (`references/styles.json`):** 22 catalogued styles: the original seven, seven added single-image references, and eight multi-panel boards. Saved whole-design styles require explicit owner selection for another post; no automatic rotation.
3. **Mode B — Reverse-engineer any supplied image style:** Evidence-first measurement (`analyze_reference.py`) -> clean-room `style-spec.json` -> DealDock-linted `prepare_plan.py` -> ImageGen -> `analyze_reference.py --compare`.
4. **Carousel entrypoint:** `skills/reg-carousel/SKILL.md` (`$reg-carousel`) uses the shared `skills/reg/references/carousel-design.md` workflow. The planner supports slide roles, board panel selection, and `approved_cover_path` binding. Both skills have local `.agents/skills/` junctions.

## Owner reference intake (14 December 2026)

- Inspected and descriptively renamed 15 newly supplied images without changing their bytes: seven individual designs and eight multi-panel boards in `private-references/designs/carousel/`.
- Original/new names, SHA-256 and dimensions: `skills/reg/references/design-reference-index.json`. All 15 hashes were checked after renaming.
- Measured full specs: `skills/reg/references/style-specs/`; readable design-only recipes: `skills/reg/references/owner-design-recipes.md`. Source text/claims are not imported as content.
- Boards supply layout families; they do not prove original swipe order. The new brief determines slide count and sequencing.
- Validation: 20 unit tests pass, both skill entrypoints validate, all 15 full specs validate against their JSON schema, and all 22 saved-style briefs prepare successfully.
- The earlier audit's unresolved issues are documented in local `projects/reference-intake/audit-findings.md`: leftover sample wording/stale workflow references and incomplete linter enforcement. Do not claim the whole knowledge pack is research-only or comprehensively validated.

## DealDock product & content rules (summary)

- **What DealDock is:** Revenue recovery inbox for Instagram-first & email commerce creators (India ₹4L–₹40L/mo, global \$5K–\$50K/mo) and talent managers. Sorts DMs/emails by estimated value, separates spam, routes uncertain messages to Review, drafts replies in the creator's own voice, requires **human approval before every send** (never auto-sends), and records closed deals in a Revenue Ledger.
- **Live pilot truth (`offer-and-claims.md`):** Live today: Instagram DMs + email (`"Instagram, email and more"`). Built but NOT live for pilot creators yet: invoices, payment reminders, follow-up nudges, scam warnings. **Never claim:** `"scam detection"`, `"coming soon"`, self-serve signup, open US signup, auto-send, or subscription prices (`₹4,000`/`\$49` in content; CTA is `"Comment PILOT"`).
- **Content & copy (`anti-ai-slop.md`, `pillars.md`, `viral-human-playbook.md`):** ~90% creator education (craft/tools/psychology, fast news, brand-deal money/contracts) and ~10% DealDock/behind-the-build; cap DM-only ideas at 1 in 12. Automated `dealdock_lint.py` enforces zero AI slop words, zero em-dashes/arrows/emoji bullets, zero forbidden claims, and zero subscription prices.
- **Visual & brand rules (`rejected-and-preferences.md`):**
  - **Always 4:5 (`1080x1350`)** unless explicitly requested otherwise (`custom_size_requested: true`).
  - **Unbranded & faceless artwork:** No `DealDock` wordmark/logo on artwork, no floating `Example` labels (disclose `"Example"` / `"AI-generated scene"` in captions), no founder faces/hands, no Manta Scout character.
  - **Palette:** DealDock orange `#FF7A1A` ONLY on product/feature posts (`is_product_post: true`), never on non-product posts; never yellow `#F9D84A`.
  - **Distinct imagery:** Every carousel slide needs a distinct content-relevant subject; never repeat the same desk photo.
  - **Built-in ImageGen only:** Never draw artwork with HTML/CSS/SVG/canvas/Pillow or paid APIs. `analyze_reference.py` is read-only.

## Why Markdown (`.md`) over OG `.html` / `.xlsx` source files

The Obsidian vault's original exports (`dealdock-instagram-research.html` 927 KB, `.xlsx` workbook, `.csv`) remain untouched in `D:\Documents\DeltaResearch\Delta Research\Instagram\Source files\`. REG stores the structured `.md` files in `references/dealdock/` because Markdown is compact, zero-noise, and directly readable by Codex without binary parsing.

## Git & Verification status

- Git remote: `https://github.com/deviljitu1/REG.git` (`main`). `.gitignore` excludes `.agents/`, `pyrefly.toml`, `private-references/`, `projects/`, and caches.
- Smoke test sample generated under `projects/reg-smoke-test/` (`slide-01-v1.jpg`, `864x1152` `3:4` due to `generate_image` preset limit; documented honestly in `quality-review.md`).
- Local discovery: `.agents/skills/reg` and `.agents/skills/reg-carousel` point to this checkout. Global skill links were not added. Raw images remain Git-ignored and must be restored separately on a fresh checkout.
- Pending: commit & push integration updates to `https://github.com/deviljitu1/REG.git` when requested.
