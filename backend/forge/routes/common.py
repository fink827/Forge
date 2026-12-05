"""Shared request models, dependencies and helpers for the route modules."""
from __future__ import annotations

import json
import logging
import os
import re
from typing import Any

from fastapi import Header, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from .. import ai, db, llm_compat
from ..engine import DesignError
from ..spec import DesignSpec, resolve
from ..worker import POOL

log = logging.getLogger("forge.api")


# ----------------------------------------------------------------------------- public-hosting guards
_CLIENT_RE = re.compile(r"^[A-Za-z0-9-]{16,64}$")
MAX_PROJECTS = int(os.environ.get("FORGE_MAX_PROJECTS", "200"))
# The desktop app has one user: every browser on that computer sees the same projects.
SINGLE_WORKSPACE = os.environ.get("FORGE_SINGLE_WORKSPACE") == "1"
# A public deployment sets this: then no request falls into the shared 'local' workspace, which
# anyone who leaves the header out could otherwise read and change (docker-compose.prod.yml).
REQUIRE_WORKSPACE = os.environ.get("FORGE_REQUIRE_WORKSPACE") == "1" and not SINGLE_WORKSPACE


def client_id(x_forge_client: str | None = Header(default=None)) -> str:
    """Anonymous per-browser workspace id. Not authentication — it keeps visitors of a public
    demo from seeing each other's projects. Requests without it use the shared 'local' space,
    and so does every request in the desktop app (FORGE_SINGLE_WORKSPACE=1)."""
    if SINGLE_WORKSPACE:
        return "local"
    if not x_forge_client:
        if REQUIRE_WORKSPACE:
            raise HTTPException(400, "Missing workspace id (X-Forge-Client header).")
        return "local"
    if not _CLIENT_RE.match(x_forge_client):
        raise HTTPException(400, "Malformed workspace id.")
    return x_forge_client


class BuildRequest(BaseModel):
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


def _user_cred(x_anthropic_key: str | None, x_llm_provider: str | None,
               x_llm_key: str | None) -> tuple[str, str | None]:
    """(provider id, key) for one request. X-Anthropic-Key keeps working as before; X-LLM-Provider
    names one of this host's OpenAI-compatible providers (an id, never an address) and X-LLM-Key
    carries the visitor's key for it. Shape-checked only; used for this request, never stored or
    logged."""
    pid = (x_llm_provider or "").strip().lower()
    if not pid or pid == "anthropic":
        return "anthropic", _user_key(x_anthropic_key or x_llm_key)
    if not x_llm_key:
        return pid, None
    if not ai.llm_config()["byok"]:
        raise HTTPException(403, "This deployment does not accept user-supplied API keys.")
    p = llm_compat.get(pid)
    if p is None:
        raise HTTPException(400, "This server does not offer that AI provider.")
    if not llm_compat.valid_key(p, x_llm_key):
        raise HTTPException(400, f"That doesn't look like a {p.label} API key (expected {p.key_hint}).")
    return pid, x_llm_key.strip()


def ndjson(events) -> StreamingResponse:
    """Stream an async iterator of dicts as NDJSON (one JSON object per line, unbuffered)."""
    async def gen():
        async for ev in events:
            yield json.dumps(ev, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n"

    return StreamingResponse(gen(), media_type="application/x-ndjson",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
