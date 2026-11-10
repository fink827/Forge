"""Linear-static finite-element analysis of a FORGE part.

Pipeline: exact B-rep → gmsh tetrahedral mesh (curvature-refined) → scikit-fem quadratic
tetrahedra (P2, 10-node; linear tets lock in bending) → sparse direct solve → von Mises stress,
displacement, reaction forces.

Boundary conditions are applied to B-rep faces chosen in the viewer (same face ids as the
tessellation). gmsh surfaces are matched to FORGE faces by centre of mass and area, which is
exact because both come from the same OpenCascade geometry (exchanged as native BREP).

Units: mm, N, MPa. Validated against Euler–Bernoulli beam theory, uniform tension and the
Kirsch hole concentration in tests/test_fea.py. It is linear elastic and isotropic — FDM parts
are weaker across layers, which the report states instead of hiding.
"""
from __future__ import annotations

import base64
import json
import math
import os
import tempfile
import time
from typing import Any

import cadquery as cq
import numpy as np

from .engine import DesignError, build_components
from .materials import get_material

# per quality: (× target size, curvature refinement in elements per 2π, vertex budget)
QUALITY = {"coarse": (2.0, 12, 2000), "normal": (1.5, 18, 3500), "fine": (1.0, 24, 9000)}


def available() -> bool:
    try:
        import gmsh  # noqa: F401
        import skfem  # noqa: F401
        return True
    except Exception:
        return False


def _b64(a: np.ndarray) -> str:
    return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()


def _mesh(shape: cq.Shape, h: float, curvature: int = 24) -> tuple[np.ndarray, np.ndarray, dict[int, tuple]]:
    """Tet mesh of `shape` with target size h. Returns nodes, tets and, per gmsh surface,
    (centre of mass, area, triangles)."""
    import gmsh

    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "part.brep")
        shape.exportBrep(path)
        gmsh.initialize(interruptible=False)
        try:
            gmsh.option.setNumber("General.Terminal", 0)
            gmsh.model.add("forge")
            gmsh.model.occ.importShapes(path)
            gmsh.model.occ.synchronize()
            gmsh.option.setNumber("Mesh.MeshSizeMax", h)
            gmsh.option.setNumber("Mesh.MeshSizeMin", h / 8)
            gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", curvature)  # elements per 2π
            gmsh.option.setNumber("Mesh.Algorithm3D", 1)  # Delaunay
            gmsh.option.setNumber("Mesh.Optimize", 1)
            gmsh.model.mesh.generate(3)
            tags, coords, _ = gmsh.model.mesh.getNodes()
            X = coords.reshape(-1, 3)
            idx = np.full(int(tags.max()) + 1, -1, dtype=np.int64)
            idx[tags.astype(np.int64)] = np.arange(len(tags))
            types, _, enodes = gmsh.model.mesh.getElements(3)
            if 4 not in list(types):
                raise DesignError("The mesher produced no tetrahedra for this part.")
            tets = idx[np.asarray(enodes[list(types).index(4)], dtype=np.int64)].reshape(-1, 4)
            surf: dict[int, tuple] = {}
            for _, s in gmsh.model.getEntities(2):
                com = np.array(gmsh.model.occ.getCenterOfMass(2, s))
                area = gmsh.model.occ.getMass(2, s)
                st, _, sn = gmsh.model.mesh.getElements(2, s)
                tri = (idx[np.asarray(sn[list(st).index(2)], dtype=np.int64)].reshape(-1, 3)
                       if 2 in list(st) else np.zeros((0, 3), np.int64))
                surf[s] = (com, area, tri)
        finally:
            gmsh.finalize()
    used = np.unique(tets)
    remap = -np.ones(len(X), dtype=np.int64)
    remap[used] = np.arange(len(used))
    surf = {k: (c, a, remap[t]) for k, (c, a, t) in surf.items()}
    return X[used], remap[tets], surf


def _match_faces(shape: cq.Shape, surf: dict[int, tuple], ids: list[int]) -> dict[int, int]:
    faces = shape.Faces()
    out = {}
    for fid in ids:
        if not 0 <= fid < len(faces):
            raise DesignError(f"Face {fid} doesn't exist on this part.")
        f = faces[fid]
        c, a = f.Center(), f.Area()
        best, bd = None, math.inf
        for s, (com, area, _) in surf.items():
            if abs(area - a) > 1e-3 * max(a, 1e-9) + 1e-9:
                continue
            d = float(np.linalg.norm(com - np.array([c.x, c.y, c.z])))
            if d < bd:
                best, bd = s, d
        if best is None or bd > 1e-3 * max(1.0, math.sqrt(a)):
            raise DesignError(f"Couldn't locate face {fid} in the analysis mesh.")
        out[fid] = best
    return out


