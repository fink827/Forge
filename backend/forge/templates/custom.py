"""Generic feature-based part: a base body plus an ordered list of allowlisted operations.

This lets the AI describe parts that don't match a template (e.g. "a 50 mm cube with a 10 mm
through hole and filleted vertical edges", or "a revolved knob, shelled to 2 mm") while still
only using deterministic, validated geometry operations — never generated code.

Base bodies: box, cylinder, tube, or `revolve` (the first feature must then be a revolve that
adds material). Operations: hole, circular/grid hole patterns, pocket, slot, boss, revolve
(add or cut), linear pattern of an earlier hole/pocket/slot/boss, shell, fillet and chamfer.
"""
from __future__ import annotations

import math
from typing import Annotated, Any, Literal, Union

import cadquery as cq
from pydantic import BaseModel, Field, TypeAdapter

from ..threads import SIMPLIFIED_NOTE, SIZES, countersink_cones, iso, tap_cutter, thread_dims
from .base import Check, Component, FeatureNode, History, Param, Template

Num = Annotated[float, Field(ge=-1000, le=1000)]
Pos = Annotated[float, Field(gt=0, le=1000)]
Depth = Annotated[float, Field(ge=0, le=1000)]


class HoleOp(BaseModel):
    op: Literal["hole"]
    x: Num = 0
    y: Num = 0
    diameter: Pos
    depth: Depth = 0  # 0 = through


class CircularHolesOp(BaseModel):
    op: Literal["circular_holes"]
    count: Annotated[int, Field(ge=2, le=72)]
    pcd: Pos
    diameter: Pos
    depth: Depth = 0
    start_angle: Annotated[float, Field(ge=-360, le=360)] = 0
    cx: Num = 0
    cy: Num = 0


class GridHolesOp(BaseModel):
    op: Literal["grid_holes"]
    rows: Annotated[int, Field(ge=1, le=30)]
    cols: Annotated[int, Field(ge=1, le=30)]
    spacing_x: Pos
    spacing_y: Pos
    diameter: Pos
    depth: Depth = 0


class PocketOp(BaseModel):
    op: Literal["pocket"]
    x: Num = 0
    y: Num = 0
    length: Pos
    width: Pos
    depth: Pos
    corner_radius: Annotated[float, Field(ge=0, le=500)] = 0


class SlotOp(BaseModel):
    op: Literal["slot"]
    x: Num = 0
    y: Num = 0
    length: Pos
    width: Pos
    angle: Annotated[float, Field(ge=-360, le=360)] = 0
    depth: Depth = 0


class BossOp(BaseModel):
    op: Literal["boss"]
    x: Num = 0
    y: Num = 0
    diameter: Pos
    height: Pos
    hole_diameter: Depth = 0


class ThreadedHoleOp(BaseModel):
    """Tapped ISO metric coarse hole from the top face (real helical internal thread);
    depth 0 = through. `clearance` is radial (capped at h/4 to keep ≥ 50 % engagement)."""
    op: Literal["threaded_hole"]
    x: Num = 0
    y: Num = 0
    size: Literal[SIZES]  # type: ignore[valid-type]
    depth: Depth = 0
    clearance: Annotated[float, Field(ge=0, le=0.6)] = 0.15
    countersink: bool = True


def tap_clearance(f: ThreadedHoleOp) -> float:
    t = iso(f.size)
    return min(f.clearance, round(thread_dims(t["d"], t["P"])["depth"] / 4, 3))


class RevolveOp(BaseModel):
    """Closed (r, z) profile revolved about a vertical axis through (cx, cy).

    r is the radial distance from the axis (≥ 0), z the height. `add` unions the revolved body
    with the part (or forms the base when base_shape is `revolve`); `cut` removes it (grooves,
    countersinks, domed recesses)."""
    op: Literal["revolve"]
    profile: Annotated[list[Annotated[list[Annotated[float, Field(ge=-1000, le=1000)]],
                                      Field(min_length=2, max_length=2)]],
                       Field(min_length=3, max_length=64)]
    mode: Literal["add", "cut"] = "add"
    angle: Annotated[float, Field(gt=0, le=360)] = 360
    cx: Num = 0
    cy: Num = 0


