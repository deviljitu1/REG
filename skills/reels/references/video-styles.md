# Video Styles & Per-Brand Rotation

Every video post picks a distinct visual & motion approach suited to the brand's industry, content rules (`art_bans`, `palette`, `fonts`), and footage availability — without repeating the exact same video treatment two posts in a row.

## Style Families (For `video-style-rotation.md` & `reel-brief.json`)

| Style ID | Family | Best For | Key Visual / Motion Trait |
|---|---|---|---|
| `clean-footage-cut` | Real Footage | Cafes, hospitality, makers, physical spaces | Fast beat-synced trims (`1.2–1.8s`), optional LUT, clean safe-zone caption bar, brand logo outro |
| `editorial-poster` | Swiss / Editorial Motion | Insights, menu guides, founder POV | Paper or deep dark ground, oversized cropped background keyword, blur-to-sharp display headline, constant `1–2%` push |
| `blur-whip-essay` | Minimal UI / Essay | SaaS workflows, myth-busting, tips | Light neutral canvas, zero hard cuts (fast directional blur-whips `0.25s`), stacked pill tags & UI cards |
| `two-tone-sting` | Kinetic Logo / Promo | Launches, announcements, seasonal reminders | Strictly 2 brand tones + 1 tiny accent, bounce-synced polarity flips, circle wipe into logo |
| `color-block-explainer` | Flat / 2.5D Explainer | Step-by-step how-tos, comparisons | Rotating brand palette blocks (`D`, `L`, `S`), clean wireframe/object actors, short top label |
| `halftone-collage` | Tactile Stop-Motion | Storytelling, quotes, artisan craft | `12–15 fps` tactile stop-motion cadence, paper grain, monochrome subject + brand-accent highlight |
| `dark-grid-morph` | Glossy UI Match-Morph | Product demos, software highlights | Dark/light subtle grid flip, frosted cards, smooth object-to-container match transitions |
| `story-short` | Character / Narrative | Audience empathy stories, subtle CTA | Original illustrated/code hero, voice-first cut timings, 3-shot Problem -> Solution -> Action ending |

## Per-Brand Rotation Tracking (`BRANDS/<SLUG>/Strategy/video-style-rotation.md`)

When starting a brand's video series, create `BRANDS/<SLUG>/Strategy/video-style-rotation.md` (no dates in folder names; dates go inside the table row only):

```markdown
# <Brand Name> — Video Style Rotation (Round 1)

| # | Style ID | Post Folder (`Building/` -> `Output/`) | Scheduled Date | Status |
|---|---|---|---|---|
| 1 | clean-footage-cut | `coffee-pour-reel` | 2026-12-28 | building |
```

## Selection Rules

1. **Owner reference overrides rotation:** If the user supplies a specific reference reel (`copy-a-reference`), use that measured `style-spec.md` for that piece alone and resume rotation on the next post.
2. **Respect brand bans:** Skip any style requiring elements barred by `brand.json` (for example, `art_bans` prohibiting faces/people -> choose object, food, UI, or typographic compositions instead).
3. **Never force full-canvas forbidden accents:** If the chosen style uses a dark/light ground swap, use `feed_theme.roles` (`L` / `D` / `S`) cleanly and reserve `avoid_full_canvas` accents for borders, highlights, and key typography.
