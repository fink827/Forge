"use client";
import dynamic from "next/dynamic";
import { useEffect } from "react";
import { Activity, AlertTriangle, Bot, Boxes, Factory, Gauge, ListTree, SlidersHorizontal, X } from "lucide-react";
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
import SimulatePanel, { FeaLegend } from "./Simulate";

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
  "Generate a module 1.5 spur gear with 24 teeth, 8 mm face width and a 5 mm D-shaft bore.",
  "Design a rigid shaft coupler from a 5 mm motor shaft to an 8 mm lead screw, 25 mm long with M3 set screws.",
  "Make a 20-tooth GT2 pulley for a 6 mm belt with a 5 mm D-shaft bore and two M3 set screws.",
  "Design a pillow block for a 608 bearing with M5 mounting slots.",
  "Make an M8 x 30 hex bolt.",
  "Make a 60 x 30 x 8 mm bar with a row of 4 M5 tapped holes 12 mm apart.",
  "Design a 3:1 helical gear pair, module 1.5, 20° helix.",
  "Make a GT2 belt drive with a 20-tooth driver and a 60-tooth driven pulley about 80 mm apart.",
];

function EmptyState() {
  const { templates, startFromTemplate, sendMessage, busy, health, userKey } = useForge();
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
          Describe a mechanical part. FORGE turns it into a validated parametric spec, builds real B-rep CAD geometry,
          measures it, checks manufacturability and exports verified STEP & STL.
        </p>
        <div className="mt-6"><PromptBox autoFocus large /></div>
        <div className="mt-3 space-y-1">
          {EXAMPLES.map((e) => (
            <button key={e} disabled={!!busy} onClick={() => sendMessage(e)}
              className="block w-full truncate rounded-lg px-3 py-1.5 text-left text-[12px] text-slate-500 hover:bg-white/[0.04] hover:text-slate-300 disabled:opacity-40">
              <span className="mr-2 text-[#ff6b2c]">→</span>{e}
            </button>
          ))}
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
                <div className="pointer-events-none absolute inset-0"><ViewportHud /><ComparePanel /><FeaLegend /></div>
              </>
            ) : <EmptyState />}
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
            <div className="flex h-10 shrink-0 items-center gap-0.5 border-b border-white/[0.06] px-1.5">
              {TABS.map((t) => (
                <button key={t.id} onClick={() => s.setRightTab(t.id)} aria-label={t.label} title={t.label}
                  className={clsx("flex h-7 flex-1 items-center justify-center gap-1 rounded-md px-1 text-[11.5px] font-medium transition",
                    s.rightTab === t.id ? "bg-white/[0.08] text-slate-100" : "text-slate-500 hover:text-slate-300")}>
                  <t.icon size={13} /><span className="hidden min-[400px]:inline">{t.label}</span>
                </button>
              ))}
            </div>
            <div className="min-h-0 flex-1">
              {s.rightTab === "assistant" && <Assistant />}
              {s.rightTab === "parameters" && <Parameters />}
              {s.rightTab === "features" && <FeatureTree />}
              {s.rightTab === "analysis" && <AnalysisPanel />}
              {s.rightTab === "simulate" && <SimulatePanel />}
              {s.rightTab === "manufacture" && <ManufacturePanel />}
            </div>
          </aside>
        </div>
      </div>
    </div>
  );
}
