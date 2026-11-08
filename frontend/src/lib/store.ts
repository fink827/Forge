"use client";
import { create } from "zustand";
import { api, ApiError, setUserKey } from "./api";
import type { Build, ConvergenceResult, ConvergenceRow, FeaLoad, FeaResult, Health, OptimizeEval, OptimizeResult, OptimizeStart, Material, Message, Project, ProjectSummary, SavedComponent, Spec, TemplateDef } from "./types";

export type CameraPreset = "front" | "top" | "right" | "iso" | "fit";
export type RightTab = "assistant" | "parameters" | "features" | "analysis" | "simulate" | "manufacture";
export type SidebarSection = "projects" | "history" | "components" | "templates" | "settings";
export type Tool = "orbit" | "select" | "measure";

export interface ViewSettings {
  camera: "perspective" | "orthographic";
  grid: boolean; axes: boolean; edges: boolean; wireframe: boolean; xray: boolean;
  thinWalls: boolean; dims: boolean; section: boolean; sectionPos: number;
  motion: boolean; rpm: number;
}
export interface Selection { component: string; faceId: number }
export interface MeasurePoint { p: [number, number, number] }
export interface SimState {
  component: string | null;
  fixtures: number[];
  load: FeaLoad;
  quality: "coarse" | "normal" | "fine";
  pick: null | "fixture" | "load";
  running: boolean;
  result: FeaResult | null;
  resultHash: string | null;
  error: string | null;
  setupText: string | null;
  opt: null | { running: boolean; result: OptimizeResult | null; error: string | null;
                /** live search progress: what is being sized, and each FEA run as it finishes */
                start: OptimizeStart | null; runs: OptimizeEval[] };
  /** self-weight as a body force, in multiples of g (0 = off); acts along −Z */
  gravity: number;
  conv: null | { running: boolean; rows: ConvergenceRow[]; result: ConvergenceResult | null; error: string | null; hash: string };
  field: "stress" | "displacement";
  deform: number; // × the auto exaggeration
  show: boolean;
}
const SIM0: SimState = {
  component: null, fixtures: [], load: { faces: [], force_n: 50, direction: [0, 0, -1] }, quality: "normal",
  pick: null, running: false, result: null, resultHash: null, error: null, setupText: null, opt: null, gravity: 0, conv: null,
  field: "stress", deform: 1, show: true,
};

function feaBody(spec: Spec, sim: SimState) {
  const loads = sim.load.faces.length && sim.load.force_n ? [sim.load] : [];
  return { spec, component: sim.component ?? undefined, fixtures: sim.fixtures, loads, quality: sim.quality,
           gravity: sim.gravity > 0 ? { g: sim.gravity, direction: [0, 0, -1] as [number, number, number] } : undefined };
}

interface State {
  health: Health | null;
  templates: TemplateDef[];
  materials: Material[];
  projects: ProjectSummary[];
  components: SavedComponent[];
  project: Project | null;
  build: Build | null;
  busy: null | { kind: "chat" | "build" | "load"; label: string };
  error: { message: string; errors: string[] } | null;
  view: ViewSettings;
  tool: Tool;
  selection: Selection | null;
  measure: MeasurePoint[];
  hidden: Record<string, boolean>;
  units: "mm" | "in";
  rightTab: RightTab;
  sidebar: SidebarSection;
  viewRequest: { preset: CameraPreset; nonce: number };
  highlightParams: string[];
  /** feature-tree node whose faces are highlighted in the viewport */
  featureFocus: string | null;
  setFeatureFocus: (name: string | null) => void;
  drawer: boolean;
  setDrawer: (open: boolean) => void;
  sim: SimState;
  tour: null | { step: number; total: number; caption: string };
  runTour: () => Promise<void>;
  stopTour: () => void;
  setSim: (p: Partial<SimState>) => void;
  toggleSimFace: (component: string, faceId: number) => void;
  autoSim: () => Promise<void>;
  optimizeFromChat: (projectId: string, loadN: number, targetSf: number, maxDeflection?: number) => Promise<void>;
  runSim: () => Promise<void>;
  /** the current analysis on coarse, normal and fine meshes, to show the mesh is fine enough */
  runConvergence: () => Promise<void>;
  simulateFromChat: (projectId: string, loadN: number) => Promise<void>;
  compare: null | { versionId: string; number: number; build: Build | null; loading: boolean };
  startCompare: (versionId: string) => Promise<void>;
  endCompare: () => void;
  userKey: string | null;
  keyRemembered: boolean;
  keyStatus: null | { state: "checking" | "ok" | "error"; message: string };

