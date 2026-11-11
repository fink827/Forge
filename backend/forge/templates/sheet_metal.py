"""Bent sheet-metal bracket with its flat pattern.

One bend joins two flanges. The flanges are dimensioned the way a drawing does it: from the
outside of the sheet to the outside corner where the two outer faces would meet (the outside
mould line). The flat blank a shop cuts is shorter than the two flange lengths added together,
by the bend deduction:

    bend allowance   BA   = θ · (R + K·T)          length of the neutral axis through the bend
    outside setback  OSSB = (R + T) · tan(θ / 2)
    bend deduction   BD   = 2 · OSSB − BA
    flat length      L    = A + B − BD

with θ the bend angle (the angle the flange is turned through), R the inside radius, T the
thickness and K the K-factor: where the neutral axis sits through the thickness (0.5 = the
middle; real values are 0.3 to 0.5 and depend on the material, the tooling and R/T — ask the
shop for theirs).
"""
from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any

import cadquery as cq

from ..parsing import METRIC_CLEARANCE
from .base import Check, Component, FeatureNode, History, Param, Template

if TYPE_CHECKING:
    from ..parsing import ParseContext


def bend_math(T: float, R: float, K: float, angle_deg: float, A: float, B: float) -> dict[str, float]:
    th = math.radians(angle_deg)
    BA = th * (R + K * T)
    OSSB = (R + T) * math.tan(th / 2)
    BD = 2 * OSSB - BA
    return {"theta": th, "BA": BA, "OSSB": OSSB, "BD": BD, "flat_a": A - OSSB, "flat_b": B - OSSB,
            "L": A + B - BD}


