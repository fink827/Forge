"""FORGE as tools for an AI assistant, over the Model Context Protocol (MCP).

The assistant's model runs in the user's own client (Claude Code, the Claude apps, any MCP
client): FORGE holds no key and calls no model here. What it offers are its engineering functions
as tools (the parametric CAD kernel, the measurements, the checks, the finite-element analysis
and the design review), so every number the assistant reports comes from a tool result, measured
or computed by the same code the app uses. Nothing in this module is AI.

Transport: Streamable HTTP, stateless. One JSON-RPC message per POST, answered with JSON; there
are no sessions and no server-initiated stream (GET answers 405, as the specification allows).
A browser page on another site can't use it: a request that carries an `Origin` is only served
when that origin is this deployment's own (the DNS-rebinding rule of the specification).
"""
from __future__ import annotations

import json
import logging
import os
import secrets
from typing import Any
from urllib.parse import urlsplit

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response

from .. import ai, db
from ..engine import DesignError
from ..materials import MATERIALS
from ..templates import TEMPLATES
from ..worker import POOL, TIMEOUT_S, CadTimeout
from .common import _build, _validate_spec

log = logging.getLogger("forge.api")
router = APIRouter()

PROTOCOLS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
FALLBACK_PROTOCOL = "2025-06-18"  # answered when a client asks for a revision this server doesn't know
SERVER_INFO = {"name": "forge", "title": "FORGE", "version": "1.0.0"}
MAX_DESIGNS = int(os.environ.get("FORGE_MCP_MAX_DESIGNS", "500"))  # saved through MCP; the oldest go first
G = 9.80665

INSTRUCTIONS = """FORGE builds real parametric CAD parts (OpenCascade B-rep solids) and checks them with \
engineering code. Use it to design a mechanical part from a description.

How to work:
1. list_part_types, then describe_part_type for the one that fits: it lists the parameters and their limits.
2. build_part with the parameters that differ from the defaults. It returns the full spec, the measured size, \
volume and mass, the engineering checks (pass / warn / fail) and the fixes FORGE can apply.
3. If the part has to carry a load, check_strength runs a finite-element analysis. Change a dimension with \
build_part and check again until the safety factor is what the user needs (2 or more is a common target).
4. fix_warnings applies the fixes that need no decision and checks the rebuilt part again. A fix marked \
needs_decision changes how the part fits other parts: ask the user, or decide and say that you did.
5. save_design returns a link where the user sees the part in 3D and downloads STEP and STL files. Give the \
user that link.

Rules:
- Lengths are millimetres, masses grams, forces newtons.
- Report only numbers a tool returned, and say what the tool says about them (exact, measured, estimate). \
Never guess a mass, a safety factor or whether something fits.
- When build_part refuses a design, its reasons say what to change. When no part type fits the request, say \
so; `custom` covers blocks, cylinders and turned parts with holes, pockets, bosses, threads, lofts and sweeps.
- These tools are deterministic engineering code (a CAD kernel, measurements, FEA), not AI. Strength results \
are linear-static for an isotropic material; printed parts are weaker across their layers."""

_SPEC_ARG = {"type": "object",
             "description": "The design, exactly as build_part returned it in `spec` (template, params, material, name, features)."}

