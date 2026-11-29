// FEA, convergence and sizing state and actions.
import type { StateCreator } from "zustand";
import { api } from "../api";
import type { ConvergenceResult, ConvergenceRow, FeaExtraCase, FeaLoad, FeaResult, LoadDir, ModalResult, OptimizeEval, OptimizeResult, OptimizeStart, Spec } from "../types";
import type { ForgeState } from "./index";
import { errOf } from "./util";

export interface SimState {
  component: string | null;
  fixtures: number[];
  /** faces on sliding supports: held against moving in or out, free to slide (a bore becomes a pin) */
  sliders: number[];
  load: FeaLoad;
  quality: "coarse" | "normal" | "fine";
  pick: null | "fixture" | "slider" | "load";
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
  /** more loads on the same faces, each analysed on its own (a load-case envelope) */
  extraCases: FeaExtraCase[];
  /** which load case the viewport shows: an index, the envelope, or (null) the governing case */
  caseView: number | "envelope" | null;
  /** static stress analysis, or natural frequencies */
  kind: "static" | "modal";
  modal: { running: boolean; result: ModalResult | null; error: string | null; hash: string | null;
           /** index into result.modes */ selected: number; animate: boolean };
}
export const SIM0: SimState = {
  component: null, fixtures: [], sliders: [], load: { faces: [], force_n: 50, direction: [0, 0, -1] }, quality: "normal",
  pick: null, running: false, result: null, resultHash: null, error: null, setupText: null, opt: null, gravity: 0, conv: null,
  field: "stress", deform: 1, show: true, extraCases: [], caseView: null, kind: "static",
  modal: { running: false, result: null, error: null, hash: null, selected: 0, animate: true },
};

const DIR_NAME: Record<string, string> = { normal: "into face", "0,0,-1": "−Z", "0,0,1": "+Z", "1,0,0": "+X", "-1,0,0": "−X", "0,1,0": "+Y", "0,-1,0": "−Y" };
/** "50 N −Z": how a load case is named in requests, tables and the legend. */
export const caseName = (force_n: number, direction: LoadDir) =>
  `${force_n} N ${DIR_NAME[direction === "normal" ? "normal" : direction.join(",")] ?? "custom"}`;

/** The load cases an analysis will run: the main load, then each extra one on the same faces. */
export function simCases(sim: SimState): { name: string; load: FeaLoad }[] {
  const extra = sim.extraCases.filter((c) => c.force_n !== 0);
  if (!extra.length || !sim.load.faces.length || !sim.load.force_n) return [];
  const out: { name: string; load: FeaLoad }[] = [];
  for (const c of [sim.load, ...extra]) {
    let name = caseName(c.force_n, c.direction);
    for (let k = 2; out.some((o) => o.name === name); k++) name = `${caseName(c.force_n, c.direction)} (${k})`;
    out.push({ name, load: { faces: sim.load.faces, force_n: c.force_n, direction: c.direction } });
  }
  return out;
}

export function feaBody(spec: Spec, sim: SimState) {
  const loads = sim.load.faces.length && sim.load.force_n ? [sim.load] : [];
  const gravity = sim.gravity > 0 ? { g: sim.gravity, direction: [0, 0, -1] as [number, number, number] } : undefined;
  const cases = simCases(sim);
  return { spec, component: sim.component ?? undefined, fixtures: sim.fixtures, sliders: sim.sliders.length ? sim.sliders : undefined,
           loads, quality: sim.quality, gravity,
           // self-weight, when on, acts in every case
           cases: cases.length ? cases.map((c) => ({ name: c.name, loads: [c.load], gravity })) : undefined };
}

/** What the viewport, the legend and the headline tiles show for a static result: one load
 *  case (the governing one unless another is picked) or the envelope of all of them. */
