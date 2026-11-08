"""FORGE HTTP API (FastAPI)."""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
from contextlib import asynccontextmanager
from typing import Any

import re as _re
import time as _time
from collections import defaultdict, deque

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response, StreamingResponse
from pydantic import BaseModel, Field

from . import ai, db
from .engine import DesignError
from .materials import MATERIALS
from .report import bom_csv, pdf_report
from .spec import DesignSpec, default_spec, resolve, spec_hash
from .templates import TEMPLATES
from .worker import POOL, TIMEOUT_S, CadTimeout

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("forge.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init()
    await asyncio.to_thread(POOL.warm)
    log.info("CAD workers warm. LLM: %s", ai.llm_config())
    yield
    POOL.shutdown()


app = FastAPI(title="FORGE API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.environ.get("FORGE_CORS_ORIGINS",
                                                     "http://localhost:3000,http://127.0.0.1:3000").split(",")],
    allow_methods=["*"], allow_headers=["*"], expose_headers=["X-Forge-Verification", "Content-Disposition"],
)


# ----------------------------------------------------------------------------- public-hosting guards
_CLIENT_RE = _re.compile(r"^[A-Za-z0-9-]{16,64}$")
MAX_PROJECTS = int(os.environ.get("FORGE_MAX_PROJECTS", "200"))


def client_id(x_forge_client: str | None = Header(default=None)) -> str:
    """Anonymous per-browser workspace id. Not authentication — it keeps visitors of a public
    demo from seeing each other's projects. Requests without it use the shared 'local' space."""
    if not x_forge_client:
        return "local"
    if not _CLIENT_RE.match(x_forge_client):
        raise HTTPException(400, "Malformed workspace id.")
    return x_forge_client


_RATE = {"ai": int(os.environ.get("FORGE_RATE_AI", "20")),
         "cad": int(os.environ.get("FORGE_RATE_CAD", "120"))}
_hits: dict[tuple[str, str], deque] = defaultdict(deque)
# Number of reverse proxies that APPEND to X-Forwarded-For in front of this backend. The client
# is the entry that the outermost trusted proxy appended, i.e. the N-th from the right; anything
# to its left is client-supplied and spoofable. 0 = ignore the header, use the socket peer.
TRUSTED_PROXIES = int(os.environ.get("FORGE_TRUSTED_PROXIES", "1"))


def client_ip(request: Request) -> str:
    peer = request.client.host if request.client else "?"
    if TRUSTED_PROXIES <= 0:
        return peer
    hops = [h.strip() for h in request.headers.get("x-forwarded-for", "").split(",") if h.strip()]
    if not hops:
        return peer
    return hops[-TRUSTED_PROXIES] if len(hops) >= TRUSTED_PROXIES else hops[0]


def _bucket(method: str, path: str) -> str | None:
    if path.endswith("/chat") or path in ("/api/interpret", "/api/llm/check"):
        return "ai"
    if method == "POST" or "/export/" in path or path.endswith("/build") or path.endswith("/thumbnail"):
        return "cad"
    return None


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    bucket = _bucket(request.method, request.url.path)
    if bucket and _RATE[bucket] > 0:
        ip = client_ip(request)
        q = _hits[(bucket, ip)]
        now = _time.monotonic()
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= _RATE[bucket]:
            return JSONResponse(status_code=429, content={
                "error": f"Rate limit: max {_RATE[bucket]} {'AI' if bucket == 'ai' else 'CAD'} requests "
                         "per minute. Please wait a moment.", "errors": []})
        q.append(now)
    return await call_next(request)


@app.exception_handler(DesignError)
async def _design_error(_: Request, e: DesignError):
    return JSONResponse(status_code=422, content={"error": str(e), "errors": e.errors})


@app.exception_handler(CadTimeout)
async def _timeout(_: Request, e: CadTimeout):
    return JSONResponse(status_code=504, content={"error": str(e), "errors": [str(e)]})


# ----------------------------------------------------------------------------- models
class BuildRequest(BaseModel):
    spec: dict[str, Any]


class CreateProject(BaseModel):
    name: str = Field(default="Untitled design", max_length=120)
    template: str | None = None
    spec: dict[str, Any] | None = None


