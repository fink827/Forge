"""Grade a design against a written list of requirements (brief 07, section 3).

`evaluate(spec, requirements)` builds the spec with the CAD kernel, measures it, runs the
finite-element analysis on the fine mesh when a load is required, and says for each requirement
what was wanted, what was measured, whether it passed and how the number was obtained.

Deterministic engineering code: the same spec and requirements always give the same answer, and
nothing here is AI. A requirement it cannot check as written (an unknown key, a wrong type, an
unknown check id, a parameter the part type doesn't have) is refused with the reason, never
skipped: a typo must not pass.

Requirement keys (every key optional; an absent or null key is not checked):

    part_type          str     the spec's part type must be this one
    material           str     the spec's material id must be this one
    max_mass_g         number  mass (exact volume × density) ≤ this
    min_mass_g         number  mass ≥ this
    max_size_mm        [3]     bounding box ≤ this, both sorted largest-first (orientation-free)
    min_size_mm        [3]     bounding box ≥ this, same comparison
    load               object  {load_kg | force_n, min_safety_factor?, max_deflection_mm?}: FEA on
                               the fine mesh with the supports `fea.suggest` proposes
    no_failed_checks   bool    true: no check of the part has status `fail`
    no_warnings        bool    true: no check has status `warn` or `fail`
    checks_pass        [str]   each of these check ids has status `pass`
    params             object  name → {"min", "max"} or {"equals"} on the spec's parameters
    derived            object  name → {"min", "max"} or {"equals"} on the part type's derived values
"""
from __future__ import annotations

import math
import re
from typing import Any

from .engine import DesignError, build_design
from .materials import MATERIALS
from .spec import DesignSpec, default_spec, resolve
from .templates import TEMPLATES

G = 9.80665
KEYS = ("part_type", "material", "max_mass_g", "min_mass_g", "max_size_mm", "min_size_mm", "load",
        "no_failed_checks", "no_warnings", "checks_pass", "params", "derived")
LOAD_KEYS = ("load_kg", "force_n", "min_safety_factor", "max_deflection_mm")
RANGE_KEYS = ("min", "max", "equals")
MAX_FORCE_N = 1e6  # as check_strength
# Measured mass and size are compared allowing for the kernel's floating-point noise only: an exact
# 40 × 20 × 10 mm block measures 7999.999999999998 mm³. One part in 10⁹ (a nanometre on a metre).
REL_NOISE = 1e-9
_NUM = re.compile(r"-?\d+(?:\.\d+)?")
_RATIO = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*:\s*1\s*$")


# ----------------------------------------------------------------------------- shared with the MCP tools
def measured(b: dict) -> dict:
    """The numbers of a build an assistant may quote, with how each was obtained (build_part's
    `measured` block)."""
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


def strength_setup(g: dict, force_n: float, quality: str) -> dict:
    """The FEA setup check_strength uses: FORGE's suggested supports and load faces (`fea.suggest`)."""
    return {"component": g["component"], "fixtures": g["fixtures"], "sliders": [], "quality": quality, "gravity": None,
            "loads": [{"faces": g["load_faces"], "force_n": force_n, "direction": g["direction"]}]}


def _r(x: Any, n: int = 2) -> Any:
    return round(float(x), n) if isinstance(x, (int, float)) and not isinstance(x, bool) else x


# ----------------------------------------------------------------------------- validation
def _is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def derived_number(v: Any) -> float | None:
    """A derived value as one number, when it is one: a number, a string holding exactly one number
    with its unit ('36.0 mm', 'Ø3.4 mm', '1.12 %'), or a ratio written 'N : 1'. Anything else
    ('66.52 × 50 mm', 'M8×1.25 (ISO coarse)') can only be compared with `equals`."""
    if _is_num(v):
        return float(v)
    if not isinstance(v, str):
        return None
    m = _RATIO.match(v)
    if m:
        return float(m.group(1))
    nums = _NUM.findall(v)
    return float(nums[0]) if len(nums) == 1 else None


