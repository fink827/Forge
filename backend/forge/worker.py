"""Runs CAD jobs in separate processes with a hard timeout so a pathological geometry request
can never hang or crash the API process."""
from __future__ import annotations

import asyncio
import multiprocessing as mp
import os
import threading
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures import TimeoutError as FutTimeout
from typing import Any

from . import engine

TIMEOUT_S = float(os.environ.get("FORGE_CAD_TIMEOUT", "45"))
WORKERS = int(os.environ.get("FORGE_CAD_WORKERS", "2"))


class CadTimeout(Exception):
    pass


def _job(kind: str, args: tuple) -> tuple[str, Any]:
    try:
        if kind == "build":
            return "ok", engine.build_design(*args)
        if kind == "export":
            return "ok", engine.export_bytes(*args)
        if kind == "drawing":
            return "ok", engine.drawing_views(*args)
        if kind == "thumbnail":
            return "ok", engine.thumbnail_svg(*args)
        if kind == "fea":
            from . import fea
            return "ok", fea.run_fea(*args)
        if kind == "fea_suggest":
            from . import fea
            return "ok", fea.suggest(*args)
        if kind == "optimize":
            from . import fea
            return "ok", fea.optimize(*args)
        if kind == "warm":
            import cadquery  # noqa: F401
            return "ok", True
        return "error", ([f"unknown job {kind}"], "")
    except engine.DesignError as e:
        return "design_error", (e.errors, str(e))
    except Exception as e:  # never let a worker die silently
        return "error", ([f"{type(e).__name__}: {e}"], str(e))


class CadPool:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._pool: ProcessPoolExecutor | None = None

    def _get(self) -> ProcessPoolExecutor:
        with self._lock:
            if self._pool is None:
                self._pool = ProcessPoolExecutor(max_workers=WORKERS,
                                                 mp_context=mp.get_context("spawn"))
            return self._pool

    def _reset(self) -> None:
        with self._lock:
            pool, self._pool = self._pool, None
        if pool is not None:
            for p in list(getattr(pool, "_processes", {}).values()):
                try:
                    p.kill()
                except Exception:
                    pass
            pool.shutdown(wait=False, cancel_futures=True)

    def run_sync(self, kind: str, *args: Any, timeout: float = TIMEOUT_S) -> Any:
        fut = self._get().submit(_job, kind, args)
        try:
            status, payload = fut.result(timeout=timeout)
        except FutTimeout:
            self._reset()
            raise CadTimeout(f"CAD operation exceeded {timeout:.0f} s and was terminated.")
        except Exception as e:  # BrokenProcessPool etc.
            self._reset()
            raise engine.DesignError(f"CAD worker crashed: {e}") from e
        if status == "ok":
            return payload
        errors, msg = payload
        raise engine.DesignError(msg or errors[0], errors)

    async def run(self, kind: str, *args: Any, timeout: float = TIMEOUT_S) -> Any:
        return await asyncio.to_thread(self.run_sync, kind, *args, timeout=timeout)

    def warm(self) -> None:
        futs = [self._get().submit(_job, "warm", ()) for _ in range(WORKERS)]
        for f in futs:
            f.result(timeout=120)

    def shutdown(self) -> None:
        self._reset()


POOL = CadPool()
