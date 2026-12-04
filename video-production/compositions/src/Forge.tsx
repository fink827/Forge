import React from "react";
import {
  AbsoluteFill,
  Easing,
  Img,
  interpolate,
  Sequence,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { Audio, Video } from "@remotion/media";
import { loadFont as loadSans } from "@remotion/google-fonts/LibreFranklin";
import { loadFont as loadMono } from "@remotion/google-fonts/SourceCodePro";
import captions from "./data/captions.json";
import { SCENES, Scene, Seg, Zoom } from "./data/edl";

const { fontFamily: SANS } = loadSans("normal", { weights: ["400", "500", "600", "700"], subsets: ["latin"] });
const { fontFamily: MONO } = loadMono("normal", { weights: ["400", "500"], subsets: ["latin"] });

export const FPS = 30;
const C = {
  ground: "#161513",
  panel: "#1c1b19",
  raised: "#262422",
  text: "#f6f4f0",
  muted: "#8e8a83",
  accent: "#f0692d",
  accentSoft: "#f5a077",
  onAccent: "#1d1009",
};

type Cap = { speechStart: number; speechEnd: number; duration: number; pages: { text: string; from: number; to: number }[] };
const CAPS = captions as Record<string, Cap>;

const VO_DELAY = 0.5; // seconds from the start of a screen scene to the first word
const VO_PRE = 0.2; // seconds of room tone kept before the first word
const FADE = 6; // frames

const segFrames = (s: Seg) => Math.round(((s.out - s.in) / (s.rate ?? 1)) * FPS);

export const sceneFrames = (sc: Scene): number => {
  if (sc.kind === "title" || sc.kind === "end") return Math.round(sc.dur * FPS);
  return sc.segs.reduce((a, s) => a + segFrames(s), 0);
};

export const totalFrames = () => SCENES.reduce((a, s) => a + sceneFrames(s), 0);

// ---------- framing ----------
const OUT_W = 1920;
const OUT_H = 1080;
const TERMINAL_BG = "#191919"; // shot10's terminal background, sampled from the footage

const Framed: React.FC<{ src: string; srcW: number; srcH: number; seg: Seg; muted: boolean }> = ({ src, srcW, srcH, seg, muted }) => {
  const frame = useCurrentFrame();
  const dur = segFrames(seg);
  const [z0, z1]: [Zoom, Zoom] = Array.isArray(seg.z) ? seg.z : [seg.z ?? { s: 1, x: srcW / 2, y: srcH / 2 }, seg.z ?? { s: 1, x: srcW / 2, y: srcH / 2 }];
  const t = interpolate(frame, [0, Math.max(1, dur - 1)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.inOut(Easing.cubic),
  });
  const s = z0.s + (z1.s - z0.s) * t;
  let x = z0.x + (z1.x - z0.x) * t;
  let y = z0.y + (z1.y - z0.y) * t;
  const k = (OUT_W / srcW) * s; // output px per source px
  const halfW = OUT_W / 2 / k;
  const halfH = OUT_H / 2 / k;
  x = Math.min(Math.max(x, halfW), srcW - halfW);
  y = Math.min(Math.max(y, halfH), srcH - halfH);
  const top = OUT_H / 2 - y * k;
  const maskH = seg.maskTop ? Math.max(0, top + seg.maskTop * k) : 0;
  return (
    <AbsoluteFill style={{ overflow: "hidden", backgroundColor: C.ground }}>
      <Video
        src={staticFile(`media/${src}`)}
        trimBefore={Math.round(seg.in * FPS)}
        playbackRate={seg.rate ?? 1}
        muted={muted}
        style={{
          position: "absolute",
          width: srcW * k,
          height: srcH * k,
          left: OUT_W / 2 - x * k,
          top,
          maxWidth: "none",
        }}
      />
      {maskH > 0 ? <div style={{ position: "absolute", left: 0, right: 0, top: 0, height: maskH, background: TERMINAL_BG }} /> : null}
    </AbsoluteFill>
  );
};

// ---------- overlays ----------
const Pill: React.FC<{ children: React.ReactNode; style?: React.CSSProperties }> = ({ children, style }) => (
  <div
    style={{
      fontFamily: SANS,
      fontSize: 26,
      fontWeight: 500,
      color: C.text,
      background: "rgba(22,21,19,0.86)",
      border: "1px solid rgba(246,244,240,0.12)",
      borderRadius: 999,
      padding: "10px 22px",
      boxShadow: "0 8px 30px rgba(0,0,0,0.35)",
      whiteSpace: "nowrap",
      ...style,
    }}
  >
    {children}
  </div>
);

const useEnter = (delay = 0) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: frame - delay, fps, config: { damping: 200 }, durationInFrames: 14 });
};

