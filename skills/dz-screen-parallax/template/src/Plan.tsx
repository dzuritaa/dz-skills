// Renders plan.json: a list of scenes, each a camera plus elements at depth.
// The format is documented in the skill's references/plan-format.md.
import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame } from "remotion";
import planJson from "../plan.json";
import {
  CaptionStyle, Caption, Dust, EASES, EaseName, Flash, Fog, Glow, Grain, Lamp, Plane, Pulse, SmokeSurge, Stage, Tendrils, Twinkles, Vignette,
  bgFile, focus, k, layerInfo, W, H,
} from "./engine";

// ------------------------------------------------------------------ types
type Focus = { focus: [number, number, number] };
type Val = number | Focus;
type Key = [number, Val] | [number, Val, EaseName];
export type Track = Val | Key[];

type Anim = { opacity?: Track; tx?: Track; ty?: Track; rx?: Track; ry?: Track; rz?: Track; scale?: Track; blur?: Track };
type Mark =
  | { type: "pulse"; x: number; y: number; color?: string; delay?: number; size?: number; period?: number }
  | { type: "twinkles"; box?: [number, number, number, number]; count?: number; seed?: string; color?: string }
  | { type: "glow"; x: number; y: number; w: number; h: number; color?: string; opacity?: Track };
type Element =
  | ({ type: "backdrop"; shot: string; z: Track; filter?: string; marks?: Mark[] } & Anim)
  | ({ type: "layer"; shot: string; name: string; z: Track; dx?: number; dy?: number; filter?: string; shadow?: boolean; marks?: Mark[] } & Anim)
  | ({ type: "image"; src: string; x: number; y: number; w: number; h: number; z: Track; filter?: string; shadow?: boolean } & Anim)
  | ({ type: "text"; text: string; x: number; y: number; w?: number; z: Track; font?: string; size?: number; color?: string; align?: "left" | "center" | "right"; letterSpacing?: number; weight?: number | string } & Anim)
  | { type: "fog"; z: Track; opacity: Track; seed?: number; speed?: number; offset?: number; filter?: string }
  | { type: "dust"; count?: number; seed?: string; color?: string; zMin?: number; zMax?: number; focusZ?: number; opacity?: Track }
  | { type: "tendrils"; z: Track; rise: Track; color?: string; glow?: string; count?: number; seed?: string; filter?: string };
type Overlay =
  | { type: "lamp"; x?: string; y?: string; color?: string; power?: number; flicker?: number }
  | ({ type: "caption"; text: string; start: number; end: number } & CaptionStyle)
  | { type: "text"; text: string; y: number; x?: number; w?: number; size?: number; font?: string; color?: string; align?: "left" | "center" | "right"; letterSpacing?: number; weight?: number | string; opacity?: Track; blur?: Track }
  | { type: "black"; opacity: Track }
  | { type: "fill"; color: string; opacity: Track };
type Enter =
  | { type: "smoke"; half?: number; peak?: number; seed?: number; filter?: string; at?: number }
  | { type: "flash"; half?: number; colors?: [string, string, string]; at?: number };
type Camera = { x?: Track; y?: Track; z?: Track; rx?: Track; ry?: Track; rz?: Track };
type Scene = { name: string; dur: number; overlap?: number; fadeIn?: number; background?: string; camera?: Camera; elements?: Element[]; overlays?: Overlay[]; enter?: Enter };
type Plan = {
  width?: number; height?: number; fps?: number; background?: string;
  fonts?: { family: string; file: string }[];
  look?: { grain?: number; vignette?: number; caption?: CaptionStyle };
  audio?: { src: string; from?: number; volume?: number; fadeIn?: number; fadeOut?: number }[];
  scenes: Scene[];
};

export const plan = planJson as unknown as Plan;

// ------------------------------------------------------------------ tracks
const num = (v: Val, axis: "x" | "y"): number => (typeof v === "number" ? v : focus(...v.focus)[axis]);

/** Evaluate a track at frame f. Each key's ease shapes the segment that ends at it. */
export const ev = (t: Track | undefined, f: number, dflt = 0, axis: "x" | "y" = "x"): number => {
  if (t === undefined) return dflt;
  if (!Array.isArray(t)) return num(t, axis);
  if (t.length === 0) return dflt;
  if (f <= t[0][0]) return num(t[0][1], axis);
  for (let i = 1; i < t.length; i++) {
    const [f1, v1, e] = t[i];
    if (f <= f1) {
      const [f0, v0] = t[i - 1];
      return k(f, [f0, f1], [num(v0, axis), num(v1, axis)], EASES[e ?? "inOut"]);
    }
  }
  return num(t[t.length - 1][1], axis);
};