def _range(where: str, rng: Any, numeric: bool, errors: list[str]) -> None:
    """A {"min", "max"} or {"equals"} object. `numeric` = min/max are allowed."""
    if not isinstance(rng, dict) or not rng:
        errors.append(f"{where}: give an object with 'min' and/or 'max', or 'equals'.")
        return
    extra = [k for k in rng if k not in RANGE_KEYS]
    if extra:
        errors.append(f"{where}: unknown key(s) {', '.join(map(repr, extra))}; use 'min', 'max' or 'equals'.")
    if "equals" in rng:
        if "min" in rng or "max" in rng:
            errors.append(f"{where}: give 'equals' or a 'min'/'max' range, not both.")
        if not (_is_num(rng["equals"]) or isinstance(rng["equals"], (str, bool))):
            errors.append(f"{where}: 'equals' must be a number, a string or true/false.")
        return
    for k in ("min", "max"):
        if k in rng and not _is_num(rng[k]):
            errors.append(f"{where}: '{k}' must be a number.")
    if not numeric and ("min" in rng or "max" in rng):
        errors.append(f"{where}: this value isn't a single number, so only 'equals' can check it.")
    if _is_num(rng.get("min")) and _is_num(rng.get("max")) and rng["min"] > rng["max"]:
        errors.append(f"{where}: 'min' ({rng['min']:g}) is larger than 'max' ({rng['max']:g}).")


def _size(key: str, v: Any, errors: list[str]) -> None:
    if not (isinstance(v, list) and len(v) == 3 and all(_is_num(x) and x > 0 for x in v)):
        errors.append(f"{key}: give three positive numbers in millimetres, e.g. [80, 40, 60] (order doesn't matter).")


def validate(requirements: Any, spec: dict) -> tuple[dict, list[str]]:
    """The requirements with null keys dropped, and every reason they can't be checked as written
    (except check ids, which need the built part). `spec` is the canonical spec being graded."""
    if not isinstance(requirements, dict):
        return {}, ["`requirements` must be a JSON object (see check_requirements' description for its keys)."]
    errors: list[str] = []
    unknown = [k for k in requirements if k not in KEYS]
    if unknown:
        errors.append("Unknown requirement key(s): " + ", ".join(map(repr, unknown)) + ". Known keys: " + ", ".join(KEYS) + ".")
    req = {k: v for k, v in requirements.items() if k in KEYS and v is not None}
    if not req and not unknown:
        errors.append("There is nothing to check: give at least one requirement.")
    ref = req.get("part_type")
    if "part_type" in req and (not isinstance(ref, str) or ref not in TEMPLATES):
        errors.append(f"part_type: unknown part type {ref!r}. Part types: " + ", ".join(TEMPLATES) + ".")
        ref = None
    ref = ref or spec["template"]
    if "material" in req and (not isinstance(req["material"], str) or req["material"] not in MATERIALS):
        errors.append(f"material: unknown material {req['material']!r}. Materials: " + ", ".join(MATERIALS) + ".")
    for k in ("max_mass_g", "min_mass_g"):
        if k in req and not (_is_num(req[k]) and req[k] > 0):
            errors.append(f"{k}: must be a positive number of grams.")
    if _is_num(req.get("min_mass_g")) and _is_num(req.get("max_mass_g")) and req["min_mass_g"] > req["max_mass_g"]:
        errors.append("min_mass_g is larger than max_mass_g: no part can meet both.")
    for k in ("max_size_mm", "min_size_mm"):
        if k in req:
            _size(k, req[k], errors)
    if "load" in req:
        ld = req["load"]
        if not isinstance(ld, dict):
            errors.append("load: must be an object {load_kg or force_n, min_safety_factor, max_deflection_mm}.")
        else:
            extra = [k for k in ld if k not in LOAD_KEYS]
            if extra:
                errors.append("load: unknown key(s) " + ", ".join(map(repr, extra)) + "; known: " + ", ".join(LOAD_KEYS) + ".")
            given = [k for k in ("load_kg", "force_n") if ld.get(k) is not None]
            if len(given) != 1:
                errors.append("load: give the load as exactly one of load_kg or force_n.")
            else:
                v = ld[given[0]]
                force = (v * G if given[0] == "load_kg" else v) if _is_num(v) else None
                if force is None or not 0 < force <= MAX_FORCE_N:
                    errors.append(f"load: {given[0]} must be a positive number (at most {MAX_FORCE_N:,.0f} N).")
            for k in ("min_safety_factor", "max_deflection_mm"):
                if ld.get(k) is not None and not (_is_num(ld[k]) and ld[k] > 0):
                    errors.append(f"load: {k} must be a positive number.")
            if ld.get("min_safety_factor") is None and ld.get("max_deflection_mm") is None:
                errors.append("load: say what the load must satisfy: min_safety_factor and/or max_deflection_mm.")
    for k in ("no_failed_checks", "no_warnings"):
        if k in req and not isinstance(req[k], bool):
            errors.append(f"{k}: must be true or false.")
    if "checks_pass" in req:
        cp = req["checks_pass"]
        if not (isinstance(cp, list) and cp and all(isinstance(c, str) and c for c in cp)):
            errors.append("checks_pass: must be a non-empty list of check ids (strings), as build_part's `checks` lists them.")
    if "params" in req:
        ps = req["params"]
        tpl = TEMPLATES[ref]
        if not isinstance(ps, dict) or not ps:
            errors.append("params: must be an object of parameter name → {min, max} or {equals}.")
        else:
            names = {p.name: p for p in tpl.params}
            for name, rng in ps.items():
                if name not in names:
                    errors.append(f"params: a {tpl.name} has no parameter {name!r}. Its parameters: " + ", ".join(names) + ".")
                    continue
                _range(f"params.{name}", rng, names[name].kind in ("float", "int"), errors)
    if "derived" in req:
        ds = req["derived"]
        if not isinstance(ds, dict) or not ds:
            errors.append("derived: must be an object of derived value name → {min, max} or {equals}.")
        else:
            values = _derived_of(spec if spec["template"] == ref else default_spec(ref))
            for name, rng in ds.items():
                if name not in values:
                    errors.append(f"derived: a {TEMPLATES[ref].name} has no derived value {name!r}. "
                                  + ("Its derived values: " + ", ".join(map(repr, values)) + "." if values
                                     else "It has no derived values."))
                    continue
                _range(f"derived.{name}", rng, derived_number(values[name]) is not None, errors)
    return req, errors


