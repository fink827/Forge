from __future__ import annotations

import math
from typing import Any

import cadquery as cq

from .base import Check, Component, FeatureNode, History, Param, Template, bore_profile


def inv(a: float) -> float:
    return math.tan(a) - a


def involute_gear_wire(m: float, z: int, alpha_deg: float, backlash: float = 0.0,
                       samples: int = 12) -> cq.Wire:
    """Exact involute spur gear outline (standard full-depth, addendum m, dedendum 1.25 m).

    Each flank is a B-spline interpolated through points computed analytically from the
    involute equation; tips and roots are true circular arcs.
    """
    alpha = math.radians(alpha_deg)
    r = m * z / 2
    rb = r * math.cos(alpha)
    ra = r + m
    rf = r - 1.25 * m
    # half tooth angle at the pitch circle (minus backlash split on both flanks)
    psi = math.pi / (2 * z) - backlash / (2 * r)
    theta0 = psi + inv(alpha)  # half-angle of tooth at the base circle

    r_start = max(rb, rf)

    def flank_pts(sign: int, centre: float) -> list[cq.Vector]:
        pts = []
        for i in range(samples + 1):
            rho = r_start + (ra - r_start) * (i / samples)
            phi = inv(math.acos(min(rb / rho, 1.0)))
            ang = centre + sign * (theta0 - phi)
            pts.append(cq.Vector(rho * math.cos(ang), rho * math.sin(ang), 0))
        return pts

    def polar(rad, ang):
        return cq.Vector(rad * math.cos(ang), rad * math.sin(ang), 0)

    pitch = 2 * math.pi / z
    edges: list[cq.Edge] = []
    for k in range(z):
        c = k * pitch
        # right flank (sign -1) goes from root up to tip, on the clockwise side of the tooth
        right = flank_pts(-1, c)
        left = flank_pts(+1, c)
        tip_r_ang = c - (theta0 - inv(math.acos(rb / ra)))
        tip_l_ang = c + (theta0 - inv(math.acos(rb / ra)))
        base_r_ang = c - theta0 if rf < rb else c - (theta0 - inv(math.acos(rb / r_start)))
        base_l_ang = c + theta0 if rf < rb else c + (theta0 - inv(math.acos(rb / r_start)))

        # radial line from root circle up to base circle (only when root is below base)
        if rf < rb:
            edges.append(cq.Edge.makeLine(polar(rf, base_r_ang), polar(rb, base_r_ang)))
        edges.append(cq.Edge.makeSpline(right))
        edges.append(cq.Edge.makeThreePointArc(polar(ra, tip_r_ang), polar(ra, c),
                                               polar(ra, tip_l_ang)))
        edges.append(cq.Edge.makeSpline(list(reversed(left))))
        if rf < rb:
            edges.append(cq.Edge.makeLine(polar(rb, base_l_ang), polar(rf, base_l_ang)))
        # root arc to next tooth
        next_r_ang = (c + pitch) - (theta0 if rf < rb else (theta0 - inv(math.acos(rb / r_start))))
        start_ang = base_l_ang
        mid = (start_ang + next_r_ang) / 2
        edges.append(cq.Edge.makeThreePointArc(polar(rf if rf < rb else r_start, start_ang),
                                               polar(rf if rf < rb else r_start, mid),
                                               polar(rf if rf < rb else r_start, next_r_ang)))
    return cq.Wire.assembleEdges(edges)


