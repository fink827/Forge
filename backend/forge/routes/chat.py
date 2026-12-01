"""The AI layer over HTTP: conversational design edits, stateless interpretation and key checks."""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from .. import ai, db, review
from ..engine import DesignError
from .common import (_build, _head_spec, _project_or_404, _user_key, client_id)
from .review import FixRequest, fix_project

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
    if current is not None and review.is_fix_request(req.message):
        # "fix the warnings", "make it printable": the design review's rules, not an interpreter
        return await fix_project(pid, p, FixRequest(), said=req.message)
    history = db.recent_messages(pid, 10)
    db.add_message(pid, "user", req.message)
    cmd = ai.chat_command(req.message)
    if cmd:  # "undo that", "thanks!": handled here, the same with or without a key
        return await _chat_command(cmd, pid, p)
    asked = ai.measurement_question(req.message) if current else []
    if asked:  # "what is the mass?": answered from the design's own measurements, nothing changes
        try:
            reply = _measured_answer(asked, await _build(current), p)
        except DesignError as e:
            reply = "I couldn't measure the current design: " + "; ".join(e.errors)
        m = db.add_message(pid, "assistant", reply, None, {"engine": "measure", "action": "answer", "asked": asked})
        return {"project": db.get_project(pid), "reply": m, "build": None, "version": None}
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


async def _chat_command(cmd: str, pid: str, p: dict) -> dict:
    """Undo and redo move the current version back or forward, exactly as the toolbar's buttons do
    (no new version); thanks and hello get a short reply. Nothing here is interpreted by AI."""
    vs = sorted(p.get("versions", []), key=lambda v: v["number"])
    i = next((k for k, v in enumerate(vs) if v["id"] == p.get("head_version_id")), -1)
    build = None
    if cmd in ("undo", "redo"):
        j = i - 1 if cmd == "undo" else i + 1
        if i < 0 or not 0 <= j < len(vs):
            reply = ("There's nothing to undo: " + ("no design yet." if i < 0 else f"v{vs[i]['number']} is the first version.")
                     if cmd == "undo" else "There's nothing to redo: this is the latest version.")
        else:
            v = vs[j]
            build = await _build(v["spec"])
            db.set_head(pid, v["id"])
            what = f" (“{v['message']}”)" if v.get("message") else ""
            reply = (f"{'Undone' if cmd == 'undo' else 'Redone'}: back to v{v['number']}{what}. "
                     f"Every version stays in Design History.")
    elif cmd == "thanks":
        reply = "You're welcome."
    else:
        reply = ("Hello. Describe a part with its sizes, for example “a 65 mm wheel, 15 mm wide, with a 4 mm "
                 "D-shaped shaft hole”, or ask for a change to the current design.")
    m = db.add_message(pid, "assistant", reply, None, {"engine": "rules", "action": cmd})
    return {"project": db.get_project(pid), "reply": m, "build": build, "version": None}


def _measured_answer(asked: list[str], build: dict, project: dict) -> str:
    """The numbers a question asked for, from the current version's build: the CAD kernel's exact
    volume (and the mass from it and the material's density), the exact bounding box, the surface
    area; the filament use is the FDM estimate shown in the Make tab, and says so."""
    an = build["analysis"]
    tot, mat = an["totals"], an["material"]
    n = next((v["number"] for v in project.get("versions", []) if v["id"] == project.get("head_version_id")), None)
    parts = []
    for k in asked:
        if k == "mass":
            parts.append(f"mass {tot['mass_g']:.2f} g in {mat['name']} ({mat['density']:g} g/cm³), from the exact "
                         f"volume of {tot['volume_mm3'] / 1000:.2f} cm³")
        elif k == "volume" and "mass" not in asked:
            parts.append(f"volume {tot['volume_mm3'] / 1000:.2f} cm³ ({tot['volume_mm3']:,.0f} mm³), exact")
        elif k == "size":
            x, y, z = tot["bbox_size"]
            parts.append(f"overall size {x:.2f} × {y:.2f} × {z:.2f} mm (X × Y × Z, exact bounding box)")
        elif k == "area":
            parts.append(f"surface area {tot['area_mm2'] / 100:.2f} cm²")
        elif k == "material" and "mass" not in asked:
            parts.append(f"material {mat['name']} ({mat['density']:g} g/cm³); say e.g. “make it PETG” to change it")
        elif k == "filament":
            fdm = an.get("fdm")
            parts.append(f"filament about {fdm['filament_length_m']:.2f} m ({fdm['filament_mass_g']:.1f} g): an estimate "
                         f"assuming {fdm['assumptions']}, not a slicer result" if fdm else
                         "no filament estimate: this part isn't printed in this material (see Make for its estimate)")
    return f"Measured on the current design{f' (v{n})' if n else ''}: " + "; ".join(parts) + "."
