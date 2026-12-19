# Reference fidelity and review

Choose the features intended to carry over before generation. Compare the actual reference image and result, not just their style names. For a multi-panel reference board compare the chosen panel's treatment; do not reproduce the reference board itself.

Check these observable traits:

- **Hierarchy:** headline remains the first read; body fits the requested density. Line breaks and type scale match the intended visual rhythm.
- **Type anatomy:** width, weight, serif structure, italics, counters and overlap match the chosen recipe or reverse-engineered spec. Record named fonts as unverified when only a screenshot is available.
- **Composition:** subject position, relative area, negative space, overlap and edge cropping follow the intended anchors. Percentages in style recipes are starting estimates, not measured exact geometry.
- **Image treatment:** cutout edge, photographic realism, monochrome/grain, doodle stroke or composite lighting is consistent with the selected reference.
- **Subject relevance:** the main object or scene makes the approved post or slide point visible. Compare it with the written `image_description`. Reference people, poses, furniture, and props are absent unless the new content independently calls for them. If the output repeats a reference subject, revise the image while keeping the chosen treatment.
- **Series:** common type/spacing/image language; distinct relevant image on each slide. Background changes follow the chosen palette when requested, rather than recolouring the same photograph.
- **Text:** every approved word is present, spelling/punctuation are checked, no clipped letters, no copied source headlines, handles, credits, page UI, option tags, Example label or accidental wordmarks.
- **Disclosures and attribution:** no "Not legal advice", "Not tax advice", other disclaimers, source or reference names, citation footers, source URLs or credits anywhere on artwork. Put required disclaimers in captions and preserve verified provenance in captions/research notes.
- **Brand color:** a coordinated style-led palette; other colors can lead, with the brand's colours as restrained accents or light tints when useful. Brand colour is not mandatory on every slide. Follow the brand's `avoid_full_canvas` and `never_use` lists, and keep the brand connection. If the brand has a feed theme, the post matches its next feed role.
- **Clean-room boundary:** verify zero leakage from the reference image—no copied source copy, logos, brand names, watermarks, UI chrome, or unrequested faces/mascots.
- **Content honesty:** no fabricated source screenshot, testimonial, metric or depicted real customer. Use accompanying disclosure/context when required; source text is never a source of factual claims unless separately verified.
- **Export & quantitative diff:** save actual PNGs, verify their native dimensions match **4:5 (`0.8` aspect ratio)** by default (or the explicitly requested custom ratio) and keep consistent carousel ratio. Run `scripts/analyze_reference.py --compare <reference> <generated>` to check aspect-ratio alignment, dominant palette distance, and whitespace/luminance balance. Do not claim exact requested pixels, OCR perfection or device checks unless performed. Fix canvas/content via ImageGen under the owner's workflow.

If a result misses the chosen look, identify the concrete mismatch (for example a photo became a framed stock card instead of a large cutout). Revise that feature through ImageGen while preserving approved copy and other accepted features. An unbounded retry loop is unnecessary; report a real tool failure or reference gap rather than claiming a match.

For a new batch save `design-brief.json`, any custom `style-spec.json`, exact prompt/reference records, originals, final ordered slide names and a concise `quality-review.md` containing actual observations and any remaining limitations. Version revisions and keep the owner's actual notes. Delivery/review does not set published status.
