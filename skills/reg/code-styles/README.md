# Code library (Claude): REG styles built in code

These styles are rendered with code (Remotion stills), so an agent without ImageGen can make finished slides with exact text for any brand. The ImageGen library (Codex) is `../references/styles.json`; the two are kept separate. Route rules: `../references/build-routes.md`.

| Style | Template | Pictures | Roles |
|---|---|---|---|
| minimal-creator-editorial | `styles/MinimalCreatorEditorial.tsx` | optional small cutout | all |
| jumbo-type | `styles/JumboType.tsx` | none (type only) | cover, second-cover, close |

Colours come from the brand, never from the template: the brief sets each slide's background (checked against the brand's `never_use` and `avoid_full_canvas` and the feed role), text turns dark or cream to stay readable, and small marks (dashes, underlines) use the brand's boldest colour that shows on that background.

## Install once

The renderer lives in `../renderer/` and needs Node 20 or newer: `cd <skill>/renderer && npm install`. With the headless Chrome Remotion downloads on the first render, it takes about 900 MB of disk; it is git-ignored. Then from the owner's workspace:

`python <skill>/scripts/render_code_slides.py BRANDS/<SLUG>/Building/<post>/brief.json`

It writes `slide-01-v1.png` ... and `sheet-v1.png` next to the brief, plus a code-route `plan.json`; the next render becomes `v2`. `post_folders.py approve` picks the newest version as usual.

## Ready-made templates (edit and re-render)

`templates/` holds briefs you can reuse; `templates/previews/` shows each one with the sample café brand.

| Template | Style | What it is |
|---|---|---|
| `carousel-minimal-5.brief.json` | minimal-creator-editorial | 5-slide carousel: cover, point, steps, copy-this message, close |
| `single-jumbo.brief.json` | jumbo-type | Single image or carousel cover, giant type |

To use one: copy it to `BRANDS/<SLUG>/Building/<post>/brief.json`, set `brand`, replace `headline`, `body`, `background` and `caption` (the sample copy is filler), then render. Never edit the template itself for one post.

## Add a collected design

1. **Save the reference image** in `../assets/design-references/` (or point at the existing image when it copies an ImageGen-library style).
2. **Check it can be built in code.** Good: flat colour, type, rules, shapes, labels, grids, simple paper edges. Not good: photos, painted illustration, real paper texture or shadows that carry the look. Those belong in the ImageGen library.
3. **Write the template** `styles/<PascalName>.tsx`: a component taking `RegSlideProps`. Use `FitText` (or the jumbo fit loop) so text never overflows. Fonts from `@remotion/google-fonts` only (free licence). Use `slide.background`, `inkFor()` and `accent` for colour; never hard-code a brand colour. No logos, handles, page numbers or source names on the art.
4. **Register it:** add it to `TEMPLATES` in `RegSlide.tsx` and an entry in `registry.json` (id, name, template, `reference_file` relative to the skill folder, suggested_backgrounds, fonts, pictures, roles, word limits, `status: ready`).
5. **Test:** `cd <skill>/renderer && npx tsc --noEmit`, render a real brief with every role the style supports, look at each slide next to the reference, then run the unit tests (`python -m unittest discover -s skills/reg/scripts -t skills/reg/scripts`; add `REG_RENDER_TEST=1` to include a real render).
