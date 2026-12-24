import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { LOWER, SHOULDER, UPPER, poseAt } from "./rig";
import type { Arm, HandSide, Move, Pt } from "./rig";

/** One cut-out picture of a generated character. pivot is the joint it turns on, end the next joint (image pixels). */
export type CharacterPart = { src: string; width: number; height: number; pivot: [number, number]; end?: [number, number]; size?: number };
export type CharacterProps = {
  x: number;
  y: number;
  scale: number;
  moves: Move[];
  face: boolean;
  skin: string;
  hair: string;
  shirt: string;
  parts?: Partial<Record<"head" | "torso" | "upperArm" | "forearm" | "hand", CharacterPart>>;
};

const gap = (a: Pt, b: Pt): number => Math.hypot(b.x - a.x, b.y - a.y);
const mix = (a: number, b: number, p: number): number => a + (b - a) * p;
const degrees = (radians: number): number => (radians * 180) / Math.PI;

/** Places a picture so its pivot sits on the joint and, for a bone, its end sits on the next joint (reached), keeping its width. */
const Part: React.FC<{ part: CharacterPart; at: Pt; angle: number; length: number; reached?: number; flip?: boolean }> = ({ part, at, angle, length, reached = length, flip }) => {
  const [px, py] = part.pivot;
  const [ex, ey] = part.end ?? [px, py + part.height];
  const bone = Math.hypot(ex - px, ey - py) || 1;
  const own = Math.atan2(ey - py, ex - px);
  return (
    <image
      href={part.src}
      width={part.width}
      height={part.height}
      transform={`translate(${at.x} ${at.y}) rotate(${degrees(angle)}) scale(${reached / bone} ${(flip ? -1 : 1) * (length / bone)}) rotate(${degrees(-own)}) translate(${-px} ${-py})`}
    />
  );
};

/** A darker tone of a hex colour, so an arm stays visible in front of a body of the same colour. */
const shade = (hex: string, keep: number): string =>
  `rgb(${[1, 3, 5].map((i) => Math.round(parseInt(hex.slice(i, i + 2), 16) * keep)).join(",")})`;

/** A limb that narrows from one joint to the next, with round ends that meet the next limb. */
const limb = (a: Pt, b: Pt, ra: number, rb: number): string => {
  const length = Math.max(gap(a, b), Math.abs(ra - rb) + 0.01);
  const along = Math.atan2(b.y - a.y, b.x - a.x);
  const open = Math.acos((ra - rb) / length);
  const on = (c: Pt, r: number, angle: number) => `${c.x + r * Math.cos(angle)} ${c.y + r * Math.sin(angle)}`;
  return `M ${on(a, ra, along + open)} A ${ra} ${ra} 0 1 1 ${on(a, ra, along - open)} L ${on(b, rb, along - open)} A ${rb} ${rb} 0 0 1 ${on(b, rb, along + open)} Z`;
};

/** Mitten-style hand with four fingers. It narrows as it turns edge on and shortens as it points at the viewer. */
const Hand: React.FC<{ arm: Arm; side: HandSide; skin: string; scale: number }> = ({ arm, side, skin, scale }) => {
  const { fingers, palm } = arm;
  const long = 0.45 + 0.55 * arm.handLength;
  const wide = Math.sign(palm || 1) * (0.5 + 0.5 * Math.abs(palm));
  const line = shade(skin, 0.8);
  const finger = (y: number, length: number, curl: number, spread: number) => {
    const x1 = 50 * long;
    const x2 = x1 + length * (1 - 0.75 * curl) * long;
    return { d: `M ${x1} ${y * wide} Q ${(x1 + x2) / 2} ${(y + spread * 0.2) * wide} ${x2} ${(y + spread * (1 - curl)) * wide}`, width: 15.5 };
  };
  const all = [
    finger(20, 33, fingers.others, 11),
    finger(7, 44, fingers.others, 4),
    finger(-7, 48, fingers.others, -3),
    finger(-20, 42, fingers.index, -10),
    { d: `M ${14 * long} ${-14 * wide} Q ${26 * long} ${-32 * wide} ${(48 - 8 * fingers.thumb) * long} ${(-46 + 26 * fingers.thumb) * wide}`, width: 17 },
  ];
  const palmShape = `M 0 -21 Q ${30 * long} ${-32} ${54 * long} ${-27 * Math.abs(wide)} L ${54 * long} ${27 * Math.abs(wide)} Q ${30 * long} 30 0 21 Z`;
  const layer = (stroke: string, extra: number) => (
    <g stroke={stroke} strokeLinecap="round" strokeLinejoin="round" fill="none">
      {all.map((f, i) => <path key={i} d={f.d} strokeWidth={f.width + extra} />)}
      <path d={palmShape} fill={stroke} strokeWidth={6 + extra} />
    </g>
  );
  return (
    <g transform={`translate(${arm.hand.x} ${arm.hand.y}) rotate(${degrees(arm.wristAngle)}) scale(${scale} ${side === "right" ? scale : -scale})`}>
      {layer(line, 5)}
      {layer(skin, 0)}
    </g>
  );
};

