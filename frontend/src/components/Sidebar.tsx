"use client";
import { Bookmark, Clock, Cog, FolderOpen, GitCompare, History, LayoutTemplate, Plus, RotateCcw, Trash2 } from "lucide-react";
import clsx from "clsx";
import { useForge, type SidebarSection } from "@/lib/store";
import { TemplateIcon } from "./TemplateIcon";
import ApiKeySettings from "./ApiKeySettings";
import Thumb from "./Thumb";

function ago(t: number) {
  const s = Date.now() / 1000 - t;
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  return `${Math.floor(s / 86400)}d ago`;
}

const SOURCE_LABEL: Record<string, string> = { llm: "AI", rules: "Parser", manual: "Edit", template: "Template", restore: "Restore", import: "Import", fix: "Review" };

export function Logo() {
  return (
    <div className="flex items-center gap-2 px-1">
      <svg width="22" height="22" viewBox="0 0 32 32" aria-hidden>
        <defs><linearGradient id="fg" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stopColor="#ffb17a" /><stop offset="1" stopColor="#ff5a1f" /></linearGradient></defs>
        <path d="M6 4h20l-4 7H13l-1.5 4H20l-3.5 6H9.2L7 28H3z" fill="url(#fg)" />
      </svg>
      <span className="text-[15px] font-semibold tracking-[0.18em] text-slate-100">FORGE</span>
    </div>
  );
}