const KICKER_SHOW = 5.5; // seconds a section title stays up
const useLeave = (at: number) => {
  const frame = useCurrentFrame();
  return interpolate(frame, [at * FPS, at * FPS + 10], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
};

const Kicker: React.FC<{ index: number; text: string; chips?: string[] }> = ({ index, text, chips }) => {
  const p = useEnter(4);
  const p2 = useEnter(12);
  const out = useLeave(KICKER_SHOW);
  return (
    <div style={{ position: "absolute", left: 48, top: 40, display: "flex", flexDirection: "column", gap: 12, alignItems: "flex-start", opacity: out }}>
      <Pill style={{ opacity: p, transform: `translateY(${(1 - p) * -16}px)`, display: "flex", gap: 14, alignItems: "center" }}>
        <span style={{ fontFamily: MONO, color: C.accent, fontWeight: 500 }}>{String(index).padStart(2, "0")}</span>
        <span style={{ fontWeight: 600 }}>{text}</span>
      </Pill>
      {chips?.map((c) => (
        <Pill key={c} style={{ opacity: p2, fontSize: 22, color: C.accentSoft, transform: `translateY(${(1 - p2) * -12}px)` }}>
          {c}
        </Pill>
      ))}
    </div>
  );
};

const Note: React.FC<{ text: string }> = ({ text }) => {
  const p = useEnter(2);
  const out = useLeave(KICKER_SHOW);
  return (
    <div style={{ position: "absolute", left: 48, top: 40, opacity: p * out, transform: `translateY(${(1 - p) * -12}px)` }}>
      <Pill style={{ fontSize: 24, color: C.accentSoft }}>{text}</Pill>
    </div>
  );
};

const FastForward: React.FC<{ size: number; color: string }> = ({ size, color }) => (
  <svg width={size * 1.4} height={size} viewBox="0 0 14 10" style={{ display: "block" }}>
    <path d="M0 0 L7 5 L0 10 Z M7 0 L14 5 L7 10 Z" fill={color} />
  </svg>
);

const SpeedTag: React.FC<{ text: string }> = ({ text }) => {
  const p = useEnter(0);
  return (
    <div style={{ position: "absolute", right: 48, top: 40, opacity: p }}>
      <Pill style={{ fontFamily: MONO, fontSize: 24, background: C.accent, color: C.onAccent, border: "none", fontWeight: 500, display: "flex", alignItems: "center", gap: 12 }}>
        <FastForward size={16} color={C.onAccent} />
        {text}
      </Pill>
    </div>
  );
};

const Captions: React.FC<{ clip: string; offset: number }> = ({ clip, offset }) => {
  // offset: scene time (s) at which the clip's time 0 plays
  const frame = useCurrentFrame();
  const t = frame / FPS - offset;
  const cap = CAPS[clip];
  if (!cap) return null;
  const page = cap.pages.find((p, i) => {
    const next = cap.pages[i + 1];
    const end = next ? Math.min(next.from, p.to + 0.6) : p.to + 0.8;
    return t >= p.from - 0.05 && t < end;
  });
  if (!page) return null;
  return (
    <div style={{ position: "absolute", left: 0, right: 0, bottom: 56, display: "flex", justifyContent: "center" }}>
      <div
        style={{
          fontFamily: SANS,
          fontSize: 42,
          fontWeight: 600,
          lineHeight: 1.25,
          color: C.text,
          background: "rgba(22,21,19,0.84)",
          borderRadius: 16,
          padding: "12px 28px",
          maxWidth: 1500,
          textAlign: "center",
          boxShadow: "0 10px 40px rgba(0,0,0,0.4)",
        }}
      >
        {page.text}
      </div>
    </div>
  );
};

const LowerThird: React.FC<{ title: string; sub: string }> = ({ title, sub }) => {
  const frame = useCurrentFrame();
  const p = useEnter(0);
  const out = interpolate(frame, [100, 114], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{ position: "absolute", left: 72, bottom: 190, opacity: p * out, transform: `translateX(${(1 - p) * -30}px)` }}>
      <div style={{ display: "flex", alignItems: "stretch", gap: 18, background: "rgba(22,21,19,0.84)", borderRadius: 16, padding: "16px 28px 16px 20px" }}>
        <div style={{ width: 6, borderRadius: 3, background: C.accent }} />
        <div>
          <div style={{ fontFamily: SANS, fontSize: 48, fontWeight: 700, color: C.text, textShadow: "0 2px 12px rgba(0,0,0,0.6)" }}>{title}</div>
          <div style={{ fontFamily: SANS, fontSize: 28, fontWeight: 500, color: C.text, opacity: 0.85, textShadow: "0 2px 12px rgba(0,0,0,0.6)" }}>{sub}</div>
        </div>
      </div>
    </div>
  );
};

