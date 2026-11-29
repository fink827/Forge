"""Runs CAD jobs in separate processes with a hard timeout so a pathological geometry request
can never hang or crash the API process."""
from __future__ import annotations

import asyncio
import multiprocessing as mp
import os
import queue as _queue
import threading
import time
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures import TimeoutError as FutTimeout
from typing import Any, AsyncIterator

from . import engine

TIMEOUT_S = float(os.environ.get("FORGE_CAD_TIMEOUT", "45"))
WORKERS = int(os.environ.get("FORGE_CAD_WORKERS", "2"))
# Generative runs take minutes and get their own pool: a timeout kills every worker of the pool it
# happens in (a process pool can't stop one task), so a visitor's runaway build must not share
# workers with someone else's generative run (tests/test_worker_isolation.py).
LONG_WORKERS = max(1, int(os.environ.get("FORGE_LONG_WORKERS", "1")))


class CadTimeout(Exception):
    pass


def _job(kind: str, args: tuple, progress: Any = None, cancel: Any = None) -> tuple[str, Any]:
    try:
        if kind == "generative":
            from .topopt import pipeline
            from .topopt.solver import Cancelled
            try:
                return "ok", pipeline.run(*args, on_event=progress.put if progress is not None else None,
                                          cancel=cancel.is_set if cancel is not None else None)
            except Cancelled:
                return "design_error", (["cancelled"], "The generative run was cancelled.")
        if kind == "generative_step":
            from .topopt import to_step
            return "ok", to_step.mesh_to_step(*args)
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
        if kind == "fea_modal":
            from . import fea
            return "ok", fea.modal(*args)
        if kind == "import_step":
            from . import importer
            return "ok", importer.import_step(*args)
        if kind == "fea_suggest":
            from . import fea
            return "ok", fea.suggest(*args)
        if kind == "optimize":
            from . import fea
            return "ok", fea.optimize(*args, on_event=progress.put if progress is not None else None)
        if kind == "fea_convergence":
            from . import fea
            return "ok", fea.convergence(*args, on_event=progress.put if progress is not None else None)
        if kind == "warm":
            import importlib

            importlib.import_module("cadquery")  # load the kernel once, so the first real job is fast
            return "ok", True
        return "error", ([f"unknown job {kind}"], "")
    except engine.DesignError as e:
        return "design_error", (e.errors, str(e))
    except Exception as e:  # never let a worker die silently
        return "error", ([f"{type(e).__name__}: {e}"], str(e))


class CadPool:
    def __init__(self, workers: int = WORKERS) -> None:
        self.workers = workers
        self._lock = threading.Lock()
        self._pool: ProcessPoolExecutor | None = None
        self._manager: Any = None  # multiprocessing Manager for progress queues (lazy)

    def _get(self) -> ProcessPoolExecutor:
        with self._lock:
            if self._pool is None:
                self._pool = ProcessPoolExecutor(max_workers=self.workers,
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

    def _queue(self) -> Any:
        with self._lock:
            if self._manager is None:
                self._manager = mp.get_context("spawn").Manager()
            return self._manager.Queue()

    async def stream(self, kind: str, *args: Any, timeout: float = TIMEOUT_S,
                     cancellable: bool = False) -> AsyncIterator[dict]:
        """Like `run`, but yields the job's progress events (dicts) while it runs, then
        `{"type": "result", "data": ...}` or `{"type": "error", "message", "errors"}`.

        With `cancellable`, the job gets a flag that is set when the consumer stops listening
        (the client disconnected or pressed Cancel), so a long run doesn't keep a worker busy."""
        q = self._queue()
        cancel = self._manager.Event() if cancellable else None
        fut = self._get().submit(_job, kind, args, q, cancel)
        try:
            async for ev in self._relay(fut, q, timeout):
                yield ev
        finally:
            if cancel is not None and not fut.done():
                try:
                    cancel.set()
                except Exception:  # noqa: BLE001 — the manager may already be shutting down
                    pass

    async def _relay(self, fut: Any, q: Any, timeout: float) -> AsyncIterator[dict]:
        deadline = time.monotonic() + timeout

        def drain(block: bool) -> list:
            out = []
            try:
                out.append(q.get(timeout=0.25) if block else q.get_nowait())
                while True:
                    out.append(q.get_nowait())
            except (_queue.Empty, EOFError, OSError):
                pass
            return out

        while not fut.done():
            if time.monotonic() > deadline:
                self._reset()
                yield {"type": "error", "message": f"CAD operation exceeded {timeout:.0f} s and was terminated.",
                       "errors": []}
                return
            for ev in await asyncio.to_thread(drain, True):
                yield ev
        for ev in await asyncio.to_thread(drain, False):
            yield ev
        try:
            status, payload = fut.result()
        except Exception as e:  # BrokenProcessPool etc.
            self._reset()
            yield {"type": "error", "message": f"CAD worker crashed: {e}", "errors": []}
            return
        if status == "ok":
            yield {"type": "result", "data": payload}
        else:
            errors, msg = payload
            yield {"type": "error", "message": msg or errors[0], "errors": errors}

    async def run(self, kind: str, *args: Any, timeout: float = TIMEOUT_S) -> Any:
        return await asyncio.to_thread(self.run_sync, kind, *args, timeout=timeout)

    def warm(self) -> None:
        futs = [self._get().submit(_job, "warm", ()) for _ in range(self.workers)]
        for f in futs:
            f.result(timeout=120)

    def shutdown(self) -> None:
        self._reset()
        with self._lock:
            mgr, self._manager = self._manager, None
        if mgr is not None:
            try:
                mgr.shutdown()
            except Exception:
                pass


POOL = CadPool()
POOL_LONG = CadPool(LONG_WORKERS)  # generative design only; started on first use
