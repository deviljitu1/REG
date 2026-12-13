---
name: reg-carousel
description: Create DealDock 4:5 carousels or extract reusable carousel design systems from owner-supplied references. Use for coordinated slide layouts, cover-to-body consistency, and carousel reference intake within REG.
---

# REG Carousel

Create original DealDock carousel copy from verified research and coordinated artwork from the owner's selected visual references. This skill is the carousel entrypoint for the sibling `reg` skill in this repository; keep both installed together.

1. Read [REG's core instructions](../reg/SKILL.md) for current DealDock claims, brand rules, voice, reference handling and ImageGen requirements. Resolve relative resources inside that document from `skills/reg/`.
2. Read [the carousel design workflow](../reg/references/carousel-design.md). Use it for reference intake, slide roles, sequence planning, selected-panel matching, approved-cover binding and ordered output review.
3. Read only the chosen entry in [the style catalogue](../reg/references/styles.json), its linked full style spec, and its actual reference image. New owner references have descriptive recipes in [owner-design-recipes.md](../reg/references/owner-design-recipes.md). Inspect every supplied sequence/board before describing it.
4. Generate fresh content from research, preserving citations and verification status. Never import screenshot copy, sample hooks, source statistics or CTAs as content. The current brief determines slide count. A multi-post board does not prove source carousel order.
5. Use the shared scripts under `../reg/scripts/`. Pass `format: "carousel"`, ordered slides, relevant `role`/`reference_panel` values and, once chosen, `approved_cover_path` to `prepare_plan.py`. Generate and revise actual artwork with built-in ImageGen and verify each raster.

Keep selected whole-design styles specific to the current carousel and its revisions unless the owner explicitly asks to reuse one. Preserve original reference bytes, source-to-new filename records and prior output versions. Report actual output dimensions and unresolved limitations; delivery or review never implies publication.