const Logo: React.FC<{ size: number }> = ({ size }) => <Img src={staticFile("media/brand/logo.svg")} style={{ width: size, height: size }} />;

// ---------- scenes ----------
const TitleScene: React.FC = () => {
  const frame = useCurrentFrame();
  const p = useEnter(2);
  const p2 = useEnter(14);
  const out = interpolate(frame, [62, 78], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ backgroundColor: C.ground, alignItems: "center", justifyContent: "center", opacity: out }}>
      <div style={{ display: "flex", alignItems: "center", gap: 28, transform: `scale(${0.9 + 0.1 * p})`, opacity: p }}>
        <Logo size={120} />
        <div style={{ fontFamily: SANS, fontSize: 128, fontWeight: 700, letterSpacing: 6, color: C.text }}>FORGE</div>
      </div>
      <div style={{ marginTop: 28, fontFamily: SANS, fontSize: 40, fontWeight: 500, color: C.muted, opacity: p2, transform: `translateY(${(1 - p2) * 12}px)` }}>
        Describe a part. Get real, checked CAD.
      </div>
    </AbsoluteFill>
  );
};

const Line: React.FC<{ delay: number; children: React.ReactNode; style?: React.CSSProperties }> = ({ delay, children, style }) => {
  const p = useEnter(delay);
  return <div style={{ opacity: p, transform: `translateY(${(1 - p) * 14}px)`, ...style }}>{children}</div>;
};

// Shot 10's opener: what the live run connects. Tool names are FORGE's MCP tools
// (backend/forge/routes/mcp.py); the command is ~/forge-mcp-demo/start.sh, as run for the recording.
const MCP_TOOLS = ["list_part_types", "describe_part_type", "build_part", "check_strength", "fix_warnings", "save_design"];

const Box: React.FC<{ delay: number; title: string; sub: string; width: number; children: React.ReactNode; accent?: boolean }> = ({
  delay,
  title,
  sub,
  width,
  children,
  accent,
}) => {
  const p = useEnter(delay);
  return (
    <div
      style={{
        width,
        opacity: p,
        transform: `translateY(${(1 - p) * 18}px)`,
        background: C.panel,
        border: `2px solid ${accent ? C.accent : "rgba(246,244,240,0.14)"}`,
        borderRadius: 22,
        padding: "30px 34px",
        boxShadow: "0 20px 60px rgba(0,0,0,0.35)",
      }}
    >
      <div style={{ fontSize: 44, fontWeight: 700 }}>{title}</div>
      <div style={{ marginTop: 6, fontSize: 26, fontWeight: 500, color: accent ? C.accentSoft : C.muted }}>{sub}</div>
      <div style={{ marginTop: 22 }}>{children}</div>
    </div>
  );
};

