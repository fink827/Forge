"""PDF engineering summary + CSV bill of materials, generated from real build data."""
from __future__ import annotations

import csv
import io
import time

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

from .templates import TEMPLATES

INK = colors.HexColor("#111827")
MUTED = colors.HexColor("#6b7280")
ACCENT = colors.HexColor("#ea580c")
LINE = colors.HexColor("#e5e7eb")
STATUS = {"pass": colors.HexColor("#16a34a"), "warn": colors.HexColor("#d97706"),
          "fail": colors.HexColor("#dc2626"), "info": colors.HexColor("#2563eb")}


def bom_rows(build: dict) -> list[dict]:
    rows = []
    made = [c for c in build["analysis"]["components"]
            if not (build["spec"]["template"] == "belt_drive" and c["name"] == "Belt")]  # bought, listed below
    sheet = hasattr(TEMPLATES[build["spec"]["template"]], "flat_pattern")
    bought: dict[str, dict] = {}
    for c in made:
        if c.get("bom_name") == "":  # belongs to another line (e.g. a motor's shaft)
            continue
        if c.get("purchased"):
            name = c.get("bom_name") or c["name"]
            if name in bought:
                bought[name]["qty"] += c["quantity"]
                continue
            # a reference part is an envelope: no volume or mass to report
            row = {"item": 0, "part": name, "qty": c["quantity"],
                   "material": "purchased" if c.get("reference") else c["material_name"],
                   "volume_cm3": "" if c.get("reference") else round(c["volume_mm3"] / 1000, 3),
                   "mass_g": "" if c.get("reference") else round(c["mass_g"], 2),
                   "size_mm": " x ".join(f"{s:.2f}" for s in c["bbox"]["size"]), "process": "Purchased"}
            bought[name] = row
            rows.append(row)
            continue
        rows.append({
            "item": 0, "part": c.get("bom_name") or c["name"], "qty": c["quantity"], "material": c["material_name"],
            "volume_cm3": round(c["volume_mm3"] / 1000, 3), "mass_g": round(c["mass_g"], 2),
            "size_mm": " x ".join(f"{s:.2f}" for s in c["bbox"]["size"]),
            "process": "Laser cut and bend" if sheet else
            "3D print" if c["material"] in ("pla", "petg", "abs", "asa", "nylon", "tpu", "pc") else "CNC machine",
        })
    for i, r in enumerate(rows, 1):
        r["item"] = i
    spec = build["spec"]
    tpl = TEMPLATES[spec["template"]]
    p = spec["params"]
    # purchased hardware implied by the design
    hw = []
    if spec["template"] == "enclosure" and p.get("bosses") and p.get("lid"):
        hw.append(("Self-tapping screw for Ø%.1f pilot" % p["screw_hole_diameter"], 4))
    if spec["template"] == "shaft_coupler" and p.get("set_screws"):
        hw.append(("Set screw (tap Ø%.1f)" % p["set_screw_diameter"], 2 * p["set_screws"]))
    if spec["template"] == "wheel" and p.get("mounting_holes"):
        hw.append(("Screw for Ø%.1f mounting hole" % p["mounting_hole_diameter"], p["mounting_holes"]))
    if spec["template"] == "wheel" and p.get("tire_groove") and not p.get("include_tire"):
        hw.append(("Rubber tire / O-ring, ID ≈ %.1f mm, cross-section ≈ %.1f mm" %
                   (p["diameter"] - 2 * p["tire_groove_depth"], p["tire_groove_width"]), 1))
    if spec["template"] == "timing_pulley":
        from .templates.pulley import PROFILES
        hw.append(("%s timing belt, %g mm wide (length per your layout)" %
                   (PROFILES[p["profile"]]["label"], p["belt_width"]), 1))
        if p.get("set_screws") and p.get("hub_diameter"):
            hw.append(("Set screw (tap Ø%.1f)" % p["set_screw_diameter"], p["set_screws"]))
    if spec["template"] == "belt_drive":
        from .templates.belt_drive import BeltDriveTemplate
        g = BeltDriveTemplate()._g(p)
        hw.append(("%s closed-loop timing belt, %d teeth (%g mm), %g mm wide" %
                   (g["pr"]["label"], g["belt_teeth"], g["L"], p["belt_width"]), 1))
        hw.append(("Set screw (M3) for pulley hubs", 4))
    if spec["template"] == "motor_mount":
        hw.append(("M3 set screw for the coupler (tap the Ø2.5 holes)", 2))
        hw.append(("%s screw for the foot (length to suit what it bolts to)" % p["base_screw"].upper(), 2))
    if spec["template"] == "bearing_housing":
        from .templates.bearing_housing import BEARINGS
        d, D, B = BEARINGS[p["bearing"]]
        hw.append(("%s ball bearing (%g × %g × %g mm)" % (p["bearing"], d, D, B), 1))
        n = 2 if p["style"] == "pillow_block" else 4 if p["style"] == "flange_square" else p["bolt_count"]
        hw.append(("Bolt for Ø%.1f clearance hole" % p["bolt_diameter"], n))
    for j, (name, qty) in enumerate(hw, len(rows) + 1):
        rows.append({"item": j, "part": name, "qty": qty, "material": "purchased", "volume_cm3": "",
                     "mass_g": "", "size_mm": "", "process": "buy"})
    _ = tpl
    return rows


