"use client";
import dynamic from "next/dynamic";
import { useEffect } from "react";
import { Activity, AlertTriangle, Bot, Boxes, ChevronDown, Factory, FileUp, Gauge, ListTree, Loader2, PlayCircle, SlidersHorizontal, Square, X } from "lucide-react";
import { useState } from "react";
import clsx from "clsx";
import { useForge, type RightTab } from "@/lib/store";
import Sidebar from "./Sidebar";
import Toolbar from "./Toolbar";
import ViewportHud from "./ViewportHud";
import ComparePanel from "./ComparePanel";
import Assistant, { PromptBox } from "./Assistant";
import Parameters from "./Parameters";
import { AnalysisPanel, FeatureTree, ManufacturePanel } from "./Panels";
import { TemplateIcon } from "./TemplateIcon";
import { FeaLegend } from "./Simulate";
import { GenLegend, StructuralTab } from "./Generative";

/** "a", "a and b", "a, b and c" (falsy entries left out). */
const listed = (xs: (string | false)[]) => {
  const v = xs.filter(Boolean) as string[];
  return v.length > 1 ? `${v.slice(0, -1).join(", ")} and ${v[v.length - 1]}` : v[0] ?? "";
};

/** Screw sizes the STEP-import API takes (ISO 273 clearance holes). */
const SCREWS = ["m2", "m2.5", "m3", "m4", "m5", "m6", "m8", "m10", "m12"];

/** Import someone else's part as STEP: FORGE lists the holes it found and designs a plate that
 *  bolts onto the chosen bolt pattern, checked against the imported solid. */