export interface FeaView {
  label: string | null; envelope: boolean;
  von_mises: string; displacement: string | null; displacement_magnitude: string | null; deform_scale: number;
  sf_p99: number; sf_peak: number; p99: number; peak: number; max_disp: number;
  results: FeaResult["results"] | null;
}
export function feaView(sim: SimState): FeaView | null {
  const r = sim.result;
  if (!r) return null;
  const of = (label: string | null, x: { results: FeaResult["results"]; von_mises: string; displacement: string; deform_scale: number }): FeaView => ({
    label, envelope: false, von_mises: x.von_mises, displacement: x.displacement, displacement_magnitude: null, deform_scale: x.deform_scale,
    sf_p99: x.results.safety_factor_p99, sf_peak: x.results.safety_factor, p99: x.results.p99_von_mises_mpa,
    peak: x.results.max_von_mises_mpa, max_disp: x.results.max_displacement_mm, results: x.results });
  if (r.cases && r.envelope) {
    if (sim.caseView === "envelope") {
      const e = r.envelope;
      return { label: "Envelope", envelope: true, von_mises: e.von_mises, displacement: null, displacement_magnitude: e.displacement_magnitude,
               deform_scale: 0, sf_p99: e.safety_factor_p99, sf_peak: e.safety_factor, p99: e.p99_von_mises_mpa, peak: e.max_von_mises_mpa,
               max_disp: e.max_displacement_mm, results: null };
    }
    const c = r.cases[typeof sim.caseView === "number" ? sim.caseView : r.envelope.governing_index] ?? r.cases[r.envelope.governing_index];
    return of(c.name, c);
  }
  return of(null, { results: r.results, von_mises: r.surface.von_mises, displacement: r.surface.displacement, deform_scale: r.deform_scale });
}

export interface SimSlice {
  sim: SimState;
  setSim: (p: Partial<SimState>) => void;
  toggleSimFace: (component: string, faceId: number) => void;
  autoSim: () => Promise<void>;
  optimizeFromChat: (projectId: string, loadN: number, targetSf: number, maxDeflection?: number) => Promise<void>;
  runSim: () => Promise<void>;
  /** the current analysis on coarse, normal and fine meshes, to show the mesh is fine enough */
  runConvergence: () => Promise<void>;
  /** natural frequencies and mode shapes with the current fixed faces (none: free in space) */
  runModal: () => Promise<void>;
  simulateFromChat: (projectId: string, loadN: number) => Promise<void>;
}

