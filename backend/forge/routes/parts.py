"""Stateless CAD: build, validate and drawing views of a spec. New part-library and assembly endpoints here."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .. import fits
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


class FitRequest(BaseModel):
    """Either a fit written out ("25 H7/g6"), or a size and what the fit is for."""
    fit: str | None = Field(default=None, max_length=60)
    size_mm: float | None = Field(default=None, ge=1, le=180)
    purpose: str | None = Field(default=None, max_length=120)


@router.post("/api/fits")
def iso_fit(req: FitRequest):
    """ISO 286 limits and clearances of a hole-basis fit (tables in forge/fits.py)."""
    try:
        if req.fit:
            return fits.fit(*fits.parse(req.fit))
        if req.size_mm is None:
            raise ValueError("Give a fit like '25 H7/g6', or a size and a purpose.")
        code = fits.recommend(req.purpose or "")
        return {**fits.fit(*fits.parse(f"{req.size_mm:g} {code}")), "recommended_for": req.purpose or ""}
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
