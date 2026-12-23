export type Keyframe = {
  frame: number;
  value: number;
};

export const clamp01 = (v: number): number => Math.max(0, Math.min(1, v));

export const easeOutCubic = (t: number): number => 1 - (1 - clamp01(t)) ** 3;

export const easeInOutQuad = (t: number): number => {
  const x = clamp01(t);
  return x < 0.5 ? 2 * x * x : 1 - (-2 * x + 2) ** 2 / 2;
};

/** Frame-deterministic linear/eased interpolation across keyframe points. */
export const curve = (frame: number, keys: Keyframe[], eased = true): number => {
  if (keys.length === 0) return 0;
  if (frame <= keys[0].frame) return keys[0].value;
  if (frame >= keys[keys.length - 1].frame) return keys[keys.length - 1].value;
  for (let i = 0; i < keys.length - 1; i++) {
    const a = keys[i];
    const b = keys[i + 1];
    if (frame >= a.frame && frame <= b.frame) {
      const span = Math.max(1, b.frame - a.frame);
      const raw = (frame - a.frame) / span;
      const p = eased ? easeOutCubic(raw) : raw;
      return a.value + (b.value - a.value) * p;
    }
  }
  return keys[keys.length - 1].value;
};