class Rename(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class NewVersion(BaseModel):
    spec: dict[str, Any]
    message: str = Field(default="Edited parameters", max_length=500)
    source: str = Field(default="manual", pattern="^(manual|template|restore|import)$")


class Chat(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class Head(BaseModel):
    version_id: str


class SaveComponent(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    spec: dict[str, Any]


# ----------------------------------------------------------------------------- helpers
def _validate_spec(raw: dict) -> dict:
    try:
        spec = DesignSpec.model_validate(raw)
    except Exception as e:
        raise DesignError("Invalid design specification.", [str(e)]) from e
    rd = resolve(spec)
    if not rd.ok:
        raise DesignError("The design violates its constraints.", rd.errors)
    return rd.canonical()


async def _build(spec: dict) -> dict:
    return await POOL.run("build", spec)


def _project_or_404(pid: str, owner: str) -> dict:
    p = db.get_project(pid)
    if not p or p["owner"] != owner:
        raise HTTPException(404, "Project not found")
    return p


def _head_spec(p: dict) -> dict | None:
    if not p["head_version_id"]:
        return None
    v = next((v for v in p["versions"] if v["id"] == p["head_version_id"]), None)
    return v["spec"] if v else None


def _slug(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").lower() or "forge_part"


# ----------------------------------------------------------------------------- meta
def _fea_available() -> bool:
    from . import fea
    return fea.available()


@app.get("/api/health")
async def health():
    import importlib.metadata as md

    import cadquery
    ocp_version = md.version("cadquery-ocp")

    cfg = ai.llm_config()
    try:
        await POOL.run("warm", timeout=20)
        cad = "ok"
    except Exception as e:  # pragma: no cover
        cad = f"error: {e}"
    return {"status": "ok" if cad == "ok" else "degraded", "cad": cad,
            "kernel": f"OpenCascade via OCP {ocp_version}", "cadquery": cadquery.__version__,
            "llm": {"configured": cfg["configured"], "byok": cfg["byok"], "model": cfg["model"],
                    "mode": "llm" if cfg["configured"] else "byok" if cfg["byok"] else "rules"},
            "templates": len(TEMPLATES), "fea": _fea_available()}


@app.get("/api/templates")
def templates():
    return [t.to_json() | {"default_spec": default_spec(t.id)} for t in TEMPLATES.values()]


@app.get("/api/materials")
def materials():
    return [{"id": k, **v} for k, v in MATERIALS.items()]


def _user_key(x_anthropic_key: str | None) -> str | None:
    """Visitor-supplied key from the X-Anthropic-Key header. Validated for shape only; used for
    the current request and never persisted or logged."""
    if not x_anthropic_key:
        return None
    if not ai.llm_config()["byok"]:
        raise HTTPException(403, "This deployment does not accept user-supplied API keys.")
    if not ai.valid_user_key(x_anthropic_key):
        raise HTTPException(400, "That doesn't look like an Anthropic API key (expected sk-ant-…).")
    return x_anthropic_key.strip()


@app.post("/api/llm/check")
async def llm_check(x_anthropic_key: str | None = Header(default=None)):
    key = _user_key(x_anthropic_key)
    if not key:
        raise HTTPException(400, "Send your key in the X-Anthropic-Key header.")
    return await asyncio.to_thread(ai.check_key, key)


# ----------------------------------------------------------------------------- stateless CAD
@app.post("/api/build")
async def build(req: BuildRequest):
    return await _build(_validate_spec(req.spec))


@app.post("/api/validate")
def validate(req: BuildRequest):
    try:
        return {"ok": True, "spec": _validate_spec(req.spec)}
    except DesignError as e:
        return {"ok": False, "errors": e.errors}


@app.post("/api/drawing")
async def drawing(req: BuildRequest):
    return await POOL.run("drawing", _validate_spec(req.spec))


class FeaLoad(BaseModel):
    faces: list[int] = Field(max_length=64)
    force_n: float = Field(ge=-1e7, le=1e7)
    direction: list[float] | str = "normal"


class FeaGravity(BaseModel):
    g: float = Field(default=1.0, ge=0, le=1000)  # multiple of standard gravity
    direction: list[float] = Field(default=[0.0, 0.0, -1.0], min_length=3, max_length=3)


class FeaRequest(BaseModel):
    spec: dict[str, Any]
    component: str | None = Field(default=None, max_length=120)
    fixtures: list[int] = Field(max_length=64)
    loads: list[FeaLoad] = Field(max_length=8)
    quality: str = Field(default="normal", pattern="^(coarse|normal|fine)$")
    gravity: FeaGravity | None = None
    # when given (and owned), the run's summary is stored with that version for its PDF report
    project_id: str | None = Field(default=None, max_length=40)
    version_id: str | None = Field(default=None, max_length=40)
    description: str = Field(default="", max_length=300)


@app.post("/api/fea/suggest")
async def fea_suggest(req: BuildRequest):
    return await POOL.run("fea_suggest", _validate_spec(req.spec))


class OptimizeRequest(BaseModel):
    spec: dict[str, Any]
    load_n: float = Field(gt=0, le=1e6)
    target_sf: float = Field(default=2.0, ge=1, le=20)
    param: str | None = Field(default=None, max_length=40)
    max_deflection_mm: float | None = Field(default=None, gt=0, le=1000)


@app.post("/api/optimize")
async def optimize(req: OptimizeRequest):
    return await POOL.run("optimize", _validate_spec(req.spec), req.load_n, req.target_sf, req.param, None,
                          req.max_deflection_mm, timeout=max(TIMEOUT_S, 240))


@app.post("/api/optimize/stream")
async def optimize_stream(req: OptimizeRequest):
    """Same as /api/optimize, streamed as NDJSON: a `start` event, one `eval` per FEA run as it
    finishes, then `result` (the /api/optimize body) or `error`."""
    spec = _validate_spec(req.spec)

    async def gen():
        async for ev in POOL.stream("optimize", spec, req.load_n, req.target_sf, req.param, None,
                                    req.max_deflection_mm, timeout=max(TIMEOUT_S, 240)):
            yield json.dumps(ev, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n"

    return StreamingResponse(gen(), media_type="application/x-ndjson",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


def _fea_setup(req: FeaRequest) -> dict:
    for ld in req.loads:
        if (ld.direction != "normal") if isinstance(ld.direction, str) else len(ld.direction) != 3:
            raise HTTPException(422, "Load direction must be 'normal' or a 3-vector.")
    return {"component": req.component, "fixtures": req.fixtures, "quality": req.quality,
            "loads": [ld.model_dump() for ld in req.loads],
            "gravity": req.gravity.model_dump() if req.gravity and req.gravity.g > 0 else None}


@app.post("/api/fea/convergence")
async def fea_convergence(req: FeaRequest):
    """The analysis on coarse, normal and fine meshes, streamed as NDJSON: one `row` per mesh,
    then `result` ({rows, change_stress, change_disp, change_peak, verdict, text}) or `error`."""
    spec, setup = _validate_spec(req.spec), _fea_setup(req)

    async def gen():
        async for ev in POOL.stream("fea_convergence", spec, setup, timeout=max(TIMEOUT_S, 300)):
            yield json.dumps(ev, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n"

    return StreamingResponse(gen(), media_type="application/x-ndjson",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.post("/api/fea")
async def fea(req: FeaRequest, owner: str = Depends(client_id)):
    setup = _fea_setup(req)
    res = await POOL.run("fea", _validate_spec(req.spec), setup, timeout=max(TIMEOUT_S, 90))
    if req.project_id and req.version_id:
        try:
            _project_or_404(req.project_id, owner)
        except HTTPException:
            return res  # not this browser's project: analyse, but don't store
        v = db.get_version(req.version_id)
        if v and v["project_id"] == req.project_id:
            db.add_fea_run(req.project_id, req.version_id, {
                "component": res["component"], "material": res["material"], "mesh": res["mesh"],
                "results": res["results"], "notes": res["notes"], "quality": req.quality,
                "load_n": sum(abs(ld.force_n) for ld in req.loads),
                "gravity_g": res["results"].get("gravity_g", 0),
                "setup": req.description or f"{len(req.fixtures)} fixed face(s), load on "
                                            f"{sum(len(ld.faces) for ld in req.loads)} face(s)"})
    return res


async def _export_response(spec: dict, fmt: str, component: str | None, project: str = "",
                           version: int | None = None, fea: dict | None = None) -> Response:
    fmt = fmt.lower()
    base = _slug(spec.get("name", "part")) + (f"_v{version}" if version else "")
    if component:
        base += "_" + _slug(component)
    if fmt == "json":
        body = json.dumps({"forge_spec": spec}, indent=2).encode()
        return Response(body, media_type="application/json",
                        headers={"Content-Disposition": f'attachment; filename="{base}.forge.json"'})
    if fmt in ("pdf", "bom"):
        b = await _build(spec)
        if fmt == "bom":
            return Response(bom_csv(b), media_type="text/csv",
                            headers={"Content-Disposition": f'attachment; filename="{base}_bom.csv"'})
        views = await POOL.run("drawing", spec)
        pdf = await asyncio.to_thread(pdf_report, b, views, project, version, fea)
        return Response(pdf, media_type="application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="{base}_summary.pdf"'})
    if fmt not in ("stl", "step", "3mf"):
        raise HTTPException(400, f"Unsupported export format '{fmt}'")
    data, report = await POOL.run("export", spec, fmt, component)
    if not report.get("ok"):
        raise DesignError("Export failed verification — refusing to deliver an invalid file.",
                          [json.dumps(report)])
    media = {"stl": "model/stl", "step": "model/step", "3mf": "model/3mf"}[fmt]
    ext = {"stl": "stl", "step": "step", "3mf": "3mf"}[fmt]
    return Response(data, media_type=media, headers={
        "Content-Disposition": f'attachment; filename="{base}.{ext}"',
        "X-Forge-Verification": json.dumps({k: v for k, v in report.items() if k != "entries"},
                                           default=float),
    })


@app.post("/api/export/{fmt}")
async def export_spec(fmt: str, req: BuildRequest, component: str | None = None):
    return await _export_response(_validate_spec(req.spec), fmt, component)


@app.post("/api/interpret")
async def interpret(body: dict, x_anthropic_key: str | None = Header(default=None)):
    """Stateless NL → spec (used by tests / integrations)."""
    msg = str(body.get("message", ""))[:2000]
    current = body.get("spec")
    res = await asyncio.to_thread(ai.interpret, msg, current, [], _user_key(x_anthropic_key))
    return {"action": res.action.model_dump(), "spec": res.spec, "errors": res.errors,
            "engine": res.engine, "changes": res.changes}


# ----------------------------------------------------------------------------- projects
@app.get("/api/projects")
def projects(owner: str = Depends(client_id)):
    return db.list_projects(owner)


@app.post("/api/projects")
async def create_project(req: CreateProject, owner: str = Depends(client_id)):
    if db.count_projects(owner) >= MAX_PROJECTS:
        raise HTTPException(429, f"Workspace limit of {MAX_PROJECTS} projects reached — delete some first.")
    spec = None
    if req.spec:
        spec = _validate_spec(req.spec)
    elif req.template:
        if req.template not in TEMPLATES:
            raise HTTPException(400, "Unknown template")
        spec = default_spec(req.template)
    b = await _build(spec) if spec else None
    name = req.name if (req.name and req.name != "Untitled design") or not spec else spec["name"]
    p = db.create_project(name, owner)
    if spec:
        v = db.add_version(p["id"], b["spec"], db.summary_from_build(b),
                           f"Started from {TEMPLATES[spec['template']].name} template"
                           if req.template else "Imported specification",
                           "template" if req.template else "import", None)
        db.add_message(p["id"], "system", f"Started from the {TEMPLATES[spec['template']].name} template.",
                       v["id"])
    return {"project": db.get_project(p["id"]), "build": b}


@app.get("/api/projects/{pid}")
def get_project(pid: str, owner: str = Depends(client_id)):
    return _project_or_404(pid, owner)


@app.patch("/api/projects/{pid}")
def rename(pid: str, req: Rename, owner: str = Depends(client_id)):
    _project_or_404(pid, owner)
    db.rename_project(pid, req.name)
    return db.get_project(pid)


@app.delete("/api/projects/{pid}")
def delete(pid: str, owner: str = Depends(client_id)):
    _project_or_404(pid, owner)
    db.delete_project(pid)
    return {"ok": True}


@app.get("/api/projects/{pid}/build")
async def project_build(pid: str, version_id: str | None = None, owner: str = Depends(client_id)):
    p = _project_or_404(pid, owner)
    vid = version_id or p["head_version_id"]
    if not vid:
        return {"build": None}
    v = db.get_version(vid)
    if not v or v["project_id"] != pid:
        raise HTTPException(404, "Version not found")
    return {"build": await _build(v["spec"]), "version": v}


@app.post("/api/projects/{pid}/versions")
async def new_version(pid: str, req: NewVersion, owner: str = Depends(client_id)):
    p = _project_or_404(pid, owner)
    spec = _validate_spec(req.spec)
    b = await _build(spec)
    v = db.add_version(pid, b["spec"], db.summary_from_build(b), req.message, req.source,
                       p["head_version_id"])
    if req.source == "manual":
        db.add_message(pid, "system", req.message, v["id"],
                       {"changes": ai.diff_specs(_head_spec(p), b["spec"]), "engine": "manual"})
    return {"project": db.get_project(pid), "version": v, "build": b}


@app.post("/api/projects/{pid}/head")
async def set_head(pid: str, req: Head, owner: str = Depends(client_id)):
    _project_or_404(pid, owner)
    v = db.get_version(req.version_id)
    if not v or v["project_id"] != pid:
        raise HTTPException(404, "Version not found")
    db.set_head(pid, v["id"])
    return {"project": db.get_project(pid), "version": v, "build": await _build(v["spec"])}


@app.post("/api/projects/{pid}/restore/{vid}")
async def restore(pid: str, vid: str, owner: str = Depends(client_id)):
    p = _project_or_404(pid, owner)
    v = db.get_version(vid)
    if not v or v["project_id"] != pid:
        raise HTTPException(404, "Version not found")
    b = await _build(v["spec"])
    nv = db.add_version(pid, b["spec"], db.summary_from_build(b), f"Restored v{v['number']}",
                        "restore", p["head_version_id"])
    db.add_message(pid, "system", f"Restored version {v['number']}.", nv["id"])
    return {"project": db.get_project(pid), "version": nv, "build": b}


@app.post("/api/projects/{pid}/chat")
async def chat(pid: str, req: Chat, x_anthropic_key: str | None = Header(default=None), owner: str = Depends(client_id)):
    user_key = _user_key(x_anthropic_key)
    p = _project_or_404(pid, owner)
    current = _head_spec(p)
    history = db.recent_messages(pid, 10)
    db.add_message(pid, "user", req.message)
    res = await asyncio.to_thread(ai.interpret, req.message, current, history, user_key)
    act = res.action
    meta: dict[str, Any] = {"engine": res.engine, "model": res.model, "action": act.action,
                            "key_source": ("user" if user_key and res.engine == "llm" else
                                           "server" if res.engine == "llm" else None),
                            "assumptions": act.assumptions, "warnings": act.warnings,
                            "attempts": res.attempts}
    if act.action in ("simulate", "optimize"):
        meta["load_n"] = act.load_n
    if act.action == "optimize":
        meta["target_sf"] = act.target_sf
        if act.max_deflection_mm:
            meta["max_deflection_mm"] = act.max_deflection_mm
    build = None
    version = None
    if res.spec is not None:
        try:
            build = await _build(res.spec)
        except DesignError as e:
            if res.engine == "llm":
                try:
                    use_user = bool(user_key) and ai.llm_config()["byok"]
                    rep = await asyncio.to_thread(ai.LLMInterpreter(user_key if use_user else None).repair_after_kernel_error,
                                                  req.message, current, res.spec, e.errors)
                    if rep.spec:
                        build = await _build(rep.spec)
                        res, act = rep, rep.action
                        meta["attempts"] += 1
                except Exception as e2:  # noqa: BLE001
                    log.warning("repair failed: %s", e2)
            if build is None:
                meta["errors"] = e.errors
                reply = ("I interpreted the request, but the CAD kernel could not build it: " +
                         "; ".join(e.errors))
                m = db.add_message(pid, "assistant", reply, None, meta)
                return {"project": db.get_project(pid), "reply": m, "build": None, "version": None}
        if p["name"] in ("Untitled design", "") and act.action == "create":
            db.rename_project(pid, build["spec"]["name"])
        version = db.add_version(pid, build["spec"], db.summary_from_build(build), req.message,
                                 res.engine if res.engine in ("llm", "rules") else "ai",
                                 p["head_version_id"])
        meta["changes"] = ai.diff_specs(current, build["spec"])
        reply = act.explanation or "Done."
    else:
        if res.errors:
            meta["errors"] = res.errors
            reply = (act.explanation + " " if act.explanation and act.action not in ("create", "modify")
                     else "") + "I couldn't apply that: " + "; ".join(res.errors)
        else:
            reply = act.explanation or "I couldn't map that request to a supported design change."
    m = db.add_message(pid, "assistant", reply, version["id"] if version else None, meta)
    return {"project": db.get_project(pid), "reply": m, "build": build, "version": version}


class Note(BaseModel):
    content: str = Field(max_length=2000)
    kind: str = Field(default="fea", pattern="^(fea)$")


@app.post("/api/projects/{pid}/notes")
async def add_note(pid: str, req: Note, owner: str = Depends(client_id)):
    """Assistant-side note computed in the browser (e.g. an FEA verdict) so it survives reloads."""
    _project_or_404(pid, owner)
    m = db.add_message(pid, "assistant", req.content, None, {"engine": "fea", "action": "note"})
    return {"project": db.get_project(pid), "reply": m}


@app.get("/api/projects/{pid}/versions/{vid}/export/{fmt}")
async def export_version(pid: str, vid: str, fmt: str, component: str | None = None, owner: str = Depends(client_id)):
    p = _project_or_404(pid, owner)
    v = db.get_version(vid)
    if not v or v["project_id"] != pid:
        raise HTTPException(404, "Version not found")
    return await _export_response(v["spec"], fmt, component, p["name"], v["number"],
                                  fea=db.latest_fea_run(vid))


# ----------------------------------------------------------------------------- thumbnails
async def _thumbnail(spec: dict) -> Response:
    """Isometric hidden-line SVG from the kernel, cached by canonical spec hash (versions are
    immutable, so a hash always maps to the same picture)."""
    rd = resolve(spec)
    if not rd.ok:
        raise DesignError("The design specification is invalid.", rd.errors)
    key = spec_hash(rd.canonical())
    svg = db.get_thumbnail(key)
    if svg is None:
        svg = await POOL.run("thumbnail", spec)
        db.put_thumbnail(key, svg)
    return Response(svg, media_type="image/svg+xml",
                    headers={"Cache-Control": "private, max-age=86400", "ETag": f'"{key}"'})


@app.get("/api/projects/{pid}/thumbnail")
async def project_thumbnail(pid: str, version_id: str | None = None, owner: str = Depends(client_id)):
    """Thumbnail of a version (default: head). Pass version_id so the URL changes with the head
    and browser caching stays correct."""
    p = _project_or_404(pid, owner)
    if version_id:
        v = next((v for v in p["versions"] if v["id"] == version_id), None)
        if not v:
            raise HTTPException(404, "Version not found")
        spec = v["spec"]
    else:
        spec = _head_spec(p)
    if not spec:
        raise HTTPException(404, "Project has no geometry yet")
    return await _thumbnail(spec)


@app.post("/api/thumbnail")
async def spec_thumbnail(req: BuildRequest):
    return await _thumbnail(_validate_spec(req.spec))


# ----------------------------------------------------------------------------- saved components
@app.get("/api/components")
def components(owner: str = Depends(client_id)):
    return db.list_components(owner)


@app.post("/api/components")
async def save_component(req: SaveComponent, owner: str = Depends(client_id)):
    spec = _validate_spec(req.spec)
    b = await _build(spec)
    return db.save_component(req.name, spec, db.summary_from_build(b), owner)


@app.delete("/api/components/{cid}")
def delete_component(cid: str, owner: str = Depends(client_id)):
    db.delete_component(cid, owner)
    return {"ok": True}