function StepImportCard() {
  const { imp, importStep, setImport, buildAdapter, busy } = useForge();
  const r = imp.result;
  const a = r?.adapter;
  return (
    <div className="mt-3" data-testid="step-import">
      <label className={clsx("flex w-fit cursor-pointer items-center gap-2 whitespace-nowrap rounded-lg bg-white/[0.04] px-3 py-2 text-[12.5px] font-medium text-slate-200 ring-1 ring-white/10 transition hover:bg-white/[0.08]",
        (imp.busy || !!busy) && "pointer-events-none opacity-40")}>
        {imp.busy ? <Loader2 size={15} className="animate-spin" /> : <FileUp size={15} />}
        Import a STEP part and design a plate that bolts to it
        <input type="file" accept=".step,.stp,.STEP,.STP" className="hidden" data-testid="step-file"
          onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; if (f) importStep(f); }} />
      </label>
      {imp.error && <div className="mt-2 rounded-md bg-red-500/10 p-2 text-[11.5px] text-red-200 ring-1 ring-red-500/20" data-testid="step-error">{imp.error}</div>}
      {r && (
        <div className="mt-2 rounded-xl bg-white/[0.03] p-3 text-[12px] text-slate-300 ring-1 ring-white/[0.08]" data-testid="step-result">
          <div className="flex items-baseline gap-2">
            <span className="font-medium text-slate-100">{r.file.name}</span>
            <span className="font-mono text-[10.5px] text-slate-500">{r.part.bbox.size.map((v) => v.toFixed(1)).join(" × ")} mm · {r.part.faces} faces</span>
            <button onClick={() => setImport({ result: null, file: null, error: null })} className="ml-auto text-slate-500 hover:text-slate-200" aria-label="Dismiss the import"><X size={13} /></button>
          </div>
          <div className="mt-1 text-[11.5px] text-slate-400">
            Found {listed([
              `${r.part.holes.length} round hole${r.part.holes.length === 1 ? "" : "s"}`,
              r.part.bosses.length > 0 && `${r.part.bosses.length} round boss${r.part.bosses.length === 1 ? "" : "es"}`,
              (r.part.recesses?.length ?? 0) > 0 &&
                `${r.part.recesses!.length} ring-shaped recess${r.part.recesses!.length === 1 ? "" : "es"} around a hub`,
            ])}
            {r.file.solids > 1 && <> in the largest of {r.file.solids} solid bodies</>}.
          </div>
          {r.part.patterns.length > 0 ? (
            <div className="mt-2 space-y-1">
              {r.part.patterns.map((p, i) => (
                <label key={i} className={clsx("flex cursor-pointer items-center gap-2 rounded-md px-2 py-1 ring-1", i === (a?.pattern ?? imp.pattern) ? "bg-white/[0.06] ring-white/15" : "ring-transparent hover:bg-white/[0.03]")}>
                  <input type="radio" name="step-pattern" checked={i === (a?.pattern ?? imp.pattern)} disabled={imp.busy}
                    onChange={() => { setImport({ pattern: i }); importStep(); }} />
                  <span>{p.description}</span>
                  <span className="ml-auto font-mono text-[10.5px] text-slate-500">{p.through ? "through" : `blind ${p.depth.toPrecision(3)} mm`}</span>
                </label>
              ))}
            </div>
          ) : <div className="mt-2 text-[11.5px] text-amber-200/90">{r.no_adapter_reason}</div>}
          {a && (
            <>
              <ul className="mt-2 space-y-1 text-[11.5px] leading-snug text-slate-400">
                {a.notes.map((n) => <li key={n} className="flex gap-1.5"><span className="text-slate-600">•</span>{n}</li>)}
              </ul>
              <div className={clsx("mt-2 rounded-md px-2 py-1.5 text-[11.5px] ring-1", a.checks.ok ? "bg-emerald-500/[0.07] text-emerald-200 ring-emerald-500/20" : "bg-red-500/10 text-red-200 ring-red-500/20")} data-testid="step-checks">
                {a.checks.ok
                  ? <>Plate {a.plate.length} × {a.plate.width} × {a.plate.thickness} mm, measured against the imported solid: no overlap, seated on the face, all {a.checks.holes_checked} holes in line.</>
                  : <>The plate does not fit: {a.checks.overlap_mm3.toFixed(2)} mm³ of overlap, largest hole offset {a.checks.worst_axis_offset_mm.toFixed(4)} mm.</>}
              </div>
              <div className="mt-2 flex items-center gap-2">
                <label className="text-[11px] text-slate-500">Screw
                  <select value={imp.screw} disabled={imp.busy} aria-label="Screw size" data-testid="step-screw"
                    onChange={(e) => { setImport({ screw: e.target.value }); importStep(); }}
                    className="ml-1.5 rounded-md bg-white/[0.04] px-1 py-1 font-mono text-[12px] text-slate-100 ring-1 ring-white/10">
                    <option value="">as detected</option>
                    {SCREWS.map((m) => <option key={m} value={m}>{m.toUpperCase()}</option>)}
                  </select>
                </label>
                <label className="text-[11px] text-slate-500">Plate thickness (mm)
                  <input type="number" min={1} max={50} step={0.5} value={imp.thickness} disabled={imp.busy} aria-label="Plate thickness"
                    onChange={(e) => setImport({ thickness: Number(e.target.value) })} onBlur={() => imp.thickness !== a.plate.thickness && importStep()}
                    onKeyDown={(e) => e.key === "Enter" && (e.target as HTMLInputElement).blur()}
                    className="ml-1.5 w-16 rounded-md bg-white/[0.04] px-1.5 py-1 font-mono text-[12px] text-slate-100 ring-1 ring-white/10" />
                </label>
                <button disabled={imp.busy || !!busy || !a.checks.ok} onClick={buildAdapter} data-testid="step-build"
                  className="ml-auto rounded-lg bg-[#ff6b2c] px-3 py-1.5 text-[12.5px] font-semibold text-black hover:bg-[#ff8a50] disabled:opacity-40">
                  Build the plate
                </button>
              </div>
            </>
          )}
          <p className="mt-2 text-[10.5px] leading-snug text-slate-600">
            Geometry recognition by the CAD kernel, not AI: round holes of one size on one axis that open onto the same flat face.
            The file is read in memory and not stored.
          </p>
        </div>
      )}
    </div>
  );
}

const Viewport = dynamic(() => import("./Viewport"), { ssr: false });

const TABS: { id: RightTab; label: string; icon: typeof Bot }[] = [
  { id: "assistant", label: "Assistant", icon: Bot },
  { id: "parameters", label: "Params", icon: SlidersHorizontal },
  { id: "features", label: "Features", icon: ListTree },
  { id: "analysis", label: "Analysis", icon: Gauge },
  { id: "simulate", label: "FEA", icon: Activity },
  { id: "manufacture", label: "Make", icon: Factory },
];