def _solve(A_full, f: np.ndarray, fixed: np.ndarray, locs: np.ndarray, maxiter: int = 800,
           direct_limit: int | None = None) -> np.ndarray:
    """Solve K u = f with u = 0 on `fixed` dofs. Smoothed-aggregation AMG (the six rigid-body
    modes as near-nullspace) preconditions conjugate gradients — seconds where a sparse direct
    solve takes tens of seconds. Falls back to the direct solver if CG doesn't converge — unless
    the system has more than `direct_limit` unknowns, where a direct solve would take minutes
    and gigabytes: then it raises instead (None, the default, always falls back).
    Dof numbering is interleaved: dof 3·k + i is component i at location locs[:, k]."""
    from scipy.sparse.linalg import cg, spsolve

    n = A_full.shape[0]
    free = np.setdiff1d(np.arange(n), fixed)
    A = A_full[free][:, free].tocsr()
    b = f[free]
    comp = free % 3
    x, y, z = locs[:, free // 3]
    B = np.zeros((len(free), 6))
    for k in range(3):
        B[comp == k, k] = 1.0
    B[comp == 0, 3], B[comp == 1, 3] = -y[comp == 0], x[comp == 1]
    B[comp == 1, 4], B[comp == 2, 4] = -z[comp == 1], y[comp == 2]
    B[comp == 0, 5], B[comp == 2, 5] = z[comp == 0], -x[comp == 2]
    u = np.zeros(n)
    try:
        import pyamg
        # 3×3 nodal blocks (fixing a face removes whole nodes, so free dofs come in triples) and
        # energy-minimising prolongation: ~40 % fewer CG iterations than the defaults
        Ab = A.tobsr(blocksize=(3, 3))
        ml = pyamg.smoothed_aggregation_solver(Ab, B=B, max_coarse=300, smooth=("energy", {"maxiter": 2}))
        sol, info = cg(Ab, b, rtol=1e-10, maxiter=maxiter, M=ml.aspreconditioner())
        if info == 0 and np.linalg.norm(A @ sol - b) <= 1e-8 * max(np.linalg.norm(b), 1e-30):
            u[free] = sol
            return u
    except Exception:
        pass
    if direct_limit is not None and len(free) > direct_limit:
        raise DesignError("The iterative solver did not converge on this mesh.")
    u[free] = spsolve(A.tocsc(), b)
    return u


def _analyse_mesh(X: np.ndarray, tets: np.ndarray, fix_tris: np.ndarray, loads: list[dict], mat: dict,
                  gravity: dict | None = None, size: tuple[float, float, float] | None = None,
                  cg_maxiter: int = 800, direct_limit: int | None = None) -> dict:
    """Linear-static P2 analysis of any tetrahedral mesh (the core of `run_fea`).

    X (n, 3) vertices, tets (m, 4); `fix_tris` (k, 3): boundary triangles (vertex ids) held
    fixed; `loads`: [{tri: (j, 3) boundary triangles, force_n, direction: [x, y, z] | "normal"}];
    `mat`: a materials-table entry; `gravity`: {g, direction}; `size`: the part's bounding-box
    extents (for the deformation scale and the large-deflection note).

    Returns the solver-level fields of the `run_fea` result (material, mesh counts, results,
    surface, deform_scale, notes, solve time) plus `volume_mm3`, the meshed volume."""
    from skfem import Basis, ElementTetP2, FacetBasis, LinearForm, MeshTet, asm

    E, nu = float(mat["e_mpa"]), float(mat["nu"])
    strength = float(mat.get("yield_mpa") or mat["tensile_mpa"])
    grav = gravity or None
    g_mult = float(grav.get("g", 0)) if grav else 0.0
    m = MeshTet(X.T.copy(), tets.T.copy())
    sb = Basis(m, ElementTetP2())  # scalar P2; vector dof 3·d + i (interleaved)
    lam = E * nu / ((1 + nu) * (1 - 2 * nu))
    mu = E / (2 * (1 + nu))

    # element stiffness, vectorised: K[(a,i),(b,j)] = Σ_q dx·(λ g_ai g_bj + μ g_aj g_bi + μ δ_ij g_a·g_b)
    G = np.stack([sb.basis[a][0].grad for a in range(10)])  # (10, 3, nel, nq)
    dx = sb.dx  # (nel, nq)
    Gw = G * dx[None, None]
    Ke = (lam * np.einsum("aiEq,bjEq->Eaibj", Gw, G, optimize=True)
          + mu * np.einsum("ajEq,biEq->Eaibj", Gw, G, optimize=True))
    gg = mu * np.einsum("akEq,bkEq->Eab", Gw, G, optimize=True)
    for i in range(3):
        Ke[:, :, i, :, i] += gg
    nel = m.nelements
    edofs = sb.element_dofs.T  # (nel, 10) scalar dofs
    vd = (3 * edofs[:, :, None] + np.arange(3)[None, None, :]).reshape(nel, 30)
    rows = np.repeat(vd, 30, axis=1).ravel()
    cols = np.tile(vd, (1, 30)).ravel()
    from scipy.sparse import coo_matrix
    ndof = 3 * sb.N
    K = coo_matrix((Ke.reshape(nel, 900).ravel(), (rows, cols)), shape=(ndof, ndof)).tocsr()
    del Ke, Gw

    fkey = {tuple(f): i for i, f in enumerate(np.sort(m.facets.T, axis=1))}

    def facets(tri: np.ndarray) -> np.ndarray:
        return np.array([fkey[tuple(t)] for t in np.sort(tri, axis=1)], dtype=np.int64)

    fixed_scalar = sb.get_dofs(facets(fix_tris)).all()
    fixed = (3 * fixed_scalar[:, None] + np.arange(3)[None, :]).ravel()

    f = np.zeros(ndof)
    for ld in loads:
        F = float(ld.get("force_n", 0))
        if not F or not len(ld["tri"]):
            continue
        fac = facets(ld["tri"])
        fb = FacetBasis(m, ElementTetP2(), facets=fac)
        tri = m.p[:, m.facets[:, fac]]  # (3 coords, 3 vertices, n)
        area = float(0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0], axis=0), axis=0).sum())
        d = ld.get("direction", [0, 0, -1])
        if d == "normal":  # pressure pushing into the faces
            for i in range(3):
                f[i::3] += asm(LinearForm(lambda v, w, i=i: -F / area * w.n[i] * v), fb)
        else:
            dv = np.asarray(d, dtype=float)
            if dv.shape != (3,) or np.linalg.norm(dv) < 1e-12:
                raise DesignError("Load direction must be a non-zero 3-vector or 'normal'.")
            phi = asm(LinearForm(lambda v, w: v), fb)
            for i in range(3):
                f[i::3] += dv[i] / np.linalg.norm(dv) * F / area * phi
    weight_n = 0.0
    if g_mult:
        gd = np.asarray(grav.get("direction", [0, 0, -1]), dtype=float)
        if gd.shape != (3,) or np.linalg.norm(gd) < 1e-12:
            raise DesignError("Gravity direction must be a non-zero 3-vector.")
        gd /= np.linalg.norm(gd)
        # density g/cm³ → kg/mm³ (×1e-6); × 9.80665 m/s² → N/mm³
        b = float(mat["density"]) * 1e-6 * 9.80665 * g_mult
        phi = asm(LinearForm(lambda v, w: v), sb)  # ∫ v dV per scalar dof
        for i in range(3):
            f[i::3] += b * gd[i] * phi
        weight_n = b * float(phi.sum())
    t1 = time.perf_counter()
    u = _solve(K, f, fixed, sb.doflocs, cg_maxiter, direct_limit)
    t_solve = time.perf_counter() - t1

    # equilibrium check: reactions at the supports must balance the applied loads
    r = K @ u - f
    react = np.array([r[fixed[fixed % 3 == k]].sum() for k in range(3)])
    app = np.array([f[k::3].sum() for k in range(3)])
    eq_err = float(np.linalg.norm(react + app) / max(np.linalg.norm(app), 1e-12))

    # strains/stresses at quadrature points → element von Mises (peak over points) + vertex average
    ue = u.reshape(-1, 3)[edofs]  # (nel, 10, 3)
    grad = np.einsum("Eai,ajEq->Eqij", ue, G, optimize=True)  # du_i/dx_j
    eps = 0.5 * (grad + grad.transpose(0, 1, 3, 2))
    tr = np.trace(eps, axis1=2, axis2=3)
    S = 2 * mu * eps + lam * tr[..., None, None] * np.eye(3)
    vm_q = np.sqrt(0.5 * ((S[..., 0, 0] - S[..., 1, 1]) ** 2 + (S[..., 1, 1] - S[..., 2, 2]) ** 2
                          + (S[..., 2, 2] - S[..., 0, 0]) ** 2)
                   + 3 * (S[..., 0, 1] ** 2 + S[..., 1, 2] ** 2 + S[..., 0, 2] ** 2))  # (nel, nq)
    vm_el = vm_q.mean(axis=1)
    vol_el = dx.sum(axis=1)

    # surface stresses: evaluate each element's (linear) P2 stress field at its own corners and
    # average the tensors per vertex — exact for bending, where centroid averaging smears the
    # surface peak inward by ~20 %
    corners = np.array([[0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0], [0.0, 0.0, 0.0, 1.0]])
    cb = Basis(m, ElementTetP2(), quadrature=(corners, np.full(4, 1 / 24)))
    Gc = np.stack([cb.basis[a][0].grad for a in range(10)])  # (10, 3, nel, 4 corners)
    gc = np.einsum("Eai,ajEc->Ecij", ue, Gc, optimize=True)
    ec = 0.5 * (gc + gc.transpose(0, 1, 3, 2))
    Sc = 2 * mu * ec + lam * np.trace(ec, axis1=2, axis2=3)[..., None, None] * np.eye(3)  # (nel, 4, 3, 3)
    Sv = np.zeros((m.nvertices, 3, 3))
    cnt = np.zeros(m.nvertices)
    for k in range(4):
        np.add.at(Sv, m.t[k], Sc[:, k])
        np.add.at(cnt, m.t[k], 1)
    Sv /= np.maximum(cnt, 1)[:, None, None]
    vm_v = np.sqrt(0.5 * ((Sv[:, 0, 0] - Sv[:, 1, 1]) ** 2 + (Sv[:, 1, 1] - Sv[:, 2, 2]) ** 2
                          + (Sv[:, 2, 2] - Sv[:, 0, 0]) ** 2)
                   + 3 * (Sv[:, 0, 1] ** 2 + Sv[:, 1, 2] ** 2 + Sv[:, 0, 2] ** 2))
    vm_peak = float(max(vm_q.max(), vm_v.max()))
    disp = u.reshape(-1, 3)[sb.nodal_dofs[0]]  # vertex displacements (nvertices, 3)
    dmag = np.linalg.norm(disp, axis=1)

    # boundary surface for the viewer, oriented outward
    bf = m.facets[:, m.boundary_facets()].T.copy()
    el = m.f2t[0, m.boundary_facets()]
    opp = m.t[:, el].sum(axis=0) - bf.sum(axis=1)  # the tet's fourth vertex
    P = m.p.T
    nrm = np.cross(P[bf[:, 1]] - P[bf[:, 0]], P[bf[:, 2]] - P[bf[:, 0]])
    inward = np.einsum("ij,ij->i", nrm, P[opp] - P[bf[:, 0]]) > 0
    bf[inward] = bf[inward][:, [0, 2, 1]]
    verts, inv = np.unique(bf.ravel(), return_inverse=True)

    # 99th percentile over element volume, robust to the singular hot spots at sharp corners
    order = np.argsort(vm_el)
    cdf = np.cumsum(vol_el[order]) / vol_el.sum()
    vm_p99 = float(vm_el[order][np.searchsorted(cdf, 0.99)])
    fdm = "FDM" in mat["process"]
    sf_peak = strength / vm_peak if vm_peak > 0 else math.inf
    sf_p99 = strength / vm_p99 if vm_p99 > 0 else math.inf
    max_d = float(dmag.max())
    sx, sy, sz = size if size is not None else tuple(float(v) for v in (X.max(axis=0) - X.min(axis=0)))
    bbd = math.sqrt(sx ** 2 + sy ** 2 + sz ** 2)
    return {
        "material": {"id": mat["id"], "name": mat["name"], "e_mpa": E, "nu": nu, "strength_mpa": strength,
                     "strength_kind": "yield" if mat.get("yield_mpa") else "tensile"},
        "mesh": {"vertices": int(m.nvertices), "elements": int(m.nelements), "dofs": int(ndof),
                 "element": "10-node quadratic tetrahedron"},
        "volume_mm3": float(vol_el.sum()),
        "results": {
            "max_von_mises_mpa": vm_peak,
            "p99_von_mises_mpa": vm_p99,
            "max_displacement_mm": max_d,
            "safety_factor": sf_peak,
            "safety_factor_p99": sf_p99,
            "reaction_n": react.tolist(),
            "applied_n": app.tolist(),
            "equilibrium_error": eq_err,
            "body_force_n": weight_n,
            "gravity_g": g_mult,
        },
        "surface": {
            "positions": _b64(P[verts].astype(np.float32)),
            "indices": _b64(inv.reshape(-1, 3).astype(np.uint32)),
            "von_mises": _b64(vm_v[verts].astype(np.float32)),
            "displacement": _b64(disp[verts].astype(np.float32)),
            "count": int(len(verts)),
        },
        "deform_scale": (0.08 * bbd / max_d) if max_d > 0 else 1.0,
        "notes": [n for n in (
            "Linear-static, small-displacement, isotropic material.",
            (f"Includes the part's own weight ({weight_n:.3g} N" + (f" at {g_mult:g} g" if g_mult != 1 else "")
             + ") as a body force.") if g_mult else "",
            ("FDM parts are anisotropic: strength across layers is often 50–70 % of the in-plane "
             "value — orient the print so the highest stress runs along the layers.") if fdm else "",
            ("TPU is far from linear-elastic; treat these numbers as qualitative.") if mat["id"] == "tpu" else "",
            "The peak stress sits on sharp re-entrant corners or support edges, where linear "
            "elasticity predicts infinite stress; the 99th percentile is the robust figure."
            if vm_peak > 1.5 * vm_p99 else "",
            (f"Large deflection: {max_d:.3g} mm is {100 * max_d / max(sx, sy, sz):.0f} % of the part's "
             "size — beyond small-displacement theory, so treat these numbers as approximate; the part is "
             "likely too flexible for its job even if it doesn't break.")
            if max_d > 0.05 * max(sx, sy, sz) else "",
        ) if n],
        "solve_s": t_solve,
    }


