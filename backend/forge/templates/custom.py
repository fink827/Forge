"""Generic feature-based part: a primitive base body plus an ordered list of allowlisted ops.

This lets the AI describe parts that don't match a template (e.g. "a 50 mm cube with a 10 mm
through hole and filleted vertical edges") while still only using deterministic, validated
geometry operations — never generated code.
"""
from __future__ import annotations

import math
from typing import Annotated, Any, Literal, Union

import cadquery as cq
from pydantic import BaseModel, Field, TypeAdapter

from .base import Check, Component, FeatureNode, History, Param, Template

Num = Annotated[float, Field(ge=-1000, le=1000)]
Pos = Annotated[float, Field(gt=0, le=1000)]


class HoleOp(BaseModel):
    op: Literal["hole"]
    x: Num = 0
    y: Num = 0
    diameter: Pos
    depth: Annotated[float, Field(ge=0, le=1000)] = 0  # 0 = through


class CircularHolesOp(BaseModel):
    op: Literal["circular_holes"]
    count: Annotated[int, Field(ge=2, le=72)]
    pcd: Pos
    diameter: Pos
    depth: Annotated[float, Field(ge=0, le=1000)] = 0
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
    depth: Annotated[float, Field(ge=0, le=1000)] = 0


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
    depth: Annotated[float, Field(ge=0, le=1000)] = 0


class BossOp(BaseModel):
    op: Literal["boss"]
    x: Num = 0
    y: Num = 0
    diameter: Pos
    height: Pos
    hole_diameter: Annotated[float, Field(ge=0, le=1000)] = 0


class EdgeOp(BaseModel):
    op: Literal["fillet", "chamfer"]
    edges: Literal["vertical", "top", "bottom", "all"] = "all"
    size: Pos


Feature = Annotated[Union[HoleOp, CircularHolesOp, GridHolesOp, PocketOp, SlotOp, BossOp, EdgeOp],
                    Field(discriminator="op")]
FeatureList = TypeAdapter(list[Feature])
MAX_FEATURES = 24