/** Waist-up figure driven by rig.ts. Draws a simple person, or the given pictures joint by joint. */
export const Character: React.FC<CharacterProps> = (props) => {
  const { x, y, scale: s, face, skin, hair, shirt, parts = {} } = props;
  const { fps, width, height } = useVideoConfig();
  const pose = poseAt({ x, y, scale: s, moves: props.moves }, useCurrentFrame() / fps);
  const { chest, left, right } = pose;
  const bottom = Math.max(height, y + 760 * s);
  const neck = { x: chest.x + pose.lean * 1.5 * s, y: chest.y - 44 * s };
  const fold = shade(shirt, 0.84);
  const waist = { x: mix(chest.x, x, 0.6), y: chest.y + 400 * s };
  const half = (118 + pose.breath * 1.5) * s;
  const turn = pose.headTurn * 20;

  const arm = (a: Arm, side: HandSide) => {
    const upper = parts.upperArm ? null : limb(a.shoulder, a.elbow, 47 * s, 37 * s);
    const lower = parts.forearm ? null : limb(a.elbow, a.hand, 37 * s, 27 * s);
    const hand = parts.hand ? (
        <Part part={parts.hand} at={a.hand} angle={a.wristAngle} length={(parts.hand.size ?? 95) * s} reached={(parts.hand.size ?? 95) * s * Math.max(0.35, a.handLength)} flip={side === "left"} />
    ) : (
      <Hand arm={a} side={side} skin={skin} scale={s * 1.12} />
    );
    // A forearm that points at the viewer has its hand in front of it.
    const handInFront = gap(a.elbow, a.hand) < LOWER * s * 0.55;
    return (
    <g key={side}>
      {handInFront ? null : hand}
      {/* One outline around the whole sleeve, so the joints show no seams. */}
      <g stroke={fold} strokeWidth={9 * s}>
        {upper ? <path d={upper} /> : null}
        {lower ? <path d={lower} /> : null}
      </g>
      {parts.upperArm ? (
        <Part part={parts.upperArm} at={a.shoulder} angle={a.upperAngle} length={UPPER * s} reached={gap(a.shoulder, a.elbow)} flip={side === "left"} />
      ) : (
        <>
          <path d={upper ?? ""} fill={shirt} />
          <circle cx={a.shoulder.x} cy={a.shoulder.y} r={52 * s} fill={shirt} />
        </>
      )}
      {parts.forearm ? (
        <Part part={parts.forearm} at={a.elbow} angle={a.forearmAngle} length={LOWER * s} reached={gap(a.elbow, a.hand)} flip={side === "left"} />
      ) : (
        <path d={lower ?? ""} fill={shirt} />
      )}
      {handInFront ? hand : null}
    </g>
    );
  };

  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{ position: "absolute", inset: 0 }}>
      {parts.torso ? (
        <Part part={parts.torso} at={chest} angle={Math.PI / 2 + pose.lean * 0.017} length={(parts.torso.size ?? 740) * s} />
      ) : (
        <>
          <path d={limb({ x: neck.x, y: neck.y - 70 * s }, { x: neck.x, y: neck.y + 26 * s }, 37 * s, 47 * s)} fill={shade(skin, 0.9)} />
          <path
            d={`M ${waist.x - half} ${waist.y} Q ${x - 142 * s} ${waist.y + 150 * s} ${x - 136 * s} ${bottom} L ${x - 14 * s} ${bottom}
                L ${waist.x} ${waist.y + 190 * s} L ${x + 14 * s} ${bottom} L ${x + 136 * s} ${bottom} Q ${x + 142 * s} ${waist.y + 150 * s} ${waist.x + half} ${waist.y} Z`}
            fill={shade(hair, 0.85)}
          />
          <path
            d={`M ${chest.x - 56 * s} ${chest.y - 70 * s}
                C ${chest.x - 84 * s} ${chest.y - 58 * s} ${left.shoulder.x + 34 * s} ${left.shoulder.y - 55 * s} ${left.shoulder.x + 6 * s} ${left.shoulder.y - 51.5 * s}
                Q ${left.shoulder.x - 44 * s} ${left.shoulder.y - 20 * s} ${chest.x - 140 * s} ${chest.y + 110 * s}
                Q ${waist.x - half} ${chest.y + 250 * s} ${waist.x - half} ${waist.y}
                L ${waist.x - half - 6 * s} ${waist.y + 34 * s} Q ${waist.x} ${waist.y + 52 * s} ${waist.x + half + 6 * s} ${waist.y + 34 * s}
                L ${waist.x + half} ${waist.y}
                Q ${waist.x + half} ${chest.y + 250 * s} ${chest.x + 140 * s} ${chest.y + 110 * s}
                Q ${right.shoulder.x + 44 * s} ${right.shoulder.y - 20 * s} ${right.shoulder.x - 6 * s} ${right.shoulder.y - 51.5 * s}
                C ${right.shoulder.x - 34 * s} ${right.shoulder.y - 55 * s} ${chest.x + 84 * s} ${chest.y - 58 * s} ${chest.x + 56 * s} ${chest.y - 70 * s}
                Q ${chest.x} ${chest.y - 4 * s} ${chest.x - 56 * s} ${chest.y - 70 * s} Z`}
            fill={shirt}
          />
          <path d={`M ${chest.x - 56 * s} ${chest.y - 70 * s} Q ${chest.x} ${chest.y - 4 * s} ${chest.x + 56 * s} ${chest.y - 70 * s}`} fill="none" stroke={fold} strokeWidth={9 * s} strokeLinecap="round" />
        </>
      )}
      <g transform={`rotate(${pose.headTilt} ${neck.x} ${neck.y})`}>
        {parts.head ? (
          <Part part={parts.head} at={neck} angle={-Math.PI / 2} length={(parts.head.size ?? 260) * s} />
        ) : (
          <g transform={`translate(${neck.x + turn * 0.3 * s} ${neck.y - 158 * s}) scale(${s * 1.08})`}>
            <path d="M -110 8 C -122 -134 122 -134 110 8 C 112 46 100 62 90 54 L -90 54 C -100 62 -112 46 -110 8 Z" fill={hair} />
            <ellipse cx={-92 - turn * 0.5} cy={22} rx={15} ry={21} fill={shade(skin, 0.92)} />
            <ellipse cx={92 - turn * 0.5} cy={22} rx={15} ry={21} fill={shade(skin, 0.92)} />
            <path d="M -90 -10 C -90 -100 90 -100 90 -10 C 92 66 50 122 0 122 C -50 122 -92 66 -90 -10 Z" fill={skin} />
            <path d={`M -98 -6 C -100 -112 70 -130 98 -6 C 66 -22 ${10 + turn} -40 ${-30 + turn} -66 C -50 -36 -76 -16 -98 -6 Z`} fill={hair} />
            {face ? (
              <g transform={`translate(${turn} 0)`} stroke="#222222" strokeWidth={6} strokeLinecap="round" fill="none">
                {[-35, 35].map((ex) => (
                  <g key={ex}>
                    <ellipse cx={ex + pose.gaze * 7} cy={20 + pose.gazeY * 4} rx={7.5} ry={Math.max(1, 9.5 * (1 - pose.blink))} fill="#222222" stroke="none" />
                    <path d={`M ${ex - 13} ${-9 + pose.gazeY * 2} q 13 -8 26 0`} stroke={hair} />
                  </g>
                ))}
                <path d={`M ${4 + turn * 0.3} 32 q 7 13 -5 16`} stroke={shade(skin, 0.78)} />
                <path d="M -25 70 Q 0 92 25 70" />
              </g>
            ) : null}
          </g>
        )}
      </g>
      {arm(left, "left")}
      {arm(right, "right")}
    </svg>
  );
};
