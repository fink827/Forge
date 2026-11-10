"use client";
import clsx from "clsx";
import { useState } from "react";
import { Anchor, ArrowDownToLine, Feather, Grid3x3, Loader2, MousePointerClick, Play, Sparkles, X } from "lucide-react";
import { genActive, useForge } from "@/lib/store";
import type { LoadDir, OptimizeEval } from "@/lib/types";
import { turbo } from "@/lib/colormap";
import { Elapsed } from "./Assistant";

const DIRS: { label: string; v: LoadDir }[] = [
  { label: "Push into face", v: "normal" },
  { label: "−Z (down)", v: [0, 0, -1] }, { label: "+Z (up)", v: [0, 0, 1] },
  { label: "+X", v: [1, 0, 0] }, { label: "−X", v: [-1, 0, 0] },
  { label: "+Y", v: [0, 1, 0] }, { label: "−Y", v: [0, -1, 0] },
];
const SIZABLE = ["bracket", "mounting_plate", "bearing_housing", "enclosure", "custom"];
const SIZABLE_LABEL: Record<string, string> = { bracket: "thickness", mounting_plate: "thickness", bearing_housing: "wall",
                                                enclosure: "wall", custom: "height" };
const dirKey = (d: LoadDir) => (d === "normal" ? "normal" : d.join(","));

function sfTone(sf: number) {
  return sf >= 2 ? "text-emerald-300" : sf >= 1.2 ? "text-amber-300" : "text-red-300";
}

function Gradient() {
  const stops = Array.from({ length: 11 }, (_, i) => {
    const [r, g, b] = turbo(i / 10);
    return `rgb(${Math.round(r * 255)},${Math.round(g * 255)},${Math.round(b * 255)}) ${i * 10}%`;
  }).join(",");
  return <div className="h-2 w-full rounded-full" style={{ background: `linear-gradient(90deg,${stops})` }} />;
}

/** Colour legend overlaid on the viewport while FEA results are shown. */
export function FeaLegend() {
  const { sim, build } = useForge();
  const inGenerate = useForge(genActive);
  const r = sim.result;
  if (!r || !sim.show || sim.resultHash !== build?.spec_hash || inGenerate) return null;
  const stress = sim.field === "stress";
  const max = stress ? r.results.p99_von_mises_mpa : r.results.max_displacement_mm;
  const unit = stress ? "MPa" : "mm";
  return (
    <div className="pointer-events-auto absolute bottom-14 left-3 w-60 rounded-xl bg-[#0d1117]/90 p-2.5 text-[10.5px] text-slate-300 shadow-xl ring-1 ring-white/10 backdrop-blur">
      <div className="mb-1.5 flex items-center justify-between">
        <span className="font-semibold uppercase tracking-wider text-slate-400">{stress ? "von Mises stress" : "Displacement"}</span>
        <span className="text-slate-500">×{(r.deform_scale * sim.deform).toFixed(0)} deform</span>
      </div>
      <Gradient />
      <div className="mt-1 flex justify-between font-mono">
        <span>0</span><span>{(max / 2).toPrecision(3)}</span><span>{stress ? "≥ " : ""}{max.toPrecision(3)} {unit}</span>
      </div>
      {stress && <div className="mt-1 text-[9.5px] leading-snug text-slate-500">Scale saturates at the 99th percentile; peak {r.results.max_von_mises_mpa.toPrecision(3)} MPa.</div>}
    </div>
  );
}

const PHASE: Record<string, string> = { bracket: "bracketing", bisect: "bisecting", confirm: "confirming" };

/** Mass against safety factor for every FEA run of a sizing search: the trade-off curve, the
 *  target line, and the lightest point that clears it. Drawn live as runs stream in. */
