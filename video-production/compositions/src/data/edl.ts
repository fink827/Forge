// Edit decision list for the FORGE demo. All times are in seconds of the source clip.
// Screen clips are the proxies in public/media/proxy (Chrome's own bars cropped off: 2880x1620,
// except shot10, the full 2880x1800 screen). Every number a label or card quotes is listed in
// references/claims.md; every sped-up segment carries a `speed` label (rules in ../README.md).

export type Zoom = { s: number; x: number; y: number };

export type Seg = {
  in: number;
  out: number;
  rate?: number;
  // zoom at the start and (optionally) the end of the segment, in source pixels
  z?: Zoom | [Zoom, Zoom];
  // shown top-right while the segment plays; required whenever rate > 1
  speed?: string;
  // a pill shown top-left for the segment's first seconds (e.g. "Live run · …")
  note?: string;
  // cover the source above this y (source px) with the terminal's background: hides account notices
  maskTop?: number;
  // a graphic card instead of footage; `in`/`out` only set its length
  card?: "mcp";
};

export type Scene =
  | { kind: "title"; id: string; dur: number }
  | { kind: "end"; id: string; dur: number }
  | {
      kind: "screen" | "face";
      id: string;
      src: string;
      srcW: number;
      srcH: number;
      segs: Seg[];
      // voice: for screen scenes a separate clip, for face scenes the video's own sound
      vo: string;
      voDelay?: number;
      kicker?: string;
      chips?: string[];
    };

const SCREEN = { srcW: 2880, srcH: 1620 };
const panel = (y: number, s = 2): Zoom => ({ s, x: 2160, y });
const full: Zoom = { s: 1, x: 1440, y: 810 };
const landingBox: Zoom = { s: 1.7, x: 1290, y: 640 };
const chatBox: Zoom = { s: 1.8, x: 2400, y: 1300 };
// tight on the face: keeps the photos on the dresser (right edge) out of frame
// shot10's terminal at full width; everything above y 320 (Claude Code's banner: account and
// login notices) is masked, the window shows from the request down
const TERM: Zoom = { s: 1, x: 1440, y: 904 };
const LIVE = "Live run · 4 Dec 2026 · Claude Code (Opus 5.5) · only FORGE's tools";
const face: Zoom = { s: 1.6, x: 1010, y: 640 };

