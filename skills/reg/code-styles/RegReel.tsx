import React from "react";
import { AbsoluteFill, Composition, Img, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont as loadManrope } from "@remotion/google-fonts/Manrope";
import { loadFont as loadInter } from "@remotion/google-fonts/Inter";
import { Character } from "./Character";
import type { CharacterProps } from "./Character";
import { curve } from "./curve";
import { inkFor } from "./types";

export type ReelScene = {
  duration: number;
  headline: string;
  subtext?: string;
  image?: string;
  /** Footage already trimmed and cropped to 9:16, as 1.jpg, 2.jpg ... in this folder of the job's publicDir. */
  footage?: { dir: string; frames: number };
  character?: CharacterProps;
  textPosition?: "upper" | "center" | "lower";
  accentColor?: string;
  bgColor?: string;
};

export type RegReelProps = {
  brandName: string;
  cta?: string;
  videoStyle: string;
  width: number;
  height: number;
  fps: number;
  lightHex: string;
  darkHex: string;
  accentHex: string;
  logoDataUrl?: string;
  showLogoOutro: boolean;
  outroDuration: number;
  scenes: ReelScene[];
};

const head = loadManrope("normal", { weights: ["800"], subsets: ["latin"] });
const body = loadInter("normal", { weights: ["400", "600"], subsets: ["latin"] });

// Instagram 9:16 safe boundaries (px in 1080x1920): clear top 14%, bottom 32%, right 12%.
const SAFE_LEFT = 72;
const SAFE_RIGHT = 150;
const SAFE_TOP = 300;
const SAFE_BOTTOM = 650;

