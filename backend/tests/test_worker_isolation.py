"""A timed-out CAD job must not take other people's jobs down with it (audit A4).

A `ProcessPoolExecutor` can't stop one task: on a timeout `CadPool` kills every worker process,
and every other job in that pool fails with "CAD worker crashed". Generative runs take minutes,
so they run in their own pool (`worker.POOL_LONG`): a build that times out in the shared pool
leaves them running."""
import asyncio
import json

import pytest

from forge import worker
from forge.spec import default_spec

from test_generative_api import beam


def generative_args():
    s, fix, tip = beam()
    setup = {"fixtures": fix, "loads": [{"faces": tip, "force_n": 30, "direction": [0, 0, -1]}]}
    options = {"target": {"mass_fraction": 0.5}, "voxels": 2500, "max_iter": 14, "verify_quality": "coarse"}
    return s, setup, options


async def run_while_another_job_times_out(pool_for_generative):
    events = []

    async def consume():
        async for ev in pool_for_generative.stream("generative", *generative_args(), timeout=300):
            events.append(ev)

    task = asyncio.create_task(consume())
    for _ in range(600):  # wait until the optimiser is iterating
        if any(e.get("type") == "iter" for e in events) or task.done():
            break
        await asyncio.sleep(0.1)
    assert any(e.get("type") == "iter" for e in events), events[-1:]
    with pytest.raises(worker.CadTimeout):  # someone else's build overruns its limit
        await worker.POOL.run("build", default_spec("gear_pair"), timeout=0.01)
    await task
    return events


def test_a_timeout_in_the_shared_pool_leaves_a_generative_run_going():
    events = asyncio.run(run_while_another_job_times_out(worker.POOL_LONG))
    assert events[-1]["type"] == "result", json.dumps(events[-1])[:300]


def test_why_it_needs_its_own_pool_a_timeout_kills_its_neighbours():
    """The same thing with the generative run in the shared pool: it is killed."""
    events = asyncio.run(run_while_another_job_times_out(worker.POOL))
    assert events[-1]["type"] == "error" and "crashed" in events[-1]["message"]


def test_a_timeout_reaches_the_user_with_something_to_change(monkeypatch):
    """The 504 a user sees says what to do, not only that the build stopped."""
    from fastapi.testclient import TestClient

    from forge import api

    async def too_slow(*_a, **_k):
        raise worker.CadTimeout("CAD operation exceeded 45 s and was terminated.")

    with TestClient(api.app) as client:
        monkeypatch.setattr(worker.POOL, "run", too_slow)
        r = client.post("/api/build", json={"spec": default_spec("gear_pair")})
    assert r.status_code == 504
    body = r.json()
    assert body["error"].startswith("CAD operation exceeded 45 s") and "Make it smaller or simpler" in body["error"]
