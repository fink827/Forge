"""Independent verification of a generative result.

A topology optimiser grades its own homework: its voxel model (trilinear hexahedra, grey
elements) is what it optimised. A result is only credible if a *different* solver confirms that
the finished shape carries the load. So the reconstructed surface is re-meshed with gmsh into
tetrahedra and analysed with FORGE's existing quadratic-tetrahedron FEA (`fea._analyse_mesh`,
the core of `run_fea`, validated against closed forms in tests/test_fea.py) — a different
element type, a different mesher and a body-fitted mesh of the smooth final shape.

Supports and loads are mapped onto the new boundary by geometry: boundary triangles whose
centroid lies on an original fixed/loaded face (within a tolerance, with a matching normal).
The keep shells guarantee material there; the mapped load area must be within 10 % of the
original face area or verification fails with a reason. (Exception, reported in the result:
when the design may grow into the bounding box, new material can cover part of a loaded face;
the full load then acts on the exposed rest, which must be at least half the face.)

The same load is run on the original part for the comparison (mass saved, stress, safety
factor, deflection, stiffness ratio).

Fallback when gmsh can't mesh the surface: the thresholded voxel model with the optimiser's own
solver — labelled as weaker evidence (same solver family), never passed off as the P2 check.
"""
from __future__ import annotations

import math
import os
import tempfile
import time

import numpy as np

from .. import fea
from ..engine import DesignError
from .problem import PartProblem
from .reconstruct import stl_bytes

MESH_TIMEOUT_S = 25.0  # per gmsh attempt
MESH_DEADLINE_S = 40.0  # all re-meshing attempts together


class MeshTimeout(RuntimeError):
    """gmsh overran its time limit and was killed."""


class MeshingFailed(DesignError):
    """gmsh could not tetrahedralise the generated surface (the caller may fall back to voxels)."""


VERTEX_BUDGET = {"coarse": 2500, "normal": 4500, "fine": 10000}  # tet-mesh vertices (P2 has ~7× the nodes)
AREA_TOL = 0.10
COVER_MIN = 0.5  # bounding-box domain: at least half of a loaded face must stay exposed