const EXAMPLES = [
  "Design a 65 mm diameter wheel, 15 mm wide, with a 4 mm D-shaped shaft hole and a recessed groove for a rubber tire.",
  "Make an electronics enclosure 100 x 60 x 35 mm with 2 mm walls, M3 screw bosses, a lid and ventilation slots.",
  "Make a NEMA 17 motor mount assembly with a 4 mm plate and an 8 mm output shaft 60 mm long.",
  "Make a sheet metal bracket from 2 mm aluminium, 40 mm and 30 mm flanges, 50 mm wide, with two M4 holes in each flange.",
  "Make a 20-tooth GT2 pulley for a 6 mm belt with a 5 mm D-shaft bore and two M3 set screws.",
  "Make an M8 x 30 hex bolt.",
  "Generate a module 1.5 spur gear with 24 teeth, 8 mm face width and a 5 mm D-shaft bore.",
  "Design a rigid shaft coupler from a 5 mm motor shaft to an 8 mm lead screw, 25 mm long with M3 set screws.",
  "Design a pillow block for a 608 bearing with M5 mounting slots.",
  "Make a 60 x 30 x 8 mm bar with a row of 4 M5 tapped holes 12 mm apart.",
  "Design a 3:1 helical gear pair, module 1.5, 20° helix.",
  "Make a GT2 belt drive with a 20-tooth driver and a 60-tooth driven pulley about 80 mm apart.",
  "Make a snap-fit clip 20 mm long, 2 mm thick and 8 mm wide with a 1.5 mm hook in PETG.",
  "Make a hinge 40 mm long with 25 mm leaves, 3 mm thick, 5 knuckles and a 3 mm pin.",
  "Make an M4 hex standoff 12 mm long.",
  "Make a 1/4-20 bolt 1 inch long.",
];

const CAPS = ["Exact B-rep (OpenCascade)", "Verified STEP / STL / DXF", "Real ISO and inch threads", "FEA: stress and vibration, validated",
              "Generative design, checked by FEA", "Assemblies with measured mates", "Gears & belt drives that move", "Measured, not guessed"];

function TourCaption() {
  const { tour, stopTour } = useForge();
  if (!tour) return null;
  return (
    <div className="pointer-events-auto absolute left-1/2 top-14 z-30 flex w-[min(620px,92%)] -translate-x-1/2 items-center gap-3 rounded-xl bg-[#14100d]/95 px-3.5 py-2.5 text-[12.5px] text-orange-100 shadow-2xl ring-1 ring-[#ff6b2c]/40 backdrop-blur"
         data-testid="tour-caption">
      <span className="shrink-0 rounded-md bg-[#ff6b2c] px-1.5 py-0.5 font-mono text-[11px] font-semibold text-black">{tour.step}/{tour.total}</span>
      <span className="flex-1">{tour.caption}</span>
      <button onClick={stopTour} className="flex items-center gap-1 text-[11px] text-orange-200/70 hover:text-orange-50"><Square size={11} />Stop</button>
    </div>
  );
}

