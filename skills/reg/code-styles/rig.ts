/**
 * Character movement for a waist-up figure. Pure maths (no React), so every frame can be tested.
 * Arms are solved in 3D (x out from the body, y down, z towards the viewer) and drawn flat, so a hand
 * comes up in front of the body and the arm foreshortens as a real one does.
 */
export type Pt = { x: number; y: number };
export type HandSide = "left" | "right"; // as seen on screen
export type Move = { hand: HandSide; at: number; to?: [number, number]; action?: "wave" | "rest"; pose?: "open" | "point" | "relaxed" };
export type Rig = { x: number; y: number; scale: number; moves: Move[] };
export type Fingers = { index: number; others: number; thumb: number }; // 0 straight, 1 curled
export type Arm = {
  shoulder: Pt; elbow: Pt; hand: Pt; upperAngle: number; forearmAngle: number; wristAngle: number;
  handLength: number; // 1 seen flat, less when the hand points at the viewer
  palm: number; // 1 palm to the viewer, 0 edge on, -1 back of the hand
  fingers: Fingers;
};
export type Pose = {
  left: Arm; right: Arm; chest: Pt; lean: number; breath: number; headTilt: number; headTurn: number;
  gaze: number; gazeY: number; // -1 to 1, 0 is the viewer
  blink: number; // 0 open, 1 shut
};

export const UPPER = 190;
export const LOWER = 180;
export const SHOULDER = 150;
const REACH = UPPER + LOWER;
const TAU = Math.PI * 2;

type V3 = [number, number, number];
type Quat = [number, number, number, number];
type Bend = { turn: Quat; flex: number };

const clamp = (v: number, low: number, high: number): number => Math.max(low, Math.min(high, v));
const mix = (a: number, b: number, p: number): number => a + (b - a) * p;
const dot = (a: V3, b: V3): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const plus = (a: V3, b: V3, k = 1): V3 => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];
const times = (a: V3, k: number): V3 => [a[0] * k, a[1] * k, a[2] * k];
const unit = (a: V3): V3 => times(a, 1 / (Math.hypot(...a) || 1));
const cross = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];

/** 0 to 1 the way people reach: smooth (minimum jerk), quick to speed up, longer to slow down. */
export const reachProgress = (seconds: number, duration: number): number => {
  const p = clamp(seconds / duration, 0, 1) ** 0.82;
  return p * p * p * (10 - 15 * p + 6 * p * p);
};

/** Slow movement that never quite repeats, about -1 to 1. */
const wander = (t: number, seed: number): number =>
  0.5 * Math.sin(t * 0.83 + seed) + 0.3 * Math.sin(t * 1.37 + seed * 2.3) + 0.2 * Math.sin(t * 2.21 + seed * 4.1);

const fromAxes = (x: V3, y: V3, z: V3): Quat => {
  const trace = x[0] + y[1] + z[2];
  if (trace > 0) {
    const s = 2 * Math.sqrt(trace + 1);
    return [s / 4, (y[2] - z[1]) / s, (z[0] - x[2]) / s, (x[1] - y[0]) / s];
  }
  if (x[0] > y[1] && x[0] > z[2]) {
    const s = 2 * Math.sqrt(1 + x[0] - y[1] - z[2]);
    return [(y[2] - z[1]) / s, s / 4, (y[0] + x[1]) / s, (z[0] + x[2]) / s];
  }
  if (y[1] > z[2]) {
    const s = 2 * Math.sqrt(1 + y[1] - x[0] - z[2]);
    return [(z[0] - x[2]) / s, (y[0] + x[1]) / s, s / 4, (z[1] + y[2]) / s];
  }
  const s = 2 * Math.sqrt(1 + z[2] - x[0] - y[1]);
  return [(x[1] - y[0]) / s, (z[0] + x[2]) / s, (z[1] + y[2]) / s, s / 4];
};