class CustomPartTemplate(Template):
    id = "custom"
    name = "Custom Part (feature-based)"
    category = "General"
    description = (
        "Generic prismatic part: a box, cylinder or tube base body followed by an ordered list of "
        "features — holes, circular/grid hole patterns, pockets, slots, bosses, fillets and "
        "chamfers. All features cut from or add to the top face (+Z)."
    )
    keywords = ("block", "cube", "cylinder", "tube", "spacer", "standoff", "puck", "disc", "disk")
    default_material = "pla"
    supports_features = True
    example_prompt = "A 50 mm cube with a 10 mm through hole in the middle and 3 mm fillets on the vertical edges."
    params = (
        Param("base_shape", "Base shape", "enum", "box", group="Base", description="Primitive body",
              options=("box", "cylinder", "tube")),
        Param("length", "Length", "float", 50.0, 1, 1000, "mm", "Base", "Box length (X)",
              aliases=("length", "long")),
        Param("width", "Width", "float", 50.0, 1, 1000, "mm", "Base", "Box width (Y)",
              aliases=("width", "wide")),
        Param("height", "Height", "float", 20.0, 0.5, 1000, "mm", "Base", "Height (Z)",
              aliases=("height", "tall", "thick", "thickness")),
        Param("diameter", "Diameter", "float", 40.0, 1, 1000, "mm", "Base",
              "Outer diameter for cylinder/tube", aliases=("diameter",)),
        Param("inner_diameter", "Inner diameter", "float", 20.0, 0.5, 999, "mm", "Base",
              "Inner diameter for tube"),
    )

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

    def _extent(self, p):
        if p["base_shape"] == "box":
            return p["length"] / 2, p["width"] / 2
        return p["diameter"] / 2, p["diameter"] / 2

    def validate_features(self, p, feats) -> list[str]:
        e = []
        ex, ey = self._extent(p)
        h = p["height"]
        for i, f in enumerate(feats, 1):
            if f.op in ("hole", "pocket", "slot", "boss"):
                if abs(f.x) > ex or abs(f.y) > ey:
                    e.append(f"Feature {i} ({f.op}) centre lies outside the part.")
            if f.op in ("hole", "circular_holes", "grid_holes", "slot") and f.depth > h:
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
            if f.op == "fillet" or f.op == "chamfer":
                if f.edges == "vertical" and p["base_shape"] != "box":
                    e.append(f"Feature {i}: a {p['base_shape']} has no vertical edges — use "
                             "'top', 'bottom' or 'all'.")
                if f.size >= min(h, 2 * min(ex, ey)) / 2:
                    e.append(f"Feature {i}: {f.op} size {f.size:g} mm is too large for the part.")
        return e

    def build_features(self, p: dict[str, Any], feats: list[Any]) -> list[Component]:
        h = p["height"]
        if p["base_shape"] == "box":
            body = cq.Workplane("XY").rect(p["length"], p["width"]).extrude(h)
        elif p["base_shape"] == "cylinder":
            body = cq.Workplane("XY").circle(p["diameter"] / 2).extrude(h)
        else:
            body = cq.Workplane("XY").circle(p["diameter"] / 2).circle(p["inner_diameter"] / 2).extrude(h)
        hist = History()
        hist(f"Base {p['base_shape']}", body)

        def drill(pts, d, depth):
            nonlocal body
            dz = h + 2 if depth == 0 else depth
            z0 = -1 if depth == 0 else h - depth
            body = body.cut(cq.Workplane("XY").workplane(offset=z0).pushPoints(pts)
                            .circle(d / 2).extrude(dz + (0 if depth == 0 else 1)))

        for i, f in enumerate(feats, 1):
            if f.op == "hole":
                drill([(f.x, f.y)], f.diameter, f.depth)
            elif f.op == "circular_holes":
                pts = [(f.cx + f.pcd / 2 * math.cos(math.radians(f.start_angle + 360 * k / f.count)),
                        f.cy + f.pcd / 2 * math.sin(math.radians(f.start_angle + 360 * k / f.count)))
                       for k in range(f.count)]
                drill(pts, f.diameter, f.depth)
            elif f.op == "grid_holes":
                pts = [((i - (f.cols - 1) / 2) * f.spacing_x, (j - (f.rows - 1) / 2) * f.spacing_y)
                       for i in range(f.cols) for j in range(f.rows)]
                drill(pts, f.diameter, f.depth)
            elif f.op == "pocket":
                cut = (cq.Workplane("XY").workplane(offset=h - f.depth).center(f.x, f.y)
                       .rect(f.length, f.width).extrude(f.depth + 1))
                if f.corner_radius > 0:
                    cut = cut.edges("|Z").fillet(min(f.corner_radius, min(f.length, f.width) / 2 - 0.01))
                body = body.cut(cut)
            elif f.op == "slot":
                dz = h + 2 if f.depth == 0 else f.depth + 1
                z0 = -1 if f.depth == 0 else h - f.depth
                body = body.cut(cq.Workplane("XY").workplane(offset=z0).center(f.x, f.y)
                                .slot2D(f.length, f.width, f.angle).extrude(dz))
            elif f.op == "boss":
                boss = (cq.Workplane("XY").workplane(offset=h - 0.01).center(f.x, f.y)
                        .circle(f.diameter / 2).extrude(f.height + 0.01))
                body = body.union(boss)
                if f.hole_diameter > 0:
                    body = body.cut(cq.Workplane("XY").workplane(offset=h).center(f.x, f.y)
                                    .circle(f.hole_diameter / 2).extrude(f.height + 1))
            elif f.op in ("fillet", "chamfer"):
                sel = {"vertical": body.edges("|Z"), "top": body.faces(">Z").edges(),
                       "bottom": body.faces("<Z").edges(), "all": body.edges()}[f.edges]
                body = sel.fillet(f.size) if f.op == "fillet" else sel.chamfer(f.size)
            hist(self.node_name(i, f), body)
        return [Component("Part", body.val().clean(), history=hist.steps)]

    @staticmethod
    def node_name(i: int, f: Any) -> str:
        return f"{i}. {f.op.replace('_', ' ')}"

    def feature_tree_features(self, p, feats) -> list[FeatureNode]:
        base = {"box": f"{p['length']:g} × {p['width']:g} × {p['height']:g} mm",
                "cylinder": f"Ø{p['diameter']:g} × {p['height']:g} mm",
                "tube": f"Ø{p['diameter']:g}/Ø{p['inner_diameter']:g} × {p['height']:g} mm"}[p["base_shape"]]
        nodes = [FeatureNode(f"Base {p['base_shape']}", "extrude", base,
                             ["base_shape", "length", "width", "height", "diameter", "inner_diameter"])]
        for i, f in enumerate(feats, 1):
            d = f.model_dump()
            op = d.pop("op")
            nodes.append(FeatureNode(self.node_name(i, f), op,
                                     ", ".join(f"{k}={v:g}" if isinstance(v, (int, float)) else f"{k}={v}"
                                               for k, v in d.items())))
        return nodes

    def checks(self, p):
        h = p["height"]
        out = [Check("height", "Base thickness", "pass" if h >= 1.2 else "warn", f"{h:.2f} mm", "h", "geometric")]
        if p["base_shape"] == "tube":
            w = (p["diameter"] - p["inner_diameter"]) / 2
            out.append(Check("tube", "Tube wall", "pass" if w >= 1.6 else "warn" if w >= 1.2 else "fail",
                             f"{w:.2f} mm", "(D − d)/2", "geometric"))
        return out
