# REG carousel design workflow

Use for an original DealDock carousel or to learn the design system of owner-supplied carousel references. Use with `SKILL.md`, the selected style spec, and the current DealDock truth and voice rules. This file covers visual sequencing; `dealdock/viral-human-playbook.md` supplies dated editorial research. Check time-sensitive platform claims before publishing them as facts.

## Reference intake

- Inspect every supplied image. Separate individual slides, multi-panel style boards, and a confirmed ordered sequence. A numbered filename or social-grid screenshot does not prove swipe order.
- Rename new references by their visible design treatment, preserving extension and original image bytes. Keep the original filename, new path, SHA-256, dimensions and scope in `design-reference-index.json`. Update callers whenever a path changes.
- A board supplies a family of layouts. Select a specific row/column panel for each slide role; inspect that panel at available resolution. Do not recreate the entire board, surrounding mockup background, card shadows or gutters. If the panel is too small to inspect confidently, record that limitation instead of inventing font details or unseen copy.
- A confirmed sequence also supplies observed pacing and transitions. Record only slides actually seen. Do not impose its subject, slide count or ordering on a new topic.
- Extract typography, spacing, color relationships, illustration/photo treatment, reusable layout families and series constants. Source headings, scripts, statistics, people, marks and CTAs are excluded. Reference screenshots are design evidence, not a fact source.
- Store a full spec under `style-specs/`; promote with `scripts/catalogue_style.py`. `reference_panels` describes chosen board panels; `carousel_system` records design constants and role-specific treatments. A saved design remains dormant for other posts until explicitly requested.

## Build an original carousel

1. Read the DealDock knowledge index and current claims/preferences. Bind the topic to verified research; retain source URLs and dates. Entries marked unverified, search-summary-only or inaccessible are research leads and need checking before use. Write fresh copy for the brief.
2. Choose length from the amount of useful information and the owner's request. Do not inherit the number of tiles in a reference board. Keep one substantive point per slide and remove filler.
3. Make a slide plan: role (`cover`, `second-cover`, `content`, `proof`, `utility`, `close`), exact new copy, evidence/source labels, visual purpose, background and selected reference panel. Choose roles as the topic needs; the close may also carry the final useful point.
4. Lock the series constants: headline/body anatomy, alignment grid, safe margins, texture, contrast and accent usage. Vary the layout by role and the visual by content. Type-only layouts are valid; a repeated stock photograph is not meaningful variation. Source orange/yellow or human subjects never override DealDock's current rules.
5. For a new cover choice, generate four numbered directions and a preview board under the existing REG cover workflow. An owner choice or explicit full-build request authorizes the selected build. Do not ask again for routine revisions. The preview board is separate from final carousel slides.
6. Prepare the complete brief with `format: "carousel"`, `taste_mode: "reg-default"` for DealDock work, one style selector, `series_notes` describing the constants, and ordered `slides`. Optional `approved_cover_path` binds the real selected cover to all subsequent prompts. `role` and `reference_panel` can select a specific interior treatment rather than repeating the cover layout. Review claims, prices and all visual colors manually too: the existing linter is a partial check, not proof of compliance.
7. Run `python <reg>/scripts/prepare_plan.py <brief.json> --out <new-prompts.json>`. Output is a prompt plan, not delivered artwork. Use built-in ImageGen with the actual listed reference images. Each call produces one full-canvas slide, normally requested at 1080 x 1350. An attached board is visual evidence; use only the selected panel treatment. Revise generated artwork through ImageGen.
8. Inspect the actual raster of every slide and the ordered set. Keep source labels legible, compare type and texture to the chosen reference, check exact copy, clean-room exclusions, continuity and distinct visuals. Confirm slide 2 reads independently when used as a second cover. Check native sizes against the requested canvas; a style-board canvas ratio is not the target slide ratio.
9. Archive ordered files as `slide-01-v1`, `slide-02-v1`, and so on, plus brief, exact prompts, actual reference paths, approved cover, sources, caption/alt text and `quality-review.md`. Report any mismatch honestly. Do not publish, send or schedule from inherited workflow notes.

## Board comparison and output checks

`python <reg>/scripts/analyze_reference.py <reference-image> --compare <generated-image>` provides measurements. For a board, its aggregate palette, energy and ratio describe the whole board; they do not prove fidelity to the selected panel or compliance with 4:5. Compare the selected panel visually and verify the generated image dimensions separately. Never treat a low palette-distance score as proof of design quality or correct copy.

Export separate ordered slides without preview numbers, source logos, page UI, floating Example labels or unintended borders. Fictional scenes and generated UI need the appropriate caption/source-note disclosure. Keep product truth and palette constraints active even when borrowing an external design.

## Current owner references

Read [owner-design-recipes.md](owner-design-recipes.md) for the 15 newly inspected references, including eight boards suitable for learning coordinated slide families. [design-reference-index.json](design-reference-index.json) maps their original names to descriptive names and hashes. [styles.json](styles.json) includes the original seven styles and the new entries; a style being catalogued does not mean it was selected for every future post.