def _derived_of(spec: dict) -> dict:
    rd = resolve(spec)
    return rd.template.derived(rd.params) if rd.ok else {}


def _canonical(spec: Any) -> dict:
    if not isinstance(spec, dict):
        raise DesignError("The spec must be the object build_part returned.")
    try:
        rd = resolve(DesignSpec.model_validate(spec))
    except Exception as e:  # noqa: BLE001: pydantic's message is the reason
        raise DesignError("Invalid design specification.", [str(e)]) from e
    if not rd.ok:
        raise DesignError("The design violates its constraints.", rd.errors)
    return rd.canonical()


def check_static(spec: Any, requirements: Any) -> tuple[dict, dict]:
    """Everything that can be refused without building the part: (canonical spec, requirements).
    Cheap; the MCP tool runs it before it hands the work to a CAD worker."""
    canon = _canonical(spec)
    req, errors = validate(requirements, canon)
    if errors:
        raise DesignError("The requirements can't be checked as written.", errors)
    return canon, req


# ----------------------------------------------------------------------------- grading
def _le(a: float, b: float) -> bool:
    """a ≤ b, allowing for floating-point noise in a measured `a` (REL_NOISE)."""
    return a <= b + REL_NOISE * max(abs(a), abs(b), 1.0)


def _within(v: float, rng: dict) -> bool:
    return (rng.get("min") is None or v >= rng["min"]) and (rng.get("max") is None or v <= rng["max"])


def _wanted(rng: dict, unit: str = "") -> str:
    if "equals" in rng:
        return f"= {rng['equals']}" + (f" {unit}" if unit and _is_num(rng['equals']) else "")
    lo, hi = rng.get("min"), rng.get("max")
    if lo is not None and hi is not None:
        return f"{lo:g} ≤ x ≤ {hi:g}" + (f" {unit}" if unit else "")
    return (f"≥ {lo:g}" if lo is not None else f"≤ {hi:g}") + (f" {unit}" if unit else "")