TOOLS: list[dict[str, Any]] = [
    {"name": "list_part_types", "title": "List part types",
     "description": "The kinds of part FORGE can build (wheel, bracket, enclosure, gears, pulleys, threaded "
                    "fasteners, hinge, snap-fit, sheet metal, a motor-mount assembly, a feature-based custom "
                    "part, …) and the materials it knows. Start here.",
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
     "annotations": {"readOnlyHint": True}},
    {"name": "describe_part_type", "title": "Describe a part type",
     "description": "Every parameter of one part type: name, unit, allowed range, default and what it means; for "
                    "`custom`, also the feature operations (holes, pockets, bosses, threads, revolves, lofts, sweeps).",
     "inputSchema": {"type": "object", "required": ["part_type"], "additionalProperties": False,
                     "properties": {"part_type": {"type": "string", "description": "An id from list_part_types, e.g. 'bracket'."}}},
     "annotations": {"readOnlyHint": True}},
    {"name": "build_part", "title": "Build and measure a part",
     "description": "Build a part with FORGE's CAD kernel and measure it. Give the part type and only the "
                    "parameters that differ from its defaults (or pass back a `spec` with changes in `params`). "
                    "Returns the full spec, the exact size and volume, the mass, the engineering checks and the "
                    "fixes FORGE can apply. A design that breaks a rule is refused with the reasons. Nothing is saved.",
     "inputSchema": {"type": "object", "additionalProperties": False, "properties": {
         "part_type": {"type": "string", "description": "An id from list_part_types. Not needed when `spec` is given."},
         "params": {"type": "object", "description": "Parameter values in millimetres (names from describe_part_type). "
                                                      "Parameters you leave out keep their default, or their value in `spec`."},
         "material": {"type": "string", "description": "A material id from list_part_types, e.g. 'petg'. Default: the part type's own."},
         "name": {"type": "string", "description": "A short name for the design."},
         "features": {"type": "array", "items": {"type": "object"},
                      "description": "Only for part type 'custom': the complete ordered list of feature operations."},
         "spec": {"type": "object", "description": "A spec returned earlier by build_part, to change: `params` and the other "
                                                    "arguments given here replace its values."}}},
     "annotations": {"readOnlyHint": True}},
    {"name": "check_strength", "title": "Check strength under a load (FEA)",
     "description": "Run a linear-static finite-element analysis of the design under a load, on supports FORGE "
                    "suggests for that part type (the result says how it is held and where the load acts). Returns "
                    "the safety factor against the material's strength, the stress and the deflection. Takes "
                    "seconds to a minute.",
     "inputSchema": {"type": "object", "required": ["spec"], "additionalProperties": False, "properties": {
         "spec": _SPEC_ARG,
         "load_kg": {"type": "number", "description": "The load as a mass in kilograms (converted with g = 9.80665 m/s²)."},
         "force_n": {"type": "number", "description": "The load as a force in newtons. Give this or load_kg."},
         "quality": {"type": "string", "enum": ["normal", "fine"],
                     "description": "Mesh quality; 'fine' is slower and is the one to quote as the final answer. Default 'normal'."}}},
     "annotations": {"readOnlyHint": True}},
    {"name": "fix_warnings", "title": "Fix check warnings (design review)",
     "description": "Apply FORGE's fixes for the checks that warn or fail, rebuild the part and run every check "
                    "again. A fix is kept only if its check passes on the rebuilt part and no other check got "
                    "worse. Without `check_id`: every fix that needs no decision. With `check_id` (and `option`): "
                    "that one fix, including one marked needs_decision. Returns the new spec and each check before → after.",
     "inputSchema": {"type": "object", "required": ["spec"], "additionalProperties": False, "properties": {
         "spec": _SPEC_ARG,
         "check_id": {"type": "string", "description": "A check id from build_part's `fixes`, to apply just that fix."},
         "option": {"type": "integer", "minimum": 0, "description": "Which of that check's fixes (0 = the first). Default 0."}}},
     "annotations": {"readOnlyHint": True}},
    {"name": "save_design", "title": "Save the design and get a link",
     "description": "Save the design and return a link: the page shows the part in 3D with its measurements and "
                    "offers verified STEP and STL downloads. Read-only for whoever opens it. Call this once, for "
                    "the final design, and give the user the link.",
     "inputSchema": {"type": "object", "required": ["spec"], "additionalProperties": False, "properties": {
         "spec": _SPEC_ARG, "name": {"type": "string", "description": "A short name for the design."}}},
     "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False}},
]


# ----------------------------------------------------------------------------- helpers
def _bad(message: str, *reasons: str) -> DesignError:
    return DesignError(message, list(reasons))


def _spec_from(args: dict) -> dict:
    """The spec an assistant means: a part type with the parameters that differ from the defaults,
    or a spec returned earlier with changes on top. Validated like every spec the app accepts."""
    base = args.get("spec")
    if base is not None and not isinstance(base, dict):
        raise _bad("`spec` must be the object build_part returned.")
    base = base or {}
    tid = args.get("part_type") or base.get("template")
    if not tid:
        raise _bad("Say which part type to build.", "Call list_part_types to see them.")
    if tid not in TEMPLATES:
        raise _bad(f"Unknown part type '{tid}'.", "Part types: " + ", ".join(TEMPLATES))
    params, feats = args.get("params"), args.get("features")
    if params is not None and not isinstance(params, dict):
        raise _bad("`params` must be an object of parameter names and values.")
    if feats is not None and not isinstance(feats, list):
        raise _bad("`features` must be a list of feature operations.")
    same = base.get("template") == tid
    spec = {"template": tid,
            "params": {**(base.get("params") or {} if same else {}), **(params or {})},
            "material": args.get("material") or (base.get("material") if same else None) or TEMPLATES[tid].default_material,
            "name": str(args.get("name") or (base.get("name") if same else None) or TEMPLATES[tid].name)[:120],
            "features": feats if feats is not None else (base.get("features") or [] if same else [])}
    try:
        return _validate_spec(spec)
    except DesignError as e:
        raise DesignError(str(e), [*e.errors, f"describe_part_type('{tid}') lists its parameters and their ranges."]) from e


def _need_spec(args: dict) -> dict:
    if not isinstance(args.get("spec"), dict):
        raise _bad("Give the design as `spec`: the object build_part returned.")
    return _spec_from({"spec": args["spec"]})


def _r(x: Any, n: int = 2) -> Any:
    return round(float(x), n) if isinstance(x, (int, float)) and not isinstance(x, bool) else x


def _measured(b: dict) -> dict:
    """The numbers of a build an assistant may quote, with how each was obtained."""
    a = b["analysis"]
    t, m = a["totals"], a["material"]
    out: dict[str, Any] = {"size_mm": [_r(v) for v in t["bbox_size"]], "volume_cm3": _r(t["volume_mm3"] / 1000, 3),
                           "mass_g": _r(t["mass_g"]), "material": f"{m['name']} ({m['density']:g} g/cm³)",
                           "surface_area_cm2": _r(t["area_mm2"] / 100)}
    how = "size (X × Y × Z bounding box), volume and area are exact, from the CAD solid; mass = volume × density"
    wt = a.get("wall_thickness")
    if wt:
        out["thinnest_wall_mm"] = _r(wt["min"])
        how += "; the thinnest wall is ray-cast at sampled points of the surface"
    comps = a.get("components") or []
    if len(comps) > 1:
        out["components"] = [{"name": c["name"], "quantity": c.get("quantity", 1), "material": c.get("material_name"),
                              "mass_g": _r(c.get("mass_g"))} for c in comps]
    fdm = a.get("fdm")
    if fdm:
        out["print_estimate"] = {"filament_m": _r(fdm["filament_length_m"]), "filament_g": _r(fdm["filament_mass_g"], 1),
                                 "assumes": fdm["assumptions"] + " (an estimate, not a slicer result)"}
    if a.get("derived"):
        out["derived"] = a["derived"]  # computed from the parameters by the part type (ratios, pitches, …)
    out["how"] = how
    return out


def _checks(b: dict) -> tuple[list[dict], str]:
    cs = b["analysis"]["checks"]
    n = {k: sum(1 for c in cs if c["status"] == k) for k in ("pass", "warn", "fail")}
    return ([{"id": c["id"], "status": c["status"], "title": c["title"], "detail": c["detail"]} for c in cs],
            f"{n['pass']} pass, {n['warn']} warn, {n['fail']} fail")


def _fixes(review: dict | None) -> list[dict]:
    out = []
    for it in (review or {}).get("items", []):
        opts = it.get("options") or []
        row: dict[str, Any] = {"check_id": it["id"], "title": it["title"], "status": it["status"]}
        if opts:
            row["fixes"] = [{"option": k, "change": o["text"], "why": o.get("why", ""),
                             **({"needs_decision": True} if o.get("ask") else {})} for k, o in enumerate(opts[:3])]
        else:
            row["no_automatic_fix"] = it.get("reason") or "no single dimension cures this check"
        out.append(row)
    return out


def _public_base(request: Request) -> str:
    """Where the app's pages are served, for links handed to the user."""
    explicit = os.environ.get("FORGE_PUBLIC_URL", "").strip()
    if explicit:
        return explicit.rstrip("/")
    origins = [o.strip() for o in os.environ.get("FORGE_CORS_ORIGINS", "").split(",") if o.strip()]
    return (origins[0] if origins else "http://localhost:3000").rstrip("/")


def _origin_ok(request: Request) -> bool:
    """Requests from MCP clients carry no Origin. One that does comes from a web page: it is served
    only from this deployment's own pages, or between localhost addresses on a developer's machine."""
    origin = request.headers.get("origin")
    if not origin or origin == "null":
        return origin is None
    allowed = {o.strip().rstrip("/") for o in os.environ.get(
        "FORGE_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",") if o.strip()}
    if origin.rstrip("/") in allowed:
        return True
    local = {"localhost", "127.0.0.1", "::1"}
    host = (request.headers.get("host") or "").rsplit(":", 1)[0].strip("[]")
    return (urlsplit(origin).hostname or "") in local and host in local


def _prune() -> None:
    with db.conn() as c:
        c.execute("DELETE FROM projects WHERE owner LIKE 'mcp-%' AND id NOT IN "
                  "(SELECT id FROM projects WHERE owner LIKE 'mcp-%' ORDER BY created_at DESC, rowid DESC LIMIT ?)",
                  (MAX_DESIGNS,))


# ----------------------------------------------------------------------------- the tools
async def _list_part_types(args: dict, request: Request) -> dict:
    return {"part_types": [{"id": t.id, "name": t.name, "category": t.category, "description": t.description}
                           for t in TEMPLATES.values()],
            "materials": [{"id": k, "name": v["name"], "density_g_cm3": v["density"], "process": v["process"],
                           "tensile_mpa": v["tensile_mpa"], "note": v["note"]} for k, v in MATERIALS.items()],
            "units": "millimetres, grams, newtons"}


async def _describe_part_type(args: dict, request: Request) -> dict:
    tid = args.get("part_type")
    if tid not in TEMPLATES:
        raise _bad(f"Unknown part type '{tid}'.", "Part types: " + ", ".join(TEMPLATES))
    t = TEMPLATES[tid]
    params = []
    for p in t.params:
        row: dict[str, Any] = {"name": p.name, "label": p.label, "type": p.kind, "default": p.default}
        if p.unit:
            row["unit"] = p.unit
        if p.kind in ("float", "int"):
            row["min"], row["max"] = p.min, p.max
        if p.options:
            row["options"] = list(p.options)
        if p.description:
            row["description"] = p.description
        params.append(row)
    out: dict[str, Any] = {"id": t.id, "name": t.name, "description": t.description, "default_material": t.default_material,
                           "example_request": t.example_prompt, "parameters": params}
    if getattr(t, "supports_features", False):
        out["features"] = _feature_text()
    return out


def _feature_text() -> str:
    """The feature operations of the custom part, in the words the app's own interpreter prompt uses."""
    text = ai.catalog_text()
    return text.split("- features (only for `custom`): ", 1)[1].split("\n\n", 1)[0] if "- features (only for `custom`): " in text else ""


async def _build_part(args: dict, request: Request) -> dict:
    spec = _spec_from(args)
    b = await _build(spec)
    checks, summary = _checks(b)
    return {"ok": True, "spec": b["spec"], "measured": _measured(b), "checks_summary": summary, "checks": checks,
            "fixes": _fixes(b.get("review")), "saved": False}


async def _check_strength(args: dict, request: Request) -> dict:
    spec = _need_spec(args)
    kg, n = args.get("load_kg"), args.get("force_n")
    for v in (kg, n):
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float))):
            raise _bad("The load must be a number: `load_kg` or `force_n`.")
    force = float(n) if n is not None else float(kg) * G if kg is not None else 0.0
    if not 0 < force <= 1e6:
        raise _bad("Give the load as `load_kg` or `force_n`: a positive number (at most 1,000,000 N).")
    quality = args.get("quality") or "normal"
    if quality not in ("normal", "fine"):
        raise _bad("`quality` is 'normal' or 'fine'.")
    g = await POOL.run("fea_suggest", spec)
    setup = {"component": g["component"], "fixtures": g["fixtures"], "sliders": [], "quality": quality, "gravity": None,
             "loads": [{"faces": g["load_faces"], "force_n": force, "direction": g["direction"]}]}
    res = await POOL.run("fea", spec, setup, timeout=max(TIMEOUT_S, 90))
    r, mat, mesh = res["results"], res["material"], res["mesh"]
    sf = float(r["safety_factor_p99"])
    verdict = "holds with margin" if sf >= 2 else "holds, but the margin is thin" if sf >= 1.2 else "likely to fail"
    return {"ok": True, "load": f"{force:.1f} N (≈ {force / G:.2f} kg)", "how_it_is_held": g["description"],
            "component": res["component"], "safety_factor": _r(sf), "verdict": verdict,
            "safety_factor_is": f"{mat['strength_kind']} strength of {mat['name']} ({mat['strength_mpa']:g} MPa) ÷ the "
                                "99th-percentile von Mises stress; 2 or more counts as 'with margin', under 1.2 as 'likely to fail'",
            "stress_p99_mpa": _r(r["p99_von_mises_mpa"]), "stress_peak_mpa": _r(r["max_von_mises_mpa"], 1),
            "max_deflection_mm": _r(r["max_displacement_mm"], 3),
            "reaches_strength_at_n": _r(force * sf, 1),
            "mesh": f"{mesh['elements']:,} {mesh['element']}s, {mesh['size_mm']:.1f} mm, quality '{quality}'",
            "equilibrium_error": float(f"{float(r['equilibrium_error']):.1e}"),
            "notes": res.get("notes", [])}


