// 2.5D parallax engine: flat layers placed at depth inside a CSS perspective stage.
// A plane at depth z is pre-scaled by (P - z) / P around the frame centre, so at rest it
// lands exactly where it was in the screenshot; moving the camera then shifts near planes
// more than far ones. Everything is in composition pixels (plan.width x plan.height).
import React from "react";
import { AbsoluteFill, Easing, Img, interpolate, random, staticFile, useCurrentFrame } from "remotion";
import manifest from "../public/layers/layers.json";
import plan from "../plan.json";

export const W: number = plan.width ?? 1920;
export const H: number = plan.height ?? 1080;
export const P: number = (plan as { perspective?: number }).perspective ?? 1600;
export const CX = W / 2;
export const CY = H / 2;

export type Cam = { x: number; y: number; z: number; rx: number; ry: number; rz: number };

type LayerInfo = { name: string; x: number; y: number; w: number; h: number; kind: string; file: string };
type Manifest = { scale: Record<string, number>; layers: Record<string, LayerInfo[]>; bg: Record<string, string> };
const M = manifest as unknown as Manifest;

export const layerInfo = (shot: string, name: string) => {
  const l = M.layers[shot]?.find((e) => e.name === name);
  if (!l) throw new Error(`layer "${shot}/${name}" missing: run make_layers.py after editing plan.json`);
  return l;
};
export const bgFile = (shot: string) => {
  const f = M.bg[shot];
  if (!f) throw new Error(`backdrop "${shot}" missing: run make_layers.py after editing plan.json`);
  return f;
};

/** Camera x/y that centres screenshot point (px, py) of a plane at depth z. */
export const focus = (px: number, py: number, z: number) => {
  const s = (P - z) / P;
  return { x: (px - CX) * s, y: (py - CY) * s };
};

export const EASES = {
  inOut: Easing.bezier(0.45, 0, 0.2, 1),
  in: Easing.bezier(0.6, 0, 0.9, 0.4),
  out: Easing.bezier(0.1, 0.6, 0.3, 1),
  linear: (t: number) => t,
} as const;
export type EaseName = keyof typeof EASES;

/** Keyframe helper: k(frame, [f0, f1, ...], [v0, v1, ...], easing) */
export const k = (f: number, at: number[], v: number[], e: (t: number) => number = EASES.inOut) =>
  at.length === 1 ? v[0] : interpolate(f, at, v, { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: e });

export const Stage: React.FC<{ cam: Cam; children: React.ReactNode }> = ({ cam, children }) => (
  <AbsoluteFill style={{ perspective: P, perspectiveOrigin: "50% 50%", overflow: "hidden" }}>
    <div
      style={{
        position: "absolute",
        inset: 0,
        transformStyle: "preserve-3d",
        transformOrigin: `${CX}px ${CY}px`,
        transform: `translateZ(${cam.z}px) rotateX(${cam.rx}deg) rotateY(${cam.ry}deg) rotateZ(${cam.rz}deg) translate3d(${-cam.x}px, ${-cam.y}px, 0)`,
      }}
    >
      {children}
    </div>
  </AbsoluteFill>
);

type PlaneProps = {
  x: number;
  y: number;
  w: number;
  h: number;
  z: number;
  src?: string;
  opacity?: number;
  /** transform around the plane's own centre (fly-ins, tilts) */
  local?: string;
  shadow?: boolean;
  filter?: string;
  children?: React.ReactNode;
};

export const Plane: React.FC<PlaneProps> = ({ x, y, w, h, z, src, opacity = 1, local = "", shadow, filter, children }) => {
  if (opacity <= 0) return null;
  const s = (P - z) / P;
  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        width: w,
        height: h,
        transformOrigin: `${CX - x}px ${CY - y}px`,
        transform: `translateZ(${z}px) scale(${s})`,
        transformStyle: "preserve-3d",
        opacity,
      }}
    >
      <div style={{ position: "absolute", inset: 0, transform: local, transformOrigin: "50% 50%" }}>
        {src ? (
          <Img
            src={staticFile(src)}
            style={{
              width: "100%",
              height: "100%",
              display: "block",
              // drop-shadow follows the alpha, so rounded or keyed layers cast the right shape
              filter: [shadow ? "drop-shadow(0 24px 40px rgba(0,0,0,0.6)) drop-shadow(0 6px 12px rgba(0,0,0,0.45))" : "", filter ?? ""].join(" ").trim() || undefined,
            }}
          />
        ) : null}
        {children}
      </div>
    </div>
  );
};