  setKey: (key: string, remember: boolean) => Promise<void>;
  clearKey: () => void;
  init: () => Promise<void>;
  refreshLists: () => Promise<void>;
  newDesign: () => Promise<void>;
  openProject: (id: string) => Promise<void>;
  startFromTemplate: (tid: string) => Promise<void>;
  startFromSpec: (spec: Spec, name?: string) => Promise<void>;
  sendMessage: (text: string) => Promise<void>;
  commitSpec: (spec: Spec, message: string) => Promise<boolean>;
  setHead: (versionId: string) => Promise<void>;
  restore: (versionId: string) => Promise<void>;
  undo: () => Promise<void>;
  redo: () => Promise<void>;
  rename: (name: string) => Promise<void>;
  deleteProject: (id: string) => Promise<void>;
  saveComponent: () => Promise<void>;
  deleteComponent: (id: string) => Promise<void>;
  setView: (v: Partial<ViewSettings>) => void;
  setTool: (t: Tool) => void;
  select: (s: Selection | null) => void;
  addMeasure: (p: [number, number, number]) => void;
  clearMeasure: () => void;
  toggleHidden: (name: string) => void;
  setUnits: (u: "mm" | "in") => void;
  setRightTab: (t: RightTab) => void;
  setSidebar: (s: SidebarSection) => void;
  requestView: (p: CameraPreset) => void;
  setHighlight: (p: string[]) => void;
  clearError: () => void;
}

const LS_KEY = "forge.lastProject";
const KEY_LS = "forge.anthropicKey"; // only written when the user ticks "remember on this device"
const lsGet = (k: string) => { try { return localStorage.getItem(k); } catch { return null; } };
const lsSet = (k: string, v: string | null) => { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch { /* ignore */ } };

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));

function errOf(e: unknown) {
  if (e instanceof ApiError) return { message: e.message, errors: e.errors };
  return { message: e instanceof Error ? e.message : String(e), errors: [] };
}