def run_fea(spec: dict, setup: dict) -> dict:
    """Run a linear-static analysis. `setup`:
    {component?: name, fixtures: [face ids], loads: [{faces: [ids], force_n: N,
     direction: [x, y, z] | "normal"}], quality?: coarse|normal|fine,
     gravity?: {g: multiple of standard gravity, direction: [x, y, z]}}

    `gravity` adds the part's own weight as a body force ρ·g·a on every element (a = 1 for
    self-weight; larger values model steady acceleration, e.g. 3 g in a vehicle)."""
    if not available():
        raise DesignError("FEA isn't available on this server (the gmsh mesher isn't installed "
                          "for this platform).")
    t0 = time.perf_counter()
    rd, comps = build_components(spec)
    name = setup.get("component")
    comp = next((c for c in comps if c.name == name), None) if name else comps[0]
    if comp is None:
        raise DesignError(f"No component named '{name}'.")
    if comp.mesh_scale > 1:
        raise DesignError("FEA isn't available for parts with real threads: resolving the thread "
                          "teeth would need around a million elements. Analyse an unthreaded variant.")
    fixtures = [int(i) for i in setup.get("fixtures") or []]
    loads = setup.get("loads") or []
    if not fixtures:
        raise DesignError("Pick at least one fixed face — without supports the part would just fly away.")
    grav = setup.get("gravity") or None
    g_mult = float(grav.get("g", 0)) if grav else 0.0
    if grav and not 0 <= g_mult <= 1000:
        raise DesignError("Acceleration must be between 0 and 1000 g.")
    has_force = any(abs(float(ld.get("force_n", 0))) > 0 and ld.get("faces") for ld in loads)
    if not has_force and not g_mult:
        raise DesignError("Add a load: pick the faces it acts on and a force in newtons.")
    load_faces = {int(i) for ld in loads for i in ld.get("faces") or []}
    if load_faces & set(fixtures):
        raise DesignError("A face can't be both fixed and loaded.")

    mat = get_material(comp.material or rd.spec.material)
    shape = comp.shape

    # mesh size from the target vertex count, refined on curvature; coarsen if too large
    vol = shape.Volume()
    scale, curvature, budget = QUALITY.get(setup.get("quality", "normal"), QUALITY["normal"])
    h = (vol * 6 * math.sqrt(2) / (5.5 * 4000)) ** (1 / 3) * scale
    bb = shape.BoundingBox()
    h = min(h, max(bb.xlen, bb.ylen, bb.zlen) / 6)
    best = None
    for _ in range(6):
        try:
            X, tets, surf = _mesh(shape, h, curvature)
        except Exception:  # gmsh can fail when elements get coarse relative to small features
            break
        if best is None or len(X) < len(best[0]):
            best = (X, tets, surf, h)
        if len(X) <= budget * 1.25:
            break
        h *= 1.3
        curvature = max(10, int(curvature * 0.8))
    if best is None:
        raise DesignError("The mesher couldn't mesh this part for analysis.")
    X, tets, surf, h = best
    if len(X) > budget * 3:
        raise DesignError("This part needs too many elements for an interactive analysis — try the coarse mesh.")
    t_mesh = time.perf_counter() - t0

    fmap = _match_faces(shape, surf, sorted(set(fixtures) | load_faces))

    def tris(ids) -> np.ndarray:
        return np.concatenate([surf[fmap[i]][2] for i in ids])

    mesh_loads = []
    for ld in loads:
        ids = [int(i) for i in ld.get("faces") or []]
        if not float(ld.get("force_n", 0)) or not ids:
            continue
        mesh_loads.append({"tri": tris(ids), "force_n": float(ld["force_n"]),
                           "direction": ld.get("direction", [0, 0, -1])})
    a = _analyse_mesh(X, tets, tris(fixtures), mesh_loads, mat, grav if g_mult else None,
                      (bb.xlen, bb.ylen, bb.zlen))
    return {
        "component": comp.name,
        "material": a["material"],
        "mesh": {**a["mesh"], "size_mm": round(h, 3)},
        "results": {"volume_mm3": float(shape.Volume()),
                    "mass_g": float(shape.Volume() * mat["density"] / 1000),
                    **a["results"]},
        "surface": a["surface"],
        "deform_scale": a["deform_scale"],
        "notes": a["notes"],
        "timing_ms": {"mesh": round(t_mesh * 1000), "solve": round(a["solve_s"] * 1000),
                      "total": round((time.perf_counter() - t0) * 1000)},
    }