const local = (a: Anim, f: number) =>
  `translate(${ev(a.tx, f)}px, ${ev(a.ty, f)}px) rotateX(${ev(a.rx, f)}deg) rotateY(${ev(a.ry, f)}deg) rotateZ(${ev(a.rz, f)}deg) scale(${ev(a.scale, f, 1)})`;
const blurF = (a: Anim, f: number, extra?: string) => {
  const b = ev(a.blur, f);
  return [b > 0.01 ? `blur(${b}px)` : "", extra ?? ""].join(" ").trim() || undefined;
};

// ------------------------------------------------------------------ elements
const Marks: React.FC<{ marks?: Mark[]; ox: number; oy: number }> = ({ marks, ox, oy }) => {
  const f = useCurrentFrame();
  return (
    <>
      {(marks ?? []).map((m, i) => {
        if (m.type === "pulse") return <Pulse key={i} {...m} x={m.x - ox} y={m.y - oy} />;
        if (m.type === "twinkles") {
          const b = m.box ?? [0, 0, W, H];
          return <Twinkles key={i} {...m} box={[b[0] - ox, b[1] - oy, b[2] - ox, b[3] - oy]} />;
        }
        return <Glow key={i} {...m} x={m.x - ox} y={m.y - oy} opacity={ev(m.opacity, f, 1)} />;
      })}
    </>
  );
};

const El: React.FC<{ e: Element }> = ({ e }) => {
  const f = useCurrentFrame();
  switch (e.type) {
    case "backdrop":
      return (
        <Plane x={0} y={0} w={W} h={H} z={ev(e.z, f)} src={bgFile(e.shot)} opacity={ev(e.opacity, f, 1)} local={local(e, f)} filter={blurF(e, f, e.filter)}>
          <Marks marks={e.marks} ox={0} oy={0} />
        </Plane>
      );
    case "layer": {
      const l = layerInfo(e.shot, e.name);
      const isText = l.kind === "text";
      const filter = isText ? `drop-shadow(0 10px 24px rgba(0,0,0,0.8)) ${e.filter ?? ""}` : e.filter;
      const x = l.x + (e.dx ?? 0);
      const y = l.y + (e.dy ?? 0);
      return (
        <Plane x={x} y={y} w={l.w} h={l.h} z={ev(e.z, f)} src={l.file} opacity={ev(e.opacity, f, 1)} local={local(e, f)} shadow={e.shadow ?? !isText} filter={blurF(e, f, filter)}>
          <Marks marks={e.marks} ox={l.x} oy={l.y} />
        </Plane>
      );
    }
    case "image":
      return <Plane x={e.x} y={e.y} w={e.w} h={e.h} z={ev(e.z, f)} src={e.src} opacity={ev(e.opacity, f, 1)} local={local(e, f)} shadow={e.shadow} filter={blurF(e, f, e.filter)} />;
    case "text": {
      const w = e.w ?? W;
      const size = e.size ?? 64;
      return (
        <Plane x={e.x} y={e.y} w={w} h={size * 1.4} z={ev(e.z, f)} opacity={ev(e.opacity, f, 1)} local={local(e, f)}>
          <div style={{ width: "100%", textAlign: e.align ?? "left", fontFamily: e.font, fontSize: size, fontWeight: e.weight, color: e.color ?? "#fff", letterSpacing: e.letterSpacing, filter: blurF(e, f, "drop-shadow(0 8px 20px rgba(0,0,0,0.8))"), whiteSpace: "nowrap" }}>{e.text}</div>
        </Plane>
      );
    }
    case "fog":
      return <Fog z={ev(e.z, f)} opacity={ev(e.opacity, f)} seed={e.seed} speed={e.speed} offset={e.offset} filter={e.filter} />;
    case "dust":
      return <Dust {...e} opacity={ev(e.opacity, f, 1)} />;
    case "tendrils":
      return (
        <Plane x={0} y={0} w={W} h={H} z={ev(e.z, f)} filter={e.filter}>
          <Tendrils rise={ev(e.rise, f)} color={e.color} glow={e.glow} count={e.count} seed={e.seed} />
        </Plane>
      );
  }
};

