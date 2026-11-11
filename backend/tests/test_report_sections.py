"""The PDF report's newer sections: assembly overlaps and mates, the sheet-metal flat pattern, and
a stored FEA run with several load cases. A part without any of these prints none of them."""
import io

import pypdfium2 as pdfium
import pytest
from fastapi.testclient import TestClient

from forge.api import app
from forge.spec import default_spec

H = {"X-Forge-Client": "rep44444-1111-2222-3333-444444444444"}


def text_of(pdf: bytes) -> str:
    assert pdf[:4] == b"%PDF"
    return "".join(pg.get_textpage().get_text_range() for pg in pdfium.PdfDocument(io.BytesIO(pdf)))


def pdf_of(client: TestClient, spec: dict) -> str:
    r = client.post("/api/export/pdf", json={"spec": spec})
    assert r.status_code == 200, r.text
    return text_of(r.content)


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_motor_mount_lists_its_mates_and_no_overlap(client):
    t = pdf_of(client, default_spec("motor_mount"))
    assert "Assembly — overlaps and mates" in t
    assert "No two parts overlap (36 pairs checked)." in t
    assert "Motor pilot in the plate's pilot hole" in t and "Gap between the two shaft ends" in t
    assert "Screw 4" in t                       # 17 mates: all printed, no "more" line
    assert "more mates" not in t and "NO" not in t.split("Assembly — overlaps")[1].split("Structural")[0].split()


def test_a_long_screw_lists_four_overlaps(client):
    s = default_spec("motor_mount")
    s["params"]["screw_length"] = 12
    t = pdf_of(client, s)
    assert "4 overlaps between parts (36 pairs checked)" in t
    for i in range(1, 5):
        assert f"Motor and Screw {i} 24.41 mm" in t


def test_sheet_metal_prints_its_flat_pattern(client):
    t = pdf_of(client, default_spec("sheet_metal_bracket"))
    assert "Flat pattern — the blank before bending" in t
    assert "Blank 66.52 × 50.00 mm" in t and "K-factor 0.44" in t
    assert "Bend allowance 4.524 mm, bend deduction 3.476 mm" in t
    assert "Scale 1:1" in t
    assert "Assembly — overlaps" not in t


def test_a_stored_run_with_two_cases_prints_both(client):
    from forge import db
    from forge.fea import suggest

    p = client.post("/api/projects", json={"template": "bracket"}, headers=H).json()["project"]
    vid = p["head_version_id"]
    spec = default_spec("bracket")
    g = suggest(spec)
    body = {"spec": spec, "fixtures": g["fixtures"], "quality": "coarse", "project_id": p["id"], "version_id": vid,
            "description": g["description"], "cases": [
                {"name": "Shelf load", "loads": [{"faces": g["load_faces"], "force_n": 50, "direction": [0, 0, -1]}]},
                {"name": "Side push", "loads": [{"faces": g["load_faces"], "force_n": 25, "direction": [0, 1, 0]}]}]}
    r = client.post("/api/fea", json=body, headers=H)
    assert r.status_code == 200, r.text
    run = db.latest_fea_run(vid)
    assert [c["name"] for c in run["cases"]] == ["Shelf load", "Side push"]
    assert run["envelope_safety_factor_p99"] == pytest.approx(r.json()["envelope"]["safety_factor_p99"])
    assert run["envelope_safety_factor_p99"] <= min(c["safety_factor_p99"] for c in run["cases"])
    pdf = client.get(f"/api/projects/{p['id']}/versions/{vid}/export/pdf", headers=H)
    assert pdf.status_code == 200
    t = text_of(pdf.content)
    assert "LOAD CASE" in t and "Shelf load" in t and "Side push" in t and "Envelope (worst of all cases)" in t
    # a single-case run stores no cases and prints no case table
    single = {k: v for k, v in body.items() if k != "cases"}
    single["loads"] = body["cases"][0]["loads"]
    assert client.post("/api/fea", json=single, headers=H).status_code == 200
    assert "cases" not in db.latest_fea_run(vid)
    t = text_of(client.get(f"/api/projects/{p['id']}/versions/{vid}/export/pdf", headers=H).content)
    assert "Structural check" in t and "LOAD CASE" not in t


def test_an_ordinary_part_has_none_of_the_new_sections(client):
    t = pdf_of(client, default_spec("bracket"))
    for heading in ("Assembly — overlaps", "Flat pattern", "LOAD CASE"):
        assert heading not in t
    assert "Bill of materials" in t