/** Drifting smoke sheet at depth (fog0..2.png from make_fog.py). */
export const Fog: React.FC<{ z: number; opacity: number; speed?: number; seed?: number; filter?: string; offset?: number }> = ({ z, opacity, speed = 0.6, seed = 0, filter, offset = 0 }) => {
  const f = useCurrentFrame();
  const drift = ((f * speed + offset) % (W / 3)) - W / 6;
  return (
    <Plane x={-W / 6 + drift} y={-H / 6 + Math.sin(f / 90 + seed) * 30} w={W * 1.334} h={H * 1.334} z={z} src={`layers/fog${seed % 3}.png`} opacity={opacity} filter={filter} />
  );
};

/** Floating motes, each at its own depth so they parallax with the camera. */
export const Dust: React.FC<{ count?: number; seed?: string; color?: string; zMin?: number; zMax?: number; focusZ?: number; opacity?: number }> = ({ count = 60, seed = "dust", color = "255,214,150", zMin = -300, zMax = 700, focusZ = 200, opacity = 1 }) => {
  const f = useCurrentFrame();
  return (
    <>
      {new Array(count).fill(0).map((_, i) => {
        const r = (n: number) => random(`${seed}-${i}-${n}`);
        const z = zMin + r(1) * (zMax - zMin);
        const x = -W * 0.16 + r(2) * W * 1.32 + Math.sin(f / (60 + r(3) * 80) + r(4) * 6) * 40 + f * (r(5) - 0.3) * 0.6;
        const span = H * 1.37;
        const y = -H * 0.18 + ((r(6) * span - f * (0.2 + r(7) * 0.5)) % span + span) % span;
        const size = 2 + r(8) * 5;
        const blur = Math.abs(z - focusZ) / 140;
        const tw = opacity * (0.35 + 0.65 * Math.abs(Math.sin(f / (12 + r(9) * 30) + r(10) * 9)));
        return (
          <Plane key={i} x={x} y={y} w={size} h={size} z={z}>
            <div style={{ width: "100%", height: "100%", borderRadius: "50%", background: `rgba(${color},${0.9 * tw})`, boxShadow: `0 0 ${size * 2}px rgba(${color},${0.6 * tw})`, filter: `blur(${blur}px)` }} />
          </Plane>
        );
      })}
    </>
  );
};

/** Expanding rings on a point of a backdrop or layer (screenshot pixel space of that plane). */
export const Pulse: React.FC<{ x: number; y: number; color?: string; delay?: number; size?: number; period?: number }> = ({ x, y, color = "196,160,90", delay = 0, size = 90, period = 50 }) => {
  const f = useCurrentFrame() - delay;
  if (f < 0) return null;
  return (
    <>
      {[0, period / 2].map((o) => {
        const t = ((f + o) % period) / period;
        return (
          <div key={o} style={{ position: "absolute", left: x - size / 2, top: y - size / 2, width: size, height: size, borderRadius: "50%", border: `3px solid rgba(${color},${(1 - t) * 0.9})`, transform: `scale(${0.3 + t * 1.2})`, boxShadow: `0 0 18px rgba(${color},${(1 - t) * 0.5})` }} />
        );
      })}
    </>
  );
};

