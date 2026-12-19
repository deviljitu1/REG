export type SlideRole = "cover" | "second-cover" | "content" | "proof" | "utility" | "close";

export type RegSlideProps = {
  styleId: string;
  width: number;
  height: number;
  index: number;
  total: number;
  slide: {
    role: SlideRole;
    headline: string;
    body: string;
    background: string;
  };
  /** Brand colour for small marks (dashes, underlines), chosen to show on this slide's background. */
  accent?: string;
  /** Optional transparent PNG cutout (data URL). Only present when someone with ImageGen made one. */
  cutout?: string;
};

/** Dark ink on light backgrounds, cream ink on dark ones, so any safe background colour stays readable. */
export const inkFor = (hex: string, dark = "#111111", light = "#FFF8EC"): string => {
  const n = parseInt(hex.replace("#", ""), 16);
  const ch = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map((v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  const lum = 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2];
  return lum > 0.18 ? dark : light;
};

/** Splits "[placeholder]" spans so templates can mark them. */
export const splitPlaceholders = (text: string): { text: string; slot: boolean }[] =>
  text
    .split(/(\[[^\]]+\])/g)
    .filter(Boolean)
    .map((part) => ({ text: part, slot: /^\[[^\]]+\]$/.test(part) }));
