# Build routes: ImageGen library and code library

REG keeps **two design libraries**. Which one an agent uses depends on the tools it has. Both use the same brand profile, brief, copy and fact checks, feed theme and post folders.

| Library | Who uses it | Where | How slides are made |
|---|---|---|---|
| **ImageGen library** | Codex, or any agent with a built-in image generator | [styles.json](styles.json) + `assets/design-references/` (23 styles) and the brand's `Brand/styles.json` | `prepare_plan.py` → ImageGen with the style's real reference image |
| **Code library** | Claude, or any agent without an image generator | [code-styles/registry.json](../code-styles/registry.json) + `code-styles/styles/*.tsx` | `render_code_slides.py` → Remotion still render, exact text |

## Which route

1. **Only ImageGen (Codex):** use the ImageGen library. All its styles are allowed.
2. **No ImageGen (Claude):** use the code library only, and say so. Offer only styles in `code-styles/registry.json` with `status: ready`. Never offer an ImageGen-library style, and never fake one in code.
3. **Both available:** ask the owner once per post, in the same question as the [design choice](design-choice.md):
   - **ImageGen:** the ImageGen library, as in rule 1.
   - **Code:** the code library, as in rule 2.
   - **Code + ImageGen cutouts:** a code-library layout plus small object pictures made with ImageGen (below).

An ImageGen-library style is never redrawn in HTML, CSS, SVG, canvas or Pillow. Code artwork is allowed only through a style in the code library. One post folder uses one route: the code route writes its own `plan.json` and refuses to replace an ImageGen plan.

## Code route steps

1. **Install once** (Node 20+): `cd <skill>/renderer && npm install`. The first render also downloads Remotion's headless Chrome; together they take about 900 MB of disk.
2. **Brief:** write `BRANDS/<SLUG>/Building/<post>/brief.json` as usual ([brief schema](brief-schema.json)) with `brand` and a code-library `style_id`. Each slide's `background` is any six-digit hex the brand allows: text turns dark or cream by itself, mid-tones that can't be made readable are refused, and the brand's `never_use` and `avoid_full_canvas` colours are refused. A brand with a feed theme needs `feed_role`, and the cover takes that role's colour. Ready-made starting points: `code-styles/templates/`.
3. **Render:** `python <skill>/scripts/render_code_slides.py BRANDS/<SLUG>/Building/<post>/brief.json`. It runs the brand's copy, claim, amount, name and colour checks, the style's roles and word limits and the feed check, then writes `slide-01-v1.png` ..., `sheet-v1.png` and `plan.json` next to the brief. Each re-render is the next version (`v2`, `v3` ...); earlier versions stay.
4. **Look** at every slide at phone size ([visual checks](visual-checks.md)): text fits, nothing overlaps, no lone word on the last line where it reads badly. Change the copy or background and re-render rather than accepting a weak slide.
5. **Cover picks:** make the cover options from the code-library styles that support the `cover` role (and from different allowed backgrounds when there are fewer than 4 styles), then the usual cover-pick flow.
6. **Approve** as usual with `post_folders.py approve`, only after the owner says so.

## Real photo slides (both libraries)

For a calendar row with `visual_type: original-photo`, or when the owner wants their own photo posted clean, never generate or redraw the picture.

1. In `brief.json`, give the slide only `"original_photo": true` and `"image_source": "Research/media/<photo>"` (a path inside the brand folder). It takes no headline, body or background. A single photo post needs no `style_id`; a carousel still needs one for its designed slides.
2. **Photo post, or the ImageGen library:** run `prepare_plan.py` and save the result as `plan.json`, then run the `crop-photo` command it gives for each photo slide.
   **Code library carousel:** `render_code_slides.py` crops the photo slides itself.
3. Look at the crop. To keep the subject in frame, run `post_folders.py crop-photo <brand> <post> "<photo>" --slide N --center X Y` (0 to 1 each) for a new version.

## Code + ImageGen cutouts (both available)

- `render_code_slides.py <brief.json> --request-cutouts` writes `cutouts-request.md` in the post folder: one row per slide with an `image_description`.
- The agent with ImageGen makes each transparent PNG and saves it as `cutouts/slide-NN.png` in the post folder. Claude cannot start Codex itself: hand over through the shared agent log, or the owner passes it on.
- Re-render. Slides with a cutout file get it; the rest stay type-led. Styles whose `pictures` is `none` never take cutouts.

## Adding a design to the code library

See [code-styles/README.md](../code-styles/README.md).