const McpCard: React.FC = () => {
  const arrow = useEnter(48);
  return (
    <AbsoluteFill style={{ backgroundColor: C.ground, fontFamily: SANS, color: C.text, alignItems: "center", justifyContent: "center" }}>
      <div style={{ display: "flex", alignItems: "center", gap: 0, marginTop: -40 }}>
        <Box delay={8} width={500} title="Claude Code" sub="Opus 5.5 · the AI">
          <div style={{ fontSize: 28, lineHeight: 1.45, color: C.text, opacity: 0.9 }}>
            Reads the request, plans, calls tools and writes the answer.
          </div>
        </Box>
        <div style={{ width: 290, display: "flex", flexDirection: "column", alignItems: "center", opacity: arrow }}>
          <div style={{ fontFamily: MONO, fontSize: 30, fontWeight: 500, color: C.accent, marginBottom: 10 }}>MCP</div>
          <div style={{ fontSize: 22, color: C.muted, marginBottom: 8 }}>tool calls</div>
          <svg width={230} height={44} viewBox="0 0 230 44">
            <path d="M10 12 H212" stroke={C.accent} strokeWidth={4} strokeDasharray={`${arrow * 202} 400`} />
            <path d="M204 4 L218 12 L204 20" stroke={C.accent} strokeWidth={4} fill="none" opacity={arrow} />
            <path d="M220 32 H18" stroke={C.muted} strokeWidth={4} strokeDasharray={`${arrow * 202} 400`} />
            <path d="M26 24 L12 32 L26 40" stroke={C.muted} strokeWidth={4} fill="none" opacity={arrow} />
          </svg>
          <div style={{ fontSize: 22, color: C.muted, marginTop: 8 }}>measured results</div>
        </div>
        <Box delay={78} width={720} accent title="FORGE" sub="engineering code, not AI: CAD, FEA, design review">
          <div style={{ display: "flex", flexWrap: "wrap", gap: 12 }}>
            {MCP_TOOLS.map((t, i) => (
              <Chip key={t} delay={120 + i * 7} text={t} />
            ))}
          </div>
        </Box>
      </div>
      <Line delay={250} style={{ position: "absolute", bottom: 200, display: "flex", flexDirection: "column", alignItems: "center", gap: 16 }}>
        <div
          style={{
            fontFamily: MONO,
            fontSize: 25,
            color: C.text,
            background: TERMINAL_BG,
            border: "1px solid rgba(246,244,240,0.14)",
            borderRadius: 14,
            padding: "16px 26px",
          }}
        >
          <span style={{ color: C.muted }}>$ </span>claude --strict-mcp-config --mcp-config forge-mcp.json <span style={{ color: C.accentSoft }}>--tools &quot;&quot; --allowedTools &quot;mcp__forge&quot;</span>
        </div>
        <div style={{ fontSize: 28, fontWeight: 500, color: C.muted }}>Built-in tools off: no shell, no files, no other connectors. Only FORGE&apos;s six tools.</div>
      </Line>
    </AbsoluteFill>
  );
};

const Chip: React.FC<{ delay: number; text: string }> = ({ delay, text }) => {
  const p = useEnter(delay);
  return (
    <div
      style={{
        fontFamily: MONO,
        fontSize: 25,
        color: C.text,
        background: C.raised,
        borderRadius: 10,
        padding: "8px 14px",
        opacity: p,
        transform: `scale(${0.9 + 0.1 * p})`,
      }}
    >
      {text}
    </div>
  );
};

