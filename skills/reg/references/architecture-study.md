# Existing design system & REA study

Inspected 13 December 2026. Sources examined for REG's dual architecture:

## Sources actually read

- `https://github.com/alchaincyf/huashu-design` (live repository/README) and installed `~/.claude/skills/huashu-design/` (`SKILL.md`, `references/modules/xiaohongshu.md`, `references/workflow.md`, `references/evolution.md`, `references/scene-templates.md`, `scripts/ref_card.py`, package metadata and licence).
- An earlier brand-specific image-post skill and local `VIDEO EDITOR/tools/image-kit/` (`layouts.md`, `render.mjs`).
- `https://github.com/NabilRFG12/Reverse-Engineer-anything` (REA) public architecture summaries/documentation via web search (agent skill + structured MCP/evidence workflow for reverse-engineering closed targets into clean-room specifications and verified reconstructions).

## What was learned and adapted

### 1. From Huashu Design & Image-Kit (Design System Structure)

| Existing mechanism | REG adaptation |
| --- | --- |
| Small entrypoint routes into media-specific modules | Narrow social-art entrypoint routes to a selected style recipe or reverse-engineering protocol |
| Style specimens with concrete layout and type systems | Owner screenshots plus seven explicit composition/type/image recipes |
| Scene template + visual style + actual subject | Prepared ImageGen prompt combines exact approved words, reference traits and one distinct subject |
| Original reference image + measurements, then comparison | Inspect the actual screenshot; compare hierarchy, silhouette, density, palette and texture after generation |
| Preferences, appearance ledger and evidence scope | Saved source IDs, original prompts, owner revisions and dormant favourites; no automatic whole-design reuse |
| Render and inspect outputs before delivery | Built-in ImageGen output inspection, exact text comparison and honest native-dimension checks |
| Direction choice before full implementation | Existing owner workflow: four options only when needed; an owner pick/full-build request proceeds directly |

### 2. From Reverse-Engineer-Anything / REA (Image Reverse-Engineering Pipeline)

| REA software pattern | REG image adaptation |
| --- | --- |
| Target scouting & readiness check | Phase 1 (`analyze_reference.py`): extract native dimensions, aspect ratio, palette hex shares, luminance and 3x3 spatial density before prompting |
| Evidence-first inspection (facts vs. assumptions) | Phase 2 (`reverse-engineering-protocol.md`): document observed pixel/layout/type facts separately from design hypotheses |
| Clean-room specification | Phase 3 (`style-spec-schema.json`): capture reusable visual grammar while isolating source text, brands, handles, faces and UI chrome in `do_not_copy` |
| Clean-room reimplementation | Phase 4 (`prepare_plan.py`): regenerate original ImageGen artwork using either saved `style_id` or custom `style_spec` + new content brief (`reg-default` or `clean-room-external`) |
| Behavioral/output verification loop | Phase 5 (`analyze_reference.py --compare` + `visual-checks.md`): check palette/ratio/whitespace drift and clean-room leakage after generation |

REG does not adopt Huashu's compulsory three-direction gate, HTML artwork renderer, mandatory visible logos, bird assets, named-artist recipes or automatic choices after a cover is selected. REG uses built-in ImageGen for artwork and read-only Python/Pillow analysis (`analyze_reference.py`) purely for objective measurement and visual diffing.

Huashu's measurement command was previously run read-only against the first two supplied screenshots (`private-references/design-measurements.json`). The first image is a four-panel reference board: its whole-image palette measures the board and must not be treated as a single output layout. The second image's measured dominant near-white share is 77.9%; that is a reference observation, not an exact requirement for every REG design.

The screenshot designs remain third-party visual references. REG contains original written recipes and original helper code, not copied renderer implementations.
