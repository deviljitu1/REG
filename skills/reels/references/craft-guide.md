# Video Craft, Pacing, Hooks & Motion Guidelines

Translate **construction mechanics, pacing, visual contrast, hook patterns, and SFX timing** into each brand's own assets inside `BRANDS/<SLUG>/`. Never reuse third-party footage, characters, music, copy, or logos.

---

## 1. Six Production Engines

| Archetype | Render Feel | Canvas, Framerate & Texture | Layer Stack (Back -> Front) | Transition & Motion Physics |
|---|---|---|---|---|
| **Editorial Poster Cut** | Code motion 2.5D layers | 30 fps; alternating neutral paper & deep void ground + vignette | 1. Paper/void BG -> 2. Giant cropped scrolling BG word -> 3. Flat brand accent circle/block + dotted orbits -> 4. Subject cutout -> 5. Subtle HUD framing -> 6. Blurred-up kinetic type | Brisk cuts every `1.3–1.7s` disguised by `0.2–0.4s` exit moves (push-up, zoom-past, whip-pan). Constant `1–2%` slow push-in (`0` dead static frames). Words enter via blur-to-sharp + opacity ramp over `0.15–0.25s`. |
| **Minimal Blur-Whip Essay** | Pure vector + UI motion | 30 fps; light crisp canvas, subtle drifting halos | 1. Light canvas -> 2. Drifting blurred rings -> 3. Geometric brackets -> 4. Vector icons / UI cards / tag pills -> 5. Mixed Sans + Italic Serif display type | Zero hard cuts. Scenes transition via fast directional motion-blur whips (`0.2–0.35s`), overshoot scale pops on cards, and smooth typewriter text builds. |
| **Two-Tone Kinetic Sting** | Vector shapes + trim paths | 30 fps; strictly 2 base tones + 1 tiny accent | 1. Solid BG -> 2. Expanding/shrinking circle wipe -> 3. Single dot/capsule actor -> 4. Trim-path wordmark + geometric tagline | Single-take feel. Instant polarity flips (light <-> dark) fire right after bounce apexes. Circle wipes clear the frame in `~0.40s`. |
| **Color-Block Explainer** | Vectors + 2.5D camera | 24 fps; fine paper grain; 3–4 rotating brand-safe color blocks | 1. Grainy solid color block -> 2. Dashed guide lines / wireframe box -> 3. Minimal vector object actors -> 4. Short 2-word top header | Color-block cuts land on script signposts (*"First..."*, *"Then..."*). Inside each block, objects stay alive (device flips, signal dots, live ticks). |
| **Tactile Paper Collage** | Halftone cutouts + camera | `12–15 fps` intentional handmade stop-motion cadence on paper grain | 1. Paper grain BG -> 2. Monochrome cutouts with soft cast shadows -> 3. Brand-colored video/type masked inside object screens -> 4. Mixed Sans + Serif payoff type | Vertical camera pushes and drops (`0.4–0.6s`) swap scenes cleanly. Depth layering lets foreground cutouts open to reveal key words. |
| **Dark-Grid Match-Morph** | Glossy UI + lens/glass | 30 fps; light <-> dark grid polarity flips | 1. Subtle grid BG + radial glow -> 2. Glossy UI cards, ruler ticks, frosted glass frames -> 3. High-contrast display typography | Match-morph chain: each closing object becomes the next scene's container; optional `100ms` neutral flash bridges dark-to-light flips. |

---

## 2. Density & Voiceover Budgets

| Format Tier | Target Length | Word Budget & Rate | Spoken Share | Idea / Visual Rate | On-Screen Text Pattern |
|---|---|---|---|---|---|
| **Micro Teaser** | `8–12s` | `20–25 words` @ `~3.0 w/s` | `~75%` | New visual morph every `~1.0s` | **Key nouns only** (`2–4` words max per beat) |
| **Manifesto / Short Take** | `11–16s` | `23–39 words` @ `2.3–3.2 w/s` | `57–74%` | New visual every `1.5–2.0s` | Small light lead-in + large bold payoff keyword |
| **Minimal Essay** | `25–30s` | `55–65 words` @ `~2.3 w/s` | `~77%` | Visual shift every `0.5–1.5s` | Tight synchronized phrase pops + pill tags |
| **How-To Explainer** | `45–55s` | `140–160 words` @ `~3.1 w/s` | `~81%` | Hard cut every `3.5–6s`; constant internal motion | Clean 2-word top labels while VO explains |
| **Outro / Brand Sting** | `2–3s` outro / `8–10s` standalone | `0 words` VO | `0%` | Beat flip every `0.3–0.4s` | Short `3–5 word` tagline resolving into brand logo |

### Voiceover & Caption Sync Rules
1. **Frame-zero hook (`0.00s`):** Voiced reels begin speaking cleanly on beat `0` (`<= 0.3s` first sound) with zero throat-clearing or empty music intros.
2. **Breath punctuation:** Intentional `0.3–0.4s` pauses mark structural turns; never leave dead silent gaps over `0.6s`.
3. **Zero text-to-VO mismatch:** Spoken anchor words and on-screen headlines must match cleanly.

---

## 3. Opening Hook Formulas (`0.00s – 2.00s`)

- **Question + Object Reveal:** Lead with the viewer's real question paired immediately with an unexpected visual closeup.
- **Bold Contrarian Claim:** Short statement in the first `0.9s` that flips an everyday assumption (`"Most menus hide the easiest dinner win"`).
- **Mid-Thought Twist (`Not X, It's Y`):** Contradict common advice in line 1 while strong composition holds attention.
- **Metaphor + Tactile Entry:** Physical texture/unblur rising cleanly while speaking calm, grounded words.
- **Beat-Synced Rhythm (No VO):** Tight visual flips locked to crisp percussive audio cues every `0.4s`.

---

## 4. Visual Quality Bar (Six-Point Review)

1. **60-30-10 Discipline (One Bold Accent):** Neutral brand base (`L` or `D`) + clean ink + one accent color (`A` or `S`) at most per scene. Respect `avoid_full_canvas` and `never_use` from `brand.json`.
2. **Contrast Polarity Flips:** Alternate light and dark scenes on transitions to refresh attention naturally.
3. **Zero Dead Frames:** Even during holds, apply subtle `1–2%` zoom drift, shifting texture, or secondary motion.
4. **Scannable Hierarchy (`0.3s` read time):** Big short focal headline inside safe zones (`x: 72..930, y: 290..1240`), zero tiny unreadable paragraphs.
5. **Hidden Cuts via Continuity:** Prefer whip-pans, match-morphs, or camera pushes over jarring random jump cuts.
6. **Tactile Depth Over Flat Clip-Art:** Layer subtle vignette, soft shadows, grain, or clean architectural framing behind real product/food photography.

For sound levels and SFX placement, see [sound check](sound-check.md) and [film sound & voice](film-sound-and-voice.md).
