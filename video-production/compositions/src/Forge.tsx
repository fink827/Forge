import React from "react";
import {
  AbsoluteFill,
  Easing,
  Img,
  interpolate,
  Sequence,
  staticFile,
  useCurrentFrame,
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
// Same world as the app (docs/DESIGN.md): warm graphite, flat surfaces split by hairlines, plain
// sentence-case words, orange only for the one thing to act on, mono only for typed or measured text.
// Motion: overlays fade; each card has one authored moment, tied to what the voice says.
const SUB = "#c9c4bb"; // warm grey for secondary text (slate-300 in the app's remap)
const HAIR = "rgba(246,244,240,0.10)";

const useFade = (start = 0, len = 8) => {
  const frame = useCurrentFrame();
  return interpolate(frame, [start, start + len], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.quad) });
};

const KICKER_SHOW = 5.5; // seconds a section title stays up
const useLeave = (at: number) => {
  const frame = useCurrentFrame();
  return interpolate(frame, [at * FPS, at * FPS + 10], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
};

// a flat label floating over the footage: opaque raised surface, 8 px corners, a shadow that falls downward
const Plate: React.FC<{ children: React.ReactNode; style?: React.CSSProperties }> = ({ children, style }) => (
  <div
    style={{
      fontFamily: SANS,
      color: C.text,
      background: C.raised,
      border: `1px solid ${HAIR}`,
      borderRadius: 8,
      padding: "14px 22px",
      boxShadow: "0 14px 32px rgba(0,0,0,0.38)",
      ...style,
    }}
  >
    {children}
  </div>
);

// "Live run · 4 Dec 2026 · …": the first phrase is the label, the rest its details
const LabelLine: React.FC<{ text: string }> = ({ text }) => {
  const [head, ...rest] = text.split(" · ");
  return (
    <span>
      <span style={{ color: C.text, fontWeight: 600 }}>{head}</span>
      {rest.length ? <span style={{ color: SUB }}>{" · " + rest.join(" · ")}</span> : null}
    </span>
  );
};

const Kicker: React.FC<{ text: string; chips?: string[] }> = ({ text, chips }) => {
  const p = useFade(3);
  const out = useLeave(KICKER_SHOW);
  return (
    <div style={{ position: "absolute", left: 56, top: 48, opacity: p * out }}>
      <Plate>
        <div style={{ fontSize: 32, fontWeight: 600, letterSpacing: -0.2 }}>{text}</div>
        {chips?.map((c) => (
          <div key={c} style={{ marginTop: 6, fontSize: 23 }}>
            <LabelLine text={c} />
          </div>
        ))}
      </Plate>
    </div>
  );
};

const Note: React.FC<{ text: string }> = ({ text }) => {
  const p = useFade(2);
  const out = useLeave(KICKER_SHOW);
  return (
    <div style={{ position: "absolute", left: 56, top: 48, opacity: p * out }}>
      <Plate style={{ fontSize: 24 }}>
        <LabelLine text={text} />
      </Plate>
    </div>
  );
};

const FastForward: React.FC<{ size: number; color: string }> = ({ size, color }) => (
  <svg width={size * 1.4} height={size} viewBox="0 0 14 10" style={{ display: "block" }}>
    <path d="M0 0 L7 5 L0 10 Z M7 0 L14 5 L7 10 Z" fill={color} />
  </svg>
);

// how much a segment is sped up: a measured figure, so the figures are mono
const SpeedTag: React.FC<{ text: string }> = ({ text }) => {
  const p = useFade(0, 6);
  const [rate, ...rest] = text.split(" · ");
  return (
    <div style={{ position: "absolute", right: 56, top: 48, opacity: p }}>
      <Plate style={{ display: "flex", alignItems: "center", gap: 14, padding: "12px 20px", fontSize: 25 }}>
        <FastForward size={15} color={C.accent} />
        <span style={{ fontFamily: MONO, fontWeight: 500 }}>{rate}</span>
        {rest.length ? <span style={{ color: SUB }}>{rest.join(" · ")}</span> : null}
      </Plate>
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
          letterSpacing: 0.1,
          color: C.text,
          background: "rgba(22,21,19,0.88)",
          borderRadius: 8,
          padding: "12px 26px",
          maxWidth: 1500,
          textAlign: "center",
        }}
      >
        {page.text}
      </div>
    </div>
  );
};

