"""The AI layer over HTTP: conversational design edits, stateless interpretation and key checks."""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from .. import ai, db
from ..engine import DesignError
from .common import (_build, _head_spec, _project_or_404, _user_key, client_id)

log = logging.getLogger("forge.api")
router = APIRouter()


class Chat(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


@router.post("/api/llm/check")
async def llm_check(x_anthropic_key: str | None = Header(default=None)):
    key = _user_key(x_anthropic_key)
    if not key:
        raise HTTPException(400, "Send your key in the X-Anthropic-Key header.")
    return await asyncio.to_thread(ai.check_key, key)


@router.post("/api/interpret")
async def interpret(body: dict, x_anthropic_key: str | None = Header(default=None)):
    """Stateless NL → spec (used by tests / integrations)."""
    msg = str(body.get("message", ""))[:2000]
    current = body.get("spec")
    res = await asyncio.to_thread(ai.interpret, msg, current, [], _user_key(x_anthropic_key))
    return {"action": res.action.model_dump(), "spec": res.spec, "errors": res.errors,
            "engine": res.engine, "changes": res.changes}


@router.post("/api/projects/{pid}/chat")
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