class SpurGearTemplate(Template):
    id = "spur_gear"
    name = "Spur Gear"
    category = "Power transmission"
    description = (
        "Involute spur gear (ISO full-depth profile) defined by module, tooth count and pressure "
        "angle, with bore options, an optional hub and lightening holes."
    )
    keywords = ("gear", "spur gear", "pinion", "cog", "sprocket")
    default_material = "nylon"
    example_prompt = "Generate a module 1.5 spur gear with 24 teeth, 8 mm face width and a 5 mm D-shaft bore."
    params = (
        Param("module", "Module", "float", 1.5, 0.3, 10, "mm", "Tooth geometry",
              "Pitch diameter / tooth count", aliases=("module", "mod")),
        Param("teeth", "Teeth", "int", 24, 8, 200, "", "Tooth geometry", "Number of teeth",
              aliases=("teeth", "tooth")),
        Param("pressure_angle", "Pressure angle", "float", 20.0, 14.5, 25, "°", "Tooth geometry",
              "Standard is 20°"),
        Param("backlash", "Backlash", "float", 0.1, 0, 1, "mm", "Tooth geometry",
              "Circular backlash removed from tooth thickness"),
        Param("face_width", "Face width", "float", 8.0, 1, 200, "mm", "Body",
              "Axial thickness of the gear", aliases=("face width", "thick", "width", "thickness")),
        Param("bore_type", "Bore type", "enum", "round", group="Shaft interface",
              description="Bore profile", options=("round", "d_shaft", "double_d", "hex")),
        Param("bore_diameter", "Bore Ø", "float", 5.0, 1, 150, "mm", "Shaft interface",
              "Shaft diameter", aliases=("bore", "shaft", "shaft hole", "axle")),
        Param("flat_depth", "D-flat depth", "float", 0.5, 0.1, 20, "mm", "Shaft interface",
              "Depth of the D flat"),
        Param("hub_diameter", "Hub Ø", "float", 0.0, 0, 300, "mm", "Hub",
              "Raised hub diameter (0 = no hub)", aliases=("hub",)),
        Param("hub_length", "Hub length", "float", 5.0, 0.5, 100, "mm", "Hub",
              "Hub protrusion beyond the gear face"),
        Param("lightening_holes", "Lightening holes", "int", 0, 0, 12, "", "Web",
              "Weight-reduction holes in the gear body"),
        Param("lightening_hole_diameter", "Lightening hole Ø", "float", 6.0, 1, 200, "mm", "Web",
              "Diameter of each lightening hole"),
        Param("chamfer", "Tooth chamfer", "float", 0.0, 0, 3, "mm", "Finishing",
              "Chamfer on the bore edges", aliases=("chamfer",)),
    )

    def _geom(self, p):
        m, z = p["module"], p["teeth"]
        a = math.radians(p["pressure_angle"])
        r = m * z / 2
        return {"r": r, "rb": r * math.cos(a), "ra": r + m, "rf": r - 1.25 * m}

    def validate(self, p):
        e = []
        g = self._geom(p)
        z_min = 2 / math.sin(math.radians(p["pressure_angle"])) ** 2
        if p["teeth"] < z_min:
            e.append(f"{p['teeth']} teeth will undercut at {p['pressure_angle']:g}° pressure angle "
                     f"(minimum ≈ {math.ceil(z_min)}) — not supported without profile shift.")
        if p["backlash"] >= math.pi * p["module"] / 4:
            e.append("Backlash is too large for this module.")
        rim = g["rf"] - (p["bore_diameter"] / 2)
        if rim < 1.5 * p["module"]:
            e.append(f"Bore too large: only {rim:.1f} mm between bore and tooth root "
                     f"(need ≥ {1.5 * p['module']:.1f} mm).")
        if p["hub_diameter"]:
            if p["hub_diameter"] <= p["bore_diameter"] + 2:
                e.append("Hub must be at least 2 mm larger than the bore.")
            if p["hub_diameter"] >= 2 * g["rf"]:
                e.append("Hub must be smaller than the root diameter.")
        if p["bore_type"] in ("d_shaft", "double_d") and p["flat_depth"] >= p["bore_diameter"] / 2:
            e.append("D-flat depth must be less than the bore radius.")
        if p["lightening_holes"]:
            inner = max(p["hub_diameter"], p["bore_diameter"] + 4) / 2
            outer = g["rf"] - 1.5 * p["module"]
            span = outer - inner
            if p["lightening_hole_diameter"] >= span:
                e.append(f"Lightening holes must be < {max(span, 0):.1f} mm for this gear.")
            elif p["lightening_holes"] > 1:
                pcd = (inner + outer) / 2
                if 2 * pcd * math.sin(math.pi / p["lightening_holes"]) <= p["lightening_hole_diameter"] + 1:
                    e.append("Lightening holes overlap.")
        if p["chamfer"] >= min(p["face_width"] / 3, p["bore_diameter"] / 4):
            e.append("Chamfer too large for the bore / face width.")
        return e

    def build(self, p: dict[str, Any]) -> list[Component]:
        g = self._geom(p)
        fw = p["face_width"]
        wire = involute_gear_wire(p["module"], p["teeth"], p["pressure_angle"], p["backlash"])
        face = cq.Face.makeFromWires(wire)
        solid = cq.Solid.extrudeLinear(face, cq.Vector(0, 0, fw))
        body = cq.Workplane("XY").add(solid)
        h = History()
        h("Gear body", body)
        total_h = fw
        if p["hub_diameter"]:
            hub = cq.Workplane("XY").workplane(offset=fw - 0.01).circle(
                p["hub_diameter"] / 2).extrude(p["hub_length"] + 0.01)
            body = h("Hub", body.union(hub))
            total_h += p["hub_length"]
        if p["lightening_holes"]:
            inner = max(p["hub_diameter"], p["bore_diameter"] + 4) / 2
            outer = g["rf"] - 1.5 * p["module"]
            holes = (cq.Workplane("XY").workplane(offset=-1)
                     .polarArray((inner + outer) / 2, 0, 360, p["lightening_holes"])
                     .circle(p["lightening_hole_diameter"] / 2).extrude(fw + 2))
            body = h("Lightening holes", body.cut(holes))
        bore = bore_profile(cq.Workplane("XY").workplane(offset=-1), p["bore_type"],
                            p["bore_diameter"], p["flat_depth"]).extrude(total_h + 2)
        body = h("Bore", body.cut(bore))
        if p["chamfer"] > 0 and p["bore_type"] == "round":
            body = body.faces("<Z or >Z").edges(
                cq.selectors.RadiusNthSelector(0)).chamfer(p["chamfer"])
            h("Bore chamfer", body)
        return [Component("Gear", body.val().clean(), history=h.steps)]

    def feature_tree(self, p):
        g = self._geom(p)
        return [
            FeatureNode("Involute profile", "sketch",
                        f"m{p['module']:g}, z={p['teeth']}, α={p['pressure_angle']:g}°",
                        ["module", "teeth", "pressure_angle", "backlash"]),
            FeatureNode("Gear body", "extrude", f"{p['face_width']:g} mm face, Ø{2 * g['ra']:.2f} OD",
                        ["face_width"]),
            FeatureNode("Hub", "extrude", f"Ø{p['hub_diameter']:g} × {p['hub_length']:g}",
                        ["hub_diameter", "hub_length"], p["hub_diameter"] > 0),
            FeatureNode("Lightening holes", "circular pattern",
                        f"{p['lightening_holes']} × Ø{p['lightening_hole_diameter']:g}",
                        ["lightening_holes", "lightening_hole_diameter"], p["lightening_holes"] > 0),
            FeatureNode("Bore", "cut", f"{p['bore_type']} Ø{p['bore_diameter']:g}",
                        ["bore_type", "bore_diameter", "flat_depth"]),
            FeatureNode("Bore chamfer", "chamfer", f"{p['chamfer']:g} mm", ["chamfer"], p["chamfer"] > 0),
        ]

    def checks(self, p):
        g = self._geom(p)
        m = p["module"]
        tooth_t = math.pi * m / 2 - p["backlash"]
        rim = g["rf"] - p["bore_diameter"] / 2
        ratio = p["face_width"] / m
        return [
            Check("tooth", "Tooth thickness at pitch circle",
                  "pass" if tooth_t >= 1.2 else "warn" if tooth_t >= 0.8 else "fail",
                  f"{tooth_t:.2f} mm — FDM needs ≥ ~1.2 mm (module ≥ ~0.8)",
                  "s = π·m/2 − j", "geometric"),
            Check("rim", "Rim below tooth root", "pass" if rim >= 2.5 * m else "warn",
                  f"{rim:.2f} mm (guideline ≥ 2.5·m = {2.5 * m:.2f} mm)", "r_f − r_bore", "rule"),
            Check("face", "Face width ratio", "pass" if 6 <= ratio <= 16 else "info",
                  f"b/m = {ratio:.1f} (typical 6–16)", "b / m", "rule"),
            Check("contact", "Profile", "info",
                  f"Base circle Ø{2 * g['rb']:.2f} mm; root Ø{2 * g['rf']:.2f} mm. Standard "
                  "full-depth teeth with no profile shift.", "d_b = d·cos α", "geometric"),
        ]

    def derived(self, p):
        g = self._geom(p)
        m = p["module"]
        return {
            "Pitch diameter": f"{2 * g['r']:.3f} mm",
            "Outside diameter": f"{2 * g['ra']:.3f} mm",
            "Root diameter": f"{2 * g['rf']:.3f} mm",
            "Base diameter": f"{2 * g['rb']:.3f} mm",
            "Circular pitch": f"{math.pi * m:.3f} mm",
            "Centre distance to identical gear": f"{2 * g['r']:.3f} mm",
        }