const Ov: React.FC<{ o: Overlay; caption: CaptionStyle }> = ({ o, caption }) => {
  const f = useCurrentFrame();
  switch (o.type) {
    case "lamp":
      return <Lamp {...o} />;
    case "caption": {
      const { type: _t, text, start, end, ...style } = o;
      return <Caption text={text} start={start} end={end} style={{ ...caption, ...style }} />;
    }
    case "text": {
      const a = ev(o.opacity, f, 1);
      if (a <= 0) return null;
      const b = ev(o.blur, f);
      return (
        <div style={{ position: "absolute", left: o.x ?? 0, width: o.w ?? W, top: o.y, textAlign: o.align ?? "center", fontFamily: o.font ?? caption.font, fontSize: o.size ?? 40, fontWeight: o.weight, color: o.color ?? caption.color ?? "#fff", letterSpacing: o.letterSpacing, opacity: a, filter: b > 0.01 ? `blur(${b}px)` : undefined, textShadow: "0 4px 20px rgba(0,0,0,0.85)" }}>
          {o.text}
        </div>
      );
    }
    case "black":
    case "fill": {
      const a = ev(o.opacity, f);
      return a > 0 ? <AbsoluteFill style={{ background: o.type === "black" ? "#000" : o.color, opacity: a }} /> : null;
    }
  }
};

const SceneView: React.FC<{ s: Scene; caption: CaptionStyle }> = ({ s, caption }) => {
  const f = useCurrentFrame();
  const c = s.camera ?? {};
  const cam = { x: ev(c.x, f, 0, "x"), y: ev(c.y, f, 0, "y"), z: ev(c.z, f), rx: ev(c.rx, f), ry: ev(c.ry, f), rz: ev(c.rz, f) };
  const fade = s.fadeIn ? k(f, [0, s.fadeIn], [0, 1]) : 1;
  return (
    <AbsoluteFill style={{ opacity: fade }}>
      <AbsoluteFill style={{ background: s.background ?? plan.background ?? "#000" }}>
        <Stage cam={cam}>
          {(s.elements ?? []).map((e, i) => (
            <El key={i} e={e} />
          ))}
        </Stage>
        {(s.overlays ?? []).map((o, i) => (
          <Ov key={i} o={o} caption={caption} />
        ))}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ timeline
export const timeline = () => {
  let t = 0;
  return plan.scenes.map((s, i) => {
    const from = i === 0 ? 0 : t - (s.overlap ?? 0);
    t = from + s.dur;
    return { s, from };
  });
};
export const totalFrames = () => {
  const tl = timeline();
  return Math.max(1, ...tl.map(({ s, from }) => from + s.dur));
};

const FONT_CSS = (plan.fonts ?? [])
  .map(({ family, file }) => `@font-face{font-family:"${family}";src:url("${staticFile(file)}");font-display:block}`)
  .join("\n");

export const PlanVideo: React.FC = () => {
  const tl = timeline();
  const look = plan.look ?? {};
  const caption = look.caption ?? {};
  const end = totalFrames();
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <style>{FONT_CSS}</style>
      {tl.map(({ s, from }, i) => (
        <Sequence key={i} from={from} durationInFrames={s.dur} name={s.name}>
          <SceneView s={s} caption={caption} />
        </Sequence>
      ))}
      {tl.map(({ s, from }, i) => {
        if (!s.enter) return null;
        const at = s.enter.at ?? from + Math.round((s.overlap ?? 0) / 2);
        return s.enter.type === "smoke" ? (
          <SmokeSurge key={`t${i}`} at={at} half={s.enter.half ?? 20} peak={s.enter.peak ?? 0.8} seed={s.enter.seed ?? 0} filter={s.enter.filter} />
        ) : (
          <Flash key={`t${i}`} at={at} half={s.enter.half} colors={s.enter.colors} />
        );
      })}
      <Vignette strength={look.vignette ?? 0.75} />
      <Grain opacity={look.grain ?? 0.09} />
      {(plan.audio ?? []).map((a, i) => {
        const from = a.from ?? 0;
        const fi = a.fadeIn ?? 0;
        const fo = a.fadeOut ?? 0;
        const len = end - from;
        const vol = a.volume ?? 1;
        return (
          <Sequence key={`a${i}`} from={from} durationInFrames={len}>
            <Audio src={staticFile(a.src)} volume={(f) => vol * (fi ? Math.min(1, f / fi) : 1) * (fo ? Math.min(1, (len - f) / fo) : 1)} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};

export { W, H };