export const useForge = create<State>((set, get) => ({
  health: null, templates: [], materials: [], projects: [], components: [],
  project: null, build: null, busy: null, error: null,
  view: { camera: "perspective", grid: true, axes: true, edges: true, wireframe: false, xray: false,
          thinWalls: false, dims: true, section: false, sectionPos: 0.5, motion: false, rpm: 30 },
  tool: "orbit", selection: null, measure: [], hidden: {}, units: "mm",
  rightTab: "assistant", sidebar: "projects", viewRequest: { preset: "iso", nonce: 0 }, highlightParams: [], featureFocus: null,
  userKey: null, keyRemembered: false, keyStatus: null,
  compare: null,
  drawer: false,
  setDrawer: (drawer) => set({ drawer }),
  sim: SIM0,
  tour: null,
  stopTour: () => set({ tour: null }),
  runTour: async () => {
    // A guided demo that drives the real app: every step is an actual request to the kernel.
    const steps: [string, () => Promise<void>][] = [
      ["Plain language → validated parametric spec → OpenCascade B-rep", async () => {
        await get().newDesign();
        await get().sendMessage("Design a 65 mm diameter wheel, 15 mm wide, with a 4 mm D-shaped shaft hole and a recessed groove for a rubber tire.");
      }],
      ["Edit in conversation — only what you asked changes; the D-shaft stays put", async () => {
        await get().sendMessage("Make the wheel 20% wider and add traction grooves");
      }],
      ["Every number is measured on the exact geometry, or labelled as an estimate", async () => {
        set({ rightTab: "analysis" });
        get().setView({ thinWalls: true });
        await wait(4500);
        get().setView({ thinWalls: false });
      }],
      ["Features map to faces: the traction grooves, traced through the build history", async () => {
        set({ rightTab: "features", featureFocus: "Traction grooves" });
        await wait(4000);
        set({ featureFocus: null });
      }],
      ["Real finite-element analysis — “will this bracket hold 5 kg?”", async () => {
        await get().startFromTemplate("bracket");
        await get().sendMessage("Will it hold 5 kg on the shelf?");
        await wait(3500);
      }],
      ["Assemblies that move: a belt drive with a whole-tooth belt, at the exact ratio", async () => {
        await get().newDesign();
        await get().sendMessage("Make a GT2 belt drive with a 20-tooth driver and a 60-tooth driven pulley about 80 mm apart.");
        get().setView({ motion: true });
        await wait(6000);
      }],
    ];
    const total = steps.length;
    for (let i = 0; i < total; i++) {
      if (i > 0 && !get().tour) return; // stopped
      set({ tour: { step: i + 1, total, caption: steps[i][0] } });
      await steps[i][1]();
      if (get().error) { set({ tour: null }); return; }
    }
    set({ tour: { step: total, total, caption: "Your turn — describe a part, or ask whether it will hold a load." } });
    await wait(5000);
    if (get().tour?.caption.startsWith("Your turn")) set({ tour: null });
  },
  // a setup change that invalidates the result (result: null) also invalidates a convergence study
  setSim: (p) => set({ sim: { ...get().sim, ...("result" in p && p.result === null ? { conv: null } : {}), ...p } }),
  toggleSimFace: (component, faceId) => {
    const sim = get().sim;
    if (!sim.pick) return;
    const comp = sim.component ?? get().build?.components[0]?.name ?? null;
    if (component !== comp) return; // analyses run on one component at a time
    const flip = (arr: number[]) => (arr.includes(faceId) ? arr.filter((f) => f !== faceId) : [...arr, faceId]);
    if (sim.pick === "fixture") {
      set({ sim: { ...sim, component: comp, fixtures: flip(sim.fixtures), load: { ...sim.load, faces: sim.load.faces.filter((f) => f !== faceId) }, result: null, conv: null, setupText: null } });
    } else {
      set({ sim: { ...sim, component: comp, load: { ...sim.load, faces: flip(sim.load.faces) }, fixtures: sim.fixtures.filter((f) => f !== faceId), result: null, conv: null, setupText: null } });
    }
  },
  autoSim: async () => {
    // Physically sensible preset from the backend (e.g. a bracket bolted to a wall through its
    // upright holes with the load on the shelf; a bearing housing loaded through its pocket).
    const b = get().build;
    if (!b) return;
    try {
      const g = await api.feaSuggest(b.spec);
      set({ sim: { ...get().sim, component: g.component, fixtures: g.fixtures,
                   load: { faces: g.load_faces, force_n: get().sim.load.force_n || 50, direction: g.direction },
                   setupText: g.description, pick: null, result: null, conv: null, error: null } });
    } catch (e) {
      set({ sim: { ...get().sim, error: errOf(e).message } });
    }
  },
  optimizeFromChat: async (projectId, loadN, targetSf, maxDeflection) => {
    const b = get().build;
    if (!b) return;
    set({ rightTab: "simulate", sim: { ...get().sim, opt: { running: true, result: null, error: null, start: null, runs: [] } },
          busy: { kind: "build", label: "Sizing with repeated FEA" } });
    let text: string;
    const live = (p: Partial<NonNullable<SimState["opt"]>>) => {
      const o = get().sim.opt;
      if (o) set({ sim: { ...get().sim, opt: { ...o, ...p } } });
    };
    try {
      const r = await api.optimizeStream({ spec: b.spec, load_n: loadN, target_sf: targetSf,
                                           max_deflection_mm: maxDeflection || undefined }, (e) => {
        if (e.type === "start") live({ start: e });
        else if (e.type === "eval" && e.valid) {
          const n = (get().sim.opt?.runs.length ?? 0) + 1;
          live({ runs: [...(get().sim.opt?.runs ?? []), e] });
          set({ busy: { kind: "build", label: `Sizing with repeated FEA · run ${n}` } });
        }
      });
      live({ running: false, result: r, error: null });
      set({ busy: null });
      const msg = `Sized for ${loadN.toFixed(0)} N at safety factor ≥ ${targetSf}${maxDeflection ? ` and ≤ ${maxDeflection} mm deflection` : ""}: ` +
        `${r.label.toLowerCase()} ${r.from} → ${r.to} ${r.unit}`;
      const committed = await get().commitSpec(r.spec, msg);
      const rows = r.evaluations.filter((e) => e.valid).map((e) =>
        `  ${String(e.value).padEnd(6)} ${e.unit_hint ?? r.unit}  SF ${e.sf!.toFixed(2).padStart(6)}  ${e.mass_g!.toFixed(1).padStart(7)} g${e.quality === "normal" ? "  (confirmed on the normal mesh)" : ""}`);
      text = `${r.label} ${r.from} → ${r.to} ${r.unit}: mass ${r.mass_change_pct >= 0 ? "+" : ""}${r.mass_change_pct.toFixed(1)} % ` +
        `(${r.start.mass_g!.toFixed(1)} → ${r.final.mass_g!.toFixed(1)} g), safety factor ${r.final.sf!.toFixed(2)} ≥ ${targetSf} under ` +
        `${loadN.toFixed(0)} N (≈ ${(loadN / 9.81).toFixed(1)} kg), max deflection ${r.final.max_disp_mm!.toPrecision(3)} mm` +
        `${maxDeflection ? ` (limit ${maxDeflection} mm)` : ""}. ${r.setup}` +
        (!maxDeflection && r.final.max_disp_mm! > 0.05 * r.size_mm
          ? `\n\nHeads-up: it deflects ${r.final.max_disp_mm!.toPrecision(2)} mm (${(100 * r.final.max_disp_mm! / r.size_mm).toFixed(0)} % of its size) — strong enough, ` +
            `but likely too flexible. Ask again with a deflection limit, e.g. "…and deflect less than 1 mm".`
          : "") +
        `\n\n${r.evaluations.length} finite-element runs:\n${rows.join("\n")}` +
        (committed ? "" : "\n\n(The new size couldn't be saved as a version.)");
      if (committed) {
        set({ sim: { ...get().sim, fixtures: [], load: { ...get().sim.load, faces: [], force_n: loadN } } });
        await get().autoSim();
        set({ rightTab: "simulate" });
        await get().runSim();
      }
    } catch (e) {
      live({ running: false, result: null, error: errOf(e).message });
      set({ busy: null });
      text = `Sizing didn't finish: ${errOf(e).message}`;
    }
    try {
      const n = await api.note(projectId, text);
      set({ project: n.project });
    } catch { /* shown in the FEA tab */ }
  },
  simulateFromChat: async (projectId, loadN) => {
    const sim = get().sim;
    // keep supports the user already picked for this design; otherwise use the suggestion
    const keep = sim.fixtures.length > 0 && sim.load.faces.length > 0;
    set({ sim: { ...sim, load: { ...sim.load, force_n: loadN } } });
    if (!keep) await get().autoSim();
    set({ sim: { ...get().sim, load: { ...get().sim.load, force_n: loadN } }, rightTab: "simulate" });
    await get().runSim();
    const s2 = get().sim;
    let text: string;
    if (s2.result) {
      const r = s2.result.results;
      const sf = r.safety_factor_p99;
      const verdict = sf >= 2 ? "Holds with margin" : sf >= 1.2 ? "Holds, but the margin is thin" : "Likely to fail";
      const cap = loadN * sf;
      text = `${verdict}: safety factor ${sf.toFixed(2)} against ${s2.result.material.name}'s ${s2.result.material.strength_kind} strength ` +
        `(${s2.result.material.strength_mpa} MPa) under ${loadN.toFixed(0)} N (≈ ${(loadN / 9.81).toFixed(1)} kg). ` +
        `99th-percentile von Mises ${r.p99_von_mises_mpa.toPrecision(3)} MPa, peak ${r.max_von_mises_mpa.toPrecision(3)} MPa, ` +
        `max deflection ${r.max_displacement_mm.toPrecision(3)} mm. The analysis is linear, so the stress reaches that strength at ≈ ` +
        `${cap.toFixed(0)} N (≈ ${(cap / 9.81).toFixed(1)} kg) with ${keep ? "your" : "the suggested"} supports` +
        `${!keep && s2.setupText ? ` (${s2.setupText.replace(/\.$/, "").toLowerCase()})` : ""}` +
        `${s2.result.notes.some((n) => n.startsWith("FDM")) ? " — less if the load pulls the printed layers apart" : ""}. ` +
        `Reactions balance the load to ${r.equilibrium_error.toExponential(0)}.`;
    } else {
      text = `The analysis didn't run: ${s2.error || "unknown error"}`;
    }
    try {
      const n = await api.note(projectId, text);
      set({ project: n.project });
    } catch { /* the result is still visible in the FEA tab */ }
  },
  runSim: async () => {
    const { build, sim } = get();
    if (!build) return;
    set({ sim: { ...sim, running: true, error: null, pick: null } });
    try {
      const project = get().project;
      const result = await api.fea({ ...feaBody(build.spec, sim),
                                     project_id: project?.id, version_id: project?.head_version_id ?? undefined,
                                     description: sim.setupText ? sim.setupText + (sim.gravity ? ` Plus self-weight at ${sim.gravity} g.` : "") : undefined });
      set({ sim: { ...get().sim, running: false, result, resultHash: build.spec_hash, show: true } });
    } catch (e) {
      set({ sim: { ...get().sim, running: false, error: errOf(e).message } });
    }
  },

  runConvergence: async () => {
    const { build, sim } = get();
    if (!build) return;
    const hash = build.spec_hash;
    const upd = (p: Partial<NonNullable<SimState["conv"]>>) => {
      const c = get().sim.conv;
      if (c && c.hash === hash) set({ sim: { ...get().sim, conv: { ...c, ...p } } });
    };
    set({ sim: { ...sim, conv: { running: true, rows: [], result: null, error: null, hash } } });
    try {
      const result = await api.feaConvergence(feaBody(build.spec, sim),
        (row) => upd({ rows: [...(get().sim.conv?.rows ?? []), row] }));
      upd({ running: false, result });
    } catch (e) {
      upd({ running: false, error: errOf(e).message });
    }
  },

  startCompare: async (versionId) => {
    const p = get().project;
    const v = p?.versions.find((x) => x.id === versionId);
    if (!p || !v) return;
    set({ compare: { versionId, number: v.number, build: null, loading: true } });
    try {
      const { build } = await api.projectBuild(p.id, versionId);
      if (get().compare?.versionId === versionId) set({ compare: { versionId, number: v.number, build, loading: false } });
    } catch (e) {
      set({ compare: null, error: errOf(e) });
    }
  },
  endCompare: () => set({ compare: null }),

  setKey: async (key, remember) => {
    key = key.trim();
    if (!key) return;
    setUserKey(key);
    set({ userKey: key, keyRemembered: remember, keyStatus: { state: "checking", message: "Verifying with Anthropic…" } });
    try {
      const r = await api.checkKey();
      if (r.ok) {
        set({ keyStatus: { state: "ok", message: `Key works — ${r.model} available.` } });
        lsSet(KEY_LS, remember ? key : null);
      } else {
        setUserKey(null);
        set({ userKey: null, keyStatus: { state: "error", message: r.error || "Key rejected." } });
      }
    } catch (e) {
      setUserKey(null);
      set({ userKey: null, keyStatus: { state: "error", message: errOf(e).message } });
    }
  },
  clearKey: () => {
    setUserKey(null);
    lsSet(KEY_LS, null);
    set({ userKey: null, keyRemembered: false, keyStatus: null });
  },

  init: async () => {
    try {
      const [health, templates, materials] = await Promise.all([api.health(), api.templates(), api.materials()]);
      set({ health, templates, materials });
    } catch (e) { set({ error: errOf(e) }); return; }
    await get().refreshLists();
    const saved = lsGet(KEY_LS);
    if (saved) { setUserKey(saved); set({ userKey: saved, keyRemembered: true, keyStatus: { state: "ok", message: "Using your saved key." } }); }
    const u = lsGet("forge.units");
    if (u === "in" || u === "mm") set({ units: u });
    const last = lsGet(LS_KEY);
    if (last && get().projects.some((p) => p.id === last)) await get().openProject(last);
  },

  refreshLists: async () => {
    try {
      const [projects, components] = await Promise.all([api.projects(), api.components()]);
      set({ projects, components });
    } catch (e) { set({ error: errOf(e) }); }
  },

  newDesign: async () => {
    set({ project: null, build: null, selection: null, measure: [], hidden: {}, rightTab: "assistant", error: null, compare: null, featureFocus: null, sim: SIM0 });
    lsSet(LS_KEY, null);
  },

  openProject: async (id) => {
    set({ busy: { kind: "load", label: "Opening project" }, error: null, selection: null, measure: [], compare: null, featureFocus: null, sim: SIM0 });
    try {
      const project = await api.project(id);
      set({ project });
      lsSet(LS_KEY, id);
      if (project.head_version_id) {
        set({ busy: { kind: "build", label: "Regenerating geometry" } });
        const { build } = await api.projectBuild(id);
        set({ build, hidden: {} });
        get().requestView("fit");
      } else set({ build: null });
    } catch (e) { set({ error: errOf(e) }); }
    set({ busy: null });
  },

  startFromTemplate: async (tid) => {
    set({ busy: { kind: "build", label: "Generating template geometry" }, error: null, selection: null, measure: [], featureFocus: null, sim: SIM0 });
    try {
      const { project, build } = await api.createProject({ template: tid });
      set({ project, build, hidden: {}, rightTab: "parameters" });
      lsSet(LS_KEY, project.id);
      get().requestView("fit");
      await get().refreshLists();
    } catch (e) { set({ error: errOf(e) }); }
    set({ busy: null });
  },

  startFromSpec: async (spec, name) => {
    set({ busy: { kind: "build", label: "Loading component" }, error: null });
    try {
      const { project, build } = await api.createProject({ spec, name: name || spec.name });
      set({ project, build, hidden: {}, rightTab: "parameters" });
      lsSet(LS_KEY, project.id);
      get().requestView("fit");
      await get().refreshLists();
    } catch (e) { set({ error: errOf(e) }); }
    set({ busy: null });
  },

  sendMessage: async (text) => {
    text = text.trim();
    if (!text || get().busy) return;
    set({ error: null, rightTab: "assistant" });
    let project = get().project;
    try {
      if (!project) {
        set({ busy: { kind: "chat", label: "Creating project" } });
        project = (await api.createProject({})).project;
        set({ project });
        lsSet(LS_KEY, project.id);
      }
      const temp: Message = { id: `tmp-${Date.now()}`, role: "user", content: text, version_id: null, meta: null,
                              created_at: Date.now() / 1000, pending: true };
      set({ project: { ...project, messages: [...project.messages, temp] },
            busy: { kind: "chat", label: get().userKey || get().health?.llm.configured ? "Interpreting with Claude" : "Interpreting request" } });
      const res = await api.chat(project.id, text);
      const hadBuild = !!get().build;
      set({ project: res.project });
      if (res.reply.meta?.action === "simulate" && get().build) {
        set({ busy: null });
        await get().simulateFromChat(project.id, res.reply.meta.load_n || 50);
        return;
      }
      if (res.reply.meta?.action === "optimize" && get().build) {
        set({ busy: null });
        await get().optimizeFromChat(project.id, res.reply.meta.load_n || 50, res.reply.meta.target_sf || 2,
                                     res.reply.meta.max_deflection_mm || undefined);
        return;
      }
      if (res.build) {
        set({ build: res.build, selection: null, measure: [],
              highlightParams: (res.reply.meta?.changes || []).map((c) => c.param) });
        if (!hadBuild) get().requestView("fit");
        setTimeout(() => get().setHighlight([]), 2600);
      }
      await get().refreshLists();
    } catch (e) {
      set({ error: errOf(e) });
      if (project) { try { set({ project: await api.project(project.id) }); } catch { /* ignore */ } }
    }
    set({ busy: null });
  },

  commitSpec: async (spec, message) => {
    const p = get().project;
    if (!p) return false;
    set({ busy: { kind: "build", label: "Rebuilding geometry" }, error: null });
    try {
      const res = await api.newVersion(p.id, spec, message);
      set({ project: res.project, build: res.build, selection: null, measure: [] });
      await get().refreshLists();
      set({ busy: null });
      return true;
    } catch (e) {
      set({ error: errOf(e), busy: null });
      return false;
    }
  },

  setHead: async (versionId) => {
    const p = get().project;
    if (!p) return;
    set({ busy: { kind: "build", label: "Loading version" }, error: null });
    try {
      const res = await api.setHead(p.id, versionId);
      set({ project: res.project, build: res.build, selection: null, measure: [] });
    } catch (e) { set({ error: errOf(e) }); }
    set({ busy: null });
  },

  restore: async (versionId) => {
    const p = get().project;
    if (!p) return;
    set({ busy: { kind: "build", label: "Restoring version" }, error: null });
    try {
      const res = await api.restore(p.id, versionId);
      set({ project: res.project, build: res.build });
      await get().refreshLists();
    } catch (e) { set({ error: errOf(e) }); }
    set({ busy: null });
  },

  undo: async () => {
    const p = get().project;
    if (!p || !p.head_version_id || get().busy) return;
    const vs = [...p.versions].sort((a, b) => a.number - b.number);
    const i = vs.findIndex((v) => v.id === p.head_version_id);
    if (i > 0) await get().setHead(vs[i - 1].id);
  },
  redo: async () => {
    const p = get().project;
    if (!p || !p.head_version_id || get().busy) return;
    const vs = [...p.versions].sort((a, b) => a.number - b.number);
    const i = vs.findIndex((v) => v.id === p.head_version_id);
    if (i >= 0 && i < vs.length - 1) await get().setHead(vs[i + 1].id);
  },

  rename: async (name) => {
    const p = get().project;
    if (!p || !name.trim()) return;
    try {
      const project = await api.rename(p.id, name.trim());
      set({ project });
      await get().refreshLists();
    } catch (e) { set({ error: errOf(e) }); }
  },

  deleteProject: async (id) => {
    try {
      await api.deleteProject(id);
      if (get().project?.id === id) { set({ project: null, build: null }); lsSet(LS_KEY, null); }
      await get().refreshLists();
    } catch (e) { set({ error: errOf(e) }); }
  },

  saveComponent: async () => {
    const b = get().build;
    if (!b) return;
    try {
      await api.saveComponent(get().project?.name || b.spec.name, b.spec);
      await get().refreshLists();
      set({ sidebar: "components" });
    } catch (e) { set({ error: errOf(e) }); }
  },
  deleteComponent: async (id) => {
    try { await api.deleteComponent(id); await get().refreshLists(); } catch (e) { set({ error: errOf(e) }); }
  },

  setView: (v) => set({ view: { ...get().view, ...v } }),
  setTool: (tool) => set({ tool, measure: tool === "measure" ? [] : get().measure }),
  select: (selection) => set({ selection }),
  addMeasure: (p) => {
    const m = get().measure;
    set({ measure: m.length >= 2 ? [{ p }] : [...m, { p }] });
  },
  clearMeasure: () => set({ measure: [] }),
  toggleHidden: (name) => set({ hidden: { ...get().hidden, [name]: !get().hidden[name] } }),
  setUnits: (units) => { lsSet("forge.units", units); set({ units }); },
  setRightTab: (rightTab) => set({ rightTab }),
  setSidebar: (sidebar) => set({ sidebar }),
  requestView: (preset) => set({ viewRequest: { preset, nonce: get().viewRequest.nonce + 1 } }),
  setHighlight: (highlightParams) => set({ highlightParams }),
  setFeatureFocus: (featureFocus) => set({ featureFocus }),
  clearError: () => set({ error: null }),
}));

// ---------- unit helpers (specs are always stored in mm)
export function fmtLen(mm: number, units: "mm" | "in", digits = 2) {
  return units === "in" ? `${(mm / 25.4).toFixed(digits + 1)} in` : `${mm.toFixed(digits)} mm`;
}
export function fmtVol(mm3: number, units: "mm" | "in") {
  return units === "in" ? `${(mm3 / 16387.064).toFixed(3)} in³` : `${(mm3 / 1000).toFixed(2)} cm³`;
}
export function fmtArea(mm2: number, units: "mm" | "in") {
  return units === "in" ? `${(mm2 / 645.16).toFixed(2)} in²` : `${(mm2 / 100).toFixed(2)} cm²`;
}