function EmptyState() {
  const { templates, startFromTemplate, sendMessage, busy, health, userKey, runTour } = useForge();
  const [more, setMore] = useState(false);
  return (
    <div className="absolute inset-0 overflow-y-auto">
      <div className="forge-grid pointer-events-none absolute inset-0" />
      <div className="relative mx-auto flex min-h-full max-w-3xl flex-col justify-center px-4 py-8 sm:px-6 sm:py-12">
        <div className="mb-2 inline-flex w-fit items-center gap-2 rounded-full bg-white/[0.04] px-3 py-1 text-[11px] text-slate-400 ring-1 ring-white/10">
          <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />OpenCascade kernel · {userKey ? "Claude (your key)" : health?.llm.configured ? "Claude interpreter" : "offline interpreter — add your key in Settings for Claude"}
        </div>
        <h1 className="text-[28px] font-semibold leading-[1.08] tracking-tight text-slate-50 sm:text-[40px] sm:leading-[1.05]">
          From an idea to an <span className="bg-gradient-to-r from-[#ffb17a] to-[#ff5a1f] bg-clip-text text-transparent">engineered object</span> in seconds.
        </h1>
        <p className="mt-3 max-w-xl text-[14px] leading-relaxed text-slate-400">
          Describe a mechanical part or a small assembly. FORGE turns it into a validated parametric spec, builds real B-rep
          CAD geometry, measures it, runs finite-element analysis, can reshape it to carry a load with less material,
          animates mechanisms and exports verified STEP, STL and DXF.
        </p>
        <div className="mt-3 flex flex-wrap gap-1.5">
          {CAPS.map((c) => <span key={c} className="rounded-full bg-white/[0.04] px-2.5 py-1 text-[10.5px] text-slate-400 ring-1 ring-white/[0.08]">{c}</span>)}
        </div>
        <button disabled={!!busy} onClick={() => runTour()}
          className="mt-4 flex w-fit items-center gap-2 whitespace-nowrap rounded-lg bg-[#ff6b2c]/10 px-3 py-2 text-[12.5px] font-medium text-[#ffb17a] ring-1 ring-[#ff6b2c]/40 transition hover:bg-[#ff6b2c]/20 disabled:opacity-40">
          <PlayCircle size={15} />Run the {health?.host?.demo_minutes ?? 2}-minute guided demo
          <span className="hidden text-[10.5px] font-normal text-orange-200/50 xl:inline">real requests, nothing pre-recorded</span>
        </button>
        <StepImportCard />
        <div className="mt-5"><PromptBox autoFocus large /></div>
        <div className="mt-3 space-y-1">
          {(more ? EXAMPLES : EXAMPLES.slice(0, 6)).map((e) => (
            <button key={e} disabled={!!busy} onClick={() => sendMessage(e)}
              className="block w-full truncate rounded-lg px-3 py-1.5 text-left text-[12px] text-slate-500 hover:bg-white/[0.04] hover:text-slate-300 disabled:opacity-40">
              <span className="mr-2 text-[#ff6b2c]">→</span>{e}
            </button>
          ))}
          {!more && EXAMPLES.length > 6 && (
            <button onClick={() => setMore(true)} className="flex items-center gap-1 px-3 py-1 text-[11.5px] text-slate-500 hover:text-slate-300">
              <ChevronDown size={12} />{EXAMPLES.length - 6} more examples
            </button>
          )}
        </div>
        <div className="mt-8 text-[10.5px] font-semibold uppercase tracking-wider text-slate-500">Or start from a parametric template</div>
        <div className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-4">
          {templates.filter((t) => t.id !== "custom").concat(templates.filter((t) => t.id === "custom")).map((t) => (
            <button key={t.id} disabled={!!busy} onClick={() => startFromTemplate(t.id)}
              className="group rounded-xl bg-white/[0.03] p-3 text-left ring-1 ring-white/[0.07] transition hover:bg-white/[0.06] hover:ring-[#ff6b2c]/40 disabled:opacity-40">
              <TemplateIcon id={t.id} size={18} className="text-[#ff8a50]" />
              <div className="mt-2 text-[12.5px] font-medium text-slate-200">{t.name}</div>
              <div className="text-[10.5px] text-slate-500">{t.category} · {t.params.length} params</div>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

export default function Workspace() {
  const s = useForge();
  useEffect(() => { s.init(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    const h = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      const st = useForge.getState();
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "z") { e.preventDefault(); if (e.shiftKey) st.redo(); else st.undo(); return; }
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      const k = e.key.toLowerCase();
      if (k === "o") st.setTool("orbit");
      else if (k === "s") st.setTool("select");
      else if (k === "m") st.setTool("measure");
      else if (k === "f") st.requestView("fit");
      else if (k === "1") st.requestView("iso");
      else if (k === "2") st.requestView("front");
      else if (k === "3") st.requestView("top");
      else if (k === "4") st.requestView("right");
      else if (k === "escape") { st.select(null); st.clearMeasure(); }
    };
    window.addEventListener("keydown", h);
    return () => window.removeEventListener("keydown", h);
  }, []);

  const showError = s.error && !(s.rightTab === "parameters" && s.error.errors.length);

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-[#0b0d10] text-slate-200">
      <div className="hidden lg:flex"><Sidebar /></div>
      {s.drawer && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="h-full shadow-2xl"><Sidebar /></div>
          <button aria-label="Close menu" className="flex-1 bg-black/60" onClick={() => s.setDrawer(false)} />
        </div>
      )}
      <div className="flex min-w-0 flex-1 flex-col">
        <Toolbar />
        <div className="flex min-h-0 flex-1 flex-col md:flex-row">
          <main className="relative min-h-[38vh] min-w-0 flex-1">
            {s.build ? (
              <>
                <div className="absolute inset-0"><Viewport /></div>
                <div className="pointer-events-none absolute inset-0"><ViewportHud /><ComparePanel /><FeaLegend /><GenLegend /></div>
              </>
            ) : <EmptyState />}
            <div className="pointer-events-none absolute inset-0"><TourCaption /></div>
            {s.busy && !s.build && (
              <div className="absolute inset-0 grid place-items-center bg-[#0b0d10]/70 backdrop-blur-sm">
                <div className="flex items-center gap-3 rounded-xl bg-[#12161b] px-4 py-3 text-[13px] text-slate-300 ring-1 ring-white/10">
                  <Boxes size={16} className="animate-pulse text-[#ff6b2c]" />{s.busy.label}…
                </div>
              </div>
            )}
            {showError && (
              <div className="absolute left-1/2 top-3 z-30 w-[min(560px,90%)] -translate-x-1/2 rounded-xl bg-[#1a1215] p-3 text-[12px] text-red-200 shadow-2xl ring-1 ring-red-500/30">
                <div className="flex items-start gap-2">
                  <AlertTriangle size={14} className="mt-0.5 shrink-0 text-red-400" />
                  <div className="flex-1">
                    <div className="font-semibold">{s.error!.message}</div>
                    {s.error!.errors.length > 0 && <ul className="mt-1 list-disc space-y-0.5 pl-4 text-red-300/90">{s.error!.errors.map((e, i) => <li key={i}>{e}</li>)}</ul>}
                  </div>
                  <button onClick={s.clearError} className="text-red-300/60 hover:text-red-200"><X size={14} /></button>
                </div>
              </div>
            )}
          </main>
          <aside className="flex h-[52vh] w-full shrink-0 flex-col border-t border-white/[0.06] bg-[#0d1014] md:h-auto md:w-[340px] md:border-l md:border-t-0 xl:w-[392px]">
            {/* six labels must fit the 340/392 px panel: tight padding, buttons sized to their label, and no icons in the 340 px panel (768 to 1279 px wide) */}
            <div className="flex h-10 shrink-0 items-center gap-0.5 border-b border-white/[0.06] px-1">
              {TABS.map((t) => (
                <button key={t.id} onClick={() => s.setRightTab(t.id)} aria-label={t.label} title={t.label}
                  className={clsx("relative flex h-7 flex-auto items-center justify-center gap-[3px] whitespace-nowrap rounded-md px-0.5 text-[11px] font-medium transition",
                    s.rightTab === t.id ? "bg-white/[0.08] text-slate-100" : "text-slate-500 hover:text-slate-300")}>
                  <t.icon size={12} className="shrink-0 md:max-xl:hidden" /><span className="hidden min-[400px]:inline">{t.label}</span>
                  {/* design review: how many checks need attention; absolute, so the six labels keep their width */}
                  {t.id === "analysis" && !!s.build?.review?.issues && (
                    <span data-testid="review-badge" title={`${s.build.review.issues} check${s.build.review.issues === 1 ? "" : "s"} with a warning or failure`}
                      className="pointer-events-none absolute right-0 top-0 grid h-[11px] min-w-[11px] place-items-center rounded-full bg-amber-400 px-[2px] font-mono text-[8px] font-bold leading-none text-black">{s.build.review.issues}</span>
                  )}
                </button>
              ))}
            </div>
            <div className="min-h-0 flex-1">
              {s.rightTab === "assistant" && <Assistant />}
              {s.rightTab === "parameters" && <Parameters />}
              {s.rightTab === "features" && <FeatureTree />}
              {s.rightTab === "analysis" && <AnalysisPanel />}
              {s.rightTab === "simulate" && <StructuralTab />}
              {s.rightTab === "manufacture" && <ManufacturePanel />}
            </div>
          </aside>
        </div>
      </div>
    </div>
  );
}