def bom_csv(build: dict) -> bytes:
    buf = io.StringIO()
    rows = bom_rows(build)
    w = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue().encode()


def _view(c: canvas.Canvas, view: dict, x: float, y: float, w: float, h: float) -> None:
    c.setStrokeColor(LINE)
    c.rect(x, y, w, h)
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 7)
    c.drawString(x + 4, y + h - 10, view["label"].upper())
    x0, y0, x1, y1 = view["bounds"]
    bw, bh = max(x1 - x0, 1e-6), max(y1 - y0, 1e-6)
    ortho = view["label"] != "Isometric"
    dim = 22 if ortho else 0  # room for dimensions on the left and bottom
    s = min((w - 16 - dim) / bw, (h - 22 - dim) / bh)
    ox = x + dim + (w - dim - bw * s) / 2 - x0 * s
    oy = y + dim + (h - 12 - dim - bh * s) / 2 - y0 * s
    for lines, col, dash, lw in ((view["hidden"], colors.HexColor("#9ca3af"), (2, 2), 0.35),
                                 (view["visible"], INK, None, 0.6)):
        c.setStrokeColor(col)
        c.setLineWidth(lw)
        c.setDash(*dash) if dash else c.setDash()
        for pl in lines:
            p = c.beginPath()
            p.moveTo(ox + pl[0][0] * s, oy + pl[0][1] * s)
            for px, py in pl[1:]:
                p.lineTo(ox + px * s, oy + py * s)
            c.drawPath(p)
    c.setDash()
    if ortho:  # overall dimensions (projected coordinates are model millimetres)
        blue = colors.HexColor("#2563eb")
        c.setStrokeColor(blue)
        c.setFillColor(blue)
        c.setLineWidth(0.4)
        X0, X1, Y0, Y1 = ox + x0 * s, ox + x1 * s, oy + y0 * s, oy + y1 * s
        yb, xl = Y0 - 10, X0 - 10
        for a, b in (((X0, Y0 - 3), (X0, yb - 3)), ((X1, Y0 - 3), (X1, yb - 3)), ((X0, yb), (X1, yb)),
                     ((X0 - 3, Y0), (xl - 3, Y0)), ((X0 - 3, Y1), (xl - 3, Y1)), ((xl, Y0), (xl, Y1))):
            c.line(a[0], a[1], b[0], b[1])
        for px, py, dx, dy in ((X0, yb, 1, 0), (X1, yb, -1, 0), (xl, Y0, 0, 1), (xl, Y1, 0, -1)):
            p = c.beginPath()
            p.moveTo(px, py)
            p.lineTo(px + dx * 4 - dy * 1.4, py + dy * 4 + dx * 1.4)
            p.lineTo(px + dx * 4 + dy * 1.4, py + dy * 4 - dx * 1.4)
            p.close()
            c.drawPath(p, fill=1, stroke=0)
        c.setFont("Helvetica", 6.5)
        c.drawCentredString((X0 + X1) / 2, yb - 8, f"{bw:.2f}".rstrip("0").rstrip("."))
        c.saveState()
        c.translate(xl - 3, (Y0 + Y1) / 2)
        c.rotate(90)
        c.drawCentredString(0, 0, f"{bh:.2f}".rstrip("0").rstrip("."))
        c.restoreState()