/** Twinkling points scattered over a box of a plane. */
export const Twinkles: React.FC<{ count?: number; seed?: string; box?: [number, number, number, number]; color?: string }> = ({ count = 90, seed = "stars", box, color = "255,236,190" }) => {
  const f = useCurrentFrame();
  const [x0, y0, x1, y1] = box ?? [0, 0, W, H];
  return (
    <>
      {new Array(count).fill(0).map((_, i) => {
        const r = (n: number) => random(`${seed}-${i}-${n}`);
        const x = x0 + r(1) * (x1 - x0);
        const y = y0 + r(2) * (y1 - y0);
        const s = 1.5 + r(3) * 3;
        const a = Math.max(0, Math.sin(f / (8 + r(4) * 20) + r(5) * 10)) ** 3;
        return <div key={i} style={{ position: "absolute", left: x, top: y, width: s, height: s, borderRadius: "50%", background: `rgba(${color},${a})`, boxShadow: `0 0 ${s * 4}px rgba(${color},${a * 0.8})` }} />;
      })}
    </>
  );
};

/** A soft glow spot on a plane (highlight a button, a region, a number). */
export const Glow: React.FC<{ x: number; y: number; w: number; h: number; color?: string; opacity?: number }> = ({ x, y, w, h, color = "255,210,140", opacity = 1 }) => {
  const f = useCurrentFrame();
  const a = opacity * (0.75 + 0.25 * Math.sin(f / 9));
  return <div style={{ position: "absolute", left: x, top: y, width: w, height: h, borderRadius: 12, mixBlendMode: "screen", boxShadow: `0 0 40px 8px rgba(${color},${0.5 * a}), inset 0 0 30px rgba(${color},${0.35 * a})`, border: `2px solid rgba(${color},${0.7 * a})` }} />;
};

/** Tapered, swaying tendrils rising from the bottom edge (SVG, frame pixel space). */
export const Tendrils: React.FC<{ rise: number; color?: string; glow?: string; count?: number; seed?: string }> = ({ rise, color = "#0d0516", glow = "150,90,220", count = 5, seed = "tendrils" }) => {
  const f = useCurrentFrame();
  const defs = new Array(count).fill(0).map((_, i) => {
    const r = (n: number) => random(`${seed}-${i}-${n}`);
    return { base: (W * (i + 0.5)) / count + (r(1) - 0.5) * (W / count) * 0.6, h: H * (0.45 + r(2) * 0.45), w: 65 + r(3) * 70, ph: r(4) * 6.28, side: r(5) > 0.5 ? 1 : -1 };
  });
  return (
    <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
      {defs.map((d, i) => {
        const N = 40;
        const left: string[] = [];
        const right: string[] = [];
        for (let j = 0; j <= N; j++) {
          const t = j / N;
          const y = H + 100 - t * d.h * rise;
          const sway = Math.sin(t * 4.2 + f / 20 + d.ph) * 90 * t + d.side * t ** 3 * 260 * Math.sin(f / 35 + d.ph);
          const x = d.base + sway;
          const half = (d.w / 2) * (1 - t) ** 0.9 + 1.5;
          left.push(`${x - half},${y}`);
          right.unshift(`${x + half},${y}`);
        }
        return <polygon key={i} points={[...left, ...right].join(" ")} fill={color} opacity={0.85} stroke={`rgba(${glow},0.35)`} strokeWidth={3} style={{ filter: `drop-shadow(0 0 18px rgba(${glow},0.45))` }} />;
      })}
    </svg>
  );
};

export type CaptionStyle = { font?: string; color?: string; size?: number; y?: number; shade?: string; letterSpacing?: number; weight?: number | string; transform?: "none" | "uppercase" };