async def _fix_warnings(args: dict, request: Request) -> dict:
    from .. import review

    spec = _need_spec(args)
    cid, option = args.get("check_id"), args.get("option")
    if cid is not None and not isinstance(cid, str):
        raise _bad("`check_id` is a check id from build_part's `fixes`.")
    if option is not None and (isinstance(option, bool) or not isinstance(option, int) or option < 0):
        raise _bad("`option` is 0 or a positive whole number.")
    ids, opt = ([cid], int(option or 0)) if cid else (None, None)
    out = await POOL.run("review_fix", spec, ids, opt, None, None, timeout=max(TIMEOUT_S, 120))
    b = out["build"]
    checks, summary = _checks(b)
    return {"ok": True, "changed": bool(out["applied"]), "summary": review.describe(out), "spec": out["spec"],
            "applied": [f"{s['text']} ({s['title']})" for s in out["steps"]],
            "tried_and_not_kept": [f"{x.get('text', '')} ({x.get('title', '')}): {x.get('detail', '')}" for x in out["rejected"]],
            "before_after": [{"check": x["title"], "before": (x["before"] or {}).get("status", "none"),
                              "after": (x["after"] or {}).get("status", "none"), "outcome": x["outcome"]} for x in out["table"]],
            "measured": _measured(b), "checks_summary": summary, "fixes_left": _fixes(out.get("remaining")), "saved": False}