const SceneLayer: React.FC<{
  scene: ReelScene;
  index: number;
  totalFrames: number;
  videoStyle: string;
  lightHex: string;
  darkHex: string;
  accentHex: string;
}> = ({ scene, index, totalFrames, videoStyle, lightHex, darkHex, accentHex }) => {
  const frame = useCurrentFrame();
  const isTwoTone = videoStyle === "two-tone-sting";
  const isEssay = videoStyle === "blur-whip-essay";
  const isGridMorph = videoStyle === "dark-grid-morph";

  const bg =
    scene.bgColor ||
    (isEssay
      ? lightHex
      : isTwoTone || videoStyle === "editorial-poster" || isGridMorph
        ? index % 2 === 0
          ? darkHex
          : lightHex
        : index % 2 === 0
          ? lightHex
          : darkHex);
  const hasText = Boolean(scene.headline || scene.subtext);
  // Text on footage sits on a dark panel, so it stays readable over any shot.
  const onFootage = Boolean(scene.footage);
  // A mid-tone brand colour is too light to be dark ink (and would vanish on itself).
  const ink = inkFor(onFootage ? darkHex : bg, inkFor(darkHex, "#111111", darkHex), lightHex);
  const accent = scene.accentColor || accentHex;

  // Continuous push-in avoids dead static frames while exit slide clears cleanly over last 8 frames.
  const zoom = 1 + (frame / Math.max(1, totalFrames)) * 0.035;
  const enterOpacity = curve(frame, [
    { frame: 0, value: 0 },
    { frame: 6, value: 1 },
  ]);
  const exitY =
    frame > totalFrames - 8
      ? curve(frame, [
          { frame: totalFrames - 8, value: 0 },
          { frame: totalFrames, value: -34 },
        ])
      : 0;
  const enterX = isEssay
    ? curve(frame, [
        { frame: 0, value: 48 },
        { frame: 8, value: 0 },
      ])
    : 0;
  const blurPx =
    frame < 7
      ? curve(frame, [
          { frame: 0, value: 8 },
          { frame: 7, value: 0 },
        ])
      : 0;

  const bgWord = (scene.headline.split(/\s+/)[0] || "BRAND").toUpperCase();
  const justify =
    scene.textPosition === "lower" ? "flex-end" : scene.textPosition === "center" ? "center" : "flex-start";

  return (
    <AbsoluteFill
      style={{
        background: bg,
        overflow: "hidden",
        transform: `scale(${zoom})`,
      }}
    >
      {scene.image ? (
        <Img
          src={scene.image}
          style={{
            position: "absolute",
            inset: 0,
            width: "100%",
            height: "100%",
            objectFit: "cover",
            opacity: 0.42,
          }}
        />
      ) : null}

      {scene.footage ? (
        <Img
          src={staticFile(`${scene.footage.dir}/${Math.min(frame + 1, scene.footage.frames)}.jpg`)}
          style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover" }}
        />
      ) : isGridMorph ? (
        <AbsoluteFill
          style={{
            backgroundImage: `linear-gradient(to right, ${ink}12 1px, transparent 1px), linear-gradient(to bottom, ${ink}12 1px, transparent 1px)`,
            backgroundSize: "54px 54px",
          }}
        />
      ) : (
        <div
          style={{
            position: "absolute",
            top: 220,
            left: -40 - frame * 0.6,
            fontFamily: head.fontFamily,
            fontWeight: 800,
            fontSize: 220,
            lineHeight: 0.9,
            color: ink,
            opacity: 0.05,
            whiteSpace: "nowrap",
            pointerEvents: "none",
          }}
        >
          {bgWord}
        </div>
      )}

      {scene.character ? <Character {...scene.character} /> : null}

      <div
        style={{
          position: "absolute",
          top: SAFE_TOP,
          bottom: SAFE_BOTTOM,
          left: SAFE_LEFT,
          right: SAFE_RIGHT,
          display: "flex",
          flexDirection: "column",
          justifyContent: justify,
          opacity: enterOpacity,
          transform: `translate(${enterX}px, ${exitY}px)`,
          filter: blurPx > 0.2 ? `blur(${blurPx.toFixed(1)}px)` : undefined,
        }}
      >
        {hasText || !onFootage ? (
          <div
            style={{
              display: "flex",
              flexDirection: "column",
              gap: 24,
              ...(onFootage ? { background: `${darkHex}E0`, borderRadius: 24, padding: "32px 36px" } : {}),
            }}
          >
            <div style={{ width: 88, height: 10, borderRadius: 4, background: accent }} />
            {scene.headline ? (
              <div
                style={{
                  fontFamily: head.fontFamily,
                  fontWeight: 800,
                  fontSize: 74,
                  lineHeight: 1.06,
                  letterSpacing: "-0.03em",
                  color: ink,
                }}
              >
                {scene.headline}
              </div>
            ) : null}
            {scene.subtext ? (
              <div
                style={{
                  fontFamily: body.fontFamily,
                  fontWeight: 400,
                  fontSize: 38,
                  lineHeight: 1.38,
                  color: ink,
                  opacity: 0.9,
                }}
              >
                {scene.subtext}
              </div>
            ) : null}
          </div>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};

const OutroLayer: React.FC<{
  brandName: string;
  cta?: string;
  darkHex: string;
  lightHex: string;
  accentHex: string;
  logoDataUrl?: string;
}> = ({ brandName, cta, darkHex, lightHex, accentHex, logoDataUrl }) => {
  const frame = useCurrentFrame();
  const opacity = curve(frame, [
    { frame: 0, value: 0 },
    { frame: 6, value: 1 },
  ]);
  const ink = inkFor(darkHex, "#111111", lightHex);
  return (
    <AbsoluteFill
      style={{
        background: darkHex,
        justifyContent: "center",
        alignItems: "center",
        padding: `${SAFE_TOP}px ${SAFE_RIGHT}px ${SAFE_BOTTOM}px ${SAFE_LEFT}px`,
        opacity,
      }}
    >
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 28, textAlign: "center" }}>
        {logoDataUrl ? (
          <Img src={logoDataUrl} style={{ width: 220, height: 220, objectFit: "contain" }} />
        ) : (
          <div style={{ width: 96, height: 10, borderRadius: 4, background: accentHex }} />
        )}
        {brandName ? (
          <div style={{ fontFamily: head.fontFamily, fontWeight: 800, fontSize: 60, color: ink }}>{brandName}</div>
        ) : null}
        {cta ? (
          <div style={{ fontFamily: body.fontFamily, fontWeight: 600, fontSize: 34, color: ink, opacity: 0.88 }}>
            {cta}
          </div>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};

export const RegReel: React.FC<RegReelProps> = (props) => {
  const { fps } = useVideoConfig();
  let offset = 0;
  return (
    <AbsoluteFill style={{ background: props.darkHex }}>
      {props.scenes.map((scene, idx) => {
        const frames = Math.max(1, Math.round(scene.duration * fps));
        const from = offset;
        offset += frames;
        return (
          <Sequence key={idx} from={from} durationInFrames={frames}>
            <SceneLayer
              scene={scene}
              index={idx}
              totalFrames={frames}
              videoStyle={props.videoStyle}
              lightHex={props.lightHex}
              darkHex={props.darkHex}
              accentHex={props.accentHex}
            />
          </Sequence>
        );
      })}
      {props.showLogoOutro ? (
        <Sequence from={offset} durationInFrames={Math.max(1, Math.round(props.outroDuration * fps))}>
          <OutroLayer
            brandName={props.brandName}
            cta={props.cta}
            darkHex={props.darkHex}
            lightHex={props.lightHex}
            accentHex={props.accentHex}
            logoDataUrl={props.logoDataUrl}
          />
        </Sequence>
      ) : null}
    </AbsoluteFill>
  );
};

const defaultReelProps: RegReelProps = {
  brandName: "Sample Brand",
  cta: "Learn more",
  videoStyle: "editorial-poster",
  width: 1080,
  height: 1920,
  fps: 30,
  lightHex: "#FAF6EF",
  darkHex: "#1F2421",
  accentHex: "#333333",
  showLogoOutro: true,
  outroDuration: 2,
  scenes: [{ duration: 3, headline: "Sample opening hook", subtext: "Brand safe motion preview." }],
};

export const RegReelComposition: React.FC = () => (
  <Composition
    id="RegReel"
    component={RegReel}
    durationInFrames={150}
    fps={30}
    width={1080}
    height={1920}
    defaultProps={defaultReelProps}
    calculateMetadata={({ props }) => {
      const fps = props.fps || 30;
      const sceneFrames = props.scenes.reduce((sum, s) => sum + Math.max(1, Math.round(s.duration * fps)), 0);
      const outroFrames = props.showLogoOutro ? Math.max(1, Math.round((props.outroDuration || 2) * fps)) : 0;
      return { width: props.width, height: props.height, fps, durationInFrames: Math.max(1, sceneFrames + outroFrames) };
    }}
  />
);
