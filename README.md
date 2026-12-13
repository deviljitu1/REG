# REG — DealDock Content & Visual Design Skill

A **DealDock-only** content and **4:5 (`1080x1350`)** image-design skill for **OpenAI Codex (`$reg`)**, adapting the evidence-first, clean-room methodology of [Reverse Engineer Anything (REA)](https://github.com/NabilRFG12/Reverse-Engineer-anything) to social graphics and carousels.

## What REG Does for DealDock

1. **DealDock Content & Claims Engine (`references/dealdock/`):**
   - Grounded in DealDock's live pilot truth (`offer-and-claims.md`, `product/workflow-and-functionality-review.md`, `product/DealDock_Product_PRD.md`), voice (`brand-voice.md`), audience (`audience.md`), content pillars (`pillars.md`), anti-AI-slop rules (`anti-ai-slop.md`), 4:5 carousel playbook (`viral-human-playbook.md`), dated owner preferences (`rejected-and-preferences.md`), and **DeltaResearch Obsidian research** (`obsidian/`).
   - `scripts/dealdock_lint.py` automatically blocks AI-slop tells, em-dashes, emoji bullets, forbidden claims (`scam detection`, `coming soon`, `auto-send`), subscription prices, `DealDock` on-art text, and orange/yellow accents on non-product posts.
2. **Mode A — REG's Saved Styles:** 22 catalogued treatments: the original seven, seven added single-image references, and eight multi-panel layout boards. Use saved whole-design styles only on explicit owner selection. [Added owner recipes](skills/reg/references/owner-design-recipes.md) describe the new visual systems; [the rename index](skills/reg/references/design-reference-index.json) preserves original filenames and image hashes.
3. **Mode B — Reverse-Engineer Any Supplied Style:** Pass any reference image through REG's 5-phase REA-for-Images loop:
   - **Scout & Measure:** `scripts/analyze_reference.py` extracts dimensions, aspect ratio, dominant hex palette, luminance, and a 3x3 spatial activity grid.
   - **Visual Deconstruction & Clean-Room Spec:** Scaffold and complete a validated `style-spec.json` (`references/style-spec-schema.json`) while stripping source text, brands, handles, faces, and watermarks (`do_not_copy`). Optionally promote into `references/styles.json` with `scripts/catalogue_style.py`.
   - **Prompt Prep & Regeneration:** `scripts/prepare_plan.py` locks **4:5 (`1080x1350`)** by default, runs `dealdock_lint.py`, and generates ImageGen prompts.
   - **Verify & Diff:** `scripts/analyze_reference.py --compare` + `references/visual-checks.md`.
4. **REG Carousel (`$reg-carousel`):** Dedicated [carousel skill](skills/reg-carousel/SKILL.md) and [shared design workflow](skills/reg/references/carousel-design.md) for reference intake, cover/body layouts, distinct slide visuals and ordered review. The planner supports slide roles, selected board panels and `approved_cover_path` for cover-to-body consistency. A style board is not a confirmed source carousel sequence.

## Using with Codex (`$reg`)

Codex discovers skills from `.agents/skills/` inside the active repository or `$HOME/.codex/skills/` globally (`SKILL.md` + `agents/openai.yaml`). Keep this repository on disk and link `skills/reg`:

* **Global Codex discovery** (recommended so `$reg` works from any repo):
  * Windows PowerShell: `New-Item -ItemType Directory -Force "$env:USERPROFILE\.codex\skills" | Out-Null; New-Item -ItemType Junction -Path "$env:USERPROFILE\.codex\skills\reg" -Target "C:\Users\Nahush Patel\Desktop\REG\skills\reg"`
  * macOS / Linux: `mkdir -p "$HOME/.codex/skills" && ln -s "$PWD/skills/reg" "$HOME/.codex/skills/reg"`
* **Repo-local Codex discovery** (`.agents/` is gitignored):
  * Windows PowerShell: `New-Item -ItemType Directory -Force .agents\skills | Out-Null; New-Item -ItemType Junction -Path .agents\skills\reg -Target "$PWD\skills\reg"`

Actual artwork uses built-in ImageGen (`SKILL.md` forbids code-drawn HTML/CSS/SVG/canvas/Pillow artwork). `analyze_reference.py` only inspects images read-only.

## Structure

- `skills/reg/SKILL.md`: Codex skill entrypoint (`$reg`).
- `skills/reg-carousel/SKILL.md`: carousel-specific entrypoint (`$reg-carousel`), installed alongside `reg`.
- `skills/reg/agents/openai.yaml`: Codex UI metadata.
- `skills/reg/references/dealdock/`: DealDock brand, claims, voice, anti-AI-slop, carousel playbook, Obsidian research (`obsidian/`), and app docs (`product/`).
- `skills/reg/references/`: reverse-engineering protocol, schemas, examples, 7 house recipes, typography notes, sources, visual checks, and architecture study.
- `skills/reg/references/style-specs/`: full measured specs for 15 added references; carousel design and owner recipe guides are linked from the skill.
- `skills/reg/scripts/`: `analyze_reference.py`, `prepare_plan.py`, `dealdock_lint.py`, `catalogue_style.py`, `test_prepare_plan.py`.
- `private-references/` & `projects/`: local raw screenshots and generated work, excluded from Git.

Both skill entrypoints are linked under this repository's `.agents/skills/` for local Codex discovery. To install globally, link both skill folders side by side. Raw reference images remain local and Git-ignored: a fresh checkout needs those images restored at the catalogue paths before close matching.