const turned = ([w, x, y, z]: Quat, v: V3): V3 => {
  const axis: V3 = [x, y, z];
  const c = times(cross(axis, v), 2);
  return plus(plus(v, c, w), cross(axis, c));
};

const slerp = (a: Quat, b: Quat, p: number): Quat => {
  const raw = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3];
  const sign = raw < 0 ? -1 : 1;
  const angle = Math.acos(Math.min(1, Math.abs(raw)));
  const [ka, kb] = angle < 1e-4 ? [1 - p, p] : [Math.sin((1 - p) * angle) / Math.sin(angle), Math.sin(p * angle) / Math.sin(angle)];
  return [0, 1, 2, 3].map((i) => ka * a[i] + kb * sign * b[i]) as Quat;
};

/** Shoulder turn and elbow bend that put the wrist on a target (from the shoulder, unscaled). */
export const solveArm = (target: V3): Bend => {
  const flat = Math.hypot(target[0], target[1]);
  const longest = REACH * 0.985;
  const fit = Math.min(1, longest / (flat || 1));
  // The hand works in front of the body, as far as the arm's length allows.
  const depth = Math.min(Math.max(target[2], flat < 90 ? 120 : 0), Math.sqrt(Math.max(0, longest * longest - (flat * fit) ** 2)));
  const to: V3 = [target[0] * fit, target[1] * fit, depth];
  const length = Math.hypot(...to);
  const dir = unit(to);
  const along = (UPPER * UPPER - LOWER * LOWER + length * length) / (2 * length);
  const height = Math.sqrt(Math.max(0, UPPER * UPPER - along * along));
  // Gravity keeps the elbow low, a little out and slightly behind the hand.
  const pole: V3 = [0.22, 0.95, -0.22];
  const side = unit(plus(pole, dir, -dot(pole, dir)));
  const upper = unit(plus(times(dir, along), side, height));
  const lower = unit(plus(to, upper, -UPPER));
  const flex = Math.acos(clamp(dot(upper, lower), -1, 1));
  const bend = unit(plus(lower, upper, -dot(lower, upper)));
  return { turn: fromAxes(upper, bend, cross(upper, bend)), flex };
};

const REST_AT: V3 = [34, 349, 55];
const WAVE_AT: V3 = [142, -42, 100];
const WAVE_TIME = 2.2;
const CURL: Record<string, Fingers> = {
  open: { index: 0.06, others: 0.1, thumb: 0.05 },
  point: { index: 0, others: 1, thumb: 0.7 },
  relaxed: { index: 0.25, others: 0.38, thumb: 0.5 },
};

type Goal = { at: number; time: number; target: Pt | V3; wave: boolean; lift: number; push: number; look: Pt | null; palm: number; aim: number; fingers: Fingers };

const outward = (side: HandSide): 1 | -1 => (side === "right" ? 1 : -1);

/** The moves of one hand as goals. A finished wave lowers itself unless something else follows. */
const goalsFor = (rig: Rig, side: HandSide): Goal[] => {
  const moves = rig.moves.filter((m) => m.hand === side).sort((a, b) => a.at - b.at);
  const all = moves.flatMap((m, i): Move[] =>
    m.action === "wave" && !m.to && !moves[i + 1] ? [m, { hand: side, at: m.at + WAVE_TIME, action: "rest" }] : [m],
  );
  let last: V3 = REST_AT;
  return all.map((move, i) => {
    const wave = !move.to && move.action === "wave";
    const from: V3 = move.to
      ? [(outward(side) * (move.to[0] - rig.x)) / rig.scale - SHOULDER, (move.to[1] - rig.y) / rig.scale, 110]
      : wave ? WAVE_AT : REST_AT;
    const distance = Math.hypot(from[0] - last[0], from[1] - last[1]) / REACH;
    last = from;
    const resting = !move.to && !wave;
    return {
      at: move.at,
      // Longer reaches take longer, lowering an arm is lazier, and no two moves take exactly the same time.
      time: (0.62 + 0.2 * Math.min(1.4, distance)) * (resting ? 1.12 : 1) * (1 + 0.04 * Math.sin(i * 2.4 + outward(side))),
      target: move.to ? { x: move.to[0], y: move.to[1] } : from,
      wave,
      lift: resting ? 0 : 34 * clamp((0.45 - from[1] / REACH) / 1.3, 0, 1),
      push: resting ? 0 : clamp((from[0] + 40) / REACH, -0.8, 1),
      look: move.to ? { x: clamp((move.to[0] - rig.x) / (300 * rig.scale), -1, 1), y: clamp((move.to[1] - rig.y + 190 * rig.scale) / (400 * rig.scale), -1, 1) } : null,
      palm: resting ? -0.35 : move.pose === "point" ? 0.55 : 1,
      aim: move.pose === "point" ? 0.75 : 0,
      fingers: CURL[move.pose ?? (resting ? "relaxed" : "open")],
    };
  });
};