const LowerThird: React.FC<{ title: string; sub: string }> = ({ title, sub }) => {
  const frame = useCurrentFrame();
  const p = useFade(0, 10);
  const out = interpolate(frame, [100, 114], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{ position: "absolute", left: 72, bottom: 190, opacity: p * out }}>
      <div style={{ fontFamily: SANS, background: "rgba(22,21,19,0.9)", borderRadius: 8, padding: "16px 26px 18px" }}>
        <div style={{ fontSize: 46, fontWeight: 600, color: C.text, letterSpacing: -0.3 }}>{title}</div>
        <div style={{ marginTop: 2, fontSize: 27, color: SUB }}>{sub}</div>
      </div>
    </div>
  );
};

const Logo: React.FC<{ size: number }> = ({ size }) => <Img src={staticFile("media/brand/logo.svg")} style={{ width: size, height: size }} />;

// ---------- scenes ----------
// Opening: the name, and a part FORGE actually made (the generative-design bracket from shot 6, as it
// appears at 1:50 into that clip). Authored moment: the part settles from a slow push-in.
const TitleScene: React.FC<{ dur: number }> = ({ dur }) => {
  const frame = useCurrentFrame();
  const total = Math.round(dur * FPS);
  const word = useFade(4, 12);
  const img = useFade(0, 16);
  const push = interpolate(frame, [0, total], [1.06, 1.0], { extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
  const out = interpolate(frame, [total - 14, total], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ backgroundColor: C.ground, opacity: out }}>
      <Img
        src={staticFile("media/brand/title-part.jpg")}
        style={{
          position: "absolute",
          right: 60,
          top: -20,
          height: 1120,
          opacity: img,
          transform: `scale(${push})`,
          transformOrigin: "60% 55%",
          WebkitMaskImage: "radial-gradient(ellipse 58% 56% at 55% 52%, #000 55%, transparent 100%)",
          maskImage: "radial-gradient(ellipse 58% 56% at 55% 52%, #000 55%, transparent 100%)",
        }}
      />
      <div style={{ position: "absolute", left: 160, top: 0, bottom: 0, display: "flex", flexDirection: "column", justifyContent: "center", opacity: word }}>
        <div style={{ display: "flex", alignItems: "center", gap: 26 }}>
          <Logo size={92} />
          <div style={{ fontFamily: SANS, fontSize: 132, fontWeight: 700, letterSpacing: 2, color: C.text, lineHeight: 1 }}>FORGE</div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

// Shot 10's opener: what the live run connects. Tool names and their titles are FORGE's MCP tools
// (backend/forge/routes/mcp.py); the command is ~/forge-mcp-demo/start.sh, as run for the recording.
const MCP_TOOLS: [string, string][] = [
  ["list_part_types", "List part types"],
  ["describe_part_type", "Describe a part type"],
  ["build_part", "Build and measure a part"],
  ["check_strength", "Check strength under a load (FEA)"],
  ["fix_warnings", "Fix check warnings (design review)"],
  ["save_design", "Save the design and get a link"],
];

const McpCard: React.FC = () => {
  const frame = useCurrentFrame();
  const all = useFade(0, 10);
  // the one authored moment: the connection draws when the voice says "connected over MCP"
  const link = interpolate(frame, [250, 274], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
  const cmd = useFade(292, 10);
  return (
    <AbsoluteFill style={{ backgroundColor: C.ground, fontFamily: SANS, color: C.text, opacity: all }}>
      <div style={{ position: "absolute", left: 160, right: 160, top: 210, display: "flex", alignItems: "flex-start" }}>
        <div style={{ width: 500 }}>
          <div style={{ fontSize: 54, fontWeight: 700, letterSpacing: -0.5 }}>Claude Code</div>
          <div style={{ marginTop: 6, fontSize: 28, color: SUB }}>Opus 5.5, the AI</div>
          <div style={{ marginTop: 34, fontSize: 30, lineHeight: 1.45, color: C.text, maxWidth: 440 }}>
            Reads the request, picks which FORGE tool to call, and writes the answer from what comes back.
          </div>
        </div>
        <div style={{ width: 300, paddingTop: 34, display: "flex", flexDirection: "column", alignItems: "center" }}>
          <div style={{ fontSize: 30, fontWeight: 600, opacity: 0.4 + 0.6 * link }}>MCP</div>
          <svg width={240} height={60} viewBox="0 0 240 60" style={{ marginTop: 14 }}>
            <path d="M8 18 H226" stroke={C.text} strokeWidth={3} strokeDasharray={`${link * 218} 400`} />
            <path d="M216 9 L228 18 L216 27" stroke={C.text} strokeWidth={3} fill="none" opacity={link} />
            <path d="M232 44 H14" stroke={SUB} strokeWidth={3} strokeDasharray={`${link * 218} 400`} />
            <path d="M24 35 L12 44 L24 53" stroke={SUB} strokeWidth={3} fill="none" opacity={link} />
          </svg>
          <div style={{ marginTop: 10, fontSize: 23, color: SUB, textAlign: "center", lineHeight: 1.4, opacity: link }}>
            tool calls,
            <br />
            measured results
          </div>
        </div>
        <div style={{ flex: 1 }}>
          <div style={{ fontSize: 54, fontWeight: 700, letterSpacing: -0.5 }}>FORGE</div>
          <div style={{ marginTop: 6, fontSize: 28, color: SUB }}>Engineering code, not AI</div>
          <div style={{ marginTop: 26 }}>
            {MCP_TOOLS.map(([name, title]) => (
              <div key={name} style={{ display: "flex", alignItems: "baseline", gap: 24, padding: "11px 0", borderTop: `1px solid ${HAIR}` }}>
                <span style={{ fontFamily: MONO, fontSize: 25, width: 300 }}>{name}</span>
                <span style={{ fontSize: 25, color: SUB }}>{title}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
      <div style={{ position: "absolute", left: 160, right: 160, top: 760, paddingTop: 30, borderTop: `1px solid ${HAIR}`, opacity: cmd }}>
        <div style={{ fontFamily: MONO, fontSize: 26, color: C.text }}>
          <span style={{ color: SUB }}>$ </span>claude --strict-mcp-config --mcp-config forge-mcp.json --tools &quot;&quot; --allowedTools &quot;mcp__forge&quot;
        </div>
        <div style={{ marginTop: 12, fontSize: 27, color: SUB }}>Built-in tools off: no shell, no files, no other connectors. Only FORGE&apos;s six tools.</div>
      </div>
    </AbsoluteFill>
  );
};

const EndRow: React.FC<{ label: string; children: React.ReactNode }> = ({ label, children }) => (
  <div style={{ display: "flex", gap: 32, padding: "16px 0", borderTop: `1px solid ${HAIR}` }}>
    <div style={{ width: 300, flexShrink: 0, fontSize: 27, fontWeight: 600 }}>{label}</div>
    <div style={{ flex: 1, fontSize: 27, lineHeight: 1.45, color: SUB }}>{children}</div>
  </div>
);

const EndScene: React.FC<{ dur: number }> = ({ dur }) => {
  const frame = useCurrentFrame();
  const total = Math.round(dur * FPS);
  const p = useFade(0, 12);
  const fadeOut = interpolate(frame, [total - 20, total - 1], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ backgroundColor: C.ground, fontFamily: SANS, color: C.text, opacity: p * fadeOut, justifyContent: "center" }}>
      <div style={{ marginLeft: 160, width: 1600 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 22 }}>
          <Logo size={64} />
          <span style={{ fontSize: 84, fontWeight: 700, letterSpacing: 1.5, lineHeight: 1 }}>FORGE</span>
        </div>
        <div style={{ marginTop: 54, fontSize: 44, lineHeight: 1.5 }}>
          <div>
            Try it at <span style={{ color: C.accentSoft, fontWeight: 600 }}>34-9-229-137.sslip.io</span> or in the Mac app.
          </div>
          <div>
            Source code, MIT licence: <span style={{ fontWeight: 600 }}>github.com/fink827/Forge</span>
          </div>
        </div>
        <div style={{ marginTop: 56 }}>
          <EndRow label="AI">
            Claude reads requests with your own Anthropic key, or drives FORGE&apos;s tools over MCP. Without a key, an offline rule-based
            parser reads them (shots 1–9 used it).
          </EndRow>
          <EndRow label="Engineering, not AI">CAD by the OpenCascade kernel. FEA is linear-static: an engineering estimate, not a certification.</EndRow>
          <EndRow label="Editing">Real runs, recorded on 4 Dec 2026. Waits are sped up where the video says so.</EndRow>
        </div>
        <div style={{ marginTop: 56, fontSize: 32, fontWeight: 500 }}>Made by Matthew Finkelstein for SLAY HACKS 2026</div>
      </div>
    </AbsoluteFill>
  );
};

const MediaScene: React.FC<{ sc: Extract<Scene, { kind: "screen" | "face" }> }> = ({ sc }) => {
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
      {sc.kicker ? <Kicker text={sc.kicker} chips={sc.chips} /> : null}
      {sc.id === "intro" ? (
        <Sequence from={10} durationInFrames={120}>
          <LowerThird title="Matthew Finkelstein" sub="Built FORGE for SLAY HACKS 2026" />
        </Sequence>
      ) : null}
      <Captions clip={sc.vo} offset={voOffset} />
    </AbsoluteFill>
  );
};

// ---------- sound ----------
// music/bed.wav and music/swish.wav are made by scripts/make-audio.py (synthesised, original).
// The bed sits at -24 LUFS and dips 10 dB around every spoken caption; a swish peaks on each
// section change (not on cuts inside a section).
const DUCK = 0.32;
const SWISH_PEAK = 0.3; // seconds into swish.wav where it is loudest

const sceneStarts = () => {
  let at = 0;
  return SCENES.map((sc) => {
    const from = at;
    at += sceneFrames(sc);
    return from;
  });
};

const speechWindows = (): [number, number][] => {
  const starts = sceneStarts();
  const out: [number, number][] = [];
  SCENES.forEach((sc, i) => {
    if (sc.kind !== "screen" && sc.kind !== "face") return;
    const cap = CAPS[sc.vo];
    if (!cap) return;
    const voTrim = Math.max(0, cap.speechStart - VO_PRE);
    const offset = sc.kind === "face" ? -sc.segs[0].in : (sc.voDelay ?? VO_DELAY) - voTrim;
    const base = starts[i] / FPS + offset;
    const end = starts[i] / FPS + sceneFrames(sc) / FPS;
    for (const pg of cap.pages) {
      const a = base + pg.from - 0.15;
      const b = Math.min(base + pg.to + 0.25, end);
      if (b > a) out.push([a, b]);
    }
  });
  return out;
};

const SoundTrack: React.FC = () => {
  const windows = React.useMemo(speechWindows, []);
  const starts = sceneStarts();
  const volume = (f: number) => {
    const t = f / FPS;
    let d = Infinity;
    for (const [a, b] of windows) {
      if (t >= a && t <= b) return DUCK;
      d = Math.min(d, Math.abs(t - a), Math.abs(t - b));
    }
    return interpolate(d, [0, 0.4], [DUCK, 1], { extrapolateRight: "clamp" });
  };
  return (
    <>
      <Audio src={staticFile("media/music/bed.wav")} volume={volume} />
      {SCENES.map((sc, i) =>
        i < 2 ? null : (
          <Sequence key={`swish-${sc.id}`} from={Math.max(0, starts[i] - Math.round(SWISH_PEAK * FPS))} durationInFrames={20} name={`swish ${sc.id}`}>
            <Audio src={staticFile("media/music/swish.wav")} volume={0.55} />
          </Sequence>
        ),
      )}
    </>
  );
};

export const ForgeDemo: React.FC = () => {
  let at = 0;
  return (
    <AbsoluteFill style={{ backgroundColor: C.ground }}>
      {SCENES.map((sc) => {
        const d = sceneFrames(sc);
        const from = at;
        at += d;
        return (
          <Sequence key={sc.id} from={from} durationInFrames={d} name={sc.id}>
            {sc.kind === "title" ? <TitleScene dur={sc.dur} /> : sc.kind === "end" ? <EndScene dur={sc.dur} /> : <MediaScene sc={sc} />}
          </Sequence>
        );
      })}
      <SoundTrack />
    </AbsoluteFill>
  );
};
