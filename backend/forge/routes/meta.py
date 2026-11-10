"""Health, template catalogue and materials."""
from __future__ import annotations

import logging

from fastapi import APIRouter

from .. import ai
from ..materials import MATERIALS
from ..spec import default_spec
from ..templates import TEMPLATES
from ..worker import POOL

log = logging.getLogger("forge.api")
router = APIRouter()


def _fea_available() -> bool:
    from .. import fea
    return fea.available()


def _generative_available() -> bool:
    from ..topopt import pipeline
    return pipeline.available()


@router.get("/api/health")
async def health():
    import importlib.metadata as md

    import cadquery
    ocp_version = md.version("cadquery-ocp")

    cfg = ai.llm_config()
    try:
        await POOL.run("warm", timeout=20)
        cad = "ok"
    except Exception as e:  # pragma: no cover
        cad = f"error: {e}"
    return {"status": "ok" if cad == "ok" else "degraded", "cad": cad,
            "kernel": f"OpenCascade via OCP {ocp_version}", "cadquery": cadquery.__version__,
            "llm": {"configured": cfg["configured"], "byok": cfg["byok"], "model": cfg["model"],
                    "mode": "llm" if cfg["configured"] else "byok" if cfg["byok"] else "rules"},
            "templates": len(TEMPLATES), "fea": _fea_available(), "generative": _generative_available()}


@router.get("/api/templates")
def templates():
    return [t.to_json() | {"default_spec": default_spec(t.id)} for t in TEMPLATES.values()]


@router.get("/api/materials")
def materials():
    return [{"id": k, **v} for k, v in MATERIALS.items()]