/** Later goals take over from earlier ones while those are still finishing, so an interrupted move never jerks. */
const follow = (goals: Goal[], t: number, start: number, value: (g: Goal) => number, delay = 0, stretch = 1): number =>
  goals.reduce((now, g) => mix(now, value(g), reachProgress(t - g.at - delay, g.time * stretch)), start);

const breathAt = (t: number): number => Math.sin((t * TAU) / 3.9) + 0.15 * wander(t, 5);

/** The body answers the hands: it moves towards a reach and starts slightly before the arm. */
const swayAt = (left: Goal[], right: Goal[], t: number): number => {
  const push = (g: Goal) => g.push;
  return follow(right, t, 0, push, -0.05, 1.2) - follow(left, t, 0, push, -0.05, 1.2);
};

const waveAt = (goals: Goal[], t: number): number =>
  goals.reduce((now, g) => {
    const kept = now * (1 - reachProgress(t - g.at, 0.35));
    if (!g.wave) return kept;
    const since = t - g.at - 0.42;
    const fade = reachProgress(since, 0.35) * (1 - reachProgress(since - 0.85, 0.95));
    // About 1.8 swings a second, each a little different.
    return kept + fade * (0.36 + 0.05 * wander(t * 2, 1)) * Math.sin(since * TAU * 1.8 + 0.25 * Math.sin(since * 2.7));
  }, 0);

type Bones = { shoulder: Pt; upper: V3; lower: V3 };

const bonesAt = (rig: Rig, side: HandSide, goals: Goal[], chest: Pt, t: number): Bones => {
  const out = outward(side);
  const lift = follow(goals, t, 0, (g) => g.lift, -0.03, 1.05);
  const shoulder = { x: chest.x + out * (SHOULDER - lift * 0.25) * rig.scale, y: chest.y - lift * rig.scale };
  const free: V3 = [wander(t, 2 + out) * 5, wander(t, 7 + out) * 3, wander(t, 4 - out) * 6];
  const solve = (g: Goal | null): Bend => {
    if (!g) return solveArm(plus(REST_AT, free));
    if (Array.isArray(g.target)) return solveArm(plus(g.target, free));
    // A placed hand holds its spot while the body breathes behind it.
    return solveArm([
      (out * (g.target.x - shoulder.x)) / rig.scale + free[0] * 0.25,
      (g.target.y - shoulder.y) / rig.scale + free[1] * 0.25,
      110,
    ]);
  };
  const now = goals.reduce((bend, g) => {
    const goal = t < g.at ? bend : solve(g);
    return {
      turn: slerp(bend.turn, goal.turn, reachProgress(t - g.at, g.time * 0.92)),
      flex: mix(bend.flex, goal.flex, reachProgress(t - g.at - 0.05, g.time)),
    };
  }, solve(null));
  const upper = turned(now.turn, [1, 0, 0]);
  const straight = plus(times(upper, Math.cos(now.flex)), turned(now.turn, [0, 1, 0]), Math.sin(now.flex));
  const swing = waveAt(goals, t);
  const lower: V3 = [
    straight[0] * Math.cos(swing) - straight[1] * Math.sin(swing),
    straight[0] * Math.sin(swing) + straight[1] * Math.cos(swing),
    straight[2],
  ];
  return { shoulder, upper, lower };
};