export const createSimSlice: StateCreator<ForgeState, [], [], SimSlice> = (set, get) => ({
  sim: SIM0,
  setSim: (p) => set({ sim: { ...get().sim, ...("result" in p && p.result === null ? { conv: null } : {}), ...p } }),
  toggleSimFace: (component, faceId) => {
    const sim = get().sim;
    if (!sim.pick) return;
    const comp = sim.component ?? get().build?.components[0]?.name ?? null;
    if (component !== comp) return; // analyses run on one component at a time
    const flip = (arr: number[]) => (arr.includes(faceId) ? arr.filter((f) => f !== faceId) : [...arr, faceId]);
    const drop = (arr: number[]) => arr.filter((f) => f !== faceId);
    // a face is fixed, sliding or loaded: picking it for one role takes it out of the others
    const fixtures = sim.pick === "fixture" ? flip(sim.fixtures) : drop(sim.fixtures);
    const sliders = sim.pick === "slider" ? flip(sim.sliders) : drop(sim.sliders);
    const faces = sim.pick === "load" ? flip(sim.load.faces) : drop(sim.load.faces);
    const supportsChanged = fixtures.length !== sim.fixtures.length || sliders.length !== sim.sliders.length;
    set({ sim: { ...sim, component: comp, fixtures, sliders, load: { ...sim.load, faces }, result: null, conv: null, setupText: null,
                 modal: supportsChanged ? { ...sim.modal, result: null, error: null } : sim.modal } });
  },
  autoSim: async () => {
    // Physically sensible preset from the backend (e.g. a bracket bolted to a wall through its
    // upright holes with the load on the shelf; a bearing housing loaded through its pocket).
    const b = get().build;
    if (!b) return;
    try {
      const g = await api.feaSuggest(b.spec);
      set({ sim: { ...get().sim, component: g.component, fixtures: g.fixtures, sliders: [],
                   load: { faces: g.load_faces, force_n: get().sim.load.force_n || 50, direction: g.direction },
                   setupText: g.description, pick: null, result: null, conv: null, error: null,
                   modal: { ...get().sim.modal, result: null, error: null } } });
    } catch (e) {
      set({ sim: { ...get().sim, error: errOf(e).message } });
    }
  },
  optimizeFromChat: async (projectId, loadN, targetSf, maxDeflection) => {
    const b = get().build;
    if (!b) return;
    set({ rightTab: "simulate", gen: { ...get().gen, open: false }, sim: { ...get().sim, kind: "static", opt: { running: true, result: null, error: null, start: null, runs: [] } },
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
        `  ${String(e.value).padEnd(6)} ${e.unit_hint ?? r.unit}  SF ${e.sf!.toFixed(2).padStart(6)}  ${e.mass_g!.toFixed(1).padStart(7)} g${e.quality === "fine" ? "  (confirmed on the fine mesh)" : e.quality === "normal" ? "  (checked on the normal mesh)" : ""}`);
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
        set({ sim: { ...get().sim, fixtures: [], sliders: [], load: { ...get().sim.load, faces: [], force_n: loadN } } });
        await get().autoSim();
        set({ rightTab: "simulate", gen: { ...get().gen, open: false } });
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
    // The answer comes from the fine mesh (shown and stored in the FEA tab). A normal-mesh solve
    // runs alongside only to say how much the answer depends on the mesh: on the default bracket
    // the normal mesh reads the safety factor about 5 % higher than the fine one.
    set({ sim: { ...get().sim, kind: "static", quality: "fine", load: { ...get().sim.load, force_n: loadN } }, rightTab: "simulate",
          gen: { ...get().gen, open: false } });
    const b = get().build;
    const normalRun = b ? api.fea(feaBody(b.spec, { ...get().sim, quality: "normal" })).catch(() => null) : Promise.resolve(null);
    await get().runSim();
    const normal = await normalRun;
    let fellBack = "";
    if (!get().sim.result && normal && b) {  // the fine mesh didn't finish: answer from the normal one, and say so
      fellBack = get().sim.error || "unknown error";
      set({ sim: { ...get().sim, quality: "normal", result: normal, resultHash: b.spec_hash, show: true, error: null, caseView: null } });
    }
    const s2 = get().sim;
    let text: string;
    if (s2.result) {
      const r = s2.result.results;
      const sf = r.safety_factor_p99;
      const verdict = sf >= 2 ? "Holds with margin" : sf >= 1.2 ? "Holds, but the margin is thin" : "Likely to fail";
      const cap = loadN * sf;
      const nsf = normal?.results.safety_factor_p99;
      const mesh = fellBack
        ? ` This is the normal mesh: the fine-mesh check didn't finish (${fellBack}).`
        : nsf ? ` From the fine mesh; the normal mesh gives ${nsf.toFixed(2)}` +
                (Math.abs(nsf / sf - 1) < 0.005 ? ", the same to within 0.5 %." :
                 ` (${Math.abs(100 * (nsf / sf - 1)).toFixed(0)} % ${nsf > sf ? "higher" : "lower"}), so the mesh moves the answer by about that much.`)
        : " From the fine mesh.";
      text = `${verdict}: safety factor ${sf.toFixed(2)} against ${s2.result.material.name}'s ${s2.result.material.strength_kind} strength ` +
        `(${s2.result.material.strength_mpa} MPa) under ${loadN.toFixed(0)} N (≈ ${(loadN / 9.81).toFixed(1)} kg).${mesh} ` +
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
      set({ sim: { ...get().sim, running: false, result, resultHash: build.spec_hash, show: true, caseView: null } });
    } catch (e) {
      set({ sim: { ...get().sim, running: false, error: errOf(e).message } });
    }
  },

  runModal: async () => {
    const { build, sim } = get();
    if (!build) return;
    const hash = build.spec_hash;
    set({ sim: { ...sim, pick: null, modal: { ...sim.modal, running: true, error: null, hash } } });
    try {
      const result = await api.feaModal({ spec: build.spec, component: sim.component ?? undefined, fixtures: sim.fixtures,
                                          sliders: sim.sliders.length ? sim.sliders : undefined,
                                          quality: sim.quality, modes: 6 });
      set({ sim: { ...get().sim, show: true, modal: { ...get().sim.modal, running: false, result, hash, selected: 0 } } });
    } catch (e) {
      set({ sim: { ...get().sim, modal: { ...get().sim.modal, running: false, result: null, error: errOf(e).message } } });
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
});