const EndScene: React.FC = () => {
  const frame = useCurrentFrame();
  const fadeOut = interpolate(frame, [8 * FPS - 20, 8 * FPS - 1], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ backgroundColor: C.ground, fontFamily: SANS, color: C.text, opacity: fadeOut, alignItems: "center", justifyContent: "center" }}>
      <div style={{ width: 1500 }}>
        <Line delay={0} style={{ display: "flex", alignItems: "center", gap: 26 }}>
          <Logo size={96} />
          <span style={{ fontSize: 100, fontWeight: 700, letterSpacing: 5 }}>FORGE</span>
        </Line>
        <Line delay={8} style={{ marginTop: 56, fontSize: 48, fontWeight: 600 }}>
          Try it: <span style={{ fontFamily: MONO, color: C.accentSoft }}>34-9-229-137.sslip.io</span> · or the Mac app
        </Line>
        <Line delay={14} style={{ marginTop: 20, fontSize: 48, fontWeight: 600 }}>
          Open source, MIT: <span style={{ fontFamily: MONO, color: C.accentSoft }}>github.com/fink827/Forge</span>
        </Line>
        <Line delay={22} style={{ marginTop: 60, fontSize: 30, lineHeight: 1.55, color: C.muted, borderLeft: `4px solid ${C.raised}`, paddingLeft: 28 }}>
          <div>
            <b style={{ color: C.text }}>AI:</b> Claude reads requests with your own Anthropic key, or drives FORGE&apos;s tools over MCP. Without a key, an
            offline rule-based parser reads requests (shots 1–9 used it).
          </div>
          <div>
            <b style={{ color: C.text }}>Engineering, not AI:</b> CAD by the OpenCascade kernel; FEA is linear-static, an engineering estimate, not a
            certification.
          </div>
          <div>
            <b style={{ color: C.text }}>Editing:</b> real runs, recorded 4 Dec 2026; waits are sped up where labelled.
          </div>
        </Line>
        <Line delay={30} style={{ marginTop: 60, fontSize: 34, fontWeight: 500 }}>
          Made by Matthew for <span style={{ color: C.accent, fontWeight: 700 }}>SLAY HACKS 2026</span>
        </Line>
      </div>
    </AbsoluteFill>
  );
};

const MediaScene: React.FC<{ sc: Extract<Scene, { kind: "screen" | "face" }>; index: number }> = ({ sc, index }) => {
  const frame = useCurrentFrame();
  const total = sceneFrames(sc);
  const cap = CAPS[sc.vo];
  const isFace = sc.kind === "face";
  // screen scenes: voice clip trimmed to just before the first word, starting VO_DELAY into the scene
  const voTrim = cap ? Math.max(0, cap.speechStart - VO_PRE) : 0;
  const voDelay = sc.voDelay ?? VO_DELAY;
  const voOffset = isFace ? -sc.segs[0].in : voDelay - voTrim;
  const fadeIn = interpolate(frame, [0, FADE], [0, 1], { extrapolateRight: "clamp" });
  const fadeOut = interpolate(frame, [total - FADE, total], [1, 0], { extrapolateLeft: "clamp" });
  let at = 0;
  return (
    <AbsoluteFill style={{ backgroundColor: C.ground }}>
      <AbsoluteFill style={{ opacity: Math.min(fadeIn, fadeOut) }}>
        {sc.segs.map((seg, i) => {
          const d = segFrames(seg);
          const from = at;
          at += d;
          return (
            <Sequence key={i} from={from} durationInFrames={d} name={`${sc.id} seg ${i + 1}`}>
              {seg.card === "mcp" ? <McpCard /> : <Framed src={sc.src} srcW={sc.srcW} srcH={sc.srcH} seg={seg} muted={!isFace} />}
              {seg.speed ? <SpeedTag text={seg.speed} /> : null}
              {seg.note ? <Note text={seg.note} /> : null}
            </Sequence>
          );
        })}
      </AbsoluteFill>
      {!isFace && cap ? (
        <Sequence from={Math.round(voDelay * FPS)} name={`${sc.id} voice`}>
          <Audio src={staticFile(`media/proxy/${sc.vo}.wav`)} trimBefore={Math.round(voTrim * FPS)} />
        </Sequence>
      ) : null}
      {sc.kicker ? <Kicker index={index} text={sc.kicker} chips={sc.chips} /> : null}
      {sc.id === "intro" ? (
        <Sequence from={10} durationInFrames={120}>
          <LowerThird title="Matthew" sub="Built FORGE for SLAY HACKS 2026" />
        </Sequence>
      ) : null}
      <Captions clip={sc.vo} offset={voOffset} />
    </AbsoluteFill>
  );
};

export const ForgeDemo: React.FC = () => {
  let at = 0;
  let n = 0;
  return (
    <AbsoluteFill style={{ backgroundColor: C.ground }}>
      {SCENES.map((sc) => {
        const d = sceneFrames(sc);
        const from = at;
        at += d;
        if (sc.kind === "screen") n += 1;
        return (
          <Sequence key={sc.id} from={from} durationInFrames={d} name={sc.id}>
            {sc.kind === "title" ? <TitleScene /> : sc.kind === "end" ? <EndScene /> : <MediaScene sc={sc} index={n} />}
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