export function OptTradeoff({ runs, target, unit, chosen }: { runs: OptimizeEval[]; target: number; unit: string; chosen?: number }) {
  const pts = runs.filter((e) => e.valid && e.sf != null && e.mass_g != null);
  if (pts.length < 2) return null;
  const W = 260, H = 120, L = 30, R = 6, T = 6, B = 20;
  const ms = pts.map((e) => e.mass_g!);
  const m0 = Math.min(...ms), m1 = Math.max(...ms);
  const ytop = Math.max(target * 1.25, Math.min(Math.max(...pts.map((e) => e.sf!)), target * 3));
  const x = (m: number) => L + (m1 > m0 ? (m - m0) / (m1 - m0) : 0.5) * (W - L - R);
  const y = (sf: number) => T + (1 - Math.min(sf, ytop) / ytop) * (H - T - B);
  const line = [...pts].sort((a, b) => a.mass_g! - b.mass_g!).map((e) => `${x(e.mass_g!).toFixed(1)},${y(e.sf!).toFixed(1)}`).join(" ");
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="mt-2 w-full" role="img" aria-label="Mass against safety factor for each FEA run" data-testid="opt-chart">
      <line x1={L} y1={H - B} x2={W - R} y2={H - B} stroke="rgba(255,255,255,.12)" />
      <line x1={L} y1={T} x2={L} y2={H - B} stroke="rgba(255,255,255,.12)" />
      <line x1={L} y1={y(target)} x2={W - R} y2={y(target)} stroke="#34d399" strokeDasharray="3 3" strokeOpacity={0.6} />
      <text x={W - R} y={y(target) - 3} textAnchor="end" fontSize={8} fill="#34d399">SF {target}</text>
      <text x={L - 3} y={T + 6} textAnchor="end" fontSize={8} fill="#64748b">{ytop.toFixed(1)}</text>
      <text x={L - 3} y={H - B} textAnchor="end" fontSize={8} fill="#64748b">0</text>
      <text x={L} y={H - 6} fontSize={8} fill="#64748b">{m0.toFixed(1)} g</text>
      <text x={W - R} y={H - 6} textAnchor="end" fontSize={8} fill="#64748b">{m1.toFixed(1)} g</text>
      <text x={(L + W - R) / 2} y={H - 6} textAnchor="middle" fontSize={8} fill="#475569">mass → · safety factor ↑</text>
      <polyline points={line} fill="none" stroke="rgba(148,163,184,.35)" />
      {pts.map((e, i) => {
        const pass = e.sf! >= target && (e.ok ?? true);
        const win = chosen != null && e.value === chosen && e.quality === "normal";
        return (
          <g key={i}>
            <title>{`${e.value} ${unit}: SF ${e.sf!.toFixed(2)}, ${e.mass_g!.toFixed(1)} g (${e.quality} mesh)`}</title>
            {win && <circle cx={x(e.mass_g!)} cy={y(e.sf!)} r={6} fill="none" stroke="#ff6b2c" strokeWidth={1.5} />}
            <circle cx={x(e.mass_g!)} cy={y(e.sf!)} r={e.quality === "normal" ? 3 : 2.4}
              fill={pass ? "#34d399" : "#64748b"} fillOpacity={e.sf! > ytop ? 0.5 : 1} />
          </g>
        );
      })}
    </svg>
  );
}

