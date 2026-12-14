---
name: reg-carousel
description: "Create DealDock 4:5 carousel copy and coordinated artwork. Ask for the design route: bundled REG style, explicitly authorized original design, or owner-provided reference."
---

# REG Carousel

Create original DealDock carousel copy from verified research and coordinated artwork using the owner's selected design route. This skill is the carousel entrypoint for the sibling `reg` skill in this repository; keep both installed together.

## Design choice before artwork

Follow [REG's design-choice workflow](../reg/references/design-choice.md). Before artwork, ask once with reply buttons and free-text input: use a saved REG style, create an original design, or use a reference the owner will provide. Wait for the answer unless the route is already clear. Content-only drafting needs no reference. The 22 saved originals are bundled in `../reg/assets/design-references/`, including eight carousel boards; inspect and attach the selected image. Original design is allowed only after the owner explicitly chooses it (`original_design_requested: true`), never as an automatic fallback. New owner references must be inspected and registered before generation. Check bundled files before claiming absence; if a specific image is missing, offer the same choices rather than demanding a re-upload. No independent outside-template imports.

## Workflow

1. Read [REG's core instructions](../reg/SKILL.md) for current DealDock claims, brand rules, voice, reference handling and ImageGen requirements. Resolve relative resources inside that document from `skills/reg/`.
2. Read [the carousel design workflow](../reg/references/carousel-design.md). Use it for reference intake, slide roles, sequence planning, selected-panel matching, approved-cover binding and ordered output review.
3. Honor the design route selected before artwork. For saved REG, select an entry from [the catalogue](../reg/references/styles.json), read its spec and inspect/attach its bundled image. Inspect and catalogue new owner references first. For an explicitly chosen original design, define one coordinated `original_design` and record `original_design_requested: true`; do not fabricate a reference. Added recipes are in [owner-design-recipes.md](../reg/references/owner-design-recipes.md).
4. Generate fresh content from research, preserving citations and verification status. Never import screenshot copy, sample hooks, source statistics or CTAs as content. Default to **4–5 slides total**, including cover and close. Use more than five only on an explicit user request, recorded as `more_slides_requested: true`; this includes content-only drafts. Do not add slides automatically to match a reference board or fit extra research. Honor an explicit shorter count. A multi-post board does not prove source carousel order.
   Keep disclaimers, source names/citations, reference names and credits off every slide. Put required disclaimers in captions; keep sources and reference provenance in captions or research notes as appropriate. Different coordinated colors may lead when they suit the selected style. DealDock orange may appear as a small accent or light tint; it is not mandatory on every slide. Keep the series cohesive and avoid a dominant saturated orange field.
5. Use the shared scripts under `../reg/scripts/`. Pass `format: "carousel"`, ordered slides, relevant `role`/`reference_panel` values and, once chosen, `approved_cover_path` to `prepare_plan.py`. Generate and revise actual artwork with built-in ImageGen and verify each raster.
   Before handing over a content-only draft, run the shared `prepare_plan.validate_slide_count(slides, more_slides_requested=False)` count gate. Content approval is required before design when the user requests that sequence; do not generate designs during content review.

Keep the selected design system consistent within its carousel and revisions. The latest design-choice rule updates the older blanket REG-only rule: saved styles remain recommended, and an original route needs an explicit owner choice for this creative. Do not ask repeatedly during its revisions. Preserve original reference bytes, filename records and prior versions. Report actual output dimensions and unresolved limitations; delivery or review never implies publication.

The bundled visual gallery is [REG reference images](../reg/assets/design-references/GALLERY.md). The shared design-choice rule takes precedence over older design-selection notes.