async def _save_design(args: dict, request: Request) -> dict:
    spec = _need_spec(args)
    if args.get("name"):
        spec = _spec_from({"spec": spec, "name": args["name"]})
    b = await _build(spec)
    project = db.create_project(b["spec"]["name"], "mcp-" + secrets.token_hex(8))  # a space of its own: listed nowhere
    version = db.add_version(project["id"], b["spec"], db.summary_from_build(b),
                             "Saved by an assistant through FORGE's MCP tools", "mcp", None)
    share = db.create_share(project["id"], version["id"])
    _prune()
    m = _measured(b)
    return {"ok": True, "saved": True, "view_url": f"{_public_base(request)}/s/{share['token']}", "name": b["spec"]["name"],
            "measured": {k: m[k] for k in ("size_mm", "volume_cm3", "mass_g", "material")},
            "checks_summary": _checks(b)[1],
            "note": "Anyone with the link can view this design in 3D and download STEP and STL files from the page; "
                    "it is read-only, and it is this exact version."}


FUNCS = {"list_part_types": _list_part_types, "describe_part_type": _describe_part_type, "build_part": _build_part,
         "check_strength": _check_strength, "fix_warnings": _fix_warnings, "save_design": _save_design}


# ----------------------------------------------------------------------------- protocol
def _dumps(o: Any) -> str:
    return json.dumps(o, ensure_ascii=False, default=lambda v: v.item() if hasattr(v, "item") else str(v))


