"""FORGE HTTP API (FastAPI)."""
from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager

import time as _time
from collections import defaultdict, deque

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import ai, db
from .engine import DesignError
from .worker import POOL, POOL_LONG, CadTimeout

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("forge.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init()
    await asyncio.to_thread(POOL.warm)
    log.info("CAD workers warm. LLM: %s", ai.llm_config())
    yield
    POOL.shutdown()
    POOL_LONG.shutdown()


app = FastAPI(title="FORGE API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.environ.get("FORGE_CORS_ORIGINS",
                                                     "http://localhost:3000,http://127.0.0.1:3000").split(",")],
    allow_methods=["*"], allow_headers=["*"], expose_headers=["X-Forge-Verification", "Content-Disposition"],
)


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
    # files built on request: a shared design's STEP/STL/3MF/USDZ, a generative result's export
    if (path.startswith("/api/share/") and path.count("/") >= 4) or (path.startswith("/api/generative/") and "/export." in path):
        return "cad"
    return None


def _prune_hits(now: float) -> None:
    """Forget clients idle for a minute, so the table can't grow without end (many addresses)."""
    for k in [k for k, q in _hits.items() if not q or now - q[-1] > 60]:
        del _hits[k]


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    bucket = _bucket(request.method, request.url.path)
    if bucket and _RATE[bucket] > 0:
        ip = client_ip(request)
        now = _time.monotonic()
        if len(_hits) > 10_000:
            _prune_hits(now)
        q = _hits[(bucket, ip)]
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= _RATE[bucket]:
            return JSONResponse(status_code=429, content={
                "error": f"Rate limit: max {_RATE[bucket]} {'AI' if bucket == 'ai' else 'CAD'} requests "
                         "per minute. Please wait a moment.", "errors": []})
        q.append(now)
    return await call_next(request)


# Largest request body accepted (the biggest legitimate one is a STEP import: 12 MB of file as
# base64 inside JSON, about 16 MB). The website's Caddy enforces a limit too (deploy/Caddyfile),
# also for bodies sent without a Content-Length.
MAX_BODY = int(float(os.environ.get("FORGE_MAX_BODY_MB", "20")) * 1_000_000)
# Host names this server answers to; empty = any. The desktop app sets its own localhost names,
# so a web page can't reach its API through a DNS-rebinding host name.
ALLOWED_HOSTS = {h.strip().lower() for h in os.environ.get("FORGE_ALLOWED_HOSTS", "").split(",") if h.strip()}


def _host_ok(host: str) -> bool:
    if not ALLOWED_HOSTS:
        return True
    host = host.strip().lower()
    name = host[1:].split("]", 1)[0] if host.startswith("[") else host.rsplit(":", 1)[0] if host.count(":") == 1 else host
    return name in ALLOWED_HOSTS


@app.middleware("http")
async def request_guards(request: Request, call_next):
    if not _host_ok(request.headers.get("host", "")):
        return JSONResponse(status_code=421, content={"error": "Unknown host name.", "errors": []})
    length = request.headers.get("content-length")
    if length is not None:
        if not length.isdigit():
            return JSONResponse(status_code=400, content={"error": "Bad Content-Length.", "errors": []})
        if int(length) > MAX_BODY:
            return JSONResponse(status_code=413, content={
                "error": f"The request is larger than {MAX_BODY // 1_000_000} MB.", "errors": []})
    return await call_next(request)


@app.exception_handler(DesignError)
async def _design_error(_: Request, e: DesignError):
    return JSONResponse(status_code=422, content={"error": str(e), "errors": e.errors})


TIMEOUT_ADVICE = ("Very large parts take longest to build and check: hundreds of gear or pulley teeth, wide "
                  "helical faces, long real threads, many holes. Make it smaller or simpler and try again.")


@app.exception_handler(CadTimeout)
async def _timeout(_: Request, e: CadTimeout):
    msg = f"{e} {TIMEOUT_ADVICE}"  # say what to change, not only that it stopped
    return JSONResponse(status_code=504, content={"error": msg, "errors": [str(e)]})


# ----------------------------------------------------------------------------- routes
from .routes import chat, export, fea, generative, meta, parts, projects, share  # noqa: E402
from .routes import mcp as mcp_routes  # noqa: E402
from .routes import review as review_routes  # noqa: E402
from .routes.common import MAX_PROJECTS, client_id  # noqa: E402,F401  (re-exported)

__all__ = ["app", "client_id", "client_ip", "MAX_PROJECTS"]

for _r in (meta.router, parts.router, fea.router, export.router, chat.router, projects.router):
    app.include_router(_r)
app.include_router(generative.router)
app.include_router(share.router)
app.include_router(review_routes.router)
app.include_router(mcp_routes.router)  # FORGE's tools for an AI assistant (Model Context Protocol)

# The downloadable app (desktop/) serves the exported frontend from this same port. Last, so
# every API route above is matched first.
if os.environ.get("FORGE_STATIC_DIR"):
    from . import static_site  # noqa: E402

    static_site.mount(app, os.environ["FORGE_STATIC_DIR"])
