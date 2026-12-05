// App, project, viewer and key state and actions: everything except the per-area slices.
import type { StateCreator } from "zustand";
import { api, setUserKey } from "../api";
import type { Build, Health, Material, Message, Project, ProjectSummary, SavedComponent, Spec, TemplateDef } from "../types";
import type { ForgeState } from "./index";
import { SIM0 } from "./sim";
import { LS_KEY, KEY_LS, KEY_PROVIDER_LS, lsGet, lsSet, wait, errOf } from "./util";
import { activeAi, providerById } from "../llm";

export type CameraPreset = "front" | "top" | "right" | "iso" | "fit";
export type RightTab = "assistant" | "parameters" | "features" | "analysis" | "simulate" | "manufacture";
export type SidebarSection = "projects" | "history" | "components" | "templates" | "settings";
export type Tool = "orbit" | "select" | "measure";

export interface ViewSettings {
  camera: "perspective" | "orthographic";
  grid: boolean; axes: boolean; edges: boolean; wireframe: boolean; xray: boolean;
  thinWalls: boolean; dims: boolean; section: boolean; sectionPos: number;
  motion: boolean; rpm: number;
  /** exploded view, 0 (assembled) to 1 */
  explode: number;
}
export interface Selection { component: string; faceId: number }
export interface MeasurePoint { p: [number, number, number] }

export interface CoreSlice {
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
  tour: null | { step: number; total: number; caption: string };
  runTour: () => Promise<void>;
  stopTour: () => void;
  compare: null | { versionId: string; number: number; build: Build | null; loading: boolean };
  startCompare: (versionId: string) => Promise<void>;
  endCompare: () => void;
  userKey: string | null;
  /** which provider the key is for ("anthropic", "gemini", "groq", "openrouter", …) */
  keyProvider: string;
  keyRemembered: boolean;
  keyStatus: null | { state: "checking" | "ok" | "error"; message: string };

  setKey: (key: string, remember: boolean, provider?: string) => Promise<void>;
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

function interpretingLabel(s: ForgeState): string {
  const ai = activeAi(s.health, s.userKey, s.keyProvider);
  return ai ? `Interpreting with ${ai.name}` : "Interpreting request";
}

export const createCoreSlice: StateCreator<ForgeState, [], [], CoreSlice> = (set, get) => ({
  health: null, templates: [], materials: [], projects: [], components: [],
  project: null, build: null, busy: null, error: null,
  view: { camera: "perspective", grid: true, axes: true, edges: true, wireframe: false, xray: false,
          thinWalls: false, dims: true, section: false, sectionPos: 0.5, motion: false, rpm: 30, explode: 0 },
  tool: "orbit", selection: null, measure: [], hidden: {}, units: "mm",
  rightTab: "assistant", sidebar: "projects", viewRequest: { preset: "iso", nonce: 0 }, highlightParams: [], featureFocus: null,
  userKey: null, keyProvider: "anthropic", keyRemembered: false, keyStatus: null,
  compare: null,
  drawer: false,
  setDrawer: (drawer) => set({ drawer }),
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
      // design review (lib/store/agent.ts): the wheel's centred web hangs in mid-air when printed flat
      ["Design review: the print warning is cured by one dimension, and the rebuilt part is measured again", async () => {
        set({ rightTab: "analysis" });
        await get().fixChecks();
        await wait(5500);
      }],
      ["Features map to faces: the traction grooves, traced through the build history", async () => {
        set({ rightTab: "features", featureFocus: "Traction grooves" });
        await wait(4000);
        set({ featureFocus: null });
      }],
      ["Assemblies that move: a belt drive with a whole-tooth belt, at the exact ratio", async () => {
        await get().newDesign();
        await get().sendMessage("Make a GT2 belt drive with a 20-tooth driver and a 60-tooth driven pulley about 80 mm apart.");
        get().setView({ motion: true });
        await wait(6000);
        get().setView({ motion: false });
      }],
      ["Real finite-element analysis — “will this bracket hold 5 kg?”", async () => {
        await get().startFromTemplate("bracket");
        await get().sendMessage("Will it hold 5 kg on the shelf?");
        await wait(3500);
      }],
      // the same supports and 5 kg load, now driving a real (draft-resolution) optimiser run
      ["Generative design: carved to 60 % of the mass, then re-checked by a separate FEA", async () => {
        get().setGen({ open: true, resolution: "draft", targetPct: 60, domain: "part", printDir: null,
                       symmetry: null, extraCases: [], targetSf: null });
        set({ rightTab: "simulate" });
        await get().runGenerative();
        await wait(5000);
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

  setKey: async (key, remember, provider = "anthropic") => {
    key = key.trim();
    if (!key) return;
    const p = providerById(get().health, provider);
    setUserKey(key, p.id);
    set({ userKey: key, keyProvider: p.id, keyRemembered: remember,
          keyStatus: { state: "checking", message: `Verifying with ${p.id === "anthropic" ? "Anthropic" : p.label}…` } });
    try {
      const r = await api.checkKey();
      if (r.ok) {
        set({ keyStatus: { state: "ok", message: `Key works — ${r.model} available.` } });
        lsSet(KEY_LS, remember ? key : null);
        lsSet(KEY_PROVIDER_LS, remember ? p.id : null);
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
    lsSet(KEY_PROVIDER_LS, null);
    set({ userKey: null, keyRemembered: false, keyStatus: null });
  },

  init: async () => {
    try {
      const [health, templates, materials] = await Promise.all([api.health(), api.templates(), api.materials()]);
      set({ health, templates, materials });
    } catch (e) { set({ error: errOf(e) }); return; }
    await get().refreshLists();
    const saved = lsGet(KEY_LS);
    if (saved) {
      const pid = providerById(get().health, lsGet(KEY_PROVIDER_LS) || "anthropic").id;
      setUserKey(saved, pid);
      set({ userKey: saved, keyProvider: pid, keyRemembered: true, keyStatus: { state: "ok", message: "Using your saved key." } });
    }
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
        void get().restoreGenerative();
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
            busy: { kind: "chat", label: interpretingLabel(get()) } });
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
});

export function fmtLen(mm: number, units: "mm" | "in", digits = 2) {
  return units === "in" ? `${(mm / 25.4).toFixed(digits + 1)} in` : `${mm.toFixed(digits)} mm`;
}
export function fmtVol(mm3: number, units: "mm" | "in") {
  return units === "in" ? `${(mm3 / 16387.064).toFixed(3)} in³` : `${(mm3 / 1000).toFixed(2)} cm³`;
}
export function fmtArea(mm2: number, units: "mm" | "in") {
  return units === "in" ? `${(mm2 / 645.16).toFixed(2)} in²` : `${(mm2 / 100).toFixed(2)} cm²`;
}