def _result(payload: dict, is_error: bool = False) -> dict:
    return {"content": [{"type": "text", "text": _dumps(payload)}], "isError": is_error}


async def call_tool(name: str, args: dict, request: Request) -> dict:
    """A tool's result. Refusals and failures are results too (`isError`), with the reasons, so the
    assistant can correct itself; only an unknown tool is a protocol error."""
    try:
        return _result(await FUNCS[name](args, request))
    except DesignError as e:
        return _result({"ok": False, "error": str(e), "reasons": e.errors}, True)
    except CadTimeout as e:
        from ..api import TIMEOUT_ADVICE

        return _result({"ok": False, "error": f"{e} {TIMEOUT_ADVICE}"}, True)
    except Exception:  # noqa: BLE001: the assistant gets a plain sentence, the log gets the traceback
        log.exception("MCP tool %s failed", name)
        return _result({"ok": False, "error": "FORGE hit an internal error running this tool. Try again, or change the design."}, True)


def _ok(mid: Any, result: dict) -> dict:
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def _err(mid: Any, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": message}}


async def handle(msg: Any, request: Request) -> dict | None:
    """One JSON-RPC message → its response, or None for a notification (and for a client's response)."""
    if not isinstance(msg, dict):
        return _err(None, -32600, "Invalid Request")
    if "method" not in msg:
        return None if ("result" in msg or "error" in msg) else _err(msg.get("id"), -32600, "Invalid Request")
    method, mid, params = msg["method"], msg.get("id"), msg.get("params") or {}
    if "id" not in msg:
        return None  # notifications/initialized, notifications/cancelled, …
    if not isinstance(method, str) or not isinstance(params, dict):
        return _err(mid, -32600, "Invalid Request")
    if method == "initialize":
        asked = params.get("protocolVersion")
        return _ok(mid, {"protocolVersion": asked if asked in PROTOCOLS else FALLBACK_PROTOCOL,
                         "capabilities": {"tools": {"listChanged": False}}, "serverInfo": SERVER_INFO,
                         "instructions": INSTRUCTIONS})
    if method == "ping":
        return _ok(mid, {})
    if method == "tools/list":
        return _ok(mid, {"tools": TOOLS})
    if method == "tools/call":
        name, args = params.get("name"), params.get("arguments") or {}
        if name not in FUNCS:
            return _err(mid, -32602, f"Unknown tool: {name}")
        if not isinstance(args, dict):
            return _err(mid, -32602, "`arguments` must be an object")
        return _ok(mid, await call_tool(name, args, request))
    return _err(mid, -32601, f"Method not found: {method}")


@router.post("/api/mcp")
async def mcp_post(request: Request):
    if not _origin_ok(request):
        return JSONResponse(_err(None, -32600, "This origin may not use FORGE's MCP endpoint."), status_code=403)
    try:
        msg = json.loads(await request.body())
    except Exception:  # noqa: BLE001
        return JSONResponse(_err(None, -32700, "Parse error"), status_code=400)
    if isinstance(msg, list):  # a batch (allowed by the 2025-03-26 revision)
        # One tool call per HTTP request: the rate limit counts requests, so a batch of tool calls
        # (each can be an FEA run) would multiply what one request is allowed to do.
        calls = sum(1 for m in msg if isinstance(m, dict) and m.get("method") == "tools/call")
        if not msg or len(msg) > 20 or calls > 1:
            return JSONResponse(_err(None, -32600, "Invalid Request: at most one tools/call per batch"
                                     if calls > 1 else "Invalid Request"), status_code=400)
        out = [r for r in [await handle(m, request) for m in msg] if r is not None]
        return JSONResponse(out) if out else Response(status_code=202)
    r = await handle(msg, request)
    return JSONResponse(r) if r is not None else Response(status_code=202)


@router.get("/api/mcp")
async def mcp_get():
    """No server-initiated stream is offered. A person who opens the address gets told what it is."""
    return JSONResponse({"error": "This is FORGE's MCP endpoint (Model Context Protocol, Streamable HTTP). Add this "
                                  "address to an MCP client such as Claude; it answers POST requests only."},
                        status_code=405, headers={"Allow": "POST"})