def pdf_report(build: dict, views: dict, project_name: str = "", version: int | None = None,
               fea: dict | None = None) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    W, H = A4
    # Helvetica (WinAnsi) has ¹²³ but no other superscripts: "mm⁴" printed as a black box
    _sup = str.maketrans({"⁰": "^0", "⁴": "^4", "⁵": "^5", "⁶": "^6", "⁷": "^7", "⁸": "^8", "⁹": "^9"})
    for meth in ("drawString", "drawCentredString", "drawRightString"):
        orig = getattr(c, meth)
        setattr(c, meth, lambda x, y, text, *a, _o=orig, **k: _o(x, y, str(text).translate(_sup), *a, **k))
    spec, a = build["spec"], build["analysis"]
    tpl = TEMPLATES[spec["template"]]
    M = 16 * mm

    def header(title: str):
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 15)
        c.drawString(M, H - M, "FORGE")
        c.setFillColor(ACCENT)
        c.circle(M + c.stringWidth('FORGE', 'Helvetica-Bold', 15) + 4, H - M + 1, 2.2, stroke=0, fill=1)
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 8)
        c.drawRightString(W - M, H - M, f"{title} · {time.strftime('%Y-%m-%d %H:%M')}")
        c.setStrokeColor(LINE)
        c.line(M, H - M - 6, W - M, H - M - 6)

    header("Engineering summary")
    y = H - M - 26
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(M, y, spec["name"])
    c.setFont("Helvetica", 9)
    c.setFillColor(MUTED)
    sub = f"{tpl.name} · {a['material']['name']} · spec {build['spec_hash']}"
    if project_name and project_name != spec["name"]:
        sub = f"{project_name} · " + sub
    if version:
        sub = f"Version {version} · " + sub
    c.drawString(M, y - 13, sub)

    # drawing views 2x2
    y_top = y - 24
    vw, vh = (W - 2 * M - 8) / 2, 70 * mm
    order = ["front", "right", "top", "iso"]
    for i, k in enumerate(order):
        col, row = i % 2, i // 2
        _view(c, views[k], M + col * (vw + 8), y_top - (row + 1) * vh - row * 8, vw, vh)
    y = y_top - 2 * vh - 8 - 16
    if views.get("front", {}).get("note"):
        c.setFillColor(MUTED)
        c.setFont("Helvetica-Oblique", 7)
        c.drawString(M, y + 6, views["front"]["note"])
        y -= 6

    def kv_table(title, rows, x, y, w):
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(x, y, title)
        y -= 12
        c.setFont("Helvetica", 8)
        for k, v in rows:
            c.setFillColor(MUTED)
            c.drawString(x, y, k)
            c.setFillColor(INK)
            c.drawRightString(x + w, y, v)
            c.setStrokeColor(LINE)
            c.line(x, y - 3, x + w, y - 3)
            y -= 11
        return y

    t = a["totals"]
    bb = t["bbox_size"]
    meas = [("Overall size (X × Y × Z)", f"{bb[0]:.2f} × {bb[1]:.2f} × {bb[2]:.2f} mm"),
            ("Volume (B-rep)", f"{t['volume_mm3'] / 1000:.3f} cm³"),
            ("Surface area", f"{t['area_mm2'] / 100:.2f} cm²"),
            ("Mass", f"{t['mass_g']:.2f} g")]
    if a["wall_thickness"]:
        meas.append(("Min wall (ray-cast)", f"{a['wall_thickness']['min']:.2f} mm"))
    if a["fdm"]:
        meas.append(("Filament (est.)", f"{a['fdm']['filament_length_m']:.2f} m / "
                                          f"{a['fdm']['filament_mass_g']:.1f} g"))
    meas += [(k, str(v)) for k, v in list(a["derived"].items())[:4]]
    colw = (W - 2 * M - 16) / 2
    y1 = kv_table("Measured properties", meas, M, y, colw)
    params = []
    for p in tpl.params:
        v = spec["params"].get(p.name)
        vs = f"{v:g}" if isinstance(v, float) else str(v)
        params.append((p.label, f"{vs} {p.unit}".strip()))
    y2 = kv_table("Parameters", params[:28], M + colw + 16, y, colw)
    c.setFont("Helvetica", 6.5)
    c.setFillColor(MUTED)
    c.drawString(M, min(y1, y2) - 4, "Volumes, areas, mass and wall thickness are measured on the "
                 "OpenCascade B-rep / mesh. Estimates and rules are labelled on page 2.")
    c.showPage()

    header("Checks & bill of materials")
    y = H - M - 28
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(M, y, "Engineering & manufacturability checks")
    y -= 14
    for ch in a["checks"]:
        c.setFillColor(STATUS.get(ch["status"], MUTED))
        c.roundRect(M, y - 2, 30, 10, 2, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 6)
        c.drawCentredString(M + 15, y + 1, ch["status"].upper())
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 8)
        c.drawString(M + 36, y, ch["title"])
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 6.5)
        c.drawRightString(W - M, y, f"[{ch['kind']}] {ch.get('formula', '')}"[:80])
        y -= 10
        c.setFont("Helvetica", 7.5)
        c.setFillColor(INK)
        text = ch["detail"]
        while text:
            cut = text[:120]
            if len(text) > 120 and " " in cut:
                cut = cut[:cut.rfind(" ")]
            c.drawString(M + 36, y, cut)
            text = text[len(cut):].strip()
            y -= 9
        y -= 4
        if y < 120:
            c.showPage()
            header("Checks (cont.)")
            y = H - M - 28
    y -= 6
    c.setFont("Helvetica-Bold", 10)
    c.setFillColor(INK)
    c.drawString(M, y, "Bill of materials")
    y -= 14
    cols = [("item", 22), ("part", 240), ("qty", 26), ("material", 70), ("mass_g", 44), ("size_mm", 110)]
    x = M
    c.setFont("Helvetica-Bold", 7.5)
    for k, w in cols:
        c.drawString(x, y, k.replace("_", " ").upper())
        x += w
    y -= 10
    c.setFont("Helvetica", 7.5)
    for r in bom_rows(build):
        x = M
        for k, w in cols:
            c.drawString(x, y, str(r[k])[:62 if k == 'part' else 30])
            x += w
        c.setStrokeColor(LINE)
        c.line(M, y - 3, W - M, y - 3)
        y -= 11
    y -= 10
    if fea:
        if y < 150:
            c.showPage()
            header("Structural check")
            y = H - M - 28
        r, m, mesh = fea["results"], fea["material"], fea["mesh"]
        sf = r["safety_factor_p99"]
        c.setFont("Helvetica-Bold", 10)
        c.setFillColor(INK)
        c.drawString(M, y, "Structural check — linear-static finite-element analysis")
        y -= 13
        c.setFont("Helvetica", 8)
        verdict = "holds with margin" if sf >= 2 else "holds, thin margin" if sf >= 1.2 else "likely to fail"
        for line in (
            f"Load {fea['load_n']:.0f} N (≈ {fea['load_n'] / 9.81:.1f} kg) on {fea['component']}: {fea['setup']}",
            f"Safety factor {sf:.2f} ({verdict}) vs {m['name']} {m['strength_kind']} strength {m['strength_mpa']:g} MPa; "
            f"von Mises 99th pct {r['p99_von_mises_mpa']:.3g} MPa, peak {r['max_von_mises_mpa']:.3g} MPa; "
            f"max deflection {r['max_displacement_mm']:.3g} mm.",
            f"Mesh: {mesh['elements']:,} {mesh['element']}s, {mesh['dofs']:,} dofs ({fea['quality']}); "
            f"E {m['e_mpa']:g} MPa, ν {m['nu']:g}; reactions balance the load to {r['equilibrium_error']:.0e}.",
        ):
            for part in simpleSplit(line, "Helvetica", 8, W - 2 * M):
                c.drawString(M, y, part)
                y -= 11
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 7)
        for n in fea.get("notes", []):
            for part in simpleSplit("• " + n, "Helvetica", 7, W - 2 * M):
                c.drawString(M, y, part)
                y -= 9
        y -= 8
    c.setFont("Helvetica", 6.5)
    c.setFillColor(MUTED)
    for line in (
        "Disclaimer: FORGE measures geometry exactly, applies simplified, documented estimates and (when run) a linear-",
        "static FEA validated against closed-form cases. It does not certify parts as safe. Validate critical parts by test.",
    ):
        c.drawString(M, y, line)
        y -= 9
    c.showPage()
    c.save()
    return buf.getvalue()