function OptRuns({ runs, target, unit }: { runs: OptimizeEval[]; target: number; unit: string }) {
  return (
    <table className="mt-1 w-full font-mono text-[10.5px] text-slate-400">
      <tbody>
        {runs.filter((e) => e.valid).map((e, i) => (
          <tr key={i} className={e.sf! >= target && (e.ok ?? true) ? "" : "text-slate-600"}>
            <td>{e.value} {unit}</td><td className="text-right">SF {e.sf!.toFixed(2)}</td>
            <td className="text-right">{e.mass_g!.toFixed(1)} g</td><td className="pl-2 text-[9.5px] text-slate-600">{e.quality}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** Step 1 of both the FEA and the Generate tab: which faces are fixed, which carry the load,
 *  how much and in which direction. One shared set-up (`sim.fixtures`, `sim.load`). */
export function SupportsAndLoad() {
  const { sim, setSim, autoSim } = useForge();
  const PickBtn = ({ mode, icon: Icon, label, count, tone }: { mode: "fixture" | "load"; icon: typeof Anchor; label: string; count: number; tone: string }) => (
    <button onClick={() => setSim({ pick: sim.pick === mode ? null : mode })}
      className={clsx("flex flex-1 items-center gap-2 rounded-lg px-2.5 py-2 text-left text-[12px] ring-1 transition",
        sim.pick === mode ? `bg-white/[0.08] ${tone} ring-current` : "bg-white/[0.03] text-slate-300 ring-white/10 hover:bg-white/[0.06]")}>
      <Icon size={14} className={tone} />
      <span className="flex-1">{label}</span>
      <span className="rounded bg-white/[0.06] px-1.5 font-mono text-[10.5px] text-slate-400">{count}</span>
    </button>
  );

  return (
    <>
      <div className="mb-1.5 flex items-center justify-between">
        <h4 className="text-[10.5px] font-semibold uppercase tracking-wider text-slate-500">1 · Supports and load</h4>
        <button onClick={autoSim} className="flex items-center gap-1 text-[11px] text-[#ff8a50] hover:text-[#ffb17a]"><Sparkles size={12} />Suggest</button>
      </div>
      <div className="flex gap-1.5">
        <PickBtn mode="fixture" icon={Anchor} label="Fixed faces" count={sim.fixtures.length} tone="text-emerald-400" />
        <PickBtn mode="load" icon={ArrowDownToLine} label="Loaded faces" count={sim.load.faces.length} tone="text-orange-400" />
      </div>
      {sim.setupText && !sim.pick && (
        <div className="mt-1.5 text-[11px] leading-snug text-slate-500">Suggested: {sim.setupText}</div>
      )}
      {sim.pick && (
        <div className="mt-1.5 flex items-center gap-1.5 rounded-md bg-sky-500/10 px-2 py-1.5 text-[11px] text-sky-200 ring-1 ring-sky-500/20">
          <MousePointerClick size={12} />Click faces in the viewport to {sim.pick === "fixture" ? "fix" : "load"} them (click again to remove).
          <button onClick={() => setSim({ pick: null })} className="ml-auto text-sky-300/70 hover:text-sky-100"><X size={12} /></button>
        </div>
      )}

      <div className="mt-2.5 grid grid-cols-2 gap-1.5">
        <label className="flex flex-col gap-1 text-[10.5px] text-slate-500">Force (N)
          <input type="number" value={sim.load.force_n} min={0} step={10}
            onChange={(e) => setSim({ load: { ...sim.load, force_n: Number(e.target.value) }, result: null })}
            className="rounded-md bg-white/[0.04] px-2 py-1.5 font-mono text-[12px] text-slate-100 ring-1 ring-white/10 focus:outline-none focus:ring-[#ff6b2c]/50" />
          <span className="text-[9.5px] text-slate-600">≈ {(sim.load.force_n / 9.81).toFixed(2)} kg weight</span>
        </label>
        <label className="flex flex-col gap-1 text-[10.5px] text-slate-500">Direction
          <select value={dirKey(sim.load.direction)}
            onChange={(e) => setSim({ load: { ...sim.load, direction: DIRS.find((d) => dirKey(d.v) === e.target.value)!.v }, result: null })}
            className="rounded-md bg-white/[0.04] px-2 py-1.5 text-[12px] text-slate-100 ring-1 ring-white/10 focus:outline-none">
            {DIRS.map((d) => <option key={dirKey(d.v)} value={dirKey(d.v)}>{d.label}</option>)}
          </select>
        </label>
      </div>
    </>
  );
}

export default function SimulatePanel() {
  const { build, sim, setSim, runSim, runConvergence, health, units, project, optimizeFromChat, busy } = useForge();
  const [targetSf, setTargetSf] = useState(2);
  const [maxDefl, setMaxDefl] = useState<number | "">("");
  if (!build) return <div className="p-4 text-[12px] text-slate-500">No design yet.</div>;
  if (health && health.fea === false) {
    return <div className="p-4 text-[12px] text-slate-400">FEA isn&apos;t available on this server (the gmsh mesher isn&apos;t installed for its platform).</div>;
  }
  const comp = sim.component ?? build.components[0]?.name;
  const stale = sim.result && sim.resultHash !== build.spec_hash;
  const r = sim.result && !stale ? sim.result : null;
  const ready = sim.fixtures.length > 0 && ((sim.load.faces.length > 0 && sim.load.force_n !== 0) || sim.gravity > 0);
  const conv = sim.conv && sim.conv.hash === build.spec_hash ? sim.conv : null;
  const fmt = (v: number, d = 3) => (Number.isFinite(v) ? v.toPrecision(d) : "∞");

  return (
    <div className="h-full overflow-y-auto px-3 py-3 text-[12px]">
      <p className="mb-3 text-[11.5px] leading-snug text-slate-400">
        Linear-static finite-element analysis on the exact CAD geometry: gmsh tetrahedral mesh, 10-node quadratic elements,
        validated against beam theory and hole stress-concentration factors.
        {build.components.length > 1 && <> Analysing <span className="text-slate-200">{comp}</span>.</>}
      </p>

      <SupportsAndLoad />
      <div className="mt-2 flex items-center gap-2 text-[10.5px] text-slate-500" title="The part's own weight as a body force on every element. Raise it to model steady acceleration (e.g. 3 g in a vehicle).">
        <label className="flex items-center gap-1.5">
          <input type="checkbox" data-testid="fea-gravity" checked={sim.gravity > 0}
            onChange={(e) => setSim({ gravity: e.target.checked ? 1 : 0, result: null })} />
          Self-weight (−Z)
        </label>
        {sim.gravity > 0 && (
          <label className="flex items-center gap-1">×
            <input type="number" min={0.1} max={1000} step={0.5} value={sim.gravity}
              onChange={(e) => setSim({ gravity: Math.max(0, Number(e.target.value)), result: null })}
              className="w-14 rounded-md bg-white/[0.04] px-1.5 py-0.5 font-mono text-[11.5px] text-slate-100 ring-1 ring-white/10" />
            g
          </label>
        )}
      </div>
      <div className="mt-2 flex items-center gap-2">
        <span className="text-[10.5px] text-slate-500">Mesh</span>
        {(["coarse", "normal", "fine"] as const).map((q) => (
          <button key={q} onClick={() => setSim({ quality: q, result: null })}
            className={clsx("rounded-md px-2 py-0.5 text-[11px] ring-1", sim.quality === q ? "bg-white/[0.08] text-slate-100 ring-white/20" : "text-slate-500 ring-transparent hover:text-slate-300")}>{q}</button>
        ))}
      </div>

      <button disabled={!ready || sim.running} onClick={runSim}
        className="mt-3 flex w-full items-center justify-center gap-2 rounded-lg bg-[#ff6b2c] py-2 text-[12.5px] font-semibold text-black transition hover:bg-[#ff8a50] disabled:cursor-not-allowed disabled:opacity-40">
        {sim.running ? <><Loader2 size={14} className="animate-spin" />Meshing and solving… <Elapsed /></> : <><Play size={14} />Run analysis</>}
      </button>
      {!ready && !sim.running && <div className="mt-1.5 text-center text-[10.5px] text-slate-500">Pick at least one fixed face and a loaded face (or turn on self-weight), or press Suggest.</div>}
      {sim.error && <div className="mt-2 rounded-md bg-red-500/10 p-2 text-[11.5px] text-red-200 ring-1 ring-red-500/20">{sim.error}</div>}
      {stale && <div className="mt-2 rounded-md bg-amber-500/10 p-2 text-[11.5px] text-amber-200 ring-1 ring-amber-500/20">The design changed since this analysis — run it again.</div>}

      {r && (
        <div className="mt-4">
          <div className="mb-1.5 flex items-center justify-between">
            <h4 className="text-[10.5px] font-semibold uppercase tracking-wider text-slate-500">2 · Results</h4>
            <label className="flex items-center gap-1.5 text-[11px] text-slate-400">
              <input type="checkbox" checked={sim.show} onChange={(e) => setSim({ show: e.target.checked })} />show on part
            </label>
          </div>
          <div className="grid grid-cols-2 gap-1.5" data-testid="fea-results">
            <div className="rounded-lg bg-white/[0.03] p-2 ring-1 ring-white/[0.06]">
              <div className="text-[10px] uppercase tracking-wider text-slate-500">Safety factor</div>
              <div className={clsx("font-mono text-[18px] font-semibold", sfTone(r.results.safety_factor_p99))}>{fmt(r.results.safety_factor_p99)}</div>
              <div className="text-[10px] text-slate-500">vs {r.material.strength_kind} {r.material.strength_mpa} MPa · peak {fmt(r.results.safety_factor)}</div>
            </div>
            <div className="rounded-lg bg-white/[0.03] p-2 ring-1 ring-white/[0.06]">
              <div className="text-[10px] uppercase tracking-wider text-slate-500">von Mises (p99)</div>
              <div className="font-mono text-[18px] font-semibold text-slate-100">{fmt(r.results.p99_von_mises_mpa)}<span className="ml-1 text-[11px] text-slate-500">MPa</span></div>
              <div className="text-[10px] text-slate-500">peak {fmt(r.results.max_von_mises_mpa)} MPa</div>
            </div>
            <div className="rounded-lg bg-white/[0.03] p-2 ring-1 ring-white/[0.06]">
              <div className="text-[10px] uppercase tracking-wider text-slate-500">Max deflection</div>
              <div className="font-mono text-[18px] font-semibold text-slate-100">
                {units === "in" ? (r.results.max_displacement_mm / 25.4).toPrecision(3) : r.results.max_displacement_mm.toPrecision(3)}
                <span className="ml-1 text-[11px] text-slate-500">{units}</span>
              </div>
            </div>
            <div className="rounded-lg bg-white/[0.03] p-2 ring-1 ring-white/[0.06]" title="Reaction forces at the supports must balance the applied load">
              <div className="text-[10px] uppercase tracking-wider text-slate-500">Equilibrium</div>
              <div className="font-mono text-[13px] font-semibold text-emerald-300">ΣR + ΣF ≈ {r.results.equilibrium_error.toExponential(0)}</div>
              <div className="text-[10px] text-slate-500">reactions {r.results.reaction_n.map((v) => v.toFixed(1)).join(" / ")} N</div>
              {!!r.results.gravity_g && <div className="text-[10px] text-slate-500">incl. weight {fmt(r.results.body_force_n ?? 0)} N{r.results.gravity_g !== 1 ? ` at ${r.results.gravity_g} g` : ""}</div>}
            </div>
          </div>
          <div className="mt-2 flex items-center gap-2">
            {(["stress", "displacement"] as const).map((f) => (
              <button key={f} onClick={() => setSim({ field: f })}
                className={clsx("rounded-md px-2 py-0.5 text-[11px] ring-1", sim.field === f ? "bg-white/[0.08] text-slate-100 ring-white/20" : "text-slate-500 ring-transparent hover:text-slate-300")}>{f}</button>
            ))}
            <span className="ml-auto text-[10.5px] text-slate-500">deform</span>
            <input type="range" min={0} max={2} step={0.05} value={sim.deform} onChange={(e) => setSim({ deform: Number(e.target.value) })} className="w-24 accent-[#ff6b2c]" />
          </div>
          <div className="mt-2 font-mono text-[10px] leading-relaxed text-slate-500">
            {r.mesh.elements.toLocaleString()} {r.mesh.element}s · {r.mesh.dofs.toLocaleString()} dofs · h {r.mesh.size_mm} mm ·
            mesh {r.timing_ms.mesh} ms · solve {r.timing_ms.solve} ms · {r.material.name} E {r.material.e_mpa} MPa ν {r.material.nu}
          </div>
          <ul className="mt-2 space-y-1 text-[11px] leading-snug text-slate-400">
            {r.notes.map((n) => <li key={n} className="flex gap-1.5"><span className="text-slate-600">•</span>{n}</li>)}
          </ul>
          <div className="mt-3 rounded-lg bg-white/[0.02] p-2.5 ring-1 ring-white/[0.06]" data-testid="fea-convergence">
            <div className="flex items-center gap-2">
              <span className="text-[10.5px] font-semibold uppercase tracking-wider text-slate-500">Mesh convergence</span>
              <button disabled={!ready || conv?.running || sim.running} onClick={runConvergence}
                className="ml-auto flex items-center gap-1.5 rounded-md bg-white/[0.06] px-2 py-1 text-[11px] text-slate-100 ring-1 ring-white/10 hover:bg-white/[0.1] disabled:opacity-40">
                {conv?.running ? <><Loader2 size={11} className="animate-spin" />{conv.rows.length}/3 meshes <Elapsed /></> : <><Grid3x3 size={11} />Check</>}
              </button>
            </div>
            {!conv && <p className="mt-1 text-[10.5px] leading-snug text-slate-500">Re-runs this analysis on coarse, normal and fine meshes to show the answer doesn&apos;t depend on the mesh.</p>}
            {conv && conv.rows.length > 0 && (
              <table className="mt-1.5 w-full font-mono text-[10.5px] text-slate-400">
                <thead><tr className="text-[9.5px] text-slate-600"><td>mesh</td><td className="text-right">dofs</td><td className="text-right">p99 MPa</td><td className="text-right">peak</td><td className="text-right">defl. mm</td></tr></thead>
                <tbody>
                  {conv.rows.map((x) => (
                    <tr key={x.quality}><td>{x.quality}</td><td className="text-right">{x.dofs.toLocaleString()}</td>
                      <td className="text-right">{fmt(x.p99_von_mises_mpa)}</td><td className="text-right">{fmt(x.max_von_mises_mpa)}</td>
                      <td className="text-right">{fmt(x.max_displacement_mm)}</td></tr>
                  ))}
                </tbody>
              </table>
            )}
            {conv?.result && (
              <p className={clsx("mt-1.5 text-[11px] leading-snug", conv.result.verdict === "converged" ? "text-emerald-300"
                : conv.result.verdict === "nearly converged" ? "text-amber-300" : "text-red-300")}>
                <span className="font-semibold capitalize">{conv.result.verdict}.</span> {conv.result.text}
              </p>
            )}
            {conv?.error && <p className="mt-1.5 text-[11px] text-red-300">{conv.error}</p>}
          </div>
        </div>
      )}
      {SIZABLE.includes(build.spec.template) && (
        <div className="mt-5 rounded-lg bg-white/[0.02] p-2.5 ring-1 ring-white/[0.06]">
          <h4 className="text-[10.5px] font-semibold uppercase tracking-wider text-slate-500">3 · Size it for this load</h4>
          <p className="mt-1 text-[11px] leading-snug text-slate-500">
            Finds the lightest {SIZABLE_LABEL[build.spec.template]} that still reaches the safety factor under {sim.load.force_n} N,
            with repeated FEA (bisection, confirmed on the normal mesh), and saves it as a new version.
          </p>
          <div className="mt-2 flex items-center gap-2">
            <label className="text-[10.5px] text-slate-500">Safety factor
              <input type="number" min={1} max={20} step={0.1} value={targetSf} onChange={(e) => setTargetSf(Number(e.target.value))}
                className="ml-1.5 w-14 rounded-md bg-white/[0.04] px-1.5 py-1 font-mono text-[12px] text-slate-100 ring-1 ring-white/10" />
            </label>
            <label className="text-[10.5px] text-slate-500" title="Optional stiffness limit">Max defl. (mm)
              <input type="number" min={0} step={0.1} value={maxDefl} placeholder="—"
                onChange={(e) => setMaxDefl(e.target.value === "" ? "" : Number(e.target.value))}
                className="ml-1.5 w-14 rounded-md bg-white/[0.04] px-1.5 py-1 font-mono text-[12px] text-slate-100 ring-1 ring-white/10" />
            </label>
            <button disabled={!project || !!busy || sim.opt?.running || !(sim.load.force_n > 0)}
              onClick={() => project && optimizeFromChat(project.id, sim.load.force_n, targetSf, maxDefl || undefined)}
              className="ml-auto flex items-center gap-1.5 rounded-md bg-white/[0.06] px-2.5 py-1.5 text-[11.5px] font-medium text-slate-100 ring-1 ring-white/10 hover:bg-white/[0.1] disabled:opacity-40">
              {sim.opt?.running ? <><Loader2 size={12} className="animate-spin" />Sizing… <Elapsed /></> : <><Feather size={12} />Optimise</>}
            </button>
          </div>
          {sim.opt?.error && <div className="mt-2 text-[11px] text-red-300">{sim.opt.error}</div>}
          {sim.opt?.running && sim.opt.start && (
            <div className="mt-2" data-testid="opt-live">
              <div className="text-[11px] text-slate-400">
                Sizing {sim.opt.start.label.toLowerCase()} from {sim.opt.start.from} {sim.opt.start.unit} ·{" "}
                {sim.opt.runs.length} FEA run{sim.opt.runs.length === 1 ? "" : "s"} so far
                {sim.opt.runs.length > 0 && <> · {PHASE[sim.opt.runs[sim.opt.runs.length - 1].phase ?? ""] ?? ""}</>}
              </div>
              <OptTradeoff runs={sim.opt.runs} target={sim.opt.start.target_sf} unit={sim.opt.start.unit} />
              <OptRuns runs={sim.opt.runs} target={sim.opt.start.target_sf} unit={sim.opt.start.unit} />
            </div>
          )}
          {sim.opt?.result && (
            <div className="mt-2" data-testid="opt-result">
              <div className="text-[11.5px] text-emerald-300">
                {sim.opt.result.label} {sim.opt.result.from} → {sim.opt.result.to} {sim.opt.result.unit} ·
                mass {sim.opt.result.mass_change_pct.toFixed(1)} % · SF {sim.opt.result.final.sf!.toFixed(2)} ·
                defl. {sim.opt.result.final.max_disp_mm!.toPrecision(2)} mm
              </div>
              <OptTradeoff runs={sim.opt.result.evaluations} target={sim.opt.result.target_sf} unit={sim.opt.result.unit}
                chosen={sim.opt.result.to} />
              <OptRuns runs={sim.opt.result.evaluations} target={sim.opt.result.target_sf} unit={sim.opt.result.unit} />
            </div>
          )}
        </div>
      )}
      <p className="mt-4 text-[10.5px] leading-snug text-slate-600">
        Not a certification: linear elasticity, small deflections, ideal supports. Validate safety-critical parts by test.
      </p>
    </div>
  );
}
