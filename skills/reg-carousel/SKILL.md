---
name: reg-carousel
description: Create DealDock 4:5 carousels using only saved REG design styles and the owner's actual reference images. Use for carousel copy, coordinated slide layouts, and owner-supplied reference intake. No outside or independently invented designs.
---

# REG Carousel

Create original DealDock carousel copy from verified research and coordinated artwork using only saved REG catalogue designs and their actual reference images. This skill is the carousel entrypoint for the sibling `reg` skill in this repository; keep both installed together.

## Strict design-source rule

**Always use the owner's existing REG styles. No outside designs or independent design invention.** Every cover alternative, interior slide and revision must use a registered style backed by the actual owner-supplied image in `private-references/designs/` or its `carousel/` folder. Inspect and attach that image. Do not substitute external templates, generic layouts, fresh ImageGen directions or the earlier unregistered cover previews. Adapt new copy, relevant subjects and permitted colors within the saved visual grammar. Only a new reference supplied by the owner may expand REG. If the required reference is missing, report its path and stop artwork generation.

## Workflow

1. Read [REG's core instructions](../reg/SKILL.md) for current DealDock claims, brand rules, voice, reference handling and ImageGen requirements. Resolve relative resources inside that document from `skills/reg/`.
2. Read [the carousel design workflow](../reg/references/carousel-design.md). Use it for reference intake, slide roles, sequence planning, selected-panel matching, approved-cover binding and ordered output review.
3. Select an entry from [the REG catalogue](../reg/references/styles.json), by content when the owner has not specified one. Read its full spec and inspect/attach its actual reference image. Every cover alternative and interior treatment must use REG; no fresh/unregistered ImageGen direction. New owner references must be inspected and catalogued before use. Added recipes are in [owner-design-recipes.md](../reg/references/owner-design-recipes.md).
4. Generate fresh content from research, preserving citations and verification status. Never import screenshot copy, sample hooks, source statistics or CTAs as content. Default to **4–5 slides total**, including cover and close. Use more than five only on an explicit user request, recorded as `more_slides_requested: true`; this includes content-only drafts. Do not add slides automatically to match a reference board or fit extra research. Honor an explicit shorter count. A multi-post board does not prove source carousel order.
   Keep source names/citations in captions and research notes, never on slide artwork. Different coordinated colors may lead when they suit the selected style. DealDock orange may appear as a small accent or light tint; it is not mandatory on every slide. Keep the series cohesive and avoid a dominant saturated orange field.
5. Use the shared scripts under `../reg/scripts/`. Pass `format: "carousel"`, ordered slides, relevant `role`/`reference_panel` values and, once chosen, `approved_cover_path` to `prepare_plan.py`. Generate and revise actual artwork with built-in ImageGen and verify each raster.
   Before handing over a content-only draft, run the shared `prepare_plan.validate_slide_count(slides, more_slides_requested=False)` count gate. Content approval is required before design when the user requests that sequence; do not generate designs during content review.

Keep the selected design system consistent within its carousel and revisions. The latest REG-only rule authorizes choosing/reusing suitable registered designs for future DealDock work; it supersedes the old fresh-direction and explicit-reuse-only defaults. Preserve original reference bytes, filename records and prior versions. Report actual output dimensions and unresolved limitations; delivery or review never implies publication.

The local visual gallery is `private-references/designs/GALLERY.md`. The strict design-source rule takes precedence over older design-selection notes.
