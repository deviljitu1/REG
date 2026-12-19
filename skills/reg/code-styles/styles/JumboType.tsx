import React, { useLayoutEffect, useRef, useState } from "react";
import { AbsoluteFill, continueRender, delayRender } from "remotion";
import { loadFont as loadPoppins } from "@remotion/google-fonts/Poppins";
import { loadFont as loadInter } from "@remotion/google-fonts/Inter";
import { RegSlideProps, inkFor } from "../types";

/*
 * Code copy of REG style "jumbo-type" (reference: skills/reg/assets/design-references/05_jumbo-type.png).
 * Type only: enormous heavy rounded words fill most of a deep field, short lines with small
 * alternating tilts, one small support line. No pictures, by design.
 */
const display = loadPoppins("normal", { weights: ["900"], subsets: ["latin"] });
const small = loadInter("normal", { weights: ["500"], subsets: ["latin"] });
const fontsReady = Promise.all([display.waitUntilDone(), small.waitUntilDone()]);

const TILTS = [-3, 2.5, -2, 3, -2.5, 2];

/** Breaks the headline into short lines of about 2 words (never more than 11 characters plus one word). */
const toLines = (text: string): string[] => {
  const words = text.split(/\s+/).filter(Boolean);
  const lines: string[] = [];
  let cur = "";
  for (const w of words) {
    if (cur && (cur.length + 1 + w.length > 11 || cur.split(" ").length >= 2)) {
      lines.push(cur);
      cur = w;
    } else cur = cur ? `${cur} ${w}` : w;
  }
  if (cur) lines.push(cur);
  return lines;
};

export const JumboType: React.FC<RegSlideProps> = ({ width, height, slide }) => {
  const pad = Math.round(width * 0.07);
  const boxW = width - pad * 2;
  const boxH = height * (slide.body ? 0.74 : 0.84);
  const CREAM = inkFor(slide.background);
  const lines = toLines(slide.headline);
  const ref = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState(260);
  const [handle] = useState(() => delayRender("jumbo fit"));

  useLayoutEffect(() => {
    fontsReady.then(() => {
      const el = ref.current;
      if (!el) return;
      let s = 300;
      const fits = () => {
        el.style.fontSize = `${s}px`;
        const box = el.getBoundingClientRect();
        const rects = Array.from(el.children).map((c) => (c as HTMLElement).getBoundingClientRect());
        const tooWide = rects.some((r) => r.right - box.left > boxW);
        const top = Math.min(...rects.map((r) => r.top));
        const bottom = Math.max(...rects.map((r) => r.bottom));
        return !tooWide && bottom - top <= boxH;
      };
      while (s > 60 && !fits()) s -= 4;
      setSize(s);
      continueRender(handle);
    });
  }, [boxW, boxH, handle]);

  return (
    <AbsoluteFill style={{ background: slide.background, padding: pad, justifyContent: "center" }}>
      <div ref={ref} style={{ fontSize: size, fontFamily: display.fontFamily, fontWeight: 900, color: CREAM, lineHeight: 1.02, letterSpacing: "-0.035em" }}>
        {lines.map((line, i) => (
          <div
            key={i}
            style={{
              display: "block",
              width: "fit-content",
              whiteSpace: "nowrap",
              transform: `rotate(${TILTS[i % TILTS.length]}deg)`,
              marginLeft: i % 2 === 1 ? size * 0.3 : 0,
              marginBottom: size * 0.04,
              transformOrigin: "center center",
            }}
          >
            {line}
          </div>
        ))}
      </div>
      {slide.body ? (
        <div
          style={{
            position: "absolute",
            left: pad,
            right: pad,
            bottom: pad,
            fontFamily: small.fontFamily,
            fontWeight: 500,
            fontSize: 34,
            lineHeight: 1.35,
            color: CREAM,
            opacity: 0.9,
          }}
        >
          {slide.body}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
