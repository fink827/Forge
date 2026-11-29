"""Finite-element analysis, suggested setups, convergence studies and load-driven sizing."""
from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from .. import db
from ..worker import POOL, TIMEOUT_S
from .common import (BuildRequest, _project_or_404, _validate_spec, client_id, ndjson)

log = logging.getLogger("forge.api")
router = APIRouter()


class FeaLoad(BaseModel):
    faces: list[int] = Field(max_length=64)
    force_n: float = Field(ge=-1e7, le=1e7)
    direction: list[float] | str = "normal"


class FeaGravity(BaseModel):
    g: float = Field(default=1.0, ge=0, le=1000)  # multiple of standard gravity
    direction: list[float] = Field(default=[0.0, 0.0, -1.0], min_length=3, max_length=3)


class FeaCase(BaseModel):
    name: str = Field(default="", max_length=60)
    loads: list[FeaLoad] = Field(default=[], max_length=8)
    gravity: FeaGravity | None = None


class FeaRequest(BaseModel):
    spec: dict[str, Any]
    component: str | None = Field(default=None, max_length=120)
    fixtures: list[int] = Field(default=[], max_length=64)
    # faces on sliding supports: no movement along the normal, free to slide (a bore is a pin)
    sliders: list[int] = Field(default=[], max_length=64)
    loads: list[FeaLoad] = Field(default=[], max_length=8)
    quality: str = Field(default="normal", pattern="^(coarse|normal|fine)$")
    gravity: FeaGravity | None = None
    # several load cases on the same supports (replaces loads/gravity); the result gains
    # `cases` and `envelope`
    cases: list[FeaCase] | None = Field(default=None, max_length=8)
    # when given (and owned), the run's summary is stored with that version for its PDF report
    project_id: str | None = Field(default=None, max_length=40)
    version_id: str | None = Field(default=None, max_length=40)
    description: str = Field(default="", max_length=300)


@router.post("/api/fea/suggest")
async def fea_suggest(req: BuildRequest):
    return await POOL.run("fea_suggest", _validate_spec(req.spec))


class OptimizeRequest(BaseModel):
    spec: dict[str, Any]
    load_n: float = Field(gt=0, le=1e6)
    target_sf: float = Field(default=2.0, ge=1, le=20)
    param: str | None = Field(default=None, max_length=40)
    max_deflection_mm: float | None = Field(default=None, gt=0, le=1000)


@router.post("/api/optimize")
async def optimize(req: OptimizeRequest):
    return await POOL.run("optimize", _validate_spec(req.spec), req.load_n, req.target_sf, req.param, None,
                          req.max_deflection_mm, timeout=max(TIMEOUT_S, 480))  # fine-mesh confirmation


@router.post("/api/optimize/stream")
async def optimize_stream(req: OptimizeRequest):
    """Same as /api/optimize, streamed as NDJSON: a `start` event, one `eval` per FEA run as it
    finishes, then `result` (the /api/optimize body) or `error`."""
    spec = _validate_spec(req.spec)

    return ndjson(POOL.stream("optimize", spec, req.load_n, req.target_sf, req.param, None,
                                    req.max_deflection_mm, timeout=max(TIMEOUT_S, 480)))


def _fea_setup(req: FeaRequest) -> dict:
    def grav(g: FeaGravity | None) -> dict | None:
        return g.model_dump() if g and g.g > 0 else None

    for ld in [*req.loads, *(ld for c in req.cases or [] for ld in c.loads)]:
        if (ld.direction != "normal") if isinstance(ld.direction, str) else len(ld.direction) != 3:
            raise HTTPException(422, "Load direction must be 'normal' or a 3-vector.")
    setup = {"component": req.component, "fixtures": req.fixtures, "sliders": req.sliders, "quality": req.quality,
             "loads": [ld.model_dump() for ld in req.loads], "gravity": grav(req.gravity)}
    if req.cases:
        setup["cases"] = [{"name": c.name.strip(), "loads": [ld.model_dump() for ld in c.loads],
                           "gravity": grav(c.gravity)} for c in req.cases]
    return setup


class ModalRequest(BaseModel):
    spec: dict[str, Any]
    component: str | None = Field(default=None, max_length=120)
    fixtures: list[int] = Field(default=[], max_length=64)  # none: the part is free in space
    sliders: list[int] = Field(default=[], max_length=64)
    quality: str = Field(default="normal", pattern="^(coarse|normal|fine)$")
    modes: int = Field(default=6, ge=1, le=12)


@router.post("/api/fea/modal")
async def fea_modal(req: ModalRequest):
    """Natural frequencies and mode shapes (see `fea.modal`)."""
    return await POOL.run("fea_modal", _validate_spec(req.spec),
                          {"component": req.component, "fixtures": req.fixtures, "sliders": req.sliders,
                           "quality": req.quality, "modes": req.modes}, timeout=max(TIMEOUT_S, 120))


@router.post("/api/fea/convergence")
async def fea_convergence(req: FeaRequest):
    """The analysis on coarse, normal and fine meshes, streamed as NDJSON: one `row` per mesh,
    then `result` ({rows, change_stress, change_disp, change_peak, verdict, text}) or `error`."""
    spec, setup = _validate_spec(req.spec), _fea_setup(req)

    return ndjson(POOL.stream("fea_convergence", spec, setup, timeout=max(TIMEOUT_S, 300)))


def _governing_loads(req: FeaRequest, res: dict) -> list[FeaLoad]:
    """The loads behind the headline numbers: the governing case's when there are cases."""
    if not req.cases:
        return req.loads
    return req.cases[res["envelope"]["governing_index"]].loads


@router.post("/api/fea")
async def fea(req: FeaRequest, owner: str = Depends(client_id)):
    setup = _fea_setup(req)
    res = await POOL.run("fea", _validate_spec(req.spec), setup, timeout=max(TIMEOUT_S, 90))
    if req.project_id and req.version_id:
        try:
            _project_or_404(req.project_id, owner)
        except HTTPException:
            return res  # not this browser's project: analyse, but don't store
        v = db.get_version(req.version_id)
        if v and v["project_id"] == req.project_id:
            db.add_fea_run(req.project_id, req.version_id, {
                "component": res["component"], "material": res["material"], "mesh": res["mesh"],
                "results": res["results"], "notes": res["notes"], "quality": req.quality,
                "load_n": sum(abs(ld.force_n) for ld in _governing_loads(req, res)),
                "gravity_g": res["results"].get("gravity_g", 0),
                "setup": (req.description or f"{len(req.fixtures)} fixed face(s), load on "
                                             f"{sum(len(ld.faces) for ld in _governing_loads(req, res))} face(s)")
                         + (f" Governing case of {len(req.cases)}: {res['results'].get('case')}." if req.cases else ""),
                **({"cases": [{"name": c["name"], "safety_factor_p99": c["results"]["safety_factor_p99"],
                               "p99_von_mises_mpa": c["results"]["p99_von_mises_mpa"],
                               "max_displacement_mm": c["results"]["max_displacement_mm"]} for c in res["cases"]],
                    "envelope_safety_factor_p99": res["envelope"]["safety_factor_p99"]} if req.cases else {})})
    return res
