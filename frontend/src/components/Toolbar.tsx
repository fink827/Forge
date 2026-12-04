"use client";
import { Bookmark, Check, ChevronDown, Copy, Download, Link2, Menu, FileBox, FileJson, FileText, Loader2, Redo2, Ruler, Table, Undo2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import clsx from "clsx";
import { api, baseHeaders } from "@/lib/api";
import { useForge } from "@/lib/store";

interface Verification { ok: boolean; format: string; volume_error_pct?: number; watertight?: boolean; reimported_solids?: number; triangles?: number; components?: number; bytes: number;
  checks?: { flat_length_mm: number; flat_width_mm: number; holes: number; bend_lines: number } }

export default function Toolbar() {
  const { project, build, rename, undo, redo, units, setUnits, saveComponent, busy, setDrawer } = useForge();
  const [name, setName] = useState(project?.name || "");
  const [open, setOpen] = useState(false);
  const [exporting, setExporting] = useState<string | null>(null);
  const [verified, setVerified] = useState<Verification | null>(null);
  const [exportErr, setExportErr] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [share, setShare] = useState<{ open: boolean; url: string | null; version: number | null; copied: boolean; error: string | null }>(
    { open: false, url: null, version: null, copied: false, error: null });
  const shareBox = useRef<HTMLDivElement>(null);
  const menu = useRef<HTMLDivElement>(null);
  useEffect(() => setShare({ open: false, url: null, version: null, copied: false, error: null }), [project?.id]);
  useEffect(() => setName(project?.name || ""), [project?.name]);
  useEffect(() => {
    const h = (e: MouseEvent) => {
      if (menu.current && !menu.current.contains(e.target as Node)) setOpen(false);
      if (shareBox.current && !shareBox.current.contains(e.target as Node)) setShare((s) => ({ ...s, open: false }));
    };
    window.addEventListener("mousedown", h);
    return () => window.removeEventListener("mousedown", h);
  }, []);

  const vs = project ? [...project.versions].sort((a, b) => a.number - b.number) : [];
  const hi = vs.findIndex((v) => v.id === project?.head_version_id);
  const head = hi >= 0 ? vs[hi] : null;

  async function doShare() {
    if (!project) return;
    try {
      const s = await api.shareProject(project.id);
      const url = `${window.location.origin}/s/${s.token}`;
      let copied = false;
      try { await navigator.clipboard.writeText(url); copied = true; } catch { /* no clipboard permission: the link is shown to copy by hand */ }
      setShare({ open: true, url, version: s.version, copied, error: null });
    } catch (e) {
      setShare({ open: true, url: null, version: null, copied: false, error: e instanceof Error ? e.message : String(e) });
    }
  }
  async function stopSharing() {
    if (!project) return;
    await api.stopSharing(project.id).catch(() => null);
    setShare({ open: false, url: null, version: null, copied: false, error: null });
  }

  async function doExport(fmt: string, component?: string) {
    if (!project || !head) return;
    setExporting(fmt + (component || "")); setExportErr(null); setVerified(null);
    try {
      const res = await fetch(api.exportUrl(project.id, head.id, fmt, component), { headers: baseHeaders() });
      if (!res.ok) {
        const b = await res.json().catch(() => ({}));
        throw new Error(b.error || `Export failed (${res.status})`);
      }
      const v = res.headers.get("X-Forge-Verification");
      if (v) setVerified(JSON.parse(v));
      const blob = await res.blob();
      const cd = res.headers.get("Content-Disposition") || "";
      const fname = /filename="([^"]+)"/.exec(cd)?.[1] || `forge.${fmt}`;
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = fname; a.click();
      setTimeout(() => URL.revokeObjectURL(url), 2000);
    } catch (e) {
      setExportErr(e instanceof Error ? e.message : String(e));
    }
    setExporting(null);
  }

  const items = [
    { fmt: "step", label: "STEP (AP214)", sub: `CAD interchange · ${(build?.components.length ?? 1) > 1 ? "assembly" : "solid"}`, icon: FileBox },
    { fmt: "stl", label: "STL", sub: "3D printing · binary mesh", icon: FileBox },
    { fmt: "3mf", label: "3MF", sub: "Modern slicers", icon: FileBox },
    { fmt: "usdz", label: "USDZ (AR)", sub: "True size · AR Quick Look on iPhone/iPad", icon: FileBox },
    ...(build?.flat_pattern ? [{ fmt: "dxf", label: "DXF flat pattern", sub: "Laser / waterjet cutting · bend line", icon: FileBox }] : []),
    { fmt: "pdf", label: "PDF summary", sub: "Drawings, checks, BOM", icon: FileText },
    { fmt: "bom", label: "Bill of materials", sub: "CSV", icon: Table },
    { fmt: "json", label: "Design spec", sub: "Editable FORGE JSON", icon: FileJson },
  ];

  return (
    <header className="flex h-12 shrink-0 items-center gap-1 border-b border-white/[0.06] bg-panel px-2 sm:gap-3 sm:px-3">
      <button aria-label="Open menu" onClick={() => setDrawer(true)}
        className="grid h-8 w-8 place-items-center rounded-md text-slate-300 hover:bg-white/5 lg:hidden"><Menu size={16} /></button>
      <div className="flex min-w-0 items-center gap-2">
        {project ? (
          <input value={name} onChange={(e) => setName(e.target.value)} aria-label="Design name" maxLength={120}
            onBlur={() => (name.trim() ? name !== project.name && rename(name) : setName(project.name))}
            onKeyDown={(e) => e.key === "Enter" && (e.target as HTMLInputElement).blur()}
            className="w-24 min-w-0 truncate rounded-md bg-transparent px-2 py-1 text-[13px] font-medium sm:w-36 md:w-64 text-slate-100 outline-none hover:bg-white/5 focus:bg-white/5 focus:ring-1 focus:ring-white/10" />
        ) : <span className="whitespace-nowrap px-2 text-[13px] text-slate-500">New design</span>}
        {head && <span className="shrink-0 rounded bg-white/5 px-1.5 py-0.5 font-mono text-[11px] text-slate-400">v{head.number}</span>}
        {project && <span className="hidden text-[12px] text-slate-600 xl:inline">Autosaved</span>}
      </div>

      <div className="flex shrink-0 items-center gap-0.5 sm:ml-2">
        <button title="Undo (⌘Z)" disabled={hi <= 0 || !!busy} onClick={undo}
          className="grid h-8 w-7 place-items-center rounded-md text-slate-400 hover:bg-white/5 hover:text-slate-100 disabled:opacity-30 sm:w-8"><Undo2 size={15} /></button>
        <button title="Redo (⌘⇧Z)" disabled={hi < 0 || hi >= vs.length - 1 || !!busy} onClick={redo}
          className="grid h-8 w-7 place-items-center rounded-md text-slate-400 hover:bg-white/5 hover:text-slate-100 disabled:opacity-30 sm:w-8"><Redo2 size={15} /></button>
      </div>

      <div className="flex-1" />

      {busy && <div className="flex items-center gap-2 text-[12px] text-slate-400"><Loader2 size={13} className="animate-spin text-accent" /><span className="hidden md:inline">{busy.label}</span></div>}

      <div className="hidden items-center rounded-md bg-white/[0.04] p-0.5 ring-1 ring-white/[0.06] sm:flex" title="Display units (specs are stored in mm)">
        <Ruler size={12} className="mx-1.5 text-slate-500" />
        {(["mm", "in"] as const).map((u) => (
          <button key={u} onClick={() => setUnits(u)}
            className={clsx("rounded px-2 py-1 text-[12px] font-medium", units === u ? "bg-white/10 text-slate-100" : "text-slate-500 hover:text-slate-300")}>{u}</button>
        ))}
      </div>

      <button disabled={!build} onClick={async () => { await saveComponent(); setSaved(true); setTimeout(() => setSaved(false), 1800); }}
        className="flex h-8 items-center gap-1.5 rounded-md px-2.5 text-[13px] text-slate-300 ring-1 ring-white/10 hover:bg-white/5 disabled:opacity-40">
        <Bookmark size={13} className={saved ? "fill-accent text-accent" : ""} /><span className="hidden md:inline">{saved ? "Saved" : "Save component"}</span>
      </button>

      <div className="relative" ref={shareBox}>
        <button disabled={!head || !!busy} onClick={doShare} data-testid="share-button" title="Make a read-only link to this version"
          className="flex h-8 items-center gap-1.5 rounded-md px-2.5 text-[13px] text-slate-300 ring-1 ring-white/10 hover:bg-white/5 disabled:opacity-40">
          <Link2 size={13} /><span className="hidden md:inline">Share</span>
        </button>
        {share.open && (
          <div className="fixed inset-x-2 top-14 z-50 rounded-lg border border-white/10 bg-raised p-3 text-[13px] shadow-2xl sm:absolute sm:inset-x-auto sm:right-0 sm:top-10 sm:w-[22rem]" data-testid="share-popover">
            {share.error ? <div className="text-red-300">{share.error}</div> : (
              <>
                <div className="font-medium text-slate-100">Read-only link to version {share.version}</div>
                <div className="mt-1.5 flex items-center gap-1.5">
                  <input readOnly value={share.url ?? ""} data-testid="share-link" onFocus={(e) => e.target.select()}
                    className="min-w-0 flex-1 rounded-md bg-white/[0.04] px-2 py-1.5 font-mono text-[12px] text-slate-200 ring-1 ring-white/10 focus:outline-none" />
                  <button title="Copy the link" onClick={async () => { try { await navigator.clipboard.writeText(share.url ?? ""); setShare((s) => ({ ...s, copied: true })); } catch { /* ignore */ } }}
                    className="grid h-7 w-7 place-items-center rounded-md text-slate-300 ring-1 ring-white/10 hover:bg-white/5">
                    {share.copied ? <Check size={13} className="text-emerald-400" /> : <Copy size={13} />}
                  </button>
                </div>
                <p className="mt-1.5 text-[12px] leading-snug text-slate-500">
                  Anyone with the link can view this version, measure it and download it. They can&apos;t change it, and they see nothing
                  else of your workspace. Later edits don&apos;t show through the link: share again for a newer version.
                </p>
                <button onClick={stopSharing} data-testid="share-stop" className="mt-2 text-[12px] text-red-300/90 hover:text-red-200">Stop sharing this design</button>
              </>
            )}
          </div>
        )}
      </div>

      <div className="relative" ref={menu}>
        <button disabled={!head} onClick={() => setOpen(!open)}
          className="flex h-8 items-center gap-1.5 rounded-md bg-accent px-3 text-[13px] font-semibold text-on-accent hover:bg-accent-hover disabled:bg-white/[0.07] disabled:text-slate-500">
          {exporting ? <Loader2 size={13} className="animate-spin" /> : <Download size={13} />}Export<ChevronDown size={13} />
        </button>
        {open && (
          <div className="absolute right-0 top-10 z-50 w-[min(18rem,calc(100vw-1rem))] rounded-lg border border-white/10 bg-raised p-1.5 shadow-2xl">
            {items.map((it) => (
              <button key={it.fmt} onClick={() => doExport(it.fmt)} disabled={!!exporting}
                className="flex w-full items-center gap-3 rounded-lg px-2.5 py-2 text-left hover:bg-white/5 disabled:opacity-50">
                <it.icon size={15} className="text-slate-400" />
                <div className="flex-1"><div className="text-[13px] font-medium text-slate-100">{it.label}</div><div className="text-[12px] text-slate-500">{it.sub}</div></div>
                {exporting === it.fmt && <Loader2 size={13} className="animate-spin text-slate-400" />}
              </button>
            ))}
            {build && build.components.length > 1 && (
              <div className="mt-1 border-t border-white/5 px-2.5 pt-2 text-[12px] text-slate-500">
                Per-component STL:
                <div className="mt-1 flex flex-wrap gap-1">
                  {build.components.map((c) => (
                    <button key={c.name} onClick={() => doExport("stl", c.name)} className="rounded bg-white/5 px-2 py-1 text-slate-300 hover:bg-white/10">{c.name}</button>
                  ))}
                </div>
              </div>
            )}
            {(verified || exportErr) && (
              <div className={clsx("mt-1.5 rounded-lg px-2.5 py-2 text-[12px]", exportErr ? "bg-red-500/10 text-red-300" : verified?.ok ? "bg-emerald-500/10 text-emerald-300" : "bg-amber-500/10 text-amber-300")}>
                {exportErr ? exportErr : verified && (
                  <>
                    <div className="flex items-center gap-1 font-semibold">{verified.ok && <Check size={12} className="shrink-0" />}{verified.ok ? "Verified" : "Verification failed"} — {verified.format.toUpperCase()} · {(verified.bytes / 1024).toFixed(0)} KB</div>
                    <div className="mt-0.5 font-mono text-[11px] opacity-80">
                      {verified.format === "step" && `re-imported ${verified.reimported_solids} solid(s), volume Δ ${verified.volume_error_pct?.toExponential(1)} %`}
                      {verified.format === "stl" && `${verified.triangles?.toLocaleString()} tris, ${verified.watertight ? "watertight" : "OPEN"}, volume Δ ${verified.volume_error_pct?.toFixed(3)} %`}
                      {verified.format === "3mf" && `${verified.triangles?.toLocaleString()} tris`}
                      {verified.format === "usdz" && `read back: ${verified.triangles?.toLocaleString()} tris, ${verified.components} mesh(es), metres, volume Δ ${verified.volume_error_pct?.toFixed(3)} %`}
                      {verified.format === "dxf" && verified.checks && `read back: ${verified.checks.flat_length_mm.toFixed(2)} × ${verified.checks.flat_width_mm.toFixed(2)} mm, ${verified.checks.holes} holes, ${verified.checks.bend_lines} bend line`}
                    </div>
                  </>
                )}
              </div>
            )}
          </div>
        )}
      </div>
    </header>
  );
}
