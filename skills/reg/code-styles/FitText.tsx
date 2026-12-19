import React, { useLayoutEffect, useRef, useState } from "react";
import { continueRender, delayRender } from "remotion";

/*
 * Shrinks its text until it fits the box (width and height). Waits for the fonts first, so the
 * measurement uses the real typeface. Never cuts words: if a single word is wider than the box,
 * the size keeps dropping until it fits.
 */
export const FitText: React.FC<{
  max: number;
  min?: number;
  width: number;
  height: number;
  ready: Promise<unknown>;
  style?: React.CSSProperties;
  children: React.ReactNode;
}> = ({ max, min = 24, width, height, ready, style, children }) => {
  const ref = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState(max);
  const [handle] = useState(() => delayRender("fit text"));

  useLayoutEffect(() => {
    let cancelled = false;
    ready.then(() => {
      if (cancelled || !ref.current) return;
      const el = ref.current;
      let s = max;
      el.style.fontSize = `${s}px`;
      while (s > min && (el.scrollHeight > height + 1 || el.scrollWidth > width + 1)) {
        s -= 2;
        el.style.fontSize = `${s}px`;
      }
      setSize(s);
      continueRender(handle);
    });
    return () => {
      cancelled = true;
    };
  }, [max, min, width, height, ready, handle]);

  return (
    <div ref={ref} style={{ width, maxWidth: width, fontSize: size, overflowWrap: "normal", wordBreak: "keep-all", ...style }}>
      {children}
    </div>
  );
};