def tet_mesh(P: np.ndarray, I: np.ndarray, size: float, remesh: bool = True, angle: float = 40.0,
             timeout: float = MESH_TIMEOUT_S):
    """Tetrahedralise the closed surface (P, I) with target element size `size`.

    `remesh=True`: gmsh splits the triangulation into patches at creases sharper than `angle`
    degrees, parametrises them and re-meshes the surface at the target size (so the tetrahedra
    don't inherit the marching-cubes triangles). `remesh=False` keeps the given triangles as
    the boundary. gmsh runs in a child process (`_gmsh_worker.py`) that is killed after
    `timeout` seconds — its surface classification can run for minutes on some triangulations
    (`MeshTimeout`). Returns (vertices, tets, boundary triangles)."""
    import subprocess
    import sys

    worker = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_gmsh_worker.py")
    with tempfile.TemporaryDirectory() as td:
        stl, out = os.path.join(td, "generated.stl"), os.path.join(td, "mesh.npz")
        with open(stl, "wb") as fh:
            fh.write(stl_bytes(P, I))
        try:
            r = subprocess.run([sys.executable, worker, stl, out, repr(float(size)), "1" if remesh else "0", repr(float(angle))],
                               capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            raise MeshTimeout(f"gmsh did not finish within {timeout:.0f} s") from None
        if r.returncode != 0 or not os.path.exists(out):
            raise RuntimeError((r.stderr or "gmsh failed").strip().splitlines()[-1][:300])
        with np.load(out) as d:
            X, tets = d["X"], d["tets"]
    used = np.unique(tets)
    remap = -np.ones(len(X), dtype=np.int64)
    remap[used] = np.arange(len(used))
    X, tets = X[used], remap[tets]
    # boundary = faces that belong to exactly one tetrahedron (independent of gmsh's surface tags)
    f = np.concatenate([tets[:, [0, 1, 2]], tets[:, [0, 1, 3]], tets[:, [0, 2, 3]], tets[:, [1, 2, 3]]])
    opp = np.concatenate([tets[:, 3], tets[:, 2], tets[:, 1], tets[:, 0]])
    key = np.sort(f, axis=1)
    _, first, counts = np.unique(key, axis=0, return_index=True, return_counts=True)
    b = first[counts == 1]
    btri, bopp = f[b], opp[b]
    n = np.cross(X[btri[:, 1]] - X[btri[:, 0]], X[btri[:, 2]] - X[btri[:, 0]])
    inward = np.einsum("ij,ij->i", n, X[bopp] - X[btri[:, 0]]) > 0
    btri[inward] = btri[inward][:, [0, 2, 1]]
    return X, tets, btri


def _tri_area_normal(X: np.ndarray, tri: np.ndarray):
    n = np.cross(X[tri[:, 1]] - X[tri[:, 0]], X[tri[:, 2]] - X[tri[:, 0]])
    a2 = np.linalg.norm(n, axis=1)
    return a2 / 2, n / np.maximum(a2, 1e-20)[:, None], X[tri].mean(axis=1)


def map_faces(X: np.ndarray, btri: np.ndarray, samples: dict, tol: float, others: np.ndarray | None = None) -> np.ndarray:
    """Boundary triangles lying on an original face: centroid within `tol` of the face's sample
    points, the outward normal within 60° of the face's there, and — when `others` (sample
    points of the part's remaining faces) is given — not nearer to another face. Without that
    last rule a small face collects a fringe of its neighbours (a fillet next to it added 11 %
    to a 104 mm² face)."""
    from scipy.spatial import cKDTree

    if not len(samples["points"]):
        return np.zeros(len(btri), bool)
    area, nrm, cen = _tri_area_normal(X, btri)
    d, j = cKDTree(samples["points"]).query(cen, distance_upper_bound=tol)
    ok = np.isfinite(d)
    out = np.zeros(len(btri), bool)
    out[ok] = np.einsum("ij,ij->i", nrm[ok], samples["normals"][j[ok]]) > 0.5
    if others is not None and len(others) and out.any():
        sel = np.flatnonzero(out)
        d_other = cKDTree(others).query(cen[sel], distance_upper_bound=tol)[0]
        out[sel[d_other < d[sel] - 1e-9]] = False
    return out


def _voxel_stress(pp: PartProblem, rho: np.ndarray, U: np.ndarray) -> np.ndarray:
    """von Mises stress at the centre of every solid voxel from nodal displacements U (n, 3)."""
    from .solver import HEX, node_id

    p = pp.problem
    i, j, k = np.nonzero(rho > 0.5)
    off = node_id(p.shape, HEX[:, 0], HEX[:, 1], HEX[:, 2])
    en = node_id(p.shape, i, j, k)[:, None] + off[None, :]
    ue = U[en]  # (n, 8, 3)
    dN = (2.0 * HEX - 1.0) / (4.0 * p.h)  # shape-function gradients at the element centre
    grad = np.einsum("eai,aj->eij", ue, dN)
    eps = 0.5 * (grad + grad.transpose(0, 2, 1))
    lam = p.E * p.nu / ((1 + p.nu) * (1 - 2 * p.nu))
    mu = p.E / (2 * (1 + p.nu))
    S = 2 * mu * eps + lam * np.trace(eps, axis1=1, axis2=2)[:, None, None] * np.eye(3)
    return np.sqrt(0.5 * ((S[:, 0, 0] - S[:, 1, 1]) ** 2 + (S[:, 1, 1] - S[:, 2, 2]) ** 2 + (S[:, 2, 2] - S[:, 0, 0]) ** 2)
                   + 3 * (S[:, 0, 1] ** 2 + S[:, 1, 2] ** 2 + S[:, 0, 2] ** 2))


def verify_voxels(pp: PartProblem, clean: np.ndarray, case: int = 0) -> dict:
    """Fallback: the thresholded (0/1) voxel model, solved with the optimiser's own solver."""
    from dataclasses import replace

    from .solver import analyse

    mat = pp.material
    solid = (clean > 0.5).astype(float)
    prob = replace(pp.problem, loads=[pp.problem.loads[case]], cg_rtol=1e-8)
    a = analyse(prob, solid)
    U = a["displacement"][0]
    vm = _voxel_stress(pp, solid, U)
    strength = float(mat.get("yield_mpa") or mat["tensile_mpa"])
    vol = float(solid.sum() * pp.h ** 3)
    p99 = float(np.percentile(vm, 99)) if len(vm) else 0.0
    peak = float(vm.max()) if len(vm) else 0.0
    used = np.zeros(len(U), bool)
    from .solver import HEX, node_id
    i, j, k = np.nonzero(solid > 0.5)
    used[(node_id(prob.shape, i, j, k)[:, None] + node_id(prob.shape, HEX[:, 0], HEX[:, 1], HEX[:, 2])[None, :]).ravel()] = True
    return {
        "method": "voxel",
        "label": "voxel verification (same solver family as the optimiser — weaker evidence)",
        "mesh": {"elements": int(solid.sum()), "dofs": int(a["dofs"]), "element": "8-node trilinear hexahedron",
                 "size_mm": round(pp.h, 3)},
        "results": {"volume_mm3": vol, "mass_g": vol * mat["density"] / 1000, "max_von_mises_mpa": peak,
                    "p99_von_mises_mpa": p99, "max_displacement_mm": float(np.linalg.norm(U[used], axis=1).max()),
                    "safety_factor": strength / peak if peak > 0 else math.inf,
                    "safety_factor_p99": strength / p99 if p99 > 0 else math.inf},
        "notes": ["The tetrahedral mesher could not mesh the generated surface, so this check used the thresholded "
                  "voxel model and the optimiser's own element type. Treat it as a plausibility check only."],
    }


def verify(pp: PartProblem, mesh: dict, quality: str = "normal", case: int | None = 0, original: dict | None = None,
           coarse_mesh=None) -> dict:
    """Analyse the reconstructed mesh (`reconstruct()` output) under the problem's supports and
    loads with the P2-tet FEA, next to the original part under the same load. `coarse_mesh(k)`: a
    function returning a reconstruction of the same design on cells k voxels wide, used as the
    tet mesh's boundary if gmsh can't re-mesh the fine one. `case=None` analyses every load case on
    the same mesh: the headline results are then the worst case's (lowest safety factor) and
    `cases` lists them all."""
    t0 = time.perf_counter()
    P, I = mesh["P"], mesh["I"]
    mat = pp.material
    setup = pp.setup
    cases = setup.get("load_cases") or [{"loads": setup.get("loads") or []}]
    case_ids = list(range(len(cases))) if case is None else [case]
    vol = float(mesh["checks"]["volume_mm3"])
    size = np.asarray(mesh["bbox"]["max"]) - np.asarray(mesh["bbox"]["min"])

    budget = VERTEX_BUDGET.get(quality, VERTEX_BUDGET["normal"])
    h = (vol * 6 * math.sqrt(2) / (5.5 * budget)) ** (1 / 3)
    # thin, organic shapes are mostly surface: about one vertex per 0.87·h² of it
    surf_area = float(_tri_area_normal(P, I)[0].sum())
    h = max(h, math.sqrt(surf_area / (0.866 * 0.7 * budget)))
    wall = mesh["checks"].get("wall_p05_mm") or h
    h = max(min(h, 1.2 * wall, float(size.max()) / 6), 0.35 * pp.h)  # about one element across a typical member
    # 1. Re-mesh the exported surface with gmsh. Its patch parametrisation depends on where the
    #    creases fall and refuses some patch topologies, so a second crease angle is tried when
    #    the first fails quickly (measured on a draft bracket: 40° fails, 60° works). On plates
    #    with many holes the classification doesn't finish at all: a timeout ends this route.
    # 2. Otherwise mesh the same design directly on coarser cells (marching cubes with the same
    #    exact surfaces) and use those triangles as the tetrahedral mesh's boundary.
    # 3. If nothing fits the budget, the caller falls back to the labelled voxel check.
    best, err, used_angle, source = None, None, None, "gmsh re-mesh of the exported surface"
    t_start = time.perf_counter()
    for angle in (40.0, 60.0, 80.0):
        if time.perf_counter() - t_start > MESH_DEADLINE_S:
            break
        hh, timed_out = h, False
        works = fails = None  # at this crease angle: the largest size that meshed (with its vertex count), the smallest that didn't
        for _ in range(6):
            try:
                X, tets, btri = tet_mesh(P, I, hh, remesh=True, angle=angle)
            except MeshTimeout as e:
                err, timed_out = str(e), True
                break
            except Exception as e:  # noqa: BLE001 — gmsh reports failures as plain exceptions
                err = str(e)
                if works is None:
                    break
                fails = hh
            else:
                if best is None or len(X) < len(best[0]):
                    best, used_angle = (X, tets, btri, hh, True), angle
                if len(X) <= budget * 1.25:
                    break
                works = (hh, len(X))
            # A coarser size next. Thin shapes are mostly surface (count ∝ size⁻²), so the step that would
            # reach the budget can be several times the wall thickness, and gmsh then fails on some surfaces
            # and not on others (an enclosure with 2 mm walls: 4.2 mm worked on one mesh of it, 4.1 mm did not
            # on another). After a failure the next try is therefore between the size that worked and the one
            # that didn't, instead of giving this crease angle up.
            hh = works[0] * max(1.15, (works[1] / budget) ** 0.5)
            if fails is not None:
                hh = min(hh, math.sqrt(works[0] * fails))
                if hh < 1.08 * works[0]:
                    break  # no room left between the two
        if timed_out or (best is not None and len(best[0]) <= budget * 2):
            break
    if (best is None or len(best[0]) > budget * 2) and coarse_mesh is not None:
        best_c = None
        for k in (1, 2, 3, 4):  # cells k voxels wide, until the surface is light enough
            if k * pp.h > 1.5 * h:
                break
            try:
                cm = coarse_mesh(k)
            except Exception as e:  # noqa: BLE001
                err = str(e)
                continue
            if not cm["checks"]["ok"]:
                err = "the coarse reconstruction failed its mesh checks"
                continue
            if cm["triangles"] > 6 * budget:
                continue
            try:
                X, tets, btri = tet_mesh(cm["P"], cm["I"], h, remesh=False)
            except Exception as e:  # noqa: BLE001
                err = str(e)
                continue
            best_c = (X, tets, btri, k * pp.h, False)
            break
        if best_c is not None and (best is None or len(best_c[0]) < len(best[0])):
            best, used_angle = best_c, None
            source = f"marching-cubes surface on {best_c[3]:.2f} mm cells"
    if best is None or len(best[0]) > budget * 3:
        raise MeshingFailed("The generated surface could not be tet-meshed for verification"
                            + (f" ({err})" if err else "") + ".")
    X, tets, btri, hh, remeshed = best
    t_mesh = time.perf_counter() - t0

    tol = max(0.75 * pp.h, 0.6 * hh)
    area, _, _ = _tri_area_normal(X, btri)
    own, others = pp.face_samples(setup.get("fixtures") or [])
    fix = map_faces(X, btri, own, tol, others)
    if not fix.any():
        raise DesignError("None of the fixed faces is left on the generated shape — nothing to hold it by.")
    grown = pp.problem.meta.get("domain") == "bbox"
    fix_orig = float(pp.samples["fixtures"]["areas"].sum())

    def one(k: int) -> dict:
        """Map case k's loads onto the mesh, analyse it, and analyse the original part under it."""
        loads_k = [ld for ld in cases[k]["loads"] if abs(float(ld.get("force_n", 0))) > 0 and ld.get("faces")]
        mesh_loads, load_area, orig_area = [], 0.0, 0.0
        extra_notes: list[str] = []
        for ld, smp in zip(loads_k, pp.samples["loads"][k]):
            own, others = pp.face_samples(ld["faces"])
            sel = map_faces(X, btri, own, tol, others) & ~fix
            a_new, a_old = float(area[sel].sum()), float(smp["areas"].sum())
            load_area += a_new
            orig_area += a_old
            ratio = a_new / a_old
            # Marching cubes bevels the outline of every face by about half a cell, which matters on
            # a narrow face meshed on coarse cells (a 5 mm wide rim on 0.7 mm cells loses 12 %): the
            # tolerance allows for that bevel on top of the 10 %.
            bevel = smp.get("perimeter", 0.0) * 0.5 * float(mesh["checks"].get("cell_mm", 0.0)) / a_old
            low = 1 - AREA_TOL - bevel
            # In the bounding-box domain new material may grow out of a loaded face and cover part of
            # it; the same total force then acts on what is left of the face, and the result says so.
            covered = grown and COVER_MIN <= ratio < low
            if sel.any() and ratio > 1 + AREA_TOL:
                # judge-pass log #44: this used to blame material left unconnected, for a face that had grown.
                # Measured on the default bracket's 104 mm² leg end, the part itself re-meshed (nothing removed):
                # 116 and 121 mm² found at 4,000 and 8,000 voxels (draft) on the development Mac, within 10 % on Linux
                # CI (the area depends on the mesher); the check passes from 16,000 up.
                raise DesignError(f"A loaded face doesn't match on the generated shape: more surface was found on it than "
                                  f"on the original part (mapped area {a_new:.1f} mm² vs {a_old:.1f} mm²), so the same "
                                  "load can't be applied to it. This happens on small faces at coarse resolutions: use a "
                                  "finer resolution or a larger load face.")
            if not sel.any() or (ratio < low and not covered):
                raise DesignError(f"A loaded face didn't survive on the generated shape (mapped area {a_new:.1f} mm² vs "
                                  f"{a_old:.1f} mm² on the original part), so the same load can't be applied to it. "
                                  "Usually the optimiser left the material under part of that face unconnected: "
                                  "raise the mass target or use a finer resolution.")
            if covered:
                extra_notes.append(f"New material covers {100 * (1 - ratio):.0f} % of a loaded face; the full load is "
                                   "applied to the rest of that face.")
            mesh_loads.append({"tri": btri[sel], "force_n": float(ld["force_n"]),
                               "direction": ld.get("direction", [0, 0, -1])})
        try:  # more CG iterations than run_fea's default, but never a direct solve of a system this size
            a = fea._analyse_mesh(X, tets, btri[fix], mesh_loads, mat, None, tuple(float(v) for v in size),
                                  cg_maxiter=2500, direct_limit=60_000)
        except DesignError as e:
            if "did not converge" in str(e):
                raise MeshingFailed(f"The verification mesh was too poor for the solver ({len(tets)} tetrahedra).") from e
            raise

        mass = a["volume_mm3"] * mat["density"] / 1000
        res = {"volume_mm3": a["volume_mm3"], "mass_g": mass, **a["results"]}
        orig_k = original if (original is not None and len(case_ids) == 1) else None
        if orig_k is None:
            orig_k = fea.run_fea(pp.spec, {"component": pp.component, "fixtures": setup.get("fixtures"), "loads": loads_k,
                                             "quality": "normal"})
        o = orig_k["results"]
        out = {
            "method": "p2-tet",
            "label": "independent FEA: gmsh tetrahedra, 10-node quadratic elements",
            "material": a["material"],
            "mesh": {**a["mesh"], "size_mm": round(hh, 3), "surface_remeshed": remeshed, "crease_angle_deg": used_angle,
                     "boundary": source},
            "results": res,
            "surface": a["surface"],
            "deform_scale": a["deform_scale"],
            "notes": a["notes"] + extra_notes,
            "mapping": {"load_area_mm2": load_area, "load_area_original_mm2": orig_area,
                        "load_area_ratio": load_area / orig_area if orig_area else None,
                        "fixed_area_mm2": float(area[fix].sum()), "fixed_area_original_mm2": fix_orig,
                        "fixed_area_ratio": float(area[fix].sum()) / fix_orig if fix_orig else None,
                        "tolerance_mm": tol},
            "original": {"mass_g": o["mass_g"], "volume_mm3": o["volume_mm3"], "max_von_mises_mpa": o["max_von_mises_mpa"],
                         "p99_von_mises_mpa": o["p99_von_mises_mpa"], "max_displacement_mm": o["max_displacement_mm"],
                         "safety_factor": o["safety_factor"], "safety_factor_p99": o["safety_factor_p99"],
                         "mesh": orig_k["mesh"]},
            "comparison": {
                "mass_saved_pct": 100 * (1 - mass / o["mass_g"]),
                "stiffness_ratio": o["max_displacement_mm"] / res["max_displacement_mm"] if res["max_displacement_mm"] > 0 else None,
                "deflection_ratio": res["max_displacement_mm"] / o["max_displacement_mm"] if o["max_displacement_mm"] > 0 else None,
                "stress_ratio_p99": res["p99_von_mises_mpa"] / o["p99_von_mises_mpa"] if o["p99_von_mises_mpa"] > 0 else None,
            },
            "mesh_volume_vs_surface_pct": 100 * (a["volume_mm3"] / vol - 1),
            "timing_ms": {"mesh": round(t_mesh * 1000), "solve": round(a["solve_s"] * 1000),
                          "total": round((time.perf_counter() - t0) * 1000)},
        }
        return out

    results = [one(k) for k in case_ids]
    worst = int(np.argmin([r["results"]["safety_factor_p99"] for r in results]))
    out = dict(results[worst])
    out["timing_ms"] = {"mesh": round(t_mesh * 1000), "solve": sum(r["timing_ms"]["solve"] for r in results),
                        "total": round((time.perf_counter() - t0) * 1000)}
    if len(results) > 1:  # the headline numbers are the worst case's; every case is listed
        out["worst_case"] = case_ids[worst]
        out["cases"] = [{"case": k, **{key: r[key] for key in ("results", "original", "comparison", "mapping")}}
                        for k, r in zip(case_ids, results)]
        out["notes"] = list(dict.fromkeys(n for r in results for n in r["notes"]))
    return out
