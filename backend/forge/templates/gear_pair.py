"""Meshing spur-gear pair assembly with an optional base plate that locates both shafts at the
exact operating centre distance."""
from __future__ import annotations

import math
from typing import Any

import cadquery as cq

from .base import Check, Component, FeatureNode, Param, Template, bore_profile
from .gear import involute_gear_wire


class GearPairTemplate(Template):
    id = "gear_pair"
    name = "Gear Pair (assembly)"
    category = "Power transmission"
    description = (
        "Two meshing involute spur gears (pinion + gear) positioned at the standard centre "
        "distance a = m(z₁+z₂)/2 and phased so the teeth interlock, with an optional base plate "
        "whose shaft holes are located at that exact distance. Reports ratio and contact ratio."
    )
    keywords = ("gear pair", "gear train", "gearbox", "pinion and gear", "reduction", "gear set",
                "meshing gears", "two gears", "pinion", "gear reduction", "speed reducer")
    default_material = "nylon"
    example_prompt = "Make a 3:1 gear reduction with module 1.5, an 18-tooth pinion on a 5 mm D-shaft and an 8 mm gear bore, on a base plate."
    params = (
        Param("module", "Module", "float", 1.5, 0.3, 10, "mm", "Tooth geometry",
              "Common module of both gears", aliases=("module", "mod")),
        Param("pinion_teeth", "Pinion teeth", "int", 18, 8, 200, "", "Tooth geometry",
              "Teeth on the driving pinion"),
        Param("gear_teeth", "Gear teeth", "int", 54, 8, 400, "", "Tooth geometry",
              "Teeth on the driven gear"),
        Param("pressure_angle", "Pressure angle", "float", 20.0, 14.5, 25, "°", "Tooth geometry",
              "Standard is 20°"),
        Param("backlash", "Backlash", "float", 0.1, 0, 1, "mm", "Tooth geometry",
              "Circular backlash removed from each gear's teeth"),
        Param("face_width", "Face width", "float", 8.0, 1, 200, "mm", "Body", "Face width of both gears",
              aliases=("face width", "width", "thick", "thickness")),
        Param("pinion_bore_type", "Pinion bore", "enum", "d_shaft", group="Shafts",
              description="Pinion bore profile", options=("round", "d_shaft", "double_d", "hex")),
        Param("pinion_bore", "Pinion bore Ø", "float", 5.0, 1, 150, "mm", "Shafts", "Pinion shaft diameter"),
        Param("gear_bore_type", "Gear bore", "enum", "round", group="Shafts",
              description="Gear bore profile", options=("round", "d_shaft", "double_d", "hex")),
        Param("gear_bore", "Gear bore Ø", "float", 8.0, 1, 300, "mm", "Shafts", "Gear shaft diameter"),
        Param("flat_depth", "D-flat depth", "float", 0.5, 0.1, 20, "mm", "Shafts", "Depth of D flats"),
        Param("base_plate", "Base plate", "bool", True, group="Assembly",
              description="Plate locating both shafts at the centre distance"),
        Param("plate_thickness", "Plate thickness", "float", 5.0, 1, 50, "mm", "Assembly", "Base plate thickness"),
        Param("plate_margin", "Plate margin", "float", 6.0, 2, 100, "mm", "Assembly",
              "Plate extends this far beyond each gear's outside diameter"),
        Param("shaft_clearance", "Shaft hole clearance", "float", 0.2, 0, 2, "mm", "Assembly",
              "Diametral clearance of the plate's shaft holes"),
        Param("gap", "Gear-to-plate gap", "float", 2.0, 0.5, 50, "mm", "Assembly",
              "Axial gap between the plate and the gears"),
    )

    def _g(self, p):
        m, a = p["module"], math.radians(p["pressure_angle"])
        z1, z2 = p["pinion_teeth"], p["gear_teeth"]
        r1, r2 = m * z1 / 2, m * z2 / 2
        return {"m": m, "alpha": a, "z1": z1, "z2": z2, "r1": r1, "r2": r2,
                "ra1": r1 + m, "ra2": r2 + m, "rf1": r1 - 1.25 * m, "rf2": r2 - 1.25 * m,
                "rb1": r1 * math.cos(a), "rb2": r2 * math.cos(a), "a": r1 + r2}

    def contact_ratio(self, p) -> float:
        g = self._g(p)
        num = (math.sqrt(g["ra1"] ** 2 - g["rb1"] ** 2) + math.sqrt(g["ra2"] ** 2 - g["rb2"] ** 2)
               - g["a"] * math.sin(g["alpha"]))
        return num / (math.pi * g["m"] * math.cos(g["alpha"]))

    def validate(self, p):
        e = []
        g = self._g(p)
        z_min = 2 / math.sin(g["alpha"]) ** 2
        for name, z in (("Pinion", g["z1"]), ("Gear", g["z2"])):
            if z < z_min:
                e.append(f"{name} with {z} teeth undercuts at {p['pressure_angle']:g}° "
                         f"(minimum ≈ {math.ceil(z_min)}).")
        if p["backlash"] >= math.pi * g["m"] / 4:
            e.append("Backlash is too large for this module.")
        for name, rf, bore in (("Pinion", g["rf1"], p["pinion_bore"]), ("Gear", g["rf2"], p["gear_bore"])):
            if rf - bore / 2 < 1.5 * g["m"]:
                e.append(f"{name} bore too large: only {rf - bore / 2:.1f} mm of rim below the teeth.")
        for name, t, d in (("Pinion", p["pinion_bore_type"], p["pinion_bore"]), ("Gear", p["gear_bore_type"], p["gear_bore"])):
            if t in ("d_shaft", "double_d") and p["flat_depth"] >= d / 2:
                e.append(f"{name} D-flat depth must be less than its bore radius.")
        if not e and self.contact_ratio(p) < 1.2:
            e.append(f"Contact ratio {self.contact_ratio(p):.2f} < 1.2 — the mesh would be rough.")
        return e

    def _gear(self, z, p, bore_type, bore):
        wire = involute_gear_wire(p["module"], z, p["pressure_angle"], p["backlash"])
        solid = cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire), cq.Vector(0, 0, p["face_width"]))
        body = cq.Workplane("XY").add(solid)
        cut = bore_profile(cq.Workplane("XY").workplane(offset=-1), bore_type, bore,
                           p["flat_depth"]).extrude(p["face_width"] + 2)
        return body.cut(cut)

    def build(self, p: dict[str, Any]) -> list[Component]:
        g = self._g(p)
        pinion = self._gear(g["z1"], p, p["pinion_bore_type"], p["pinion_bore"])
        gear = self._gear(g["z2"], p, p["gear_bore_type"], p["gear_bore"])
        # Pinion has a tooth on +X; rotate the gear so a tooth gap faces the pinion (180° + half pitch).
        phase = 180.0 + 180.0 / g["z2"]
        gear = gear.rotate((0, 0, 0), (0, 0, 1), phase).translate((g["a"], 0, 0))
        comps = [Component("Pinion", pinion.val().clean(), feature="Pinion"),
                 Component("Gear", gear.val().clean(), feature="Gear")]
        if p["base_plate"]:
            t, mg, c = p["plate_thickness"], p["plate_margin"], p["shaft_clearance"]
            x0, x1 = -g["ra1"] - mg, g["a"] + g["ra2"] + mg
            h = 2 * max(g["ra1"], g["ra2"]) + 2 * mg
            z_top = -p["gap"]
            plate = (cq.Workplane("XY").workplane(offset=z_top - t).center((x0 + x1) / 2, 0)
                     .rect(x1 - x0, h).extrude(t).edges("|Z").fillet(min(mg, 8)))
            plate = plate.cut(cq.Workplane("XY").workplane(offset=z_top - t - 1).center(0, 0)
                              .circle((p["pinion_bore"] + c) / 2).extrude(t + 2))
            plate = plate.cut(cq.Workplane("XY").workplane(offset=z_top - t - 1).center(g["a"], 0)
                              .circle((p["gear_bore"] + c) / 2).extrude(t + 2))
            comps.append(Component("Base plate", plate.val().clean(), material="petg", feature="Base plate"))
        return comps

    def feature_tree(self, p):
        g = self._g(p)
        return [
            FeatureNode("Pinion", "component", f"z={g['z1']}, Ø{2 * g['ra1']:.2f} OD, {p['pinion_bore_type']} Ø{p['pinion_bore']:g}",
                        ["pinion_teeth", "pinion_bore_type", "pinion_bore"]),
            FeatureNode("Gear", "component", f"z={g['z2']}, Ø{2 * g['ra2']:.2f} OD, {p['gear_bore_type']} Ø{p['gear_bore']:g}",
                        ["gear_teeth", "gear_bore_type", "gear_bore"]),
            FeatureNode("Mate: centre distance", "constraint", f"a = m(z₁+z₂)/2 = {g['a']:.3f} mm",
                        ["module", "pinion_teeth", "gear_teeth"]),
            FeatureNode("Mate: tooth phasing", "constraint", f"gear rotated 180° + 180°/z₂ = {180 + 180 / g['z2']:.3f}°", []),
            FeatureNode("Base plate", "component", f"t={p['plate_thickness']:g}, holes at a={g['a']:.3f}",
                        ["base_plate", "plate_thickness", "plate_margin", "shaft_clearance", "gap"], p["base_plate"]),
        ]

    def checks(self, p):
        g = self._g(p)
        eps = self.contact_ratio(p)
        m = g["m"]
        tooth_t = math.pi * m / 2 - p["backlash"]
        return [
            Check("contact_ratio", "Contact ratio", "pass" if eps >= 1.4 else "warn",
                  f"ε = {eps:.3f} (≥ 1.4 recommended; ≥ 1.2 minimum for smooth transmission)",
                  "ε = [√(ra₁²−rb₁²) + √(ra₂²−rb₂²) − a·sin α] / (π·m·cos α)", "geometric"),
            Check("ratio", "Speed ratio", "info",
                  f"i = z₂/z₁ = {g['z2']}/{g['z1']} = {g['z2'] / g['z1']:.4f} : 1 — output turns "
                  f"{g['z1'] / g['z2']:.4f}× input speed, torque × {g['z2'] / g['z1']:.3f} (ideal, lossless)",
                  "i = z₂ / z₁", "estimate"),
            Check("tooth", "Tooth thickness at pitch circle",
                  "pass" if tooth_t >= 1.2 else "warn" if tooth_t >= 0.8 else "fail",
                  f"{tooth_t:.2f} mm", "s = π·m/2 − j", "geometric"),
            Check("hunting", "Hunting tooth", "pass" if math.gcd(g["z1"], g["z2"]) == 1 else "info",
                  f"gcd(z₁, z₂) = {math.gcd(g['z1'], g['z2'])} — coprime tooth counts spread wear evenly",
                  "gcd(z₁, z₂) = 1", "rule"),
        ]

    def derived(self, p):
        g = self._g(p)
        return {
            "Ratio": f"{g['z2'] / g['z1']:.4f} : 1",
            "Centre distance": f"{g['a']:.3f} mm",
            "Pinion pitch Ø": f"{2 * g['r1']:.3f} mm",
            "Gear pitch Ø": f"{2 * g['r2']:.3f} mm",
            "Contact ratio": f"{self.contact_ratio(p):.3f}",
        }
