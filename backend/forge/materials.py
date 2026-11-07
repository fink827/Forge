"""Material library. Densities are typical datasheet values (g/cm³); strengths are typical
tensile-strength figures for the bulk/filament material and are for orientation only.

Elastic data for the FEA (`e_mpa` Young's modulus, `nu` Poisson's ratio) are typical
injection-moulded / wrought datasheet values; metals also carry a yield strength. Printed parts
are anisotropic and weaker across layers — the FEA reports that rather than hiding it."""
from __future__ import annotations

MATERIALS: dict[str, dict] = {
    "pla": {"e_mpa": 3500, "nu": 0.36, "name": "PLA", "density": 1.24, "process": "FDM", "tensile_mpa": 50, "color": "#c9d1dc",
            "max_temp_c": 55, "note": "Easy to print, stiff, brittle; poor heat resistance."},
    "petg": {"e_mpa": 2100, "nu": 0.38, "name": "PETG", "density": 1.27, "process": "FDM", "tensile_mpa": 50, "color": "#cfe3f0",
             "max_temp_c": 70, "note": "Tough, slightly flexible, good layer adhesion."},
    "abs": {"e_mpa": 2200, "nu": 0.35, "name": "ABS", "density": 1.04, "process": "FDM", "tensile_mpa": 40, "color": "#f2efe9",
            "max_temp_c": 95, "note": "Heat resistant; needs enclosure to avoid warping."},
    "asa": {"e_mpa": 2000, "nu": 0.35, "name": "ASA", "density": 1.07, "process": "FDM", "tensile_mpa": 45, "color": "#eceff2",
            "max_temp_c": 95, "note": "UV-stable ABS alternative for outdoor parts."},
    "nylon": {"e_mpa": 1700, "nu": 0.39, "name": "Nylon PA12", "density": 1.01, "process": "FDM/SLS", "tensile_mpa": 48,
              "color": "#f4f1e8", "max_temp_c": 120,
              "note": "Low friction, wear resistant — good for gears and bushings."},
    "tpu": {"e_mpa": 26, "nu": 0.48, "name": "TPU 95A", "density": 1.21, "process": "FDM", "tensile_mpa": 35, "color": "#3a3f47",
            "max_temp_c": 80, "note": "Flexible elastomer for tires, grips and gaskets."},
    "pc": {"e_mpa": 2300, "nu": 0.37, "name": "Polycarbonate", "density": 1.20, "process": "FDM", "tensile_mpa": 60,
           "color": "#dfe7ee", "max_temp_c": 115, "note": "Strong and heat resistant; hard to print."},
    "pom": {"e_mpa": 2900, "nu": 0.35, "name": "POM (Delrin)", "density": 1.41, "process": "CNC", "tensile_mpa": 65,
            "color": "#f7f7f2", "max_temp_c": 100, "note": "Self-lubricating engineering plastic."},
    "al6061": {"e_mpa": 68900, "nu": 0.33, "yield_mpa": 276, "name": "Aluminium 6061-T6", "density": 2.70, "process": "CNC", "tensile_mpa": 310,
               "color": "#c7ccd3", "max_temp_c": 150, "note": "Light, strong, easy to machine."},
    "steel1018": {"e_mpa": 205000, "nu": 0.29, "yield_mpa": 370, "name": "Steel 1018", "density": 7.87, "process": "CNC", "tensile_mpa": 440,
                  "color": "#8d939b", "max_temp_c": 400, "note": "Low-carbon mild steel."},
    "ss304": {"e_mpa": 193000, "nu": 0.29, "yield_mpa": 215, "name": "Stainless 304", "density": 8.00, "process": "CNC", "tensile_mpa": 505,
              "color": "#a9afb6", "max_temp_c": 800, "note": "Corrosion resistant."},
    "brass": {"e_mpa": 97000, "nu": 0.31, "yield_mpa": 310, "name": "Brass C360", "density": 8.50, "process": "CNC", "tensile_mpa": 385,
              "color": "#c9a85a", "max_temp_c": 300, "note": "Free-machining brass."},
}

FILAMENT_DIAMETER_MM = 1.75


def get_material(mid: str) -> dict:
    if mid not in MATERIALS:
        raise KeyError(f"Unknown material '{mid}'. Supported: {', '.join(MATERIALS)}")
    return {"id": mid, **MATERIALS[mid]}
