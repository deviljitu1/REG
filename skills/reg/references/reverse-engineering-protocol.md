# REG Reverse-Engineering Protocol (REA for Images)

REG adapts the evidence-first, clean-room methodology of **Reverse Engineer Anything (REA)** to visual design and social graphics. Instead of reverse-engineering compiled binaries with Ghidra, REG reverse-engineers **any reference image** into a structured, verifiable style specification, strips away proprietary/source content, and regenerates original artwork via ImageGen—either in **REG's own house taste** or in a **clean-room match of a supplied style**.

Before artwork, follow [design-choice.md](design-choice.md): ask once with buttons/free text unless the owner already chose. This protocol covers the two reference routes; an explicitly chosen original route skips reference analysis and uses its recorded direction with `original_design_requested: true`.

## Reference operating modes

| Mode | When to use | Style source | Guardrails |
| :--- | :--- | :--- | :--- |
| **Mode A: Saved REG Styles** | Owner selects the saved route; choose a suitable registered style by content if unnamed | `references/styles.json` + `skills/reg/assets/design-references/` | Full REG house defaults (unbranded, faceless, permitted palette, `references/typography.md`); REG catalogue only |
| **Mode B: Owner Reference Intake** | Owner supplies a new design to add to REG | Inspect/measure the owner's file, complete its spec, and catalogue it before generation | No independently sourced or invented styles; generate only after registration with the actual reference attached |

---

## Five-phase reverse-engineering workflow

### Phase 1: Intake & Scout
Before describing or copying a reference image, establish hard boundaries:
1. **Inspect the actual image file.** Never guess unseen slides or extrapolate from a URL or filename alone.
2. **Run read-only measurement** with `scripts/analyze_reference.py <image>` to collect native dimensions, aspect ratio, dominant hex palette, luminance spread, near-white/dark field share, and a 3x3 spatial energy/density grid.
3. **Classify the reference scope:** single post, carousel slide, or multi-panel board (like `01_micro-doodles-board.png`). For multi-panel boards, isolate **one** panel's treatment—never reproduce the board grid itself.
4. **Carousel-specific intake:** Read [carousel-design.md](carousel-design.md). Distinguish a style board from a confirmed sequence, record role-to-panel choices and preserve the extracted series system when cataloguing.

### Phase 2: Evidence-Backed Visual Deconstruction
Deconstruct the image across six observable axes. Keep **Observed Evidence** (what is visibly/measurably in the pixels) strictly separated from **Design Hypotheses** (why it works or how to adapt it):

1. **Hierarchy & Reading Order:** What is read first, second, third? Approximate zone shares (e.g., upper 30% heading, lower 60% hero object, generous breathing space).
2. **Typography Anatomy:** Weight, width, case, serif vs. grotesk, italic contrast, letter spacing, baseline tilts/overlaps, and supporting copy size. Note font names as unverified unless a verified font file exists.
3. **Subject & Image Policy:** Does the style *require* an object/scene (`required`), use one conditionally (`conditional` / `optional`), or rely purely on letterforms (`none`)? Identify the medium (studio cutout, grainy monochrome, halftone/newsprint, photo + ink doodles, composite scene).
4. **Layout Anchors & Negative Space:** Alignment axis, diagonal vs. centered anchoring, overlapping edges, background quietness, and whether subjects sit free on the field vs. inside a shape/disk (never default to generic rounded stock cards unless the reference actually uses one).
5. **Color & Contrast System:** Background field temperature, primary ink color, and whether accents are concentrated in one geometric shape or isolated detail.
6. **Texture, Lighting & Artifacts:** Paper grain, halftone dots, ink stroke weight, torn paper rims, drop shadows, or shared directional lighting.

### Phase 3: Clean-Room Specification
Translate Phase 2 evidence into a portable `style-spec.json` conforming to [style-spec-schema.json](style-spec-schema.json).

**Clean-room rule (strict):**
- **Keep:** layout geometry, typographic contrast, scale ratios, medium/texture treatment, lighting logic, negative space discipline, and color relationships.
- **Strip (`do_not_copy`):** source headlines, claims, statistics, numbers, brand names, logos, advertiser marks, social handles, QR codes, UI chrome/arrows, watermarks, floating `Example` tags, and recognizable source faces/mascots.

Before using a new owner-supplied design, save its reference screenshot: for one brand, in `BRANDS/<SLUG>/Brand/style-library/` and register it with `catalogue_style.py <spec> --brand <slug>`; for every brand, under `skills/reg/assets/design-references/` with an entry in [styles.json](styles.json) and [style-recipes.md](style-recipes.md).

### Phase 4: Content Binding & Regeneration
1. **Decide imagery from the new brief's content** (never reuse the reference's subject just because it was in the screenshot). Each carousel slide needs a distinct `image_description` tied to that slide's point.
2. **Lock 4:5 canvas (`1080x1350`) by default:** Adapt the reference layout cleanly to 4:5 portrait unless the user explicitly requests a different size (`custom_size_requested: true` in the brief).
3. **Choose the brief's `taste_mode`:**
   - `reg-default` (default for all REG work): enforces the brand's name, art and colour rules from `brand.json` while borrowing the target's layout/type/medium grammar.
   - `clean-room-external`: legacy compatibility selector for an already registered owner-reference style. It is not permission to source or invent an outside design. For brand work use `reg-default` and current owner rules.
4. **Prepare prompts** via `scripts/prepare_plan.py <brief.json> --out <prompts.json>`.
5. **Invoke built-in ImageGen** with both the prepared prompt and the actual reference image(s). If generating a carousel after cover approval, pass both the style reference and the approved cover image.

### Phase 5: Verification & Visual Diff Loop
1. **Quantitative check:** Run `scripts/analyze_reference.py <reference_image> --compare <generated_image>` to inspect native dimensions, aspect ratio, palette and luminance. A board-wide comparison does not establish selected-panel fidelity or the target slide ratio; inspect the panel visually and check output size separately.
2. **Qualitative check:** Inspect the generated raster visually against [visual-checks.md](visual-checks.md).
3. **Clean-room leakage audit:** Confirm zero copied source headlines, logos, handles, UI arrows, or unintended faces/mascots leaked from the reference image.
4. **Targeted revision:** When a trait drifts (e.g., cutout turned into a framed box, headline lost weight contrast, or background lost paper grain), describe the exact pixel-level mismatch and revise via ImageGen rather than restarting blindly.
