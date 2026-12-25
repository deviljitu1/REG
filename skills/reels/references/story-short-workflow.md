# Story Short Workflow (Character & Narrative Reels)

Use this workflow when a brand wants a `12–30s` illustrated or character-driven short story reel: **one clear hero, one relatable problem, one clear turn, one memorable payoff**.

---

## Core Principle: Clarity & Voice Timing First

Record/lock voice timing **before** finalizing full animation (`Problem -> Solution -> Action` in three distinct shots). Trying to squeeze late voiceover edits into pre-rendered animation causes avoidable rework.

---

## Step-by-Step Pipeline (Inside `BRANDS/<SLUG>/Building/<reel-slug>/`)

1. **Concept (3 one-sentence hooks):** Pick one real customer problem from the brand's audience notes (`Strategy/audience.md`) and verify no claim conflicts (`copy_lint.py` / `offer-and-claims.md`).
2. **Tight Script (`script.md`):**
   - Budget `~2.4–2.8 words/sec` minus brief breaths (~`32–65 words` for `15–25s`).
   - Open on the tension or oddest moment immediately (`0.00s`), keep labels plain so anyone watching **on mute** can still retell: *(1) what went wrong, (2) why it happened, (3) what fixes it*.
   - Keep `problem`, `solution`, and `what to do next` as three separate shots.
3. **Character & Color Plan:**
   - Give the hero a clear silhouette and expressive prop/feature tied to the story (never use real customer/celebrity likenesses; respect `art_bans`).
   - Keep backgrounds simplified and darker/lower-contrast behind text and eyes. Obey the brand's palette (`brand.json`).
   - **Movement:** animate hands, arms and body with the built-in rig, not by hand. See [character motion](character-motion.md).
4. **Voice Stem First (`stems/vo.wav`):** Lock spoken timing cleanly before locking scene frame counts.
5. **Key Stills & `photo_check.py` (Mandatory Pre-Render Gate):**
   - Export key visuals + 1 still per scene and build `Building/<reel-slug>/photo-check.png`:
     ```sh
     python <skill>/scripts/photo_check.py BRANDS/<SLUG>/Building/<reel-slug>/photo-check.png "<Brand> — <Title>" --pictures ... --scenes ...
     ```
   - Inspect every frame for occluded eyes, cut-off props, low contrast labels, or text touching Instagram safe-zone borders (`x: 72..930, y: 290..1260`).
6. **Hardest Motion Test (`2–4s` slice):** Animate the signature transition/gag first at full fps and verify smooth easing (`0` 1-frame teleports or half-clipped wipe masks).
7. **Full Render + Sound Mix + Automatic Checks:**
   - Score to scene hit points (`sound-script.md`), leave clean breathing gaps for punchlines, and run:
     - `python <skill>/scripts/reels.py check-export BRANDS/<SLUG>/Building/<reel-slug>/reel-v1.mp4`
     - `python <skill>/scripts/sound_check.py BRANDS/<SLUG>/Building/<reel-slug>/reel-v1.mp4 --vo ... --music ... --sfx ...`
8. **Approve & Organize (`Output/<reel-slug>/`):** After owner approval, run `reels.py approve <brand> <reel-slug>` so `reel.mp4`, `cover.png`, `slide-01.png`, `caption.txt`, and logs sit cleanly in `BRANDS/<SLUG>/Output/`.

---

## Common Visual Faults & Fixes

| Symptom | Fix |
|---|---|
| Hands or arms move stiffly, float or snap | Use the `character` rig and its timing rules in [character motion](character-motion.md) |
| Props move on their own, or legs and chairs disagree with who sits and stands | Drive every prop from a hand and follow [whole-body acting](character-motion.md#whole-body-acting-legs-held-props-faces) |
| Character doesn't look trapped/crowded | Push neighboring objects closer and add subtle squash at contact points |
| Circle wipe clips mid-face | Start next shot small and centered, growing cleanly with the mask |
| Climax feels small | Scale climax elements `>= 1.4x`, brighten focal accent, let edges bleed off canvas |
| Busy background steals focus | Darken/desaturate background `15–25%` or reduce detail behind hero & type |
| Text glides behind props | Adjust exit arc so props leave the safe box before captions enter |
| Hero proportions shift across cuts | Lock shared pixel scale ratios between cuts against a common prop |
