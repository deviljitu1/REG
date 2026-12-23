# Design choice before artwork

**First, the build route ([build routes](build-routes.md)).** Check whether this session has a built-in image generator. Only ImageGen: use the ImageGen library (`styles.json`). No ImageGen: use the code library (`code-styles/registry.json`) and say so; offer only its ready styles. Both: ask in the same question below which route (ImageGen / Code / Code + ImageGen cutouts).

Before the first image generation for a new creative or carousel, ask once:

**Which design route should I use?**

- **Use a saved REG style** — choose an appropriate registered style, or use the owner's selected one.
- **Create an original design** — develop a new design for this brand and request.
- **I'll provide a reference** — wait for the owner's image in chat or their supplied file path, then inspect and register it before use.

Use a supported user-input tool with these suggested reply buttons and its built-in free-text field. In Codex, `functions.request_user_input_async` takes one question with `title` and the three strings in `options`; in Claude Code, use `AskUserQuestion`. The UI supplies free-text automatically. Do not add an Other button. Discover equivalent supported tools in other hosts; a Plan-only tool is not available outside Plan mode. If no button tool is available, show the numbered choices in chat and accept a number or typed instructions. Do not claim to have shown buttons when the host cannot render them. Do not ask for image uploads through a text-only input tool; after the owner chooses to provide a reference, accept the attachment in chat.

Wait for the reply before generating artwork. Content-only research/drafting may continue. A clear choice already made in the current request or conversation counts: a selected saved style, attached design reference, or explicit instruction to create an original design needs no repeated question. Routine revisions keep that choice. A generic "make an image" or "go on" is not authorization for an original design. A saved style is the default recommendation, but a preselected button or silence is not an answer.

## Follow the selected route

- **Saved style, code route:** read `code-styles/registry.json`, pick by content from the `ready` styles, inspect its `reference_file`, then follow [build routes](build-routes.md) (`render_code_slides.py`). An original design or owner reference on the code route means adding a new coded style first (`code-styles/README.md`).
- **Saved REG:** read `styles.json`, resolve and inspect the actual bundled image under `skills/reg/assets/design-references/`, then attach it during ImageGen. Resolve paths from the skill/repository, not the current working directory. Bundled images ship in Git. A catalogue description is not proof that the image is absent. If the selected file is missing, check its bundled location and the older local `private-references/designs/` location (including `SINGLE-IMAGE/` and `CAROUSEL/`); report the specific missing file only after checking. Offer another available saved style, an original design, or an owner reference using the same choice UI. Do not default to demanding a re-upload of all templates.
- **Original design:** this is an explicit exception to the older blanket REG-only rule, only for the current creative and its revisions. Record `original_design_requested: true` plus an `original_design` object in the brief (name, image_policy, composition, prompt_dna, do_not_copy). Never fabricate a reference path or claim it matches a saved template. Use `taste_mode: "reg-default"`. No independent external-template search/import is authorized by this choice. Do not add the generated design to the saved library or call it owner-approved unless the owner selects it for saving.
- **Owner reference:** accept their actual file, inspect and catalogue the design, and generate using that registered style. Preserve the source image bytes. Store a design for one brand in that brand's `Brand/style-library/` (`catalogue_style.py --brand <brand>`); store a design for every brand in the skill's `assets/design-references/`. Keep unrelated private files outside both.

All routes keep the brand's claims, original-content, name-on-art, art-ban, palette, off-artwork-sources and canvas rules from `brand.json`. **Design freedom inside any route:** never turn saved styles into cookie-cutter clones — keep truth, brand colors, bans, and mobile readability fixed, while letting framing, camera angle, focal hierarchy, asymmetry, and texture adapt freely to the brand's voice and each slide's point. Carousels still default to 4–5 total slides and preserve one coordinated system. If content approval was requested before design, honor it before the design-choice/generation stage.