class LinearPatternOp(BaseModel):
    """Repeat an earlier hole/pocket/slot/boss feature (1-based `target`) along one or two
    directions: instance (i, j) is offset by i·(dx, dy) + j·(dx2, dy2)."""
    op: Literal["linear_pattern"]
    target: Annotated[int, Field(ge=1, le=64)]
    count: Annotated[int, Field(ge=2, le=50)]
    dx: Num = 0
    dy: Num = 0
    count2: Annotated[int, Field(ge=1, le=50)] = 1
    dx2: Num = 0
    dy2: Num = 0


class ShellOp(BaseModel):
    """Hollow the part to a uniform wall `thickness`, leaving the top or bottom face open
    (or closed: an internal void)."""
    op: Literal["shell"]
    thickness: Pos
    open: Literal["top", "bottom", "none"] = "top"


class EdgeOp(BaseModel):
    op: Literal["fillet", "chamfer"]
    edges: Literal["vertical", "top", "bottom", "all"] = "all"
    size: Pos


Feature = Annotated[Union[HoleOp, ThreadedHoleOp, CircularHolesOp, GridHolesOp, PocketOp, SlotOp, BossOp, RevolveOp,
                          LinearPatternOp, ShellOp, EdgeOp],
                    Field(discriminator="op")]
FeatureList = TypeAdapter(list[Feature])
MAX_FEATURES = 24
MAX_PATTERN_INSTANCES = 400
PATTERNABLE = ("hole", "threaded_hole", "pocket", "slot", "boss")


def _segments_cross(a, b, c, d) -> bool:
    """Proper intersection of segments ab and cd (shared endpoints excluded)."""
    def orient(p, q, r):
        v = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        return 0 if abs(v) < 1e-12 else (1 if v > 0 else -1)
    o1, o2, o3, o4 = orient(a, b, c), orient(a, b, d), orient(c, d, a), orient(c, d, b)
    return o1 * o2 < 0 and o3 * o4 < 0


def profile_problems(pts: list[list[float]]) -> list[str]:
    e = []
    if any(r < 0 for r, _ in pts):
        e.append("radius values must be ≥ 0 (the profile may touch but not cross the axis)")
    area = 0.5 * sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
                     for i in range(len(pts)))
    if abs(area) < 1e-3:
        e.append("the profile encloses no area")
    n = len(pts)
    for i in range(n):
        if math.dist(pts[i], pts[(i + 1) % n]) < 1e-6:
            e.append("the profile has repeated consecutive points")
            break
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            if _segments_cross(pts[i], pts[(i + 1) % n], pts[j], pts[(j + 1) % n]):
                e.append("the profile edges cross each other")
                return e
    return e


def _half_size(f: Any) -> tuple[float, float]:
    """Axis-aligned half extents of a patternable feature's footprint (conservative for slots)."""
    if f.op in ("hole", "boss"):
        return f.diameter / 2, f.diameter / 2
    if f.op == "threaded_hole":
        r = iso(f.size)["d"] / 2 + f.clearance + (iso(f.size)["P"] if f.countersink else 0)
        return r, r
    if f.op == "pocket":
        return f.length / 2, f.width / 2
    return f.length / 2, f.length / 2  # slot at any angle stays within its half length


def _web(f: Any, vx: float, vy: float) -> float:
    """Material left between two neighbouring instances offset by (vx, vy)."""
    step = math.hypot(vx, vy)
    if f.op in ("hole", "boss"):
        return step - f.diameter
    if f.op == "threaded_hole":
        return step - 2 * _half_size(f)[0]
    if f.op == "pocket":  # rectangle extent along the step direction
        ux, uy = (abs(vx) / step, abs(vy) / step) if step else (1, 0)
        return step - (f.length * ux + f.width * uy)
    return step - f.length  # slot: conservative