export const SCENES: Scene[] = [
  { kind: "title", id: "title", dur: 2.6 },
  {
    kind: "face", id: "intro", src: "proxy/intro.mp4", srcW: 1920, srcH: 1080, vo: "intro",
    segs: [{ in: 2.85, out: 15.7, z: [face, { ...face, s: 1.7 }] }],
  },
  {
    kind: "screen", id: "s1", src: "proxy/shot1.mp4", ...SCREEN, vo: "vo-shot1",
    kicker: "Plain English → real CAD", chips: ["Offline parser reads the request · no AI, no key"],
    segs: [
      { in: 3.5, out: 19.6, rate: 4, speed: "4×", z: landingBox },
      { in: 19.6, out: 28, z: [full, { s: 1.15, x: 1300, y: 860 }] },
    ],
  },
  {
    kind: "screen", id: "s2", src: "proxy/shot2.mp4", ...SCREEN, vo: "vo-shot2",
    kicker: "Edit by talking · every number measured",
    segs: [
      { in: 11.5, out: 20.5, rate: 3, speed: "3×", z: chatBox },
      { in: 20.5, out: 27, z: full },
      { in: 27, out: 34, z: panel(520, 1.8) },
      { in: 34, out: 47.5, rate: 3, speed: "3×", z: [panel(520, 1.8), panel(900, 1.8)] },
    ],
  },
  {
    kind: "screen", id: "s3", src: "proxy/shot3.mp4", ...SCREEN, vo: "vo-shot3",
    kicker: "Finite-element analysis on the exact part",
    segs: [
      { in: 7.5, out: 9.5, z: full },
      { in: 13.5, out: 23, rate: 3, speed: "3×", z: chatBox },
      { in: 23.5, out: 37.5, rate: 4, speed: "4× · real run 14 s", z: full },
      { in: 37.5, out: 41, z: [full, { s: 1.1, x: 1300, y: 860 }] },
      { in: 41, out: 45.5, z: panel(975) },
      { in: 48, out: 51.5, z: panel(700) },
    ],
  },
  {
    kind: "screen", id: "s4", src: "proxy/shot4.mp4", ...SCREEN, vo: "vo-shot4",
    kicker: "Sizing optimiser · repeated FEA",
    segs: [
      { in: 6, out: 22, rate: 4, speed: "4×", z: chatBox },
      { in: 22, out: 92, rate: 10, speed: "10× · real run 70 s, 9 FEA solves", z: [full, { s: 1.12, x: 1300, y: 760 }] },
      { in: 106, out: 113, z: panel(770) },
    ],
  },
  {
    kind: "screen", id: "s5", src: "proxy/shot5.mp4", ...SCREEN, vo: "vo-shot5",
    kicker: "Vibration · natural frequencies",
    segs: [
      { in: 6, out: 10, rate: 2, speed: "2×", z: full },
      { in: 10, out: 16, rate: 4, speed: "4×", z: full },
      { in: 16, out: 22, z: [full, { s: 1.2, x: 1500, y: 860 }] },
      { in: 36, out: 40, z: { s: 1.2, x: 1500, y: 860 } },
    ],
  },
  {
    kind: "screen", id: "s6", src: "proxy/shot6.mp4", ...SCREEN, vo: "vo-shot6",
    kicker: "Generative design · checked by a second solver",
    segs: [
      { in: 14, out: 17, z: full },
      { in: 29, out: 33.5, rate: 2, speed: "2×", z: panel(1100, 1.8) },
      { in: 33.5, out: 126, rate: 10, speed: "10× · real run 1 min 28 s", z: [full, { s: 1.15, x: 1300, y: 800 }] },
      { in: 127, out: 133, z: panel(700) },
      { in: 140, out: 144, z: { s: 1.15, x: 1300, y: 850 } },
    ],
  },
  {
    kind: "screen", id: "s7", src: "proxy/shot7.mp4", ...SCREEN, vo: "vo-shot7",
    kicker: "Assemblies · measured mates · clash check",
    segs: [
      // voice: "Assemblies too. It picks the screws"
      { in: 4, out: 28, rate: 12, speed: "12×", z: landingBox },
      { in: 38, out: 39.5, z: full },
      // "and measures every mate"
      { in: 44, out: 46.5, z: panel(600) },
      // "If I change the motor screws to 12 mm, they run into the"
      { in: 80, out: 86, rate: 1.5, speed: "1.5×", z: panel(950, 1.8) },
      // "motor, and it finds all four clashes and shows them in red"
      { in: 86, out: 90, z: { s: 1.25, x: 1280, y: 980 } },
      { in: 108, out: 111, z: { s: 1.8, x: 2300, y: 800 } },
      { in: 113, out: 116, z: { s: 1.25, x: 1300, y: 850 } },
    ],
  },
  {
    kind: "screen", id: "s8", src: "proxy/shot8.mp4", ...SCREEN, vo: "vo-shot8", voDelay: 2.5,
    kicker: "Mechanisms that move",
    segs: [
      { in: 3, out: 19, rate: 5, speed: "5×", z: landingBox },
      { in: 22.5, out: 24, z: full },
      { in: 38, out: 44, z: full },
    ],
  },
  {
    kind: "screen", id: "s9", src: "proxy/shot9.mp4", ...SCREEN, vo: "vo-shot9",
    kicker: "Bring your own part · STEP import",
    segs: [
      { in: 3, out: 5.5, z: full },
      // 5.5–12 s is the file picker: cut
      { in: 12, out: 20, rate: 2, speed: "2×", z: { s: 1.4, x: 1290, y: 900 } },
      { in: 21, out: 24.5, z: full },
      { in: 27, out: 35, rate: 2, speed: "2×", z: full },
    ],
  },
  {
    kind: "screen", id: "s10", src: "proxy/shot10.mp4", srcW: 2880, srcH: 1800, vo: "vo-shot10",
    kicker: "The AI part: Claude drives FORGE over MCP",
    segs: [
      // "Here's the AI part … allowed to use only FORGE's tools": what is connected to what
      { in: 0, out: 12.3, card: "mcp" },
      // "I ask for a shelf bracket for 4 kilos": the request in Claude Code's input box, then sent
      { in: 20.4, out: 22.6, z: { s: 1.6, x: 900, y: 1500 }, note: LIVE },
      { in: 22.6, out: 24, z: TERM, maskTop: 320 },
      // "Claude picks the part, builds it, runs the fine-mesh analysis and saves it"
      { in: 24, out: 62, rate: 6, speed: "6× · the run took 39 s", z: TERM, maskTop: 320 },
      // "Every number it reports comes from FORGE … what it didn't check"
      { in: 62, out: 69, z: [{ s: 1.6, x: 900, y: 900 }, { s: 1.6, x: 900, y: 1010 }] },
      // "In the app, Claude can also read your requests": the saved link, opened (Chrome's bars cropped)
      { in: 85, out: 92.5, z: { s: 1, x: 1440, y: 988 } },
    ],
  },
  {
    kind: "face", id: "outro", src: "proxy/outro.mp4", srcW: 1920, srcH: 1080, vo: "outro",
    segs: [{ in: 1.9, out: 13.0, z: [{ ...face, s: 1.7 }, face] }],
  },
  { kind: "end", id: "end", dur: 8 },
];
