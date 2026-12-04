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

/** Safari on an iPhone or iPad (iPadOS reports itself as a Mac with a touch screen): there an
 *  `<a rel="ar">` link to a USDZ file opens AR Quick Look. */
function canOpenAr(): boolean {
  if (typeof window === "undefined") return false;
  const a = document.createElement("a");
  if (a.relList?.supports?.("ar")) return true;
  const ua = navigator.userAgent;
  return /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
}

// AR Quick Look wants the link's only child to be an image: the button is drawn as one
const AR_BADGE = "data:image/svg+xml;utf8," + encodeURIComponent(
  '<svg xmlns="http://www.w3.org/2000/svg" width="112" height="32" viewBox="0 0 112 32">' +
  '<rect width="112" height="32" rx="6" fill="#0ea5e9"/>' +
  '<text x="56" y="21" text-anchor="middle" font-family="-apple-system,Helvetica,Arial,sans-serif" font-size="13" font-weight="600" fill="#fff">View in AR</text></svg>');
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
  const [ar, setAr] = useState(false);
  useEffect(() => setAr(canOpenAr()), []);
  // the shared version as USDZ at true size; `allowsContentScaling=0` keeps AR Quick Look at 1:1
  const usdzHref = shared ? `/api/share/${encodeURIComponent(token)}/${encodeURIComponent(
    (shared.name.replace(/[^A-Za-z0-9_-]+/g, "_").replace(/^_+|_+$/g, "") || "forge"))}.usdz` : null;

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
      <div className="grid h-screen w-screen place-items-center bg-ground px-6 text-slate-200" data-testid="share-missing">
        <div className="max-w-md text-center">
          <div className="text-[15px] font-semibold text-slate-100">This design isn&apos;t available</div>
          <p className="mt-2 text-[13px] leading-relaxed text-slate-400">{error}</p>
          <Link href="/" onClick={leave} className="mt-4 inline-block rounded-md bg-accent px-3 py-2 text-[13px] font-semibold text-on-accent hover:bg-accent-hover">Open FORGE</Link>
        </div>
      </div>
    );
  }

  const btn = "flex h-8 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-md px-2 text-[13px] text-slate-300 ring-1 ring-white/10 hover:bg-white/5 disabled:opacity-40 sm:px-2.5";
  return (
    <div className="flex h-screen w-screen flex-col overflow-hidden bg-ground text-slate-200" data-testid="share-view">
      <header className="flex h-12 shrink-0 items-center gap-1.5 border-b border-white/[0.06] bg-panel px-3">
        <Link href="/" onClick={leave} className="shrink-0 text-[14px] font-bold tracking-[0.04em] text-slate-50">FORGE</Link>
        <span className="ml-1 min-w-0 truncate text-[13px] font-medium text-slate-100 sm:ml-2" data-testid="share-name">{shared?.name ?? "Loading…"}</span>
        {shared && <span className="shrink-0 rounded bg-white/5 px-1.5 py-0.5 font-mono text-[11px] text-slate-400">v{shared.version}</span>}
        <span className="hidden items-center gap-1 rounded px-1.5 py-0.5 text-[11px] text-slate-400 ring-1 ring-white/10 sm:flex">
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
          className="flex h-8 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-md bg-accent px-2 text-[13px] font-semibold text-on-accent hover:bg-accent-hover disabled:bg-white/[0.07] disabled:text-slate-500 sm:px-3">
          {busy === "copy" ? <Loader2 size={13} className="animate-spin" /> : <Copy size={13} />}<span>Open a copy<span className="hidden sm:inline"> in FORGE</span></span>
        </button>
      </header>
      {usdzHref && ar && (
        <div className="flex shrink-0 items-center gap-3 border-b border-white/[0.06] bg-sky-500/[0.06] px-3 py-2" data-testid="share-ar-bar">
          <span className="min-w-0 flex-1 text-[13px] leading-snug text-slate-300">See it on your desk at its real size.</span>
          <a rel="ar" href={`${usdzHref}#allowsContentScaling=0`} data-testid="share-ar" className="shrink-0">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={AR_BADGE} alt="View in AR" width={112} height={32} />
          </a>
        </div>
      )}
      <div className="flex min-h-0 flex-1 flex-col md:flex-row">
        <main className="relative min-h-[38vh] min-w-0 flex-1">
          {build ? (
            <>
              <div className="absolute inset-0"><Viewport /></div>
              <div className="pointer-events-none absolute inset-0"><ViewportHud /></div>
            </>
          ) : (
            <div className="absolute inset-0 grid place-items-center">
              <div className="flex items-center gap-3 rounded-lg bg-raised px-4 py-3 text-[13px] text-slate-300 ring-1 ring-white/10">
                <Boxes size={16} className="animate-pulse text-accent" />Building the shared design…
              </div>
            </div>
          )}
        </main>
        <aside className="flex h-[52vh] w-full shrink-0 flex-col border-t border-white/[0.06] bg-panel md:h-auto md:w-[340px] md:border-l md:border-t-0 xl:w-[392px]">
          <div className="flex h-10 shrink-0 items-stretch border-b border-white/[0.06] px-1.5">
            {TABS.map((t) => (
              <button key={t.id} onClick={() => setTab(t.id)}
                className={clsx("relative flex flex-1 items-center justify-center px-1 text-[12px] font-medium transition-colors",
                  tab === t.id ? "text-slate-50" : "text-slate-500 hover:text-slate-200")}>
                {t.label}
                {tab === t.id && <i aria-hidden className="absolute inset-x-1 -bottom-px h-0.5 bg-accent" />}
              </button>
            ))}
          </div>
          <div className="min-h-0 flex-1">
            {tab === "analysis" && <AnalysisPanel />}
            {tab === "features" && <FeatureTree />}
            {tab === "make" && <ManufacturePanel />}
          </div>
          {usdzHref && !ar && (
            <p className="border-t border-white/[0.06] px-3 py-2 text-[12px] leading-snug text-slate-400" data-testid="share-ar-hint">
              Open this link on an iPhone or iPad to place the part on your desk at true size in AR, or{" "}
              <a href={usdzHref} download className="text-sky-300 underline-offset-2 hover:underline" data-testid="share-usdz">download it as USDZ</a>.
            </p>
          )}
          <p className="border-t border-white/[0.06] px-3 py-2 text-[11px] leading-snug text-slate-600">
            The geometry is rebuilt from the shared specification by the same CAD kernel, so every number here is measured, not a picture.
          </p>
        </aside>
      </div>
    </div>
  );
}