export const Caption: React.FC<{ text: string; start: number; end: number; style: CaptionStyle }> = ({ text, start, end, style }) => {
  const f = useCurrentFrame();
  const { font = "serif", color = "#f1e5c6", size = 96, y = H * 0.81, shade = "8,6,4", letterSpacing = 1, weight = "normal", transform = "none" } = style;
  const a = k(f, [start, start + 18, end - 15, end], [0, 1, 1, 0]);
  if (a <= 0) return null;
  const blur = k(f, [start, start + 18], [14, 0]);
  const rise = k(f, [start, start + 30], [30, 0], EASES.out);
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <div style={{ position: "absolute", left: 0, right: 0, top: y - 140, height: 280, background: `radial-gradient(ellipse 45% 50% at 50% 50%, rgba(${shade},${0.72 * a}) 0%, rgba(${shade},0) 100%)` }} />
      <div style={{ position: "absolute", left: 60, right: 60, top: y - size * 0.6 + rise, textAlign: "center", fontFamily: font, fontSize: size, fontWeight: weight, textTransform: transform, color, opacity: a, filter: `blur(${blur}px)`, textShadow: "0 6px 30px rgba(0,0,0,0.9)", letterSpacing }}>
        {text}
      </div>
    </AbsoluteFill>
  );
};

export const Grain: React.FC<{ opacity?: number }> = ({ opacity = 0.09 }) => {
  const f = useCurrentFrame();
  if (opacity <= 0) return null;
  return (
    <AbsoluteFill style={{ mixBlendMode: "overlay", opacity, pointerEvents: "none" }}>
      <svg width={W} height={H}>
        <filter id={`g${f % 6}`}>
          <feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed={f % 6} />
          <feColorMatrix type="saturate" values="0" />
        </filter>
        <rect width={W} height={H} filter={`url(#g${f % 6})`} />
      </svg>
    </AbsoluteFill>
  );
};

export const Vignette: React.FC<{ strength?: number }> = ({ strength = 0.75 }) =>
  strength > 0 ? <AbsoluteFill style={{ background: `radial-gradient(ellipse 75% 70% at 50% 50%, rgba(0,0,0,0) 45%, rgba(0,0,0,${strength}) 100%)`, pointerEvents: "none" }} /> : null;

/** Flickering light pool (screen blend). flicker=0 gives a steady light. */
export const Lamp: React.FC<{ x?: string; y?: string; color?: string; power?: number; flicker?: number }> = ({ x = "28%", y = "18%", color = "255,190,110", power = 0.22, flicker = 1 }) => {
  const f = useCurrentFrame();
  const fl = 1 - flicker * (0.15 - 0.08 * Math.sin(f * 0.37) - 0.05 * Math.sin(f * 1.31 + 1) - 0.03 * Math.sin(f * 2.7));
  return <AbsoluteFill style={{ mixBlendMode: "screen", background: `radial-gradient(ellipse 55% 60% at ${x} ${y}, rgba(${color},${power * fl}) 0%, rgba(${color},0) 70%)`, pointerEvents: "none" }} />;
};

/** Full-frame smoke surge that hides a scene change. */
export const SmokeSurge: React.FC<{ at: number; half: number; peak: number; seed: number; filter?: string }> = ({ at, half, peak, seed, filter }) => {
  const f = useCurrentFrame();
  const a = k(f, [at - half, at, at + half], [0, peak, 0]);
  if (a <= 0) return null;
  const s = 1.2 + (f - at + half) / 120;
  const img = { position: "absolute" as const, width: W * 1.334, height: H * 1.334, left: -W / 6, top: -H / 6, filter };
  return (
    <AbsoluteFill style={{ opacity: a }}>
      <Img src={staticFile(`layers/fog${seed % 3}.png`)} style={{ ...img, transform: `scale(${s}) rotate(${(f - at) * 0.08}deg)` }} />
      <Img src={staticFile("layers/fog2.png")} style={{ ...img, transform: `scale(${s * 1.3}) translateX(${(f - at) * 6}px)`, opacity: 0.8 }} />
    </AbsoluteFill>
  );
};

export const Flash: React.FC<{ at: number; half?: number; colors?: [string, string, string] }> = ({ at, half = 10, colors = ["#ffffff", "#ffe9c4", "#3a2a10"] }) => {
  const f = useCurrentFrame();
  const a = k(f, [at - half * 0.6, at, at + half * 1.4], [0, 1, 0]);
  return a > 0 ? <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 50%, ${colors[0]} 0%, ${colors[1]} 55%, ${colors[2]} 100%)`, opacity: a }} /> : null;
};