export const poseAt = (rig: Rig, t: number): Pose => {
  const goals = { left: goalsFor(rig, "left"), right: goalsFor(rig, "right") };
  const chestAt = (time: number): Pt => ({
    x: rig.x + (swayAt(goals.left, goals.right, time) * 20 + wander(time * 0.7, 3) * 4) * rig.scale,
    y: rig.y - breathAt(time) * 4 * rig.scale,
  });
  const arm = (side: HandSide): Arm => {
    const out = outward(side);
    const mine = goals[side];
    const { shoulder, upper, lower } = bonesAt(rig, side, mine, chestAt(t), t);
    const late = bonesAt(rig, side, mine, chestAt(t - 0.09), t - 0.09).lower;
    // The hand trails the forearm; a pointing hand bends at the wrist to aim along the whole arm.
    const trail = plus(times(late, 0.85), lower, 0.15);
    const aim = follow(mine, t, 0, (g) => g.aim, 0.1);
    const tip = unit(plus(times(trail, 1 - aim), unit(plus(times(upper, UPPER), lower, LOWER)), aim));
    const step = (from: Pt, dir: V3, length: number): Pt => ({ x: from.x + out * dir[0] * length * rig.scale, y: from.y + dir[1] * length * rig.scale });
    const flat = (dir: V3): number => Math.atan2(dir[1], out * dir[0]);
    const elbow = step(shoulder, upper, UPPER);
    const finger = (key: keyof Fingers, delay: number) => follow(mine, t, CURL.relaxed[key], (g) => g.fingers[key], delay, 0.8);
    return {
      shoulder,
      elbow,
      hand: step(elbow, lower, LOWER),
      upperAngle: flat(upper),
      forearmAngle: flat(lower),
      wristAngle: flat(tip),
      handLength: Math.hypot(tip[0], tip[1]),
      palm: follow(mine, t, -0.35, (g) => g.palm, 0.08),
      fingers: { index: finger("index", 0.12), others: finger("others", 0.17), thumb: finger("thumb", 0.1) },
    };
  };
  // Eyes go first, stay until the hand has landed, then come back to the viewer. The head follows, slower.
  const looks = [...goals.left, ...goals.right].filter((g) => g.look);
  const look = (axis: "x" | "y", early: number, speed: number): number =>
    clamp(looks.reduce((sum, g) => {
      const held = reachProgress(t - g.at + early, speed) - reachProgress(t - g.at - g.time - 0.35, speed * 1.2);
      return sum + (g.look as Pt)[axis] * held;
    }, 0), -1, 1);
  const sway = swayAt(goals.left, goals.right, t - 0.08);
  const blinks = [...Array(1 + Math.ceil(t / 3)).keys()].map((i) => 1.3 + i * 3.3 + 0.9 * Math.sin(i * 12.9898));
  return {
    left: arm("left"),
    right: arm("right"),
    chest: chestAt(t),
    lean: sway * 2.2,
    breath: breathAt(t),
    headTilt: sway * 3.5 + look("x", 0.02, 0.5) * 2.5 + wander(t, 9) * 1.3,
    headTurn: clamp(look("x", 0.06, 0.45) * 0.75 + wander(t, 6) * 0.1, -1, 1),
    gaze: look("x", 0.12, 0.13),
    gazeY: look("y", 0.12, 0.13),
    blink: Math.max(0, ...blinks.map((at) => 1 - Math.abs(t - at) / 0.09)),
  };
};