# ----------------------------------------------------------------------------- convergence
def convergence(spec: dict, setup: dict, on_event=None) -> dict:
    """The same analysis on the coarse, normal and fine meshes. Quadratic tets converge fast on
    smooth stress fields, so p99 stress and deflection should settle; the *peak* stress at a sharp
    re-entrant corner is a singularity and keeps rising with refinement — reported, not hidden."""
    rows = []
    for q in ("coarse", "normal", "fine"):
        r = run_fea(spec, {**setup, "quality": q})
        row = {"quality": q, "elements": r["mesh"]["elements"], "dofs": r["mesh"]["dofs"],
               "size_mm": r["mesh"]["size_mm"], "p99_von_mises_mpa": r["results"]["p99_von_mises_mpa"],
               "max_von_mises_mpa": r["results"]["max_von_mises_mpa"],
               "max_displacement_mm": r["results"]["max_displacement_mm"],
               "safety_factor_p99": r["results"]["safety_factor_p99"], "ms": r["timing_ms"]["total"]}
        rows.append(row)
        if on_event is not None:
            try:
                on_event({"type": "row", **row})
            except Exception:  # noqa: BLE001
                pass

    def change(k):
        a, b = rows[1][k], rows[2][k]
        return abs(b - a) / max(abs(b), 1e-30)

    d_stress, d_disp, d_peak = change("p99_von_mises_mpa"), change("max_displacement_mm"), change("max_von_mises_mpa")
    worst = max(d_stress, d_disp)
    verdict = ("converged" if worst < 0.05 else "nearly converged" if worst < 0.15 else "not converged")
    text = (f"Normal → fine mesh: p99 stress changes {100 * d_stress:.1f} %, max deflection "
            f"{100 * d_disp:.1f} %. ")
    text += {"converged": "The normal mesh is good enough for these numbers.",
             "nearly converged": "Use the fine mesh for decisions close to the limit.",
             "not converged": "The mesh is still too coarse for this geometry — trust the fine-mesh "
                              "result only as a lower bound on stress."}[verdict]
    if d_peak > 0.15 and d_peak > 2 * worst:
        text += (f" The peak stress keeps changing ({100 * d_peak:.0f} %): it sits on a sharp corner, where "
                 "linear elasticity has no finite answer — that is why the safety factor uses the p99.")
    return {"rows": rows, "change_stress": d_stress, "change_disp": d_disp, "change_peak": d_peak,
            "verdict": verdict, "text": text}


