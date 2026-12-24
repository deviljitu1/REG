# Character Motion: Hands, Arms and Body

Use this whenever a person or character moves on screen. Stiff characters come from four mistakes: limbs drawn as separate floating shapes, moves that snap or run at constant speed, an arm that moves while the rest of the body stays still, and parts that all start and stop together.

## Pick the method

| Need | Use |
|---|---|
| Waist-up character that waves, points, reaches or gestures | The built-in rig: `character` in `reel-brief.json` (below). Local and free |
| The owner's own or a generated character | The same rig with `parts`: one transparent PNG per body part |
| Walking, dancing, full-body action | Real footage, or an animation the owner supplies, added as a normal video clip. The rig has no legs |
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

## If you must write new motion code

Reuse `poseAt`, `solveArm` and `reachProgress` from `<reg>/code-styles/rig.ts`. Give the hand a target and solve the elbow (inverse kinematics) for reaching, holding or touching: rotating shoulder, elbow and wrist separately makes the hand slide off its target. Blend joint turns, not hand positions, so the shoulder leads. Work in seconds, not frame counts. Never use linear timing, and never a bouncy spring for a person.

## Check before the full render

Lay out every second frame of the busiest second side by side, then watch it once at full speed. Good single stills don't prove good movement:

- The elbow bends the right way and never flips.
- No gaps at the shoulder, elbow or wrist.
- The hand touches what it should and doesn't cover the face or headline.
- Nothing is completely frozen, and nothing jumps between two frames.
