import React from "react";
import { AbsoluteFill, Img } from "remotion";
import { loadFont as loadManrope } from "@remotion/google-fonts/Manrope";
import { loadFont as loadInter } from "@remotion/google-fonts/Inter";
import { FitText } from "../FitText";
import { RegSlideProps, inkFor, splitPlaceholders } from "../types";

/*
 * Code copy of REG style "minimal-creator-editorial"
 * (reference: skills/reg/assets/design-references/carousel/09_minimal-creator-series-board.jpg).
 * Light field, left-aligned heavy stacked headline, one short dash in the brand accent, small
 * support copy, generous empty space. Optional small cutout bottom right when one is supplied.
 */
const head = loadManrope("normal", { weights: ["800"], subsets: ["latin"] });
const body = loadInter("normal", { weights: ["400", "500"], subsets: ["latin"] });
const fontsReady = Promise.all([head.waitUntilDone(), body.waitUntilDone()]);

const Dash: React.FC<{ colour: string }> = ({ colour }) => <div style={{ width: 96, height: 14, background: colour, borderRadius: 2 }} />;

const Body: React.FC<{ text: string; size: number; template: boolean; INK: string; ACCENT: string }> = ({ text, size, template, INK, ACCENT }) => {
  if (!text) return null;
  if (template) {
    return (
      <div style={{ borderLeft: `6px solid ${INK}`, paddingLeft: 36, fontFamily: body.fontFamily, fontWeight: 500, fontSize: size, lineHeight: 1.42, color: INK }}>
        {splitPlaceholders(text).map((p, i) =>
          p.slot ? (
            <span key={i} style={{ textDecoration: `underline ${ACCENT}`, textDecorationThickness: 4, textUnderlineOffset: 8 }}>
              {p.text}
            </span>
          ) : (
            <span key={i}>{p.text}</span>
          ),
        )}
      </div>
    );
  }
  return <div style={{ fontFamily: body.fontFamily, fontWeight: 400, fontSize: size, lineHeight: 1.38, color: INK, opacity: 0.9 }}>{text}</div>;
};

export const MinimalCreatorEditorial: React.FC<RegSlideProps> = ({ width, height, slide, cutout, accent }) => {
  const pad = Math.round(width * 0.09);
  const textWidth = width - pad * 2 - (cutout ? Math.round(width * 0.12) : 0);
  const INK = inkFor(slide.background);
  const ACCENT = accent ?? INK;
  const isCover = slide.role === "cover";
  const template = /\[[^\]]+\]/.test(slide.body);
  const headStyle: React.CSSProperties = {
    fontFamily: head.fontFamily,
    fontWeight: 800,
    color: INK,
    lineHeight: 1.0,
    letterSpacing: "-0.04em",
  };

  return (
    <AbsoluteFill style={{ background: slide.background, padding: pad, justifyContent: "center" }}>
      {isCover ? (
        <div style={{ display: "flex", flexDirection: "column", gap: 56 }}>
          <FitText max={150} min={60} width={textWidth} height={height * 0.52} ready={fontsReady} style={headStyle}>
            {slide.headline}
          </FitText>
          <Dash colour={ACCENT} />
          {slide.body ? <div style={{ width: textWidth * 0.8 }}><Body text={slide.body} size={44} template={false} INK={INK} ACCENT={ACCENT} /></div> : null}
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 52, marginTop: -height * 0.04 }}>
          <Dash colour={ACCENT} />
          <FitText max={template ? 104 : 116} min={52} width={textWidth} height={height * (slide.body ? 0.36 : 0.6)} ready={fontsReady} style={headStyle}>
            {slide.headline}
          </FitText>
          {slide.role === "content" || slide.role === "proof" ? <div style={{ width: textWidth, height: 2, background: INK, opacity: 0.85 }} /> : null}
          <div style={{ width: template ? textWidth : textWidth * 0.86 }}>
            <Body text={slide.body} size={template ? 46 : 44} template={template} INK={INK} ACCENT={ACCENT} />
          </div>
        </div>
      )}
      {cutout ? (
        <Img
          src={cutout}
          style={{
            position: "absolute",
            right: pad * 0.8,
            bottom: pad * 0.9,
            width: width * 0.3,
            height: width * 0.3,
            objectFit: "contain",
            filter: "drop-shadow(0 18px 22px rgba(0,0,0,0.18))",
          }}
        />
      ) : null}
    </AbsoluteFill>
  );
};
