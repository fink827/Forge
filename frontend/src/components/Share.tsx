"use client";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useEffect, useState } from "react";
import clsx from "clsx";
import { Boxes, Copy, Download, Eye, Loader2 } from "lucide-react";
import { api, baseHeaders } from "@/lib/api";
import { useForge } from "@/lib/store";
import type { SharedDesign } from "@/lib/types";
import ViewportHud from "./ViewportHud";
import { AnalysisPanel, FeatureTree, ManufacturePanel } from "./Panels";

const Viewport = dynamic(() => import("./Viewport"), { ssr: false });
const TABS = [{ id: "analysis", label: "Analysis" }, { id: "features", label: "Features" }, { id: "make", label: "Make" }] as const;

/** A shared design: one version of someone's project, to look at, measure and download.
 *  Nothing here can change it; "Open a copy" starts an independent design in the visitor's
 *  own workspace. */
export default function ShareView({ token: pageToken }: { token: string }) {
  // "_" is the desktop app's one static share page, served for every /s/<token>: take the token
  // from the address instead
  const [token] = useState(() => pageToken !== "_" || typeof window === "undefined" ? pageToken
    : decodeURIComponent(window.location.pathname.split("/").filter(Boolean).pop() || "_"));
  const build = useForge((s) => s.build);
  const [shared, setShared] = useState<SharedDesign | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<(typeof TABS)[number]["id"]>("analysis");
  const [busy, setBusy] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    useForge.setState({ project: null, build: null, rightTab: "analysis" });
    (async () => {
      try {
        const s = await api.shared(token);
        if (!live) return;
        setShared(s);
        const b = await api.build(s.spec);
        if (!live) return;
        useForge.setState({ build: b, hidden: {}, selection: null, measure: [] });
        useForge.getState().requestView("fit");
      } catch (e) {
        if (live) setError(e instanceof Error ? e.message : String(e));
      }
    })();
    return () => { live = false; };
  }, [token]);

  async function download(fmt: "step" | "stl") {
    if (!shared) return;
    setBusy(fmt);
    try {
      const res = await fetch(`/api/export/${fmt}`, { method: "POST", headers: { "Content-Type": "application/json", ...baseHeaders() },
                                                     body: JSON.stringify({ spec: shared.spec }) });
      if (!res.ok) throw new Error(`Export failed (${res.status})`);
      const name = /filename="([^"]+)"/.exec(res.headers.get("Content-Disposition") || "")?.[1] || `forge.${fmt}`;
      const url = URL.createObjectURL(await res.blob());
      const a = document.createElement("a");
      a.href = url; a.download = name; a.click();
      setTimeout(() => URL.revokeObjectURL(url), 2000);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
    setBusy(null);
  }

  async function openCopy() {
    if (!shared) return;
    setBusy("copy");
    await useForge.getState().startFromSpec(shared.spec, `${shared.name} (copy)`);
    window.location.href = "/";
  }

  // the workspace must not start from the shared design as if it were the visitor's own
  const leave = () => useForge.setState({ build: null, project: null });

  if (error && !build) {
    return (
      <div className="grid h-screen w-screen place-items-center bg-[#0b0d10] px-6 text-slate-200" data-testid="share-missing">
        <div className="max-w-md text-center">
          <div className="text-[15px] font-semibold text-slate-100">This design isn&apos;t available</div>
          <p className="mt-2 text-[13px] leading-relaxed text-slate-400">{error}</p>
          <Link href="/" onClick={leave} className="mt-4 inline-block rounded-lg bg-[#ff6b2c] px-3 py-2 text-[12.5px] font-semibold text-black hover:bg-[#ff8a50]">Open FORGE</Link>
        </div>
      </div>
    );
  }

  const btn = "flex h-8 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-md px-2 text-[12px] text-slate-300 ring-1 ring-white/10 hover:bg-white/5 disabled:opacity-40 sm:px-2.5";
  return (
    <div className="flex h-screen w-screen flex-col overflow-hidden bg-[#0b0d10] text-slate-200" data-testid="share-view">
      <header className="flex h-12 shrink-0 items-center gap-1.5 border-b border-white/[0.06] bg-[#0d1014] px-3">
        <Link href="/" onClick={leave} className="shrink-0 text-[13px] font-semibold tracking-[0.12em] text-slate-100 sm:tracking-[0.25em]">FORGE</Link>
        <span className="ml-1 min-w-0 truncate text-[13px] font-medium text-slate-100 sm:ml-2" data-testid="share-name">{shared?.name ?? "Loading…"}</span>
        {shared && <span className="shrink-0 rounded bg-white/5 px-1.5 py-0.5 font-mono text-[10px] text-slate-400">v{shared.version}</span>}
        <span className="hidden items-center gap-1 rounded-full bg-sky-500/10 px-2 py-0.5 text-[10.5px] text-sky-200 ring-1 ring-sky-500/20 sm:flex">
          <Eye size={11} />Shared design · read-only
        </span>
        <div className="flex-1" />
        <button disabled={!build || !!busy} onClick={() => download("step")} className={btn} data-testid="share-step">
          {busy === "step" ? <Loader2 size={13} className="animate-spin" /> : <Download size={13} className="hidden sm:block" />}STEP
        </button>
        <button disabled={!build || !!busy} onClick={() => download("stl")} className={btn} data-testid="share-stl">
          {busy === "stl" ? <Loader2 size={13} className="animate-spin" /> : <Download size={13} className="hidden sm:block" />}STL
        </button>
        <button disabled={!build || !!busy} onClick={openCopy} data-testid="share-copy"
          className="flex h-8 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-md bg-[#ff6b2c] px-2 text-[12px] font-semibold text-black hover:bg-[#ff7d45] disabled:opacity-40 sm:px-3">
          {busy === "copy" ? <Loader2 size={13} className="animate-spin" /> : <Copy size={13} />}<span>Open a copy<span className="hidden sm:inline"> in FORGE</span></span>
        </button>
      </header>
      <div className="flex min-h-0 flex-1 flex-col md:flex-row">
        <main className="relative min-h-[38vh] min-w-0 flex-1">
          {build ? (
            <>
              <div className="absolute inset-0"><Viewport /></div>
              <div className="pointer-events-none absolute inset-0"><ViewportHud /></div>
            </>
          ) : (
            <div className="absolute inset-0 grid place-items-center">
              <div className="flex items-center gap-3 rounded-xl bg-[#12161b] px-4 py-3 text-[13px] text-slate-300 ring-1 ring-white/10">
                <Boxes size={16} className="animate-pulse text-[#ff6b2c]" />Building the shared design…
              </div>
            </div>
          )}
        </main>
        <aside className="flex h-[52vh] w-full shrink-0 flex-col border-t border-white/[0.06] bg-[#0d1014] md:h-auto md:w-[340px] md:border-l md:border-t-0 xl:w-[392px]">
          <div className="flex h-10 shrink-0 items-center gap-0.5 border-b border-white/[0.06] px-1.5">
            {TABS.map((t) => (
              <button key={t.id} onClick={() => setTab(t.id)}
                className={clsx("flex h-7 flex-1 items-center justify-center rounded-md px-1 text-[11.5px] font-medium transition",
                  tab === t.id ? "bg-white/[0.08] text-slate-100" : "text-slate-500 hover:text-slate-300")}>{t.label}</button>
            ))}
          </div>
          <div className="min-h-0 flex-1">
            {tab === "analysis" && <AnalysisPanel />}
            {tab === "features" && <FeatureTree />}
            {tab === "make" && <ManufacturePanel />}
          </div>
          <p className="border-t border-white/[0.06] px-3 py-2 text-[10.5px] leading-snug text-slate-600">
            The geometry is rebuilt from the shared specification by the same CAD kernel, so every number here is measured, not a picture.
          </p>
        </aside>
      </div>
    </div>
  );
}
