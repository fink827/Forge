"""Stateless CAD: build, validate and drawing views of a spec. Stream B adds part-library and assembly endpoints here."""
from __future__ import annotations

import logging

from fastapi import APIRouter

from ..engine import DesignError
from ..worker import POOL
from .common import (BuildRequest, _build, _validate_spec)

log = logging.getLogger("forge.api")
router = APIRouter()


@router.post("/api/build")
async def build(req: BuildRequest):
    return await _build(_validate_spec(req.spec))


@router.post("/api/validate")
def validate(req: BuildRequest):
    try:
        return {"ok": True, "spec": _validate_spec(req.spec)}
    except DesignError as e:
        return {"ok": False, "errors": e.errors}


@router.post("/api/drawing")
async def drawing(req: BuildRequest):
    return await POOL.run("drawing", _validate_spec(req.spec))