# ----------------------------------------------------------------------------- presets
def _faces_info(shape: cq.Shape) -> list[dict]:
    """Per B-rep face: type, area, centre, plane normal, and for cylinders radius/axis and
    whether it is a hole (outward normal points toward the axis) or a convex round."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.BRepLProp import BRepLProp_SLProps
    from OCP.TopAbs import TopAbs_REVERSED

    out = []
    for i, f in enumerate(shape.Faces()):
        d = {"id": i, "type": f.geomType(), "area": f.Area(), "center": np.array(f.Center().toTuple())}
        ad = BRepAdaptor_Surface(f.wrapped)
        u = (ad.FirstUParameter() + ad.LastUParameter()) / 2
        v = (ad.FirstVParameter() + ad.LastVParameter()) / 2
        props = BRepLProp_SLProps(ad, u, v, 1, 1e-6)
        if props.IsNormalDefined():
            n = props.Normal()
            nv = np.array([n.X(), n.Y(), n.Z()]) * (-1 if f.wrapped.Orientation() == TopAbs_REVERSED else 1)
            p = props.Value()
            pv = np.array([p.X(), p.Y(), p.Z()])
            d["normal"] = nv
            if d["type"] == "CYLINDER":
                cy = ad.Cylinder()
                a, o = cy.Axis().Direction(), cy.Axis().Location()
                av, ov = np.array([a.X(), a.Y(), a.Z()]), np.array([o.X(), o.Y(), o.Z()])
                foot = ov + av * np.dot(pv - ov, av)
                d.update(radius=cy.Radius(), axis=av, origin=ov, hole=float(np.dot(nv, foot - pv)) > 0,
                         span=abs(ad.LastUParameter() - ad.FirstUParameter()))  # angular extent, rad
        out.append(d)
    return out


def suggest(spec: dict) -> dict:
    """A physically sensible starting setup for the part type (the user can change it):
    which faces are fixed, which carry the load, the direction, and a sentence saying so."""
    rd, comps = build_components(spec)
    c = comps[0]
    fs = _faces_info(c.shape)
    t = rd.spec.template
    p = rd.params
    planes = [f for f in fs if f["type"] == "PLANE" and "normal" in f]
    holes = [f for f in fs if f.get("hole")]

    def facing(axis: int, sign: int, extreme: str):
        cand = [f for f in planes if f["normal"][axis] * sign > 0.99]
        if not cand:
            return []
        ext = (min if extreme == "min" else max)(f["center"][axis] for f in cand)
        return [f for f in cand if abs(f["center"][axis] - ext) < 1e-6]

    def largest(fl):
        return max(fl, key=lambda f: f["area"]) if fl else None

    fix: list[dict] = []
    load: list[dict] = []
    direction: list[float] | str = [0.0, 0.0, -1.0]
    text = ""
    if t == "bracket":
        wall_holes = [f for f in holes if abs(f["axis"][0]) > 0.99]
        fix = wall_holes or facing(0, -1, "min")
        shelf = largest([f for f in planes if f["normal"][2] > 0.99 and f["center"][2] < p["upright_height"] / 2])
        load = [shelf] if shelf else []
        text = (f"bolted to a wall through its {len(wall_holes)} upright holes" if wall_holes
                else "clamped at its back face") + "; the load pushes down on the shelf"
    elif t == "mounting_plate":
        zholes = [f for f in holes if abs(f["axis"][2]) > 0.99]
        if zholes:  # the holes farthest from the centre are the mounting bolts
            rmax = max(np.hypot(*f["center"][:2]) for f in zholes)
            fix = [f for f in zholes if np.hypot(*f["center"][:2]) > rmax - 1e-3]
        else:
            fix = facing(2, -1, "min")
        top = largest(facing(2, 1, "max"))
        load = [top] if top else []
        text = f"bolted at its {len(fix)} outermost holes; the load presses on the top face"
    elif t == "bearing_housing":
        pocket_r = (p["bearing_od"] if "bearing_od" in p else None)
        bores = sorted([f for f in holes if f["radius"] > 4], key=lambda f: -f["area"])
        pocket = bores[0] if bores else None
        bolts = [f for f in holes if f["radius"] <= 4 and f is not pocket]
        fix = bolts or facing(2, -1, "min")
        load = [pocket] if pocket is not None else []
        direction = [0.0, 0.0, -1.0] if p["style"] == "pillow_block" else [1.0, 0.0, 0.0]
        text = (f"bolted through its {len(bolts)} mounting holes; a radial shaft load acts on the "
                "bearing pocket") + (" (downwards)" if p["style"] == "pillow_block" else " (sideways)")
        del pocket_r
    if not fix or not load:
        fix = facing(2, -1, "min")
        top = largest(facing(2, 1, "max"))
        load = [top] if top else []
        direction = [0.0, 0.0, -1.0]
        text = "standing on its bottom face; the load pushes down on its top face"
    if not fix or not load:
        raise DesignError("No obvious supports for this shape — pick the fixed and loaded faces yourself.")
    return {"component": c.name, "fixtures": [f["id"] for f in fix], "load_faces": [f["id"] for f in load],
            "direction": direction, "description": text[0].upper() + text[1:] + "."}


# ----------------------------------------------------------------------------- sizing
SIZING = {"bracket": "thickness", "mounting_plate": "thickness", "bearing_housing": "wall",
          "enclosure": "wall", "custom": "height"}


def _size(spec: dict) -> float:
    bb = build_components(spec)[1][0].shape.BoundingBox()
    return max(bb.xlen, bb.ylen, bb.zlen)


def optimize(spec: dict, load_n: float, target_sf: float = 2.0, param: str | None = None,
             direction: list[float] | str | None = None, max_deflection_mm: float | None = None,
             on_event=None) -> dict:
    """Lightest value of one sizing parameter that still reaches `target_sf` (99th-percentile
    von Mises vs strength) under `load_n` with the suggested supports.

    Stress falls monotonically as the section grows, so: evaluate the current value, expand
    up (×1.5) or down until the target is bracketed, then bisect to 0.1 mm with coarse-mesh
    FEA; finally re-check the winner on the normal mesh and step up if that check fails."""
    from .spec import resolve

    rd = resolve(spec)
    if not rd.ok:
        raise DesignError("The design is invalid.", rd.errors)
    t = rd.spec.template
    name = param or SIZING.get(t)
    if not name or name not in rd.params:
        raise DesignError(f"No sizing parameter for a {rd.template.name}; supported: "
                          + ", ".join(sorted(SIZING)) + ".")
    if t == "custom" and rd.params["base_shape"] not in ("box", "cylinder", "tube"):
        raise DesignError("Sizing works on box, cylinder and tube custom parts.")
    if not 0 < load_n <= 1e6 or not 1 <= target_sf <= 20:
        raise DesignError("Load must be positive and the safety factor between 1 and 20.")
    prm = rd.template.param(name)
    x0 = float(rd.params[name])
    lo_bound, hi_bound = float(prm.min or 0.5), float(prm.max or 1000)
    log: list[dict] = []
    cache: dict[float, dict | None] = {}
    phase = "bracket"

    def emit(ev: dict) -> None:
        if on_event is not None:
            try:
                on_event(ev)
            except Exception:  # noqa: BLE001 — a lost progress message must never fail the sizing
                pass

    emit({"type": "start", "param": name, "label": prm.label, "unit": prm.unit, "from": x0,
          "target_sf": target_sf, "max_deflection_mm": max_deflection_mm, "load_n": load_n,
          "min": lo_bound, "max": hi_bound})

    def variant(x: float) -> dict:
        v = json.loads(json.dumps(rd.canonical()))
        v["params"][name] = round(x, 2)
        return v

    def evaluate(x: float, quality: str = "coarse") -> dict | None:
        x = round(x, 2)
        key = (x, quality)
        if key in cache:
            return cache[key]
        v = variant(x)
        if not resolve(v).ok:
            cache[key] = None
            log.append({"value": x, "valid": False})
            emit({"type": "eval", "phase": phase, "value": x, "valid": False, "quality": quality})
            return None
        g = suggest(v)
        r = run_fea(v, {"fixtures": g["fixtures"], "quality": quality,
                        "loads": [{"faces": g["load_faces"], "force_n": load_n,
                                   "direction": direction or g["direction"]}]})
        res = {"value": x, "valid": True, "sf": r["results"]["safety_factor_p99"],
               "mass_g": r["results"]["mass_g"], "max_disp_mm": r["results"]["max_displacement_mm"],
               "quality": quality, "setup": g["description"]}
        res["ok"] = ok(res)
        cache[key] = res
        log.append(res)
        emit({"type": "eval", "phase": phase, **{k: v for k, v in res.items() if k != "setup"}, "n": len(log)})
        return res

    def ok(r):  # strength and (optionally) stiffness both improve monotonically with size
        return (r is not None and r["sf"] >= target_sf
                and (not max_deflection_mm or r["max_disp_mm"] <= max_deflection_mm))

    start = evaluate(x0)
    if start is None:
        raise DesignError("The current design can't be analysed.")
    lo, hi = (None, x0) if ok(start) else (x0, None)
    x = x0
    for _ in range(8):  # bracket the target
        x = x / 1.5 if hi is not None and lo is None else x * 1.5
        x = min(max(x, lo_bound), hi_bound)
        r = evaluate(x)
        if ok(r):
            hi = x if hi is None or x < hi else hi
        else:
            lo = x if lo is None or x > lo else lo
        if lo is not None and hi is not None:
            break
        if x in (lo_bound, hi_bound):
            break
    if hi is None:
        raise DesignError(f"Even at {name.replace('_', ' ')} = {x:g} {prm.unit} the part doesn't reach safety factor "
                          f"{target_sf:g}" + (f" with ≤ {max_deflection_mm:g} mm deflection" if max_deflection_mm else "")
                          + " — the safety factor stays below target; the load needs a different design (or another material).")
    if lo is None:
        lo = lo_bound
    phase = "bisect"
    while hi - lo > 0.1:  # bisection to 0.1 mm
        mid = (lo + hi) / 2
        if ok(evaluate(mid)):
            hi = mid
        else:
            lo = mid
    best = round(hi + 0.049, 1)  # round up to a printable 0.1 mm
    phase = "confirm"
    final = evaluate(best, "normal")
    while final is not None and not ok(final) and best < hi_bound:
        best = round(best + 0.1, 1)
        final = evaluate(best, "normal")
    if final is None or not ok(final):
        raise DesignError("The optimiser couldn't confirm a size on the normal mesh.")
    start_mass = start["mass_g"]
    return {"param": name, "label": prm.label, "unit": prm.unit, "from": x0, "to": best,
            "target_sf": target_sf, "max_deflection_mm": max_deflection_mm, "load_n": load_n,
            "final": final, "start": start, "size_mm": _size(variant(best)),
            "mass_change_pct": (final["mass_g"] - start_mass) / start_mass * 100,
            "evaluations": [r for r in log if r.get("valid") is not None], "spec": variant(best),
            "setup": final["setup"]}