def _equals(v: Any, want: Any) -> bool:
    if _is_num(want) and _is_num(v):
        return float(v) == float(want)
    return v == want


def evaluate(spec: dict, requirements: dict) -> dict:
    """Grade `spec` against `requirements` (see the module docstring). Raises DesignError when the
    spec is invalid or the requirements can't be checked as written."""
    canon, req = check_static(spec, requirements)
    b = build_design(canon)
    a = b["analysis"]
    checks = {c["id"]: c for c in a["checks"]}
    ref = req.get("part_type") or canon["template"]

    if "checks_pass" in req:  # check ids are known only once a part is built
        known = set(checks)
        if ref != canon["template"]:
            known = {c["id"] for c in build_design(default_spec(ref))["analysis"]["checks"]}
        bad = [c for c in req["checks_pass"] if c not in known]
        if bad:
            raise DesignError("The requirements can't be checked as written.", [
                f"checks_pass: a {TEMPLATES[ref].name} has no check {c!r}." for c in bad]
                + [f"Its check ids: {', '.join(sorted(known))}."])

    rows: list[dict] = []

    def row(name: str, wanted: str, meas: str, ok: bool, how: str, **extra: Any) -> None:
        rows.append({"requirement": name, "wanted": wanted, "measured": meas, "passed": bool(ok), "how": how, **extra})

    t = a["totals"]
    if "part_type" in req:
        row("part_type", req["part_type"], canon["template"], canon["template"] == req["part_type"],
            "the spec's part type")
    if "material" in req:
        row("material", f"{req['material']} ({MATERIALS[req['material']]['name']})",
            f"{canon['material']} ({MATERIALS.get(canon['material'], {}).get('name', '?')})",
            canon["material"] == req["material"], "the spec's material")
    mass = float(t["mass_g"])
    how_mass = "volume × density, exact solid (compared allowing 1 part in 10⁹ of floating-point noise)" + (" (sum of the parts of the assembly, each × its quantity)"
                                                  if len(a.get("components") or []) > 1 else "")
    if "max_mass_g" in req:
        row("max_mass_g", f"≤ {req['max_mass_g']:g} g", f"{mass:.2f} g", _le(mass, req["max_mass_g"]), how_mass,
            value=mass, limit=req["max_mass_g"])
    if "min_mass_g" in req:
        row("min_mass_g", f"≥ {req['min_mass_g']:g} g", f"{mass:.2f} g", _le(req["min_mass_g"], mass), how_mass,
            value=mass, limit=req["min_mass_g"])
    size = sorted((float(x) for x in t["bbox_size"]), reverse=True)
    how_size = ("bounding box of the exact CAD solid; both sides sorted largest-first, so orientation doesn't "
                "matter; each of the three must be within (allowing 1 part in 10⁹ of floating-point noise)")
    for k, le in (("max_size_mm", True), ("min_size_mm", False)):
        if k in req:
            want = sorted((float(x) for x in req[k]), reverse=True)
            ok = all(_le(s, w) if le else _le(w, s) for s, w in zip(size, want))
            row(k, ("≤ " if le else "≥ ") + " × ".join(f"{w:g}" for w in want) + " mm (largest first)",
                " × ".join(f"{s:.2f}" for s in size) + " mm (largest first)", ok, how_size, value=size, limit=want)

    strength = None
    if "load" in req:
        ld = req["load"]
        force = float(ld["force_n"]) if ld.get("force_n") is not None else float(ld["load_kg"]) * G
        load_txt = f"{force:.1f} N (≈ {force / G:.2f} kg)"
        sf_min, d_max = ld.get("min_safety_factor"), ld.get("max_deflection_mm")
        try:
            from . import fea

            g = fea.suggest(canon)
            res = fea.run_fea(canon, strength_setup(g, force, "fine"))
        except DesignError as e:  # e.g. threaded parts: no FEA of a helix; then the requirement isn't shown to hold
            why = str(e)
            for k, w in (("min_safety_factor", sf_min), ("max_deflection_mm", d_max)):
                if w is not None:
                    row(f"load.{k}", (f"≥ {w:g}" if k == "min_safety_factor" else f"≤ {w:g} mm") + f" under {load_txt}",
                        f"not analysable: {why}", False, "finite-element analysis could not run on this part")
        else:
            r, mat, mesh = res["results"], res["material"], res["mesh"]
            sf, disp = float(r["safety_factor_p99"]), float(r["max_displacement_mm"])
            mesh_txt = f"{mesh['elements']:,} {mesh['element']}s, {mesh['size_mm']:.2f} mm"
            held = g["description"]
            strength = {"load": load_txt, "how_it_is_held": held, "safety_factor": _r(sf),
                        "max_deflection_mm": _r(disp, 3), "stress_p99_mpa": _r(r["p99_von_mises_mpa"]),
                        "mesh": mesh_txt + ", quality 'fine'", "equilibrium_error": float(f"{float(r['equilibrium_error']):.1e}")}
            if sf_min is not None:
                row("load.min_safety_factor", f"≥ {sf_min:g} under {load_txt}", f"{sf:.2f}", sf >= sf_min,
                    f"linear-static FEA on the fine mesh ({mesh_txt}): {mat['strength_kind']} strength of {mat['name']} "
                    f"({mat['strength_mpa']:g} MPa) ÷ the 99th-percentile von Mises stress. {held}",
                    value=sf, limit=sf_min)
            if d_max is not None:
                row("load.max_deflection_mm", f"≤ {d_max:g} mm under {load_txt}", f"{disp:.3f} mm", disp <= d_max,
                    f"largest displacement of the fine-mesh FEA ({mesh_txt}). {held}", value=disp, limit=d_max)

    if req.get("no_failed_checks"):
        bad = [c["id"] for c in a["checks"] if c["status"] == "fail"]
        row("no_failed_checks", "no check fails", f"{len(bad)} fail" + (": " + ", ".join(bad) if bad else ""),
            not bad, f"status of FORGE's {len(a['checks'])} checks of this part")
    if req.get("no_warnings"):
        bad = [f"{c['id']} ({c['status']})" for c in a["checks"] if c["status"] in ("warn", "fail")]
        row("no_warnings", "no check warns or fails", f"{len(bad)} warn or fail" + (": " + ", ".join(bad) if bad else ""),
            not bad, f"status of FORGE's {len(a['checks'])} checks of this part")
    for cid in req.get("checks_pass") or []:
        c = checks.get(cid)
        row(f"checks_pass.{cid}", "pass", c["status"] if c else f"no such check on a {TEMPLATES[canon['template']].name}",
            bool(c) and c["status"] == "pass", (c["title"] + ": " + c["detail"]) if c else "the part is another part type")

    params = canon["params"]
    for name, rng in (req.get("params") or {}).items():
        unit = TEMPLATES[ref].param(name).unit or ""
        if name not in params or canon["template"] != ref:
            row(f"params.{name}", _wanted(rng, unit), f"the part is a {canon['template']}, not a {ref}", False,
                "the spec's parameter")
            continue
        v = params[name]
        ok = _equals(v, rng["equals"]) if "equals" in rng else (_is_num(v) and _within(float(v), rng))
        row(f"params.{name}", _wanted(rng, unit), f"{v} {unit}".strip(), ok, "the spec's parameter, exact", value=v)

    values = a.get("derived") or {}
    for name, rng in (req.get("derived") or {}).items():
        if name not in values:
            row(f"derived.{name}", _wanted(rng), f"the part is a {canon['template']}, not a {ref}", False,
                "the part type's derived value")
            continue
        v = values[name]
        if "equals" in rng:
            ok = _equals(v, rng["equals"]) or (_is_num(rng["equals"]) and derived_number(v) == float(rng["equals"]))
        else:
            n = derived_number(v)
            ok = n is not None and _within(n, rng)
        row(f"derived.{name}", _wanted(rng), str(v), ok,
            "computed by the part type from the parameters (closed-form), compared as displayed: rounded to the digits shown",
            value=derived_number(v))

    met = sum(1 for x in rows if x["passed"])
    out: dict[str, Any] = {"ok": True, "passed": met == len(rows), "met": met, "total": len(rows), "results": rows,
                           "spec": canon, "measured": measured(b)}
    if strength:
        out["strength"] = strength
    return out
