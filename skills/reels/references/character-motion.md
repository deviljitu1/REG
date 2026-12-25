# Character Motion: Hands, Arms and Body

Use this whenever a person or character moves on screen. Stiff characters come from four mistakes: limbs drawn as separate floating shapes, moves that snap or run at constant speed, an arm that moves while the rest of the body stays still, and parts that all start and stop together.

## Pick the method

| Need | Use |
|---|---|
| Waist-up character that waves, points, reaches or gestures | The built-in rig: `character` in `reel-brief.json` (below). Local and free |
| The owner's own or a generated character | The same rig with `parts`: one transparent PNG per body part |
| Walking, dancing, full-body action | Real footage, or an animation the owner supplies, added as a normal video clip. The built-in rig has no legs; for a hand-built character use [Whole-body acting](#whole-body-acting-legs-held-props-faces) below |
| Illustrated SVG cast (several characters, props, a table) | The two-joint SVG rig in [Whole-body acting](#whole-body-acting-legs-held-props-faces) |
| Realistic human | Real footage first. An AI video tool only if the owner chooses and pays for it; bring its file in as a clip |

## Use the rig

```json
{ "duration": 4.2, "headline": "Morning at the counter",
  "character": { "moves": [
    { "hand": "right", "at": 0.4, "action": "wave" },
    { "hand": "left", "at": 2.0, "to": [120, 1060], "pose": "point" },
    { "hand": "right", "at": 2.3, "action": "rest" } ] } }
```

- Works in every mode except `footage-edit`, and needs the renderer installed. `left` and `right` are as seen on screen.
- `to` is where the wrist lands; the fingers reach about 95 px further. To touch an object, aim that much short of it. `check-brief` refuses a target the arm can't reach.
- Shoulders sit at `x` 540, `y` 1180. Keep `y` at 1100 or more so the head stays clear of the headline.
- Respect the brand: `art_bans` on people or hands refuses the character, and a ban on faces draws it without one. Never copy a real person's likeness.

- To point at something, place `to` well out to that side, about 250 to 330 px from the shoulder. A bent arm close to the body reads as a raised finger, not as pointing.

The rig already moves the way people do, so don't add any of this by hand:

| What people do | What the rig does |
|---|---|
| Reach in one smooth move: quick to speed up, longer to slow down | 0.65 to 0.95 s for each move, fastest a little before halfway |
| Look first | Eyes, then head, then body, then hand. The eyes come back to the viewer afterwards |
| Lead from the shoulder | Shoulder, elbow, wrist, then fingers. The shoulder itself rises with the arm |
| Bring a hand up in front of the body | The arm is solved in 3D, then drawn flat, so it foreshortens |
| Wave loosely | Low elbow, about 1.8 swings a second, each a little different. It fades, then the arm lowers itself |
| Never stand perfectly still | Breathing, slow sway and uneven blinking that never visibly loop |

## Time the gestures

- Start a gesture 0.1 to 0.2 s **before** the spoken word it belongs to. The hand lands about 0.8 s after `at`.
- One gesture per idea. Hold it at least 0.6 s before the next one; a wave takes about 2.2 s, then the arm lowers itself.
- Offset the two hands by 0.15 s or more. Hands that move in perfect sync look robotic.
- Bring a hand back to `rest` when its point is made.

## Generated characters (`parts`)

1. Generate the character front-facing in a neutral pose with the arms away from the body, on a plain background.
2. Get separate transparent PNGs for `torso` (no arms), `head`, `upperArm`, `forearm` and `hand`. Draw a little extra past each joint so no gap opens when it bends. Any part you leave out is drawn by the rig.
3. Draw the arm parts for the right side of the screen; the left side is mirrored.
4. For each part give `pivot` (the joint it turns on) and `end` (the next joint) in that image's own pixels: shoulder to elbow, elbow to wrist, wrist to fingertips, neck to top of head, chest to hips.
5. Save the PNGs in the brand folder, for example `Research/media/character/`.

```json
"parts": { "forearm": { "source": "Research/media/character/forearm.png", "pivot": [50, 30], "end": [50, 280] } }
```

## Whole-body acting: legs, held props, faces

Proven on a 62 s, four-character SVG short. Use it when characters are drawn in SVG or code instead of the built-in rig. Every rule below fixed a visible fault in an earlier cut.

### Arms: two joints, solved, never slid
- Build each arm as nested groups: shoulder, upper arm, elbow, forearm, wrist, hand with thumb and curled fingers. Draw the sleeve hanging straight down and turn it only with `rotation` around an exact `svgOrigin` per joint.
- Give the **hand** a target and solve shoulder and elbow from it (two-bone inverse kinematics). Choose the elbow side (`out`, `down`, `up`, `in`) so it never flips. Log a warning when a target is out of reach, then move the target, not the arm length.
- **Hide the resting arm whenever an articulated arm acts.** Two arms on one shoulder is the most common fault. Keep arms in their own layer drawn after the table and clip them at the table top, so a hand resting behind the edge never shows in front of it.
- Anticipation then overshoot: a small pull-back before a push, a settle after. A heavy, old character moves slowly (1.4 to 2 s, `sine.inOut`, no bounce); an eager or nervous one moves in quick, hesitant steps; a graceful one eases in and out; a relaxed one lags the rest of the body.

### Props: a hand always holds them
- Nothing moves by itself. For every prop that moves, name the hand and the grip point on the prop, then drive the prop from that palm every frame (sample at 1/24 s) so contact never slips.
- Check the grip distance at the start of each hold; more than about 7 px means a visible gap.
- A pour needs the stream to start at the computed spout tip of the tilted pot. Draw it as one path and reveal it with a dash offset, so there is never a gap between spout and stream.
- Cloth and folding: animate scale on an inner group, with the hands moving to the corners on the same beats.

### Legs and lower body
- **Seated:** show the chair back behind the shoulders, a darkened under-table shade, and the knees and boots tucked. Straight legs under a table read as standing.
- **Standing:** show the full legs and feet, with a floor shadow, and keep them visibly different from the seated cast so the viewer knows who stands.
- **Walk or step:** move the whole body forward in two tweens (a short lead, then a settle), with a slight lift of the body and a small lean into the move. Move the body layer and the arms layer together; a step that moves one without the other leaves the arms behind.
- **Weight shift:** when a standing character holds still for more than about 1.5 s, add a slow shift of 3 to 6 px sideways with a 1 to 2 degree tilt. Never freeze.
- Without real leg animation, keep feet planted and put the effort into the hips, torso and head; planted feet look natural, sliding feet do not.

### Faces and head
- Keep eyes and mouth as separate states and cross-fade them (0.12 to 0.5 s). Turn the head 3 to 7 degrees toward whatever the character looks at, a little before the eyes arrive.
- Order a reaction: eyes first, head second, mouth last. Offset a second character's reaction by about 0.2 s.
- Show the story with the sound off: worry, surprise and relief each need a different eye shape, not only a different mouth.

### Camera and set
- Push in on the hands at the key action, then ease back out. A prop shown only in a wide shot is not seen.
- Keep the scene's border outside the camera group. Give the camera group an invisible 2 by 2 anchor at the origin when scene art has negative coordinates, or the framing shifts by hundreds of pixels.

### Check before the full render
- Snapshot every contact beat (hand reaches, takes, sets down) and every expression change, 3 to 4 frames at a time.
- Look for: a floating arm, a second resting arm, a gap at a spout, a prop that jumps, legs that contradict the seated or standing state, and captions overlapping faces.
- Run the project's own check for overlapping tweens before rendering. Show the stills and wait for approval before the full render.

## If you must write new motion code

Reuse `poseAt`, `solveArm` and `reachProgress` from `<reg>/code-styles/rig.ts`. Give the hand a target and solve the elbow (inverse kinematics) for reaching, holding or touching: rotating shoulder, elbow and wrist separately makes the hand slide off its target. Blend joint turns, not hand positions, so the shoulder leads. Work in seconds, not frame counts. Never use linear timing, and never a bouncy spring for a person.

## Check before the full render

Lay out every second frame of the busiest second side by side, then watch it once at full speed. Good single stills don't prove good movement:

- The elbow bends the right way and never flips.
- No gaps at the shoulder, elbow or wrist.
- The hand touches what it should and doesn't cover the face or headline.
- Nothing is completely frozen, and nothing jumps between two frames.
