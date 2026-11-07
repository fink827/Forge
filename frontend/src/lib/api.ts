import type { Build, FeaLoad, FeaResult, Health, OptimizeResult, Material, Message, Project, ProjectSummary, SavedComponent, Spec, TemplateDef, Version, Views } from "./types";

export class ApiError extends Error {
  constructor(message: string, public errors: string[] = [], public status = 0) { super(message); }
}

// ---- per-browser identity & optional bring-your-own-key
// The workspace id is an anonymous random id (not authentication) that keeps visitors of a
// public deployment from seeing each other's projects.
let userKey: string | null = null;
export function setUserKey(k: string | null) { userKey = k && k.trim() ? k.trim() : null; }

function clientId(): string {
  try {
    let id = localStorage.getItem("forge.client");
    if (!id) {
      id = crypto.randomUUID();
      localStorage.setItem("forge.client", id);
    }
    return id;
  } catch {
    return "local";
  }
}

export function baseHeaders(withKey = false): Record<string, string> {
  const h: Record<string, string> = {};
  const id = clientId();
  if (id !== "local") h["X-Forge-Client"] = id;
  if (withKey && userKey) h["X-Anthropic-Key"] = userKey;
  return h;
}

async function req<T>(path: string, init?: RequestInit, withKey = false): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`/api${path}`, { ...init, headers: { "Content-Type": "application/json", ...baseHeaders(withKey), ...(init?.headers || {}) } });
  } catch {
    throw new ApiError("Cannot reach the FORGE backend. Is it running on port 8000?");
  }
  if (!res.ok) {
    let body: { error?: string; errors?: string[]; detail?: unknown } = {};
    try { body = await res.json(); } catch { /* not json */ }
    const detail = Array.isArray(body.detail) ? body.detail.map((d: { msg?: string }) => d.msg).join("; ") : (body.detail as string | undefined);
    throw new ApiError(body.error || detail || `Request failed (${res.status})`, body.errors || [], res.status);
  }
  return res.json() as Promise<T>;
}

async function text(path: string, init?: RequestInit): Promise<string> {
  const res = await fetch(`/api${path}`, { ...init, headers: { "Content-Type": "application/json", ...baseHeaders() } });
  if (!res.ok) throw new ApiError(`Request failed (${res.status})`, [], res.status);
  return res.text();
}

const post = <T>(path: string, body?: unknown, withKey = false) =>
  req<T>(path, { method: "POST", body: JSON.stringify(body ?? {}) }, withKey);

export const api = {
  health: () => req<Health>("/health"),
  templates: () => req<TemplateDef[]>("/templates"),
  materials: () => req<Material[]>("/materials"),
  build: (spec: Spec) => post<Build>("/build", { spec }),
  validate: (spec: Spec) => post<{ ok: boolean; errors?: string[] }>("/validate", { spec }),
  drawing: (spec: Spec) => post<Views>("/drawing", { spec }),
  note: (pid: string, content: string) => post<{ project: Project; reply: Message }>(`/projects/${pid}/notes`, { content, kind: "fea" }),
  feaSuggest: (spec: Spec) => post<{ component: string; fixtures: number[]; load_faces: number[]; direction: [number, number, number] | "normal"; description: string }>("/fea/suggest", { spec }),
  optimize: (body: { spec: Spec; load_n: number; target_sf: number; param?: string; max_deflection_mm?: number }) => post<OptimizeResult>("/optimize", body),
  fea: (body: { spec: Spec; component?: string; fixtures: number[]; loads: FeaLoad[]; quality: string;
                 project_id?: string; version_id?: string; description?: string }) =>
    post<FeaResult>("/fea", body),
  projects: () => req<ProjectSummary[]>("/projects"),
  project: (id: string) => req<Project>(`/projects/${id}`),
  createProject: (body: { name?: string; template?: string; spec?: Spec }) =>
    post<{ project: Project; build: Build | null }>("/projects", body),
  rename: (id: string, name: string) => req<Project>(`/projects/${id}`, { method: "PATCH", body: JSON.stringify({ name }) }),
  deleteProject: (id: string) => req<{ ok: boolean }>(`/projects/${id}`, { method: "DELETE" }),
  projectBuild: (id: string, versionId?: string) =>
    req<{ build: Build | null; version?: Version }>(`/projects/${id}/build${versionId ? `?version_id=${versionId}` : ""}`),
  newVersion: (id: string, spec: Spec, message: string) =>
    post<{ project: Project; version: Version; build: Build }>(`/projects/${id}/versions`, { spec, message, source: "manual" }),
  setHead: (id: string, versionId: string) =>
    post<{ project: Project; version: Version; build: Build }>(`/projects/${id}/head`, { version_id: versionId }),
  restore: (id: string, versionId: string) =>
    post<{ project: Project; version: Version; build: Build }>(`/projects/${id}/restore/${versionId}`),
  chat: (id: string, message: string) =>
    post<{ project: Project; reply: Message; build: Build | null; version: Version | null }>(`/projects/${id}/chat`, { message }, true),
  checkKey: () => post<{ ok: boolean; model?: string; error?: string }>("/llm/check", {}, true),
  components: () => req<SavedComponent[]>("/components"),
  saveComponent: (name: string, spec: Spec) => post<SavedComponent>("/components", { name, spec }),
  deleteComponent: (id: string) => req<{ ok: boolean }>(`/components/${id}`, { method: "DELETE" }),
  /** Kernel-rendered isometric hidden-line SVG (cached server-side by spec hash). */
  projectThumbnail: (pid: string, versionId: string) => text(`/projects/${pid}/thumbnail?version_id=${versionId}`),
  specThumbnail: (spec: Spec) => text("/thumbnail", { method: "POST", body: JSON.stringify({ spec }) }),
  exportUrl: (pid: string, vid: string, fmt: string, component?: string) =>
    `/api/projects/${pid}/versions/${vid}/export/${fmt}${component ? `?component=${encodeURIComponent(component)}` : ""}`,
};

export function decodeF32(b64: string): Float32Array {
  const bin = atob(b64); const buf = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i);
  return new Float32Array(buf.buffer);
}
export function decodeU32(b64: string): Uint32Array {
  const bin = atob(b64); const buf = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i);
  return new Uint32Array(buf.buffer);
}
