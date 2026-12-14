# REG — DealDock Content & Visual Design Skill

A **DealDock-only** content and **4:5 (`1080x1350`)** image-design skill for **OpenAI Codex (`$reg`)**, adapting the evidence-first, clean-room methodology of [Reverse Engineer Anything (REA)](https://github.com/NabilRFG12/Reverse-Engineer-anything) to social graphics and carousels.

## What REG Does for DealDock

1. **DealDock Content & Claims Engine (`references/dealdock/`):**
   - Grounded in DealDock's live pilot truth (`offer-and-claims.md`, `product/workflow-and-functionality-review.md`, `product/DealDock_Product_PRD.md`), voice (`brand-voice.md`), audience (`audience.md`), content pillars (`pillars.md`), anti-AI-slop rules (`anti-ai-slop.md`), 4:5 carousel playbook (`viral-human-playbook.md`), dated owner preferences (`rejected-and-preferences.md`), and **DeltaResearch Obsidian research** (`obsidian/`).
   - `scripts/dealdock_lint.py` automatically blocks AI-slop tells, em-dashes, emoji bullets, forbidden claims (`scam detection`, `coming soon`, `auto-send`), subscription prices, `DealDock` on-art text, explicit source-attribution labels, and saturated orange/yellow full-canvas backgrounds. Brand orange is now used subtly across content through small accents or pale peach/neutral mixes; source attribution belongs in captions/research notes only.
2. **Mode A — REG's Saved Styles:** 22 catalogued treatments: the original seven, seven added single-image references, and eight multi-panel layout boards. These 22 original reference images ship in `skills/reg/assets/design-references/`. Before artwork, ask once whether to use saved REG, an original design, or an owner-provided reference; honor an existing clear choice. [Added owner recipes](skills/reg/references/owner-design-recipes.md) describe the new visual systems; [the rename index](skills/reg/references/design-reference-index.json) preserves original filenames and image hashes.
3. **Mode B — Reverse-Engineer Any Supplied Style:** Pass any reference image through REG's 5-phase REA-for-Images loop:
   - **Scout & Measure:** `scripts/analyze_reference.py` extracts dimensions, aspect ratio, dominant hex palette, luminance, and a 3x3 spatial activity grid.
   - **Visual Deconstruction & Clean-Room Spec:** Scaffold and complete a validated `style-spec.json` (`references/style-spec-schema.json`) while stripping source text, brands, handles, faces, and watermarks (`do_not_copy`). Register before reference-based generation in `references/styles.json` with `scripts/catalogue_style.py`.
   - **Prompt Prep & Regeneration:** `scripts/prepare_plan.py` locks **4:5 (`1080x1350`)** by default, runs `dealdock_lint.py`, and generates ImageGen prompts.
   - **Verify & Diff:** `scripts/analyze_reference.py --compare` + `references/visual-checks.md`.
4. **REG Carousel (`$reg-carousel`):** Dedicated [carousel skill](skills/reg-carousel/SKILL.md) and [shared design workflow](skills/reg/references/carousel-design.md) for reference intake, cover/body layouts, distinct slide visuals and ordered review. The planner supports slide roles, selected board panels and `approved_cover_path` for cover-to-body consistency. A style board is not a confirmed source carousel sequence.

Carousel content and artwork default to **4–5 slides total**, including cover and close. More than five requires an explicit user request (`more_slides_requested: true`). The shared `prepare_plan.validate_slide_count` helper also checks content-only drafts before any design is selected.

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
- `skills/reg/assets/design-references/`: 22 tracked owner-supplied originals (14 main references and 8 carousel boards) plus [visual gallery](skills/reg/assets/design-references/GALLERY.md).
- Six additional original HEIC carousel frames are preserved in `skills/reg/assets/design-references/carousel/incoming/carousel-1/`, pending visual inspection and registration. They are not counted among the 22 registered styles.
- `skills/reg/assets/font-references/`: five owner typography screenshots, bundled as visual references; these are not font binaries. `assets/reference-manifest.json` records the SHA-256 of all 33 original images.
- `private-references/` & `projects/`: unrelated private references and generated work, excluded from Git.

Both skill entrypoints are linked under this repository's `.agents/skills/` for local Codex discovery. To install globally, link both skill folders side by side. Registered reference images are bundled with the skill in Git: a fresh checkout can use the saved styles without asking the owner to upload them again.

Palette clarification (14 Dec 2026): other coordinated colors may lead when they suit the design. DealDock orange is an optional restrained accent or tint, not mandatory on every slide. Keep the overall series and brand tone consistent.

Latest design-choice rule (14 Dec 2026): before artwork, offer reply buttons and free-text input for saved REG, an original design, or an owner-provided reference. Wait unless the route is already chosen. Original design is allowed only after an explicit choice, recorded as `original_design_requested: true` with an `original_design` direction; it is never an automatic fallback. New owner references are inspected and registered before use. See [the workflow](skills/reg/references/design-choice.md). This updates the older blanket REG-only prohibition; no independent outside-template import is authorized.

## Review a finished carousel

The [usage rights example](examples/usage-rights/README.md) contains the approved copy, final PNGs and review notes. From the repository root, prepare its plan and check the exported files:

```sh
python3 skills/reg/scripts/prepare_plan.py examples/usage-rights/brief.json --out /tmp/usage-rights-plan.json
python3 skills/reg/scripts/check_export.py /tmp/usage-rights-plan.json examples/usage-rights
```

Use a new plan filename when revising a brief. Review the images in their numbered order against the approved text, subject and reference at phone size. Treat missing, mismatched or unreadable exports as previews.
