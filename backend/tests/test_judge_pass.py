"""Regressions from the judge's-eye pass (docs/streams/d-judge-pass-log.md): things a first-time
user hit that were wrong or a dead end. Geometry is checked against closed-form volumes."""
import math

import pytest

from forge.ai import RuleInterpreter
from forge.templates import TEMPLATES


def _solid(tid: str, component: int = 0, **params):
    tpl = TEMPLATES[tid]
    p = {**tpl.defaults(), **params}
    assert tpl.validate(p) == []
    shape = tpl.build(p)[component].shape
    return shape.val() if hasattr(shape, "val") else shape


def _ring_faces(solid, kind: str) -> list[tuple[float, float, float]]:
    """(outer radius, z min, z max) of every face of that surface type."""
    out = []
    for f in solid.Faces():
        if f.geomType() == kind:
            bb = f.BoundingBox()
            out.append((round((bb.xmax - bb.xmin) / 2, 3), round(bb.zmin, 3), round(bb.zmax, 3)))
    return sorted(out)


# ---- wheel: "Round the outer edges" rounded the hub, not the rim (log #18) -----------------

def test_wheel_rim_fillet_is_on_the_rim_and_removes_the_closed_form_volume():
    """A fillet of radius r on the convex circular edge of a cylinder of radius R removes, by
    Pappus, 2π·(R − r + r/(6(1 − π/4)))·r²(1 − π/4). The default wheel has two such edges
    (R = 32.5 mm). The old selector took the smallest circles instead (the hub: two convex and two
    concave edges), which changed the volume by +1 mm³ and left the rim sharp."""
    R, r = 32.5, 1.0
    plain, filleted = _solid("wheel"), _solid("wheel", edge_fillet=r)
    spandrel = r * r * (1 - math.pi / 4)
    expected = 2 * 2 * math.pi * (R - r + r / (6 * (1 - math.pi / 4))) * spandrel
    assert plain.Volume() - filleted.Volume() == pytest.approx(expected, rel=1e-6)  # 87.04 mm³
    # exactly two rounded faces, both at the rim's outer radius, at the two ends of the width
    assert _ring_faces(filleted, "TORUS") == [(R, -7.5, -6.5), (R, 6.5, 7.5)]
    assert _ring_faces(plain, "TORUS") == []


def test_wheel_rim_chamfer_is_on_the_rim_and_removes_the_closed_form_volume():
    """A c × c chamfer on the same edge removes a triangle of area c²/2 whose centroid is at
    R − c/3: 2π·(R − c/3)·c²/2 per edge."""
    R, c = 32.5, 1.0
    plain, chamfered = _solid("wheel"), _solid("wheel", edge_chamfer=c)
    expected = 2 * 2 * math.pi * (R - c / 3) * c * c / 2
    assert plain.Volume() - chamfered.Volume() == pytest.approx(expected, rel=1e-6)  # 202.11 mm³
    assert _ring_faces(chamfered, "CONE") == [(R, -7.5, -6.5), (R, 6.5, 7.5)]


def test_wheel_rim_fillet_without_a_tire_groove_and_with_a_long_hub():
    """The same two edges whatever else is on the wheel: no groove, and a hub that sticks out."""
    R, r = 32.5, 1.5
    for extra in ({"tire_groove": False}, {"hub_extension": 6.0}, {"tire_groove": False, "web_position": "flush"}):
        plain, filleted = _solid("wheel", **extra), _solid("wheel", edge_fillet=r, **extra)
        expected = 2 * 2 * math.pi * (R - r + r / (6 * (1 - math.pi / 4))) * r * r * (1 - math.pi / 4)
        assert plain.Volume() - filleted.Volume() == pytest.approx(expected, rel=1e-6), extra
        assert [t[0] for t in _ring_faces(filleted, "TORUS")] == [R, R], extra


def test_round_the_outer_edges_from_the_chat_rounds_the_rim():
    """The suggestion chip, end to end through the offline interpreter and the kernel."""
    rules = RuleInterpreter()
    cur = rules.interpret("Design a 65 mm wheel, 15 mm wide, with a 4 mm D-shaped shaft hole and a groove "
                          "for a rubber tire.", None, []).spec
    new = rules.interpret("Round the outer edges", cur, []).spec
    assert new["params"]["edge_fillet"] == 1.0
    before, after = _solid("wheel", **cur["params"]), _solid("wheel", **new["params"])
    assert before.Volume() - after.Volume() == pytest.approx(87.0425, abs=0.01)
    assert [t[0] for t in _ring_faces(after, "TORUS")] == [32.5, 32.5]


def test_tire_is_rounded_on_its_outer_edges():
    """The separate TPU tire: its fillets belong on the tread side (largest radius), so the inner
    face still fills the groove it sits in."""
    tire = _solid("wheel", component=1, include_tire=True)
    outer = 32.5 + 3.0  # wheel radius + tire thickness
    assert [t[0] for t in _ring_faces(tire, "TORUS")] == [outer, outer]
    inner = [t for t in _ring_faces(tire, "CYLINDER") if t[0] == 30.5]  # groove floor: R − groove depth
    assert inner == [(30.5, -4.5, 4.5)]  # the full groove width, not rounded away