export default function Sidebar() {
  const s = useForge();
  const nav: { id: SidebarSection; label: string; icon: typeof FolderOpen }[] = [
    { id: "projects", label: "Projects", icon: FolderOpen },
    { id: "history", label: "Design History", icon: History },
    { id: "components", label: "Saved Components", icon: Bookmark },
    { id: "templates", label: "Templates", icon: LayoutTemplate },
    { id: "settings", label: "Settings", icon: Cog },
  ];
  const versions = s.project ? [...s.project.versions].sort((a, b) => b.number - a.number) : [];
  // A project whose only request was refused has no design: it isn't listed unless it is the one open
  // (judge-pass log #11; the conversation is still kept)
  const projects = s.projects.filter((p) => p.versions > 0 || p.id === s.project?.id);

  return (
    <aside className="flex h-full w-64 shrink-0 flex-col border-r border-white/[0.06] bg-[#0d1014]"
      onClick={(e) => { if ((e.target as HTMLElement).closest("[data-closes-drawer]")) s.setDrawer(false); }}>
      <div className="flex h-12 items-center border-b border-white/[0.06] px-3"><Logo /></div>
      <div className="p-2">
        <button data-closes-drawer onClick={s.newDesign}
          className="flex w-full items-center justify-center gap-2 rounded-lg bg-white/[0.06] py-2 text-[12px] font-medium text-slate-100 ring-1 ring-white/10 transition hover:bg-white/10">
          <Plus size={14} />New Design
        </button>
      </div>
      <nav className="px-2">
        {nav.map((n) => (
          <button key={n.id} onClick={() => s.setSidebar(n.id)}
            className={clsx("flex w-full items-center gap-2.5 rounded-md px-2.5 py-1.5 text-[12.5px]",
              s.sidebar === n.id ? "bg-white/[0.07] text-slate-100" : "text-slate-400 hover:bg-white/[0.04] hover:text-slate-200")}>
            <n.icon size={14} />{n.label}
            {n.id === "history" && s.project && <span className="ml-auto font-mono text-[10px] text-slate-500">{s.project.versions.length}</span>}
            {n.id === "projects" && <span className="ml-auto font-mono text-[10px] text-slate-500">{projects.length}</span>}
          </button>
        ))}
      </nav>
      <div className="mx-3 my-2 h-px bg-white/[0.06]" />
      <div className="min-h-0 flex-1 overflow-y-auto px-2 pb-3">
        {s.sidebar === "projects" && (
          <div className="space-y-0.5">
            {projects.length === 0 && <p className="px-2 py-3 text-[12px] text-slate-500">No projects yet — describe a part to start one.</p>}
            {projects.map((p) => (
              <div key={p.id} className={clsx("group flex items-center gap-2 rounded-md px-2 py-1.5",
                s.project?.id === p.id ? "bg-[#ff6b2c]/10 ring-1 ring-[#ff6b2c]/25" : "hover:bg-white/[0.04]")}>
                <button data-closes-drawer className="flex min-w-0 flex-1 items-center gap-2.5 text-left" onClick={() => s.openProject(p.id)}>
                  <Thumb cacheKey={p.head_version_id && `p:${p.id}:${p.head_version_id}`} projectId={p.id} versionId={p.head_version_id} template={p.template || ""} />
                  <div className="min-w-0">
                    <div className="truncate text-[12.5px] text-slate-200">{p.name}</div>
                    <div className="text-[10.5px] text-slate-500">
                      {p.summary ? `${p.summary.mass_g.toFixed(1)} g · ` : ""}{p.versions} ver · {ago(p.updated_at)}
                    </div>
                  </div>
                </button>
                <button title="Delete project" onClick={() => confirm(`Delete “${p.name}”? This removes all its versions.`) && s.deleteProject(p.id)}
                  className="text-slate-600 hover:text-red-400 lg:hidden lg:group-hover:block"><Trash2 size={13} /></button>
              </div>
            ))}
          </div>
        )}

        {s.sidebar === "history" && (
          <div className="relative space-y-0.5">
            {!s.project && <p className="px-2 py-3 text-[12px] text-slate-500">Open a project to see its version history.</p>}
            {versions.map((v) => {
              const isHead = v.id === s.project?.head_version_id;
              return (
                <div key={v.id} className={clsx("group rounded-md px-2 py-1.5", isHead ? "bg-white/[0.07]" : "hover:bg-white/[0.04]")}>
                  <button onClick={() => s.setHead(v.id)} className="w-full text-left">
                    <div className="flex items-center gap-2">
                      <span className={clsx("h-1.5 w-1.5 rounded-full", isHead ? "bg-[#ff6b2c]" : "bg-slate-600")} />
                      <span className="font-mono text-[11px] text-slate-400">v{v.number}</span>
                      <span className="rounded bg-white/5 px-1 text-[9.5px] uppercase tracking-wide text-slate-500">{SOURCE_LABEL[v.source] || v.source}</span>
                      <span className="ml-auto text-[10px] text-slate-600">{ago(v.created_at)}</span>
                    </div>
                    <div className="mt-0.5 line-clamp-2 pl-3.5 text-[11.5px] text-slate-300">{v.message}</div>
                    {v.summary && <div className="pl-3.5 font-mono text-[10px] text-slate-500">{(v.summary.volume_mm3 / 1000).toFixed(2)} cm³ · {v.summary.mass_g.toFixed(1)} g</div>}
                  </button>
                  {!isHead && (
                    <div className="mt-1 flex gap-3 pl-3.5 lg:opacity-60 lg:group-hover:opacity-100 lg:group-focus-within:opacity-100">
                      <button onClick={() => s.startCompare(v.id)} className="flex items-center gap-1 text-[10.5px] text-sky-300 hover:underline">
                        <GitCompare size={10} />Compare with current
                      </button>
                      <button onClick={() => s.restore(v.id)} className="flex items-center gap-1 text-[10.5px] text-[#ff8a50] hover:underline">
                        <RotateCcw size={10} />Restore
                      </button>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}

        {s.sidebar === "components" && (
          <div className="space-y-0.5">
            {s.components.length === 0 && <p className="px-2 py-3 text-[12px] text-slate-500">Save a design with “Save component” to reuse it here.</p>}
            {s.components.map((c) => (
              <div key={c.id} className="group flex items-center gap-2 rounded-md px-2 py-1.5 hover:bg-white/[0.04]">
                <button data-closes-drawer className="flex min-w-0 flex-1 items-center gap-2.5 text-left" onClick={() => s.startFromSpec(c.spec, c.name)}>
                  <Thumb cacheKey={`c:${c.id}`} spec={c.spec} template={c.spec.template} />
                  <div className="min-w-0">
                    <div className="truncate text-[12.5px] text-slate-200">{c.name}</div>
                    <div className="text-[10.5px] text-slate-500">{c.summary ? `${c.summary.material} · ${c.summary.mass_g.toFixed(1)} g` : c.spec.template}</div>
                  </div>
                </button>
                <button title="Remove" onClick={() => s.deleteComponent(c.id)} className="text-slate-600 hover:text-red-400 lg:hidden lg:group-hover:block"><Trash2 size={13} /></button>
              </div>
            ))}
          </div>
        )}

        {s.sidebar === "templates" && (
          <div className="space-y-1">
            {s.templates.map((t) => (
              <button data-closes-drawer key={t.id} onClick={() => s.startFromTemplate(t.id)} disabled={!!s.busy}
                className="flex w-full items-start gap-2.5 rounded-md px-2 py-2 text-left hover:bg-white/[0.04] disabled:opacity-50">
                <TemplateIcon id={t.id} size={16} className="mt-0.5 shrink-0 text-[#ff8a50]" />
                <div className="min-w-0">
                  <div className="text-[12.5px] text-slate-200">{t.name}</div>
                  <div className="line-clamp-2 text-[11px] text-slate-500">{t.description}</div>
                </div>
              </button>
            ))}
          </div>
        )}

        {s.sidebar === "settings" && (
          <div className="space-y-3 px-1.5 text-[12px]">
            <div>
              <div className="mb-1 text-[10.5px] font-semibold uppercase tracking-wider text-slate-500">AI interpreter (Claude)</div>
              <ApiKeySettings />
            </div>
            <div>
              <div className="mb-1 text-[10.5px] font-semibold uppercase tracking-wider text-slate-500">CAD kernel</div>
              <p className="text-slate-300">{s.health?.kernel} · CadQuery {s.health?.cadquery}</p>
              <p className="text-slate-500">Status: {s.health?.cad}</p>
            </div>
            <div>
              <div className="mb-1 text-[10.5px] font-semibold uppercase tracking-wider text-slate-500">Display units</div>
              <div className="flex gap-1">
                {(["mm", "in"] as const).map((u) => (
                  <button key={u} onClick={() => s.setUnits(u)} className={clsx("rounded px-2.5 py-1", s.units === u ? "bg-white/10 text-slate-100" : "text-slate-500 hover:bg-white/5")}>{u}</button>
                ))}
              </div>
              <p className="mt-1 text-[11px] text-slate-500">Designs are stored in millimetres; inches are a display conversion.</p>
            </div>
            <div>
              <div className="mb-1 text-[10.5px] font-semibold uppercase tracking-wider text-slate-500">Shortcuts</div>
              <ul className="space-y-0.5 text-slate-400">
                <li><kbd className="font-mono text-slate-300">⌘Z / ⌘⇧Z</kbd> undo / redo version</li>
                <li><kbd className="font-mono text-slate-300">O S M</kbd> orbit / select / measure</li>
                <li><kbd className="font-mono text-slate-300">F</kbd> fit view · <kbd className="font-mono text-slate-300">1–4</kbd> iso/front/top/right</li>
              </ul>
            </div>
          </div>
        )}
      </div>
      <div className="flex items-center gap-2 border-t border-white/[0.06] px-3 py-2 text-[10.5px] text-slate-500">
        <span className={clsx("h-1.5 w-1.5 rounded-full", s.health?.cad === "ok" ? "bg-emerald-500" : "bg-red-500")} />
        {s.health ? `Kernel ready · ${s.userKey ? "Claude (your key)" : s.health.llm.configured ? "Claude (server)" : "offline parser"}` : "Connecting…"}
        <Clock size={11} className="ml-auto opacity-0" />
      </div>
    </aside>
  );
}
