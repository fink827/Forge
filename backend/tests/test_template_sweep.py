"""A small, fixed-seed version of scripts/sweep_templates.py, plus the exact parameter sets the
full sweep found broken (brief B1, 2026-11-10).

The committed sweep draws 12 random parameter sets per template for the motor mount, the
sheet-metal bracket, the snap-fit clip, the hinge and the standoff, and asserts zero failures.
Parts with real helical threads are left out (the threaded fastener, and standoffs drawn with
helical threads): each takes 2 to 20 s to build, which would put this file far over its
90-second budget. `scripts/sweep_templates.py` covers them (docs/evidence/features/sweep.md)."""
import importlib.util
import os

import pytest

from forge.engine import build_components
from forge.spec import default_spec, resolve
from forge.threads import MAX_TURNS, iso

_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "sweep_templates.py")
_spec = importlib.util.spec_from_file_location("sweep_templates", _PATH)
sw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sw)


@pytest.mark.parametrize("tid", ["motor_mount", "sheet_metal_bracket", "snap_fit", "hinge", "standoff"])
def test_random_parameter_sets_build_or_are_refused_clearly(tid):
    jobs = [p for p in sw.cases(tid, 12, seed=1110) if p.get("threads") != "helical"]
    res = [sw.check((tid, p, False)) for p in jobs]
    failed = [(r["reason"], r["params"]) for r in res if r["status"] == "failed"]
    assert not failed, failed
    assert any(r["status"] in ("ok", "flagged") for r in res)       # the sweep does reach the build


def spec(tid, **params):
    s = default_spec(tid)
    s["params"].update(params)
    return s


# ----------------------------------------------------------------------------- regressions
@pytest.mark.parametrize("params", [
    # the kernel's helical sweep failed (BRepOffsetAPI_MakePipeShell::MakeSolid) on these
    {"kind": "hex_bolt", "size": "m24", "length": 500.0},
    {"kind": "threaded_rod", "size": "m2", "length": 34.89, "thread_length": 205.11, "clearance": 0.1, "lead_chamfer": False},
    {"kind": "threaded_rod", "size": "1/4_28_unf", "length": 246.08, "thread_length": 262.83, "clearance": 0.02, "lead_chamfer": True},
    # these built, but slower than the app's 45 s CAD timeout
    {"kind": "hex_bolt", "size": "m12x1.25", "length": 173.04, "thread_length": 68.29, "clearance": 0.37, "lead_chamfer": False},
    {"kind": "hex_bolt", "size": "m3", "length": 30.0},             # timed out in the running app: 504 after 45 s
])
def test_fastener_threads_over_the_turn_limit_are_refused_with_a_reason(params):
    errs = resolve(spec("threaded_fastener", **params)).errors
    assert len(errs) == 1 and f"at most {MAX_TURNS} per part" in errs[0] and "can't sweep" in errs[0], errs
    assert "Set a thread length of at most" in errs[0] or "Make it at most" in errs[0]


def test_the_suggested_length_is_accepted():
    P = iso("m3")["P"]
    bolt = spec("threaded_fastener", kind="hex_bolt", size="m3", length=30.0)
    assert any(f"at most {MAX_TURNS * P:g} mm" in e for e in resolve(bolt).errors)
    bolt["params"]["thread_length"] = MAX_TURNS * P                  # the rest of the shank stays plain
    assert resolve(bolt).ok
    assert resolve(spec("threaded_fastener", kind="threaded_rod", size="1/2_13_unc", length=100.0)).ok   # 51.2 turns
    # 51 turns: the first sweep timed it at 49 s only because a 19-minute test run shared the CPU
    assert resolve(spec("threaded_fastener", kind="threaded_rod", size="m5", length=40.84, thread_length=407.71)).ok


@pytest.mark.parametrize("params", [
    {"kind": "female_female", "shape": "round", "size": "m6", "length": 67.71, "across": 57.81, "thread_depth": 86.47,
     "stud_length": 4.49, "threads": "helical", "clearance": 0.13},
    {"kind": "male_female", "shape": "hex", "size": "m2.5", "length": 130.49, "across": 56.45, "thread_depth": 5.62,
     "stud_length": 20.25, "threads": "helical", "clearance": 0.47},
    {"kind": "female_female", "shape": "round", "size": "m3", "length": 175.72, "across": 29.68, "thread_depth": 28.93,
     "stud_length": 43.05, "threads": "helical", "clearance": 0.41},
])
def test_slow_helical_standoffs_are_refused_with_a_way_out(params):
    errs = resolve(spec("standoff", **params)).errors
    assert any("real threads are too long" in e and "Use pilot holes" in e for e in errs), errs
    # the same standoff with pilot holes is fine (unless something else is wrong with it)
    assert not any("real threads" in e for e in resolve(spec("standoff", **{**params, "threads": "pilot"})).errors)


def test_a_custom_part_with_a_tapped_hole_too_deep_is_refused():
    s = default_spec("custom")
    s["params"].update(base_shape="box", length=40, width=40, height=60)
    s["features"] = [{"op": "threaded_hole", "x": 0, "y": 0, "size": "m3", "depth": 0}]          # 60 mm through: 122 turns
    errs = resolve(s).errors
    assert any("M3 thread is too deep" in e and "blind hole at most" in e for e in errs), errs
    s["features"][0]["depth"] = 20                                                            # 41 turns of tap
    assert resolve(s).ok


def test_a_thread_at_the_limit_builds():
    """52 turns: under the kernel's sweep limit (64 to 80) and about 20 s to build in full."""
    P = iso("m6")["P"]
    _, (rod,) = build_components(spec("threaded_fastener", kind="threaded_rod", size="m6", length=MAX_TURNS * P,
                                      lead_chamfer=False))
    assert rod.shape.isValid() and len(rod.shape.Solids()) == 1