class CustomPartTemplate(Template):
    id = "custom"
    name = "Custom Part (feature-based)"
    category = "General"
    description = (
        "Generic part: a box, cylinder, tube or revolved base body followed by an ordered list of "
        "features — holes, circular/grid hole patterns, pockets, slots, bosses, revolves (add or "
        "cut), linear patterns of earlier features, shell, fillets and chamfers. Hole, pocket, slot "
        "and boss features work from the top face (+Z)."
    )
    keywords = ("block", "cube", "cylinder", "tube", "spacer", "standoff", "puck", "disc", "disk",
                "revolved", "lathe", "turned part", "hollow box", "tray", "washer", "bar", "strip",
                "rod", "bushing", "shim", "slab", "pipe", "dowel", "peg")
    default_material = "pla"
    supports_features = True
    example_prompt = "A 50 mm cube with a 10 mm through hole in the middle and 3 mm fillets on the vertical edges."
    params = (
        Param("base_shape", "Base shape", "enum", "box", group="Base",
              description="Primitive body, or `revolve` to use the first (revolve) feature as the base",
              options=("box", "cylinder", "tube", "revolve")),
        Param("length", "Length", "float", 50.0, 1, 1000, "mm", "Base", "Box length (X)",
              aliases=("length", "long")),
        Param("width", "Width", "float", 50.0, 1, 1000, "mm", "Base", "Box width (Y)",
              aliases=("width", "wide")),
        Param("height", "Height", "float", 20.0, 0.5, 1000, "mm", "Base", "Height (Z)",
              aliases=("height", "tall", "thick", "thickness")),
        Param("diameter", "Diameter", "float", 40.0, 1, 1000, "mm", "Base",
              "Outer diameter for cylinder/tube",
              aliases=("diameter", "od", "outer diameter", "outside diameter", "across")),
        Param("inner_diameter", "Inner diameter", "float", 20.0, 0.5, 999, "mm", "Base",
              "Inner diameter for tube", aliases=("id", "inner diameter", "inside diameter")),
    )

    # ------------------------------------------------------------------ parsing / validation
    def parse_features(self, raw: list[dict] | None) -> tuple[list[Any], list[str]]:
        raw = raw or []
        if len(raw) > MAX_FEATURES:
            return [], [f"At most {MAX_FEATURES} features are supported."]
        try:
            return FeatureList.validate_python(raw), []
        except Exception as e:  # pydantic ValidationError
            msgs = []
            for err in getattr(e, "errors", lambda: [])():
                loc = ".".join(str(x) for x in err.get("loc", ()))
                msgs.append(f"Feature {loc}: {err.get('msg')}")
            return [], msgs or [str(e)]

    def validate(self, p):
        e = []
        if p["base_shape"] == "tube" and p["inner_diameter"] >= p["diameter"] - 1.0:
            e.append("Tube inner diameter must be at least 1 mm smaller than the outer diameter.")
        return e

    def _frame(self, p, feats) -> dict[str, float]:
        """Footprint half-extents and Z range of the base body."""
        if p["base_shape"] == "revolve" and feats and feats[0].op == "revolve":
            f = feats[0]
            rmax = max(r for r, _ in f.profile)
            zs = [z for _, z in f.profile]
            return {"ex": rmax + abs(f.cx), "ey": rmax + abs(f.cy), "z0": min(zs), "z1": max(zs)}
        if p["base_shape"] == "box":
            return {"ex": p["length"] / 2, "ey": p["width"] / 2, "z0": 0.0, "z1": p["height"]}
        return {"ex": p["diameter"] / 2, "ey": p["diameter"] / 2, "z0": 0.0, "z1": p["height"]}

    @staticmethod
    def _offsets(f: LinearPatternOp) -> list[tuple[float, float]]:
        return [(i * f.dx + j * f.dx2, i * f.dy + j * f.dy2)
                for j in range(f.count2) for i in range(f.count) if (i, j) != (0, 0)]

    def validate_features(self, p, feats) -> list[str]:
        e = []
        if p["base_shape"] == "revolve":
            if not feats or feats[0].op != "revolve" or feats[0].mode != "add":
                return ["With base shape 'revolve', the first feature must be a revolve with mode 'add' "
                        "— it defines the base body."]
        fr = self._frame(p, feats)
        ex, ey, h = fr["ex"], fr["ey"], fr["z1"] - fr["z0"]
        instances = 0
        for i, f in enumerate(feats, 1):
            if f.op in PATTERNABLE:
                if abs(f.x) > ex or abs(f.y) > ey:
                    e.append(f"Feature {i} ({f.op}) centre lies outside the part.")
            if f.op == "threaded_hole":
                hx, _ = _half_size(f)
                if abs(f.x) + hx > ex or abs(f.y) + hx > ey:
                    e.append(f"Feature {i}: {f.size.upper()} threaded hole breaks out of the side of the part.")
                if f.depth and f.depth < 3 * iso(f.size)["P"]:
                    e.append(f"Feature {i}: thread depth must be at least three pitches ({3 * iso(f.size)['P']:g} mm).")
            if f.op in ("hole", "threaded_hole", "circular_holes", "grid_holes", "slot") and f.depth > h:
                e.append(f"Feature {i} ({f.op}) depth exceeds part height; use 0 for through.")
            if f.op == "pocket" and f.depth >= h:
                e.append(f"Feature {i}: pocket depth must be less than the height (it would split the part).")
            if f.op == "circular_holes" and f.pcd / 2 + f.diameter / 2 > min(ex, ey):
                e.append(f"Feature {i}: bolt circle extends beyond the part.")
            if f.op == "grid_holes":
                gx = (f.cols - 1) * f.spacing_x / 2 + f.diameter / 2
                gy = (f.rows - 1) * f.spacing_y / 2 + f.diameter / 2
                if gx > ex or gy > ey:
                    e.append(f"Feature {i}: hole grid extends beyond the part.")
            if f.op == "revolve":
                for msg in profile_problems(f.profile):
                    e.append(f"Feature {i} (revolve): {msg}.")
            if f.op == "linear_pattern":
                if f.target >= i:
                    e.append(f"Feature {i}: linear pattern must reference an earlier feature (target < {i}).")
                    continue
                tgt = feats[f.target - 1]
                if tgt.op not in PATTERNABLE:
                    e.append(f"Feature {i}: can only pattern a hole, threaded hole, pocket, slot or boss "
                             f"(feature {f.target} is a {tgt.op}).")
                    continue
                if abs(f.dx) + abs(f.dy) < 1e-6 or (f.count2 > 1 and abs(f.dx2) + abs(f.dy2) < 1e-6):
                    e.append(f"Feature {i}: pattern spacing must be non-zero.")
                    continue
                offs = self._offsets(f)
                instances += len(offs)
                hx, hy = _half_size(tgt)
                if any(abs(tgt.x + ox) + hx > ex or abs(tgt.y + oy) + hy > ey for ox, oy in offs):
                    e.append(f"Feature {i}: pattern instances run past the edge of the part.")
                for vx, vy, n in ((f.dx, f.dy, f.count), (f.dx2, f.dy2, f.count2)):
                    if n > 1 and _web(tgt, vx, vy) <= 0:
                        e.append(f"Feature {i}: pattern spacing {math.hypot(vx, vy):g} mm makes the "
                                 f"{tgt.op} instances overlap.")
            if f.op == "shell":
                lim = min(h, 2 * ex, 2 * ey) / 2
                if f.thickness >= lim:
                    e.append(f"Feature {i}: shell thickness {f.thickness:g} mm must be < {lim:.2f} mm for this part.")
            if f.op == "fillet" or f.op == "chamfer":
                if f.edges == "vertical" and p["base_shape"] not in ("box",):
                    e.append(f"Feature {i}: a {p['base_shape']} base has no vertical edges — use "
                             "'top', 'bottom' or 'all'.")
                if f.size >= min(h, 2 * min(ex, ey)) / 2:
                    e.append(f"Feature {i}: {f.op} size {f.size:g} mm is too large for the part.")
        if instances > MAX_PATTERN_INSTANCES:
            e.append(f"Linear patterns create {instances} instances; the limit is {MAX_PATTERN_INSTANCES}.")
        return e

    # ------------------------------------------------------------------ geometry
    @staticmethod
    def _revolve_solid(f: RevolveOp) -> cq.Workplane:
        prof = cq.Workplane("XZ").polyline([tuple(pt) for pt in f.profile]).close()
        return prof.revolve(f.angle, (0, 0, 0), (0, 1, 0)).translate((f.cx, f.cy, 0))

    def _apply(self, body: cq.Workplane | None, f: Any, fr: dict, dx: float = 0.0, dy: float = 0.0):
        """Apply one operation (optionally shifted by dx, dy for pattern instances)."""
        z0, z1 = fr["z0"], fr["z1"]
        h = z1 - z0

        def drill(pts, d, depth):
            if depth == 0:
                tool = (cq.Workplane("XY").workplane(offset=z0 - 1).pushPoints(pts)
                        .circle(d / 2).extrude(h + 2))
            else:
                tool = (cq.Workplane("XY").workplane(offset=z1 - depth).pushPoints(pts)
                        .circle(d / 2).extrude(depth + 1))
            return body.cut(tool)

        if f.op == "hole":
            return drill([(f.x + dx, f.y + dy)], f.diameter, f.depth)
        if f.op == "threaded_hole":
            return cq.Workplane().add(body.val().cut(self._tap_tool(f, fr, [(dx, dy)])))
        if f.op == "circular_holes":
            pts = [(f.cx + f.pcd / 2 * math.cos(math.radians(f.start_angle + 360 * k / f.count)),
                    f.cy + f.pcd / 2 * math.sin(math.radians(f.start_angle + 360 * k / f.count)))
                   for k in range(f.count)]
            return drill(pts, f.diameter, f.depth)
        if f.op == "grid_holes":
            pts = [((i - (f.cols - 1) / 2) * f.spacing_x, (j - (f.rows - 1) / 2) * f.spacing_y)
                   for i in range(f.cols) for j in range(f.rows)]
            return drill(pts, f.diameter, f.depth)
        if f.op == "pocket":
            cut = (cq.Workplane("XY").workplane(offset=z1 - f.depth).center(f.x + dx, f.y + dy)
                   .rect(f.length, f.width).extrude(f.depth + 1))
            if f.corner_radius > 0:
                cut = cut.edges("|Z").fillet(min(f.corner_radius, min(f.length, f.width) / 2 - 0.01))
            return body.cut(cut)
        if f.op == "slot":
            zs, dz = (z0 - 1, h + 2) if f.depth == 0 else (z1 - f.depth, f.depth + 1)
            return body.cut(cq.Workplane("XY").workplane(offset=zs).center(f.x + dx, f.y + dy)
                            .slot2D(f.length, f.width, f.angle).extrude(dz))
        if f.op == "boss":
            boss = (cq.Workplane("XY").workplane(offset=z1 - 0.01).center(f.x + dx, f.y + dy)
                    .circle(f.diameter / 2).extrude(f.height + 0.01))
            body = body.union(boss)
            if f.hole_diameter > 0:
                body = body.cut(cq.Workplane("XY").workplane(offset=z1).center(f.x + dx, f.y + dy)
                                .circle(f.hole_diameter / 2).extrude(f.height + 1))
            return body
        if f.op == "revolve":
            solid = self._revolve_solid(f)
            if body is None:
                return solid
            return body.union(solid) if f.mode == "add" else body.cut(solid)
        if f.op == "shell":
            if f.open == "none":
                return body.shell(-f.thickness)
            return body.faces(">Z" if f.open == "top" else "<Z").shell(-f.thickness)
        if f.op in ("fillet", "chamfer"):
            sel = {"vertical": body.edges("|Z"), "top": body.faces(">Z").edges(),
                   "bottom": body.faces("<Z").edges(), "all": body.edges()}[f.edges]
            return sel.fillet(f.size) if f.op == "fillet" else sel.chamfer(f.size)
        raise ValueError(f"Unsupported operation {f.op}")

    _display = False

    def _tap_tool(self, f: ThreadedHoleOp, fr: dict, offsets: list[tuple[float, float]]) -> cq.Shape:
        """One cutting tool for every instance (a single boolean is far faster than one per hole).
        In display mode: the ISO 6410 simplified hole at the major diameter."""
        t, c = iso(f.size), tap_clearance(f)
        z0, z1 = fr["z0"], fr["z1"]
        through = f.depth == 0
        zb = z0 - t["P"] if through else z1 - f.depth
        tools = []
        for dx, dy in offsets:
            ctr = (f.x + dx, f.y + dy)
            if self._display:
                tools.append(cq.Solid.makeCylinder(t["d"] / 2 + c, z1 - zb + 1, cq.Vector(ctr[0], ctr[1], zb)))
                if f.countersink:
                    tools += countersink_cones(t["d"], t["P"], c, z1, z0 if through else None, ctr)
            else:
                tools.append(tap_cutter(t["d"], t["P"], zb, z1, c, ctr, f.countersink, through))
        return tools[0] if len(tools) == 1 else cq.Compound.makeCompound(tools)

    def build_features(self, p: dict[str, Any], feats: list[Any], display: bool = False) -> list[Component]:
        threaded = [i for i, f in enumerate(feats, 1) if f.op == "threaded_hole" or (
            f.op == "linear_pattern" and feats[f.target - 1].op == "threaded_hole")]
        self._display = display
        try:
            comps = self._build_features(p, feats)
        finally:
            self._display = False
        if threaded and not display:
            c = comps[0]
            c.mesh_scale = 3.0
            c.wall_exclude = tuple(self.node_name(i, feats[i - 1]) for i in threaded)
            c.display_shape = self.build_features(p, feats, display=True)[0].shape
            c.drawing_note = SIMPLIFIED_NOTE
        return comps

    def _build_features(self, p: dict[str, Any], feats: list[Any]) -> list[Component]:
        h = p["height"]
        fr = self._frame(p, feats)
        hist = History()
        start = 0
        if p["base_shape"] == "revolve":
            body = self._apply(None, feats[0], fr)
            hist(self.node_name(1, feats[0]), body)
            start = 1
        else:
            if p["base_shape"] == "box":
                body = cq.Workplane("XY").rect(p["length"], p["width"]).extrude(h)
            elif p["base_shape"] == "cylinder":
                body = cq.Workplane("XY").circle(p["diameter"] / 2).extrude(h)
            else:
                body = (cq.Workplane("XY").circle(p["diameter"] / 2).circle(p["inner_diameter"] / 2)
                        .extrude(h))
            hist(f"Base {p['base_shape']}", body)
        for i, f in enumerate(feats[start:], start + 1):
            if f.op == "linear_pattern":
                tgt = feats[f.target - 1]
                if tgt.op == "threaded_hole":
                    body = cq.Workplane().add(body.val().cut(self._tap_tool(tgt, fr, self._offsets(f))))
                else:
                    for ox, oy in self._offsets(f):
                        body = self._apply(body, tgt, fr, ox, oy)
            else:
                body = self._apply(body, f, fr)
            hist(self.node_name(i, f), body)
        return [Component("Part", body.val().clean(), history=hist.steps)]

    # ------------------------------------------------------------------ metadata
    @staticmethod
    def node_name(i: int, f: Any) -> str:
        return f"{i}. {f.op.replace('_', ' ')}"

    @staticmethod
    def _detail(f: Any) -> str:
        if f.op == "revolve":
            rs = [r for r, _ in f.profile]
            zs = [z for _, z in f.profile]
            return (f"{f.mode} · {len(f.profile)}-point profile r {min(rs):g}–{max(rs):g}, "
                    f"z {min(zs):g}–{max(zs):g} · {f.angle:g}°")
        if f.op == "linear_pattern":
            s = f"feature {f.target} × {f.count} @ ({f.dx:g}, {f.dy:g})"
            if f.count2 > 1:
                s += f" × {f.count2} @ ({f.dx2:g}, {f.dy2:g})"
            return s
        d = f.model_dump()
        d.pop("op")
        return ", ".join(f"{k}={v:g}" if isinstance(v, (int, float)) else f"{k}={v}" for k, v in d.items())

    def feature_tree_features(self, p, feats) -> list[FeatureNode]:
        nodes = []
        if p["base_shape"] != "revolve":
            base = {"box": f"{p['length']:g} × {p['width']:g} × {p['height']:g} mm",
                    "cylinder": f"Ø{p['diameter']:g} × {p['height']:g} mm",
                    "tube": f"Ø{p['diameter']:g}/Ø{p['inner_diameter']:g} × {p['height']:g} mm"}[p["base_shape"]]
            nodes.append(FeatureNode(f"Base {p['base_shape']}", "extrude", base,
                                     ["base_shape", "length", "width", "height", "diameter", "inner_diameter"]))
        for i, f in enumerate(feats, 1):
            ntype = {"linear_pattern": "linear pattern", "revolve": f"revolve-{f.mode}" if f.op == "revolve" else ""}
            nodes.append(FeatureNode(self.node_name(i, f), ntype.get(f.op) or f.op, self._detail(f)))
        return nodes

    def checks(self, p):
        h = p["height"]
        out = []
        if p["base_shape"] != "revolve":
            out.append(Check("height", "Base thickness", "pass" if h >= 1.2 else "warn", f"{h:.2f} mm", "h", "geometric"))
        if p["base_shape"] == "tube":
            w = (p["diameter"] - p["inner_diameter"]) / 2
            out.append(Check("tube", "Tube wall", "pass" if w >= 1.6 else "warn" if w >= 1.2 else "fail",
                             f"{w:.2f} mm", "(D − d)/2", "geometric"))
        return out

    def checks_features(self, p, feats) -> list[Check]:
        out: list[Check] = []
        for i, f in enumerate(feats, 1):
            if f.op == "shell":
                t = f.thickness
                out.append(Check(f"shell_{i}", f"Shell wall (feature {i})",
                                 "pass" if t >= 1.2 else "warn" if t >= 0.8 else "fail",
                                 f"{t:.2f} mm nominal wall, {f.open} face "
                                 f"{'closed (internal void — needs a drain hole for resin/powder processes)' if f.open == 'none' else 'open'}",
                                 "t_shell", "geometric"))
            if f.op == "linear_pattern":
                tgt = feats[f.target - 1]
                web = min(_web(tgt, vx, vy) for vx, vy, n in ((f.dx, f.dy, f.count), (f.dx2, f.dy2, f.count2))
                          if n > 1)
                d = tgt.diameter if tgt.op == "hole" else 1.2
                out.append(Check(f"pattern_{i}", f"Web between pattern instances (feature {i})",
                                 "pass" if web >= d else "warn" if web >= 0.8 else "fail",
                                 f"{web:.2f} mm between neighbouring {tgt.op}s"
                                 + (" (rule of thumb: ≥ 1 × hole Ø)" if tgt.op == "hole" else ""),
                                 "w = |Δ| − size", "rule"))
            if f.op == "threaded_hole":
                t = iso(f.size)
                c = tap_clearance(f)
                out.append(Check(f"thread_{i}", f"Tapped hole {f.size.upper()} (feature {i})",
                                 "pass" if t["P"] >= 1.0 else "warn" if t["P"] >= 0.7 else "fail",
                                 f"{f.size.upper()}×{t['P']:g}, radial clearance {c:g} mm"
                                 + (f" (capped from {f.clearance:g})" if c < f.clearance else "")
                                 + ". FDM threads finer than ~1 mm pitch print poorly — for these use a "
                                   "heat-set insert or tap the hole after printing.",
                                 "P ≥ 1 mm for printed threads", "rule"))
            if f.op == "revolve" and f.angle < 360:
                out.append(Check(f"revolve_{i}", f"Partial revolve (feature {i})", "info",
                                 f"{f.angle:g}° sweep starting on the +X side of the axis.", "", "rule"))
        return out