class SheetMetalBracketTemplate(Template):
    id = "sheet_metal_bracket"
    name = "Sheet-Metal Bracket"
    category = "Sheet metal"
    description = (
        "A bracket bent from flat sheet: two flanges joined by one bend, with screw holes in each. "
        "FORGE unfolds it with the bend-allowance formula and exports the flat pattern as a DXF "
        "(cut outline, holes and the bend line) for laser or waterjet cutting."
    )
    keywords = ("sheet metal", "sheet-metal", "sheetmetal", "bent bracket", "folded bracket", "bent sheet",
                "flat pattern", "laser cut bracket", "press brake")
    default_material = "al6061"
    has_flat_pattern = True
    example_prompt = "Make a sheet metal bracket from 2 mm aluminium, 40 mm and 30 mm flanges, 50 mm wide, with two M4 holes in each flange."
    params = (
        Param("thickness", "Sheet thickness", "float", 2.0, 0.5, 6, "mm", "Sheet", "Thickness of the sheet",
              aliases=("thickness", "thick", "gauge")),
        Param("width", "Width", "float", 50.0, 10, 500, "mm", "Sheet", "Width along the bend line",
              aliases=("width", "wide")),
        Param("flange_a", "Base flange", "float", 40.0, 5, 500, "mm", "Flanges",
              "Outside length of the flange lying flat, to the outside corner", aliases=("base flange", "flange a", "base")),
        Param("flange_b", "Upright flange", "float", 30.0, 5, 500, "mm", "Flanges",
              "Outside length of the bent-up flange, to the outside corner", aliases=("upright flange", "flange b", "upright")),
        Param("bend_angle", "Bend angle", "float", 90.0, 10, 150, "°", "Bend",
              "Angle the upright is turned through (90° makes an L)", aliases=("bend angle",)),
        Param("bend_radius", "Inside bend radius", "float", 2.0, 0.2, 30, "mm", "Bend",
              "Inside radius of the bend", aliases=("bend radius", "inside radius", "radius")),
        Param("k_factor", "K-factor", "float", 0.44, 0.25, 0.5, "", "Bend",
              "Position of the neutral axis through the thickness (0.5 = the middle)", aliases=("k factor", "k-factor")),
        Param("holes_a", "Holes in base", "int", 2, 0, 6, "", "Holes", "Screw holes across the base flange"),
        Param("holes_b", "Holes in upright", "int", 2, 0, 6, "", "Holes", "Screw holes across the upright flange"),
        Param("hole_diameter", "Hole Ø", "float", 4.5, 1, 30, "mm", "Holes", "Diameter of every hole (4.5 clears M4)",
              aliases=("hole diameter", "hole", "holes")),
        Param("hole_edge", "Hole to flange end", "float", 10.0, 2, 250, "mm", "Holes",
              "Distance from each hole's centre to the free end of its flange"),
    )

    # ---- offline request parsing ------------------------------------------------
    def parse_text(self, ctx: ParseContext) -> str:
        num = r"(\d+(?:\.\d+)?)"
        m = ctx.find(rf"{num}\s*mm\s+(?:thick\s+)?(?:sheet|steel|stainless|alumini?um|brass|metal|plate)\b")
        if m:
            ctx.set("thickness", float(m.group(1)))
            ctx.consume(m, " " + m.group(0).split()[-1] + " ")  # keep the material word for the material matcher
        m = ctx.find(rf"{num}\s*(?:mm)?\s*(?:and|x|by|,)\s*{num}\s*mm\s+flanges?")
        if m:
            ctx.set("flange_a", float(m.group(1)))
            ctx.set("flange_b", float(m.group(2)))
            ctx.consume(m)
        m = ctx.find(rf"{num}\s*mm\s+(?:inside\s+)?(?:bend\s+)?radius|(?:bend\s+)?radius\s+(?:of\s+)?{num}\s*mm")
        if m:
            ctx.set("bend_radius", float(m.group(1) or m.group(2)))
            ctx.consume(m)
        m = ctx.find(rf"(?:bent|bend|folded|fold)\s+(?:at\s+|to\s+|by\s+)?{num}\s*(?:°|deg(?:rees?)?)|{num}\s*(?:°|deg(?:rees?)?)\s+bend")
        if m:
            ctx.set("bend_angle", float(m.group(1) or m.group(2)))
            ctx.consume(m)
        m = ctx.find(rf"k[\s-]?factor\s+(?:of\s+)?{num}")
        if m:
            ctx.set("k_factor", float(m.group(1)))
            ctx.consume(m)
        words = {"no": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
        m = ctx.find(r"(\d+|no|one|two|three|four|five|six)\s+(?:m\d+(?:\.\d+)?\s+)?(?:screw\s+|bolt\s+|mounting\s+)?holes?\s+(?:in|on|per)\s+(?:each|every|both)\s+flanges?")
        if m:
            n = int(m.group(1)) if m.group(1).isdigit() else words[m.group(1)]
            ctx.set("holes_a", n)
            ctx.set("holes_b", n)
            ctx.consume(m)
        m = ctx.find(r"\b(?:no|without)\s+(?:screw\s+|bolt\s+|mounting\s+)?holes\b")
        if m:
            ctx.set("holes_a", 0)
            ctx.set("holes_b", 0)
            ctx.consume(m)
        if ctx.fastener and ctx.fastener in METRIC_CLEARANCE:
            ctx.set("hole_diameter", METRIC_CLEARANCE[ctx.fastener])
        return ctx.text

    def _m(self, p) -> dict[str, float]:
        return bend_math(p["thickness"], p["bend_radius"], p["k_factor"], p["bend_angle"], p["flange_a"], p["flange_b"])

    def _hole_ys(self, p, n: int) -> list[float]:
        W = p["width"]
        return [W * (i + 1) / (n + 1) - W / 2 for i in range(n)]

    def validate(self, p):
        e = []
        m = self._m(p)
        d = p["hole_diameter"]
        for name, flat, n in (("base", m["flat_a"], p["holes_a"]), ("upright", m["flat_b"], p["holes_b"])):
            if flat < 1.0:
                e.append(f"The {name} flange is too short for this bend: only {flat:.1f} mm of it would stay flat. "
                         f"It needs more than {m['OSSB'] + 1:.1f} mm.")
            elif n:
                if p["hole_edge"] - d / 2 < 1.0:
                    e.append("Holes are closer than 1 mm to the end of their flange.")
                if p["hole_edge"] + d / 2 > flat - 0.5:
                    e.append(f"The holes in the {name} flange run into the bend: move them towards the flange end "
                             f"or lengthen the flange (flat part {flat:.1f} mm).")
                pitch = p["width"] / (n + 1)
                if pitch < d + 1.0 or pitch - d / 2 < 1.0:
                    e.append(f"{n} hole{'s' if n != 1 else ''} of Ø{d:g} {'don' if n != 1 else 'doesn'}'t fit across a {p['width']:g} mm width.")
        return e

    def build(self, p: dict[str, Any]) -> list[Component]:
        m = self._m(p)
        T, R, W, th = p["thickness"], p["bend_radius"], p["width"], m["theta"]
        a, b = m["flat_a"], m["flat_b"]
        cx, cz = a, R + T                      # centre of the bend, in the x–z section
        s, c = math.sin(th), math.cos(th)
        sh, ch = math.sin(th / 2), math.cos(th / 2)
        d = (c, s)                             # direction of the upright
        n = (-s, c)                            # its inward normal (towards the bend centre side)
        p2 = (cx + (R + T) * s, cz - (R + T) * c)
        p3 = (p2[0] + b * d[0], p2[1] + b * d[1])
        p4 = (p3[0] + T * n[0], p3[1] + T * n[1])
        p5 = (cx + R * s, cz - R * c)
        h = History()
        prof = (cq.Workplane("XZ").moveTo(0, 0).lineTo(a, 0)
                .threePointArc((cx + (R + T) * sh, cz - (R + T) * ch), p2)
                .lineTo(*p3).lineTo(*p4).lineTo(*p5)
                .threePointArc((cx + R * sh, cz - R * ch), (a, T))
                .lineTo(0, T).close())
        body = h("Sheet", prof.extrude(W / 2, both=True))
        d0 = p["hole_diameter"]
        if p["holes_a"]:
            pts = [(p["hole_edge"], y) for y in self._hole_ys(p, p["holes_a"])]
            body = h("Base holes", body.cut(cq.Workplane("XY").workplane(offset=-1).pushPoints(pts).circle(d0 / 2).extrude(T + 2)))
        if p["holes_b"]:
            # hole axes along the upright's normal, at hole_edge from its free end
            dist = b - p["hole_edge"]
            for y in self._hole_ys(p, p["holes_b"]):
                base = (p2[0] + dist * d[0] - n[0], p2[1] + dist * d[1] - n[1])
                cyl = cq.Solid.makeCylinder(d0 / 2, T + 2, cq.Vector(base[0], y, base[1]), cq.Vector(n[0], 0, n[1]))
                body = h("Upright holes", body.cut(cq.Workplane("XY").add(cyl)))
        return [Component("Bracket", body.val().clean(), history=h.steps)]

    # ---- flat pattern -----------------------------------------------------------
    def flat_pattern(self, p) -> dict:
        """The blank before bending, in the x–y plane: x along the flanges (the base flange's
        free end at x = 0), y across the width. Returns the DXF entities plus the numbers a
        shop asks for."""
        m = self._m(p)
        L, W = m["L"], p["width"]
        ents = [{"type": "line", "a": a, "b": b, "layer": "CUT"}
                for a, b in (((0, -W / 2), (L, -W / 2)), ((L, -W / 2), (L, W / 2)), ((L, W / 2), (0, W / 2)), ((0, W / 2), (0, -W / 2)))]
        r = p["hole_diameter"] / 2
        holes = [(p["hole_edge"], y) for y in self._hole_ys(p, p["holes_a"])]
        holes += [(L - p["hole_edge"], y) for y in self._hole_ys(p, p["holes_b"])]
        ents += [{"type": "circle", "c": c, "r": r, "layer": "CUT"} for c in holes]
        bend_x = m["flat_a"] + m["BA"] / 2
        ents.append({"type": "line", "a": (bend_x, -W / 2), "b": (bend_x, W / 2), "layer": "BEND"})
        return {"entities": ents, "length": L, "width": W, "bend_x": bend_x, "holes": holes,
                "bend_zone": [m["flat_a"], m["flat_a"] + m["BA"]],
                "bend_allowance": m["BA"], "bend_deduction": m["BD"], "outside_setback": m["OSSB"],
                "angle_deg": p["bend_angle"], "inside_radius": p["bend_radius"], "k_factor": p["k_factor"],
                "thickness": p["thickness"], "hole_diameter": p["hole_diameter"],
                "cut_length": 2 * (L + W) + len(holes) * 2 * math.pi * r,
                "note": f"Bend {p['bend_angle']:g}° up, inside radius {p['bend_radius']:g} mm, K = {p['k_factor']:g}"}

    def feature_tree(self, p):
        m = self._m(p)
        return [
            FeatureNode("Sheet", "bend", f"{p['thickness']:g} mm sheet, {p['flange_a']:g} + {p['flange_b']:g} mm flanges, "
                        f"{p['bend_angle']:g}° at R{p['bend_radius']:g}",
                        ["thickness", "width", "flange_a", "flange_b", "bend_angle", "bend_radius"]),
            FeatureNode("Base holes", "pattern", f"{p['holes_a']} × Ø{p['hole_diameter']:g}", ["holes_a", "hole_diameter", "hole_edge"],
                        p["holes_a"] > 0),
            FeatureNode("Upright holes", "pattern", f"{p['holes_b']} × Ø{p['hole_diameter']:g}", ["holes_b", "hole_diameter", "hole_edge"],
                        p["holes_b"] > 0),
            FeatureNode("Flat pattern", "constraint", f"blank {m['L']:.2f} × {p['width']:g} mm, bend deduction {m['BD']:.2f} mm",
                        ["k_factor", "bend_radius", "thickness", "bend_angle"]),
        ]

    def checks(self, p):
        m = self._m(p)
        T, R, d = p["thickness"], p["bend_radius"], p["hole_diameter"]
        out = [
            Check("flat_length", "Flat length", "info",
                  f"L = {p['flange_a']:g} + {p['flange_b']:g} − {m['BD']:.3f} = {m['L']:.3f} mm "
                  f"(bend allowance {m['BA']:.3f} mm, outside setback {m['OSSB']:.3f} mm).",
                  "L = A + B − BD;  BD = 2(R+T)·tan(θ/2) − θ(R + K·T)", "geometric"),
            Check("bend_radius", "Inside bend radius", "pass" if R >= T else "warn",
                  f"R = {R:g} mm = {R / T:.2f} × thickness. A radius of at least the thickness is the usual minimum for "
                  "mild steel and soft aluminium; hard tempers such as 6061-T6 crack unless R is 2 to 3 × T.",
                  "R ≥ T", "rule"),
        ]
        for name, flat, n in (("base", m["flat_a"], p["holes_a"]), ("upright", m["flat_b"], p["holes_b"])):
            out.append(Check(f"flange_{name}", f"{name.capitalize()} flange length", "pass" if flat >= 4 * T else "warn",
                             f"{flat:.1f} mm stays flat = {flat / T:.1f} × thickness; press-brake tooling usually needs "
                             "at least 4 × thickness to grip.", "flat part ≥ 4·T", "rule"))
            if n:
                gap = flat - p["hole_edge"] - d / 2  # hole edge to the start of the bend
                out.append(Check(f"hole_bend_{name}", f"{name.capitalize()} holes to the bend",
                                 "pass" if gap >= 2.5 * T else "warn",
                                 f"{gap:.1f} mm from the hole edge to where the bend starts; holes closer than about "
                                 f"2.5 × thickness ({2.5 * T:g} mm) get pulled oval by the bend.",
                                 "gap ≥ 2.5·T", "rule"))
        return out

    def derived(self, p):
        m = self._m(p)
        return {"Flat blank": f"{m['L']:.2f} × {p['width']:g} mm", "Bend allowance": f"{m['BA']:.3f} mm",
                "Bend deduction": f"{m['BD']:.3f} mm", "Outside setback": f"{m['OSSB']:.3f} mm",
                "Bend line at": f"{m['flat_a'] + m['BA'] / 2:.2f} mm from the base flange's end"}
