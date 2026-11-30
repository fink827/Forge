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
from .engine import volume as engine_volume
from .materials import get_material

# per quality: (× target size, curvature refinement in elements per 2π, vertex budget)
QUALITY = {"coarse": (2.0, 12, 2000), "normal": (1.5, 18, 3500), "fine": (1.0, 24, 9000)}


def available() -> bool:
    import importlib

    try:  # importable on this platform? (gmsh has no Linux-arm64 wheel)
        importlib.import_module("gmsh")
        importlib.import_module("skfem")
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


def _solver(A_full, fixed: np.ndarray, locs: np.ndarray, maxiter: int = 800, direct_limit: int | None = None):
    """A function f ↦ u solving K u = f with u = 0 on `fixed` dofs, reusable for several load
    vectors. Smoothed-aggregation AMG (the six rigid-body modes as near-nullspace) preconditions
    conjugate gradients — seconds where a sparse direct solve takes tens of seconds. Falls back to
    the direct solver if CG doesn't converge — unless the system has more than `direct_limit`
    unknowns, where a direct solve would take minutes and gigabytes: then it raises instead
    (None, the default, always falls back). The AMG hierarchy (or the factorisation) is built
    once, on the first call.
    Dof numbering is interleaved: dof 3·k + i is component i at location locs[:, k]."""
    from scipy.sparse.linalg import cg, splu

    n = A_full.shape[0]
    free = np.setdiff1d(np.arange(n), fixed)
    A = A_full[free][:, free].tocsr()
    comp = free % 3
    x, y, z = locs[:, free // 3]
    B = np.zeros((len(free), 6))
    for k in range(3):
        B[comp == k, k] = 1.0
    B[comp == 0, 3], B[comp == 1, 3] = -y[comp == 0], x[comp == 1]
    B[comp == 1, 4], B[comp == 2, 4] = -z[comp == 1], y[comp == 2]
    B[comp == 0, 5], B[comp == 2, 5] = z[comp == 0], -x[comp == 2]
    cache: dict[str, Any] = {}

    def solve(f: np.ndarray) -> np.ndarray:
        b = f[free]
        u = np.zeros(n)
        if "amg_failed" not in cache:
            try:
                if "ml" not in cache:
                    import pyamg
                    # 3×3 nodal blocks (fixing a face removes whole nodes, so free dofs come in
                    # triples) and energy-minimising prolongation: ~40 % fewer CG iterations
                    # than the defaults
                    cache["Ab"] = A.tobsr(blocksize=(3, 3))
                    cache["ml"] = pyamg.smoothed_aggregation_solver(cache["Ab"], B=B, max_coarse=300,
                                                                    smooth=("energy", {"maxiter": 2}))
                sol, info = cg(cache["Ab"], b, rtol=1e-10, maxiter=maxiter, M=cache["ml"].aspreconditioner())
                if info == 0 and np.linalg.norm(A @ sol - b) <= 1e-8 * max(np.linalg.norm(b), 1e-30):
                    u[free] = sol
                    return u
            except Exception:
                cache["amg_failed"] = True
        if direct_limit is not None and len(free) > direct_limit:
            raise DesignError("The iterative solver did not converge on this mesh.")
        if "lu" not in cache:
            cache["lu"] = splu(A.tocsc())
        u[free] = cache["lu"].solve(b)
        return u

    return solve


def _solve(A_full, f: np.ndarray, fixed: np.ndarray, locs: np.ndarray, maxiter: int = 800,
           direct_limit: int | None = None) -> np.ndarray:
    """Solve K u = f with u = 0 on `fixed` dofs (one load vector; see `_solver`)."""
    return _solver(A_full, fixed, locs, maxiter, direct_limit)(f)


class _Model:
    """A tetrahedral mesh as quadratic (P2) elements with its elastic stiffness matrix, and the
    pieces every analysis on it needs: facet lookup, held dofs, the mass matrix, the outward
    boundary surface. Vector dof 3·d + i is component i of scalar dof d (interleaved)."""

    def __init__(self, X: np.ndarray, tets: np.ndarray, E: float, nu: float):
        from scipy.sparse import coo_matrix
        from skfem import Basis, ElementTetP2, MeshTet

        self.m = m = MeshTet(X.T.copy(), tets.T.copy())
        self.sb = sb = Basis(m, ElementTetP2())
        self.lam = lam = E * nu / ((1 + nu) * (1 - 2 * nu))
        self.mu = mu = E / (2 * (1 + nu))
        # element stiffness, vectorised: K[(a,i),(b,j)] = Σ_q dx·(λ g_ai g_bj + μ g_aj g_bi + μ δ_ij g_a·g_b)
        self.G = G = np.stack([sb.basis[a][0].grad for a in range(10)])  # (10, 3, nel, nq)
        self.dx = dx = sb.dx  # (nel, nq)
        Gw = G * dx[None, None]
        Ke = (lam * np.einsum("aiEq,bjEq->Eaibj", Gw, G, optimize=True)
              + mu * np.einsum("ajEq,biEq->Eaibj", Gw, G, optimize=True))
        gg = mu * np.einsum("akEq,bkEq->Eab", Gw, G, optimize=True)
        for i in range(3):
            Ke[:, :, i, :, i] += gg
        nel = m.nelements
        self.edofs = edofs = sb.element_dofs.T  # (nel, 10) scalar dofs
        vd = (3 * edofs[:, :, None] + np.arange(3)[None, None, :]).reshape(nel, 30)
        rows = np.repeat(vd, 30, axis=1).ravel()
        cols = np.tile(vd, (1, 30)).ravel()
        self.ndof = ndof = 3 * sb.N
        self.K = coo_matrix((Ke.reshape(nel, 900).ravel(), (rows, cols)), shape=(ndof, ndof)).tocsr()
        self._fkey = {tuple(f): i for i, f in enumerate(np.sort(m.facets.T, axis=1))}

    def facets(self, tri: np.ndarray) -> np.ndarray:
        return np.array([self._fkey[tuple(t)] for t in np.sort(tri, axis=1)], dtype=np.int64)

    def fixed_dofs(self, fix_tris: np.ndarray) -> np.ndarray:
        if not len(fix_tris):
            return np.zeros(0, dtype=np.int64)
        fixed_scalar = self.sb.get_dofs(self.facets(fix_tris)).all()
        return (3 * fixed_scalar[:, None] + np.arange(3)[None, :]).ravel()

    def sliding(self, tris: np.ndarray, alpha: float, axis: tuple | None = None):
        """Stiffness of a sliding support on boundary triangles: a spring of stiffness `alpha`
        (N/mm³) against movement along the surface normal, K += α ∫ (u·n)(v·n) dS. The face can
        slide in its own plane. For a bore pass its `axis` (a point on it, its direction): the
        normal is then the exact radial direction, not the flat mesh facets' — a part turning
        about the axis or sliding along it moves exactly at right angles to that, so the pin
        resists neither. (With facet normals a meshed bore would resist turning by about 1e-4
        of its radial stiffness, which at this spring stiffness is as stiff as the part.)"""
        from scipy.sparse import coo_matrix
        from skfem import BilinearForm, ElementTetP2, FacetBasis, asm

        fb = FacetBasis(self.m, ElementTetP2(), facets=self.facets(tris))

        def normal(w):
            if axis is None:
                return w.n
            o, a = axis
            r = [w.x[k] - o[k] for k in range(3)]
            t = r[0] * a[0] + r[1] * a[1] + r[2] * a[2]
            rad = [r[k] - t * a[k] for k in range(3)]
            length = np.sqrt(rad[0] ** 2 + rad[1] ** 2 + rad[2] ** 2)
            return [rad[k] / length for k in range(3)]

        rows, cols, vals = [], [], []
        for i in range(3):
            for j in range(3):
                S = asm(BilinearForm(lambda u, v, w, i=i, j=j: alpha * normal(w)[i] * normal(w)[j] * u * v), fb).tocoo()
                rows.append(3 * S.row + i)
                cols.append(3 * S.col + j)
                vals.append(S.data)
        return coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                          shape=(self.ndof, self.ndof)).tocsr()

    def free_motion(self, Kp) -> str | None:
        """With sliding supports only: the rigid motion they leave free, in words, or None when
        the part is held. A rigid motion stores no elastic energy, so it is free exactly when
        the supports' springs don't resist it: the smallest eigenvalue of Rᵀ·Kp·R over the six
        rigid-body modes R (rotations scaled by the part's size) is then zero."""
        P = self.sb.doflocs
        c = P.mean(axis=1, keepdims=True)
        x, y, z = (P - c) / max(float(np.ptp(P, axis=1).max()), 1e-12)
        n = self.sb.N
        R = np.zeros((3 * n, 6))
        R[0::3, 0] = R[1::3, 1] = R[2::3, 2] = 1.0
        R[1::3, 3], R[2::3, 3] = -z, y      # turning about x
        R[0::3, 4], R[2::3, 4] = z, -x      # about y
        R[0::3, 5], R[1::3, 5] = -y, x      # about z
        w, V = np.linalg.eigh(R.T @ (Kp @ R))
        if w[0] > 1e-8 * max(w[-1], 1e-300):
            return None
        v = V[:, 0]
        k = int(np.argmax(np.abs(v)))
        mixed = np.sort(np.abs(v))[-2] > 0.5 * abs(v[k])
        what = (f"slide along {'XYZ'[k]}" if k < 3 else f"turn about an axis along {'XYZ'[k - 3]}")
        return what + (" (combined with another motion)" if mixed else "")

    def mass(self, rho: float):
        """Consistent mass matrix for a density `rho` (in t/mm³, so that K φ = ω² M φ gives ω in rad/s)."""
        from scipy.sparse import identity, kron
        from skfem import BilinearForm, asm

        Ms = asm(BilinearForm(lambda u, v, w: u * v), self.sb)
        return (kron(Ms, identity(3)) * rho).tocsr()

    def surface(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """The boundary for the viewer, oriented outward: (all vertex positions, the ids of the
        vertices on the boundary, triangles indexing into those ids)."""
        m = self.m
        bf = m.facets[:, m.boundary_facets()].T.copy()
        el = m.f2t[0, m.boundary_facets()]
        opp = m.t[:, el].sum(axis=0) - bf.sum(axis=1)  # the tet's fourth vertex
        P = m.p.T
        nrm = np.cross(P[bf[:, 1]] - P[bf[:, 0]], P[bf[:, 2]] - P[bf[:, 0]])
        inward = np.einsum("ij,ij->i", nrm, P[opp] - P[bf[:, 0]]) > 0
        bf[inward] = bf[inward][:, [0, 2, 1]]
        verts, inv = np.unique(bf.ravel(), return_inverse=True)
        return P, verts, inv.reshape(-1, 3)


def _analyse_mesh(X: np.ndarray, tets: np.ndarray, fix_tris: np.ndarray, loads: list[dict], mat: dict,
                  gravity: dict | None = None, size: tuple[float, float, float] | None = None,
                  cg_maxiter: int = 800, direct_limit: int | None = None,
                  cases: list[dict] | None = None, slides: list[tuple] | None = None) -> dict:
    """Linear-static P2 analysis of any tetrahedral mesh (the core of `run_fea`).

    X (n, 3) vertices, tets (m, 4); `fix_tris` (k, 3): boundary triangles (vertex ids) held
    fixed; `loads`: [{tri: (j, 3) boundary triangles, force_n, direction: [x, y, z] | "normal"}];
    `mat`: a materials-table entry; `gravity`: {g, direction}; `size`: the part's bounding-box
    extents (for the deformation scale and the large-deflection note).

    Returns the solver-level fields of the `run_fea` result (material, mesh counts, results,
    surface, deform_scale, notes, solve time) plus `volume_mm3`, the meshed volume.

    `cases`: [{name, loads, gravity}] analyses several load cases on the same mesh and supports
    (the stiffness matrix and its preconditioner are built once). The fields above are then those
    of the governing case (the lowest p99 safety factor), and the result gains `cases` (per case:
    name, results, surface fields, deform_scale, notes) and `envelope` (the worst value of every
    case at each point).

    `slides`: sliding supports as [(boundary triangles, bore axis or None)] (see
    `_Model.sliding`), enforced by a stiff spring along the surface normal; their reaction is
    part of `reaction_n`."""
    from skfem import Basis, ElementTetP2, FacetBasis, LinearForm, asm

    E, nu = float(mat["e_mpa"]), float(mat["nu"])
    strength = float(mat.get("yield_mpa") or mat["tensile_mpa"])
    mdl = _Model(X, tets, E, nu)
    m, sb, K, G, dx, edofs, ndof, lam, mu = mdl.m, mdl.sb, mdl.K, mdl.G, mdl.dx, mdl.edofs, mdl.ndof, mdl.lam, mdl.mu
    facets = mdl.facets
    fixed = mdl.fixed_dofs(fix_tris)
    Kp = None
    if slides:
        # stiff against the part: 1e4 × its own stiffness per unit area over one element size
        # (measured: the confined-bar closed form is met to 0.004 % at this value)
        h_el = float(np.cbrt(dx.sum() / m.nelements * 6 * math.sqrt(2)))
        Kp = sum(mdl.sliding(t, SLIDE_STIFFNESS * E / h_el, ax) for t, ax in slides)
        if not len(fixed):
            loose = mdl.free_motion(Kp)
            if loose:
                raise DesignError(f"The supports don't hold the part: it is free to {loose}. "
                                  "Add a fixed face, or a sliding support that stops that motion.")
        K = (K + Kp).tocsr()
    solve = _solver(K, fixed, sb.doflocs, cg_maxiter, direct_limit)
    P, verts, btri = mdl.surface()
    vol_el = dx.sum(axis=1)
    corners = np.array([[0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0], [0.0, 0.0, 0.0, 1.0]])
    cb = Basis(m, ElementTetP2(), quadrature=(corners, np.full(4, 1 / 24)))
    Gc = np.stack([cb.basis[a][0].grad for a in range(10)])  # (10, 3, nel, 4 corners)
    fdm = "FDM" in mat["process"]
    sx, sy, sz = size if size is not None else tuple(float(v) for v in (X.max(axis=0) - X.min(axis=0)))
    bbd = math.sqrt(sx ** 2 + sy ** 2 + sz ** 2)

    def p99(vm_el: np.ndarray) -> float:
        # 99th percentile over element volume, robust to the singular hot spots at sharp corners
        order = np.argsort(vm_el)
        cdf = np.cumsum(vol_el[order]) / vol_el.sum()
        return float(vm_el[order][np.searchsorted(cdf, 0.99)])

    def one(loads: list[dict], grav: dict | None) -> dict:
        g_mult = float(grav.get("g", 0)) if grav else 0.0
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
        u = solve(f)
        t_solve = time.perf_counter() - t1

        # equilibrium check: reactions at the supports must balance the applied loads
        r = K @ u - f
        react = np.array([r[fixed[fixed % 3 == k]].sum() for k in range(3)])
        if Kp is not None:  # what the sliding supports push back with
            rs = -(Kp @ u)
            react = react + np.array([rs[k::3].sum() for k in range(3)])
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

        # surface stresses: evaluate each element's (linear) P2 stress field at its own corners and
        # average the tensors per vertex — exact for bending, where centroid averaging smears the
        # surface peak inward by ~20 %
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

        vm_p99 = p99(vm_el)
        sf_peak = strength / vm_peak if vm_peak > 0 else math.inf
        sf_p99 = strength / vm_p99 if vm_p99 > 0 else math.inf
        max_d = float(dmag.max())
        return {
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
            "von_mises": _b64(vm_v[verts].astype(np.float32)),
            "displacement": _b64(disp[verts].astype(np.float32)),
            "deform_scale": (0.08 * bbd / max_d) if max_d > 0 else 1.0,
            "notes": [n for n in (
                "Linear-static, small-displacement, isotropic material.",
                ("Sliding supports hold their faces only against moving in or out, without friction: a flat face "
                 "can slide, and a bore on one is a pin that can turn and slide along its axis. They also hold a "
                 "face that would lift off, which a real support would not.") if Kp is not None else "",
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
            "_vm_el": vm_el, "_vm_v": vm_v, "_dmag": dmag,
        }

    runs = ([(str(c.get("name") or f"Case {i + 1}"), one(c.get("loads") or [], c.get("gravity") or None))
             for i, c in enumerate(cases)] if cases else [("", one(loads, gravity or None))])
    gi = min(range(len(runs)), key=lambda i: runs[i][1]["results"]["safety_factor_p99"])
    name, a = runs[gi]
    out = {
        "material": {"id": mat["id"], "name": mat["name"], "e_mpa": E, "nu": nu, "strength_mpa": strength,
                     "strength_kind": "yield" if mat.get("yield_mpa") else "tensile"},
        "mesh": {"vertices": int(m.nvertices), "elements": int(m.nelements), "dofs": int(ndof),
                 "element": "10-node quadratic tetrahedron"},
        "volume_mm3": float(vol_el.sum()),
        "results": a["results"],
        "surface": {
            "positions": _b64(P[verts].astype(np.float32)),
            "indices": _b64(btri.astype(np.uint32)),
            "von_mises": a["von_mises"],
            "displacement": a["displacement"],
            "count": int(len(verts)),
        },
        "deform_scale": a["deform_scale"],
        "notes": a["notes"],
        "solve_s": sum(r["solve_s"] for _, r in runs),
    }
    if cases:
        env_el = np.max([r["_vm_el"] for _, r in runs], axis=0)
        env_v = np.max([r["_vm_v"] for _, r in runs], axis=0)
        env_p99 = p99(env_el)
        env_peak = max(r["results"]["max_von_mises_mpa"] for _, r in runs)
        di = max(range(len(runs)), key=lambda i: runs[i][1]["results"]["max_displacement_mm"])
        out["results"] = {**a["results"], "case": name}
        out["cases"] = [{"name": n, "results": r["results"], "von_mises": r["von_mises"],
                         "displacement": r["displacement"], "deform_scale": r["deform_scale"], "notes": r["notes"]}
                        for n, r in runs]
        out["envelope"] = {
            "von_mises": _b64(env_v[verts].astype(np.float32)),
            "displacement_magnitude": _b64(np.max([r["_dmag"] for _, r in runs], axis=0)[verts].astype(np.float32)),
            "max_von_mises_mpa": env_peak,
            "p99_von_mises_mpa": env_p99,
            "safety_factor": strength / env_peak if env_peak > 0 else math.inf,
            "safety_factor_p99": strength / env_p99 if env_p99 > 0 else math.inf,
            "max_displacement_mm": runs[di][1]["results"]["max_displacement_mm"],
            "governing": name, "governing_index": gi,
            "governing_displacement": runs[di][0], "governing_displacement_index": di,
        }
    return out


MAX_CASES = 8
SLIDE_STIFFNESS = 1e4  # sliding supports: spring stiffness in units of E / element size


def _slide_specs(shape: cq.Shape, sliders: list[int], tris) -> list[tuple]:
    """Sliding supports as (boundary triangles, bore axis or None), one per face. Flat faces use
    their own normal; round faces the exact radial direction. Other surfaces are refused: a
    spring along a cone's or a blend's normal isn't a support anyone builds."""
    if not sliders:
        return []
    info = {f["id"]: f for f in _faces_info(shape)}
    out = []
    for i in sliders:
        f = info.get(i)
        if f is None:
            raise DesignError(f"Face {i} doesn't exist on this part.")
        if f["type"] == "PLANE":
            out.append((tris([i]), None))
        elif f["type"] == "CYLINDER":
            out.append((tris([i]), (f["origin"], f["axis"])))
        else:
            raise DesignError("Sliding supports work on flat faces and on round bores or pins; "
                              f"face {i} is neither ({f['type'].lower()}).")
    return out


def _component(spec: dict, setup: dict):
    """The component an analysis runs on, with the render data: (rd, comp)."""
    if not available():
        raise DesignError("FEA isn't available on this server (the gmsh mesher isn't installed "
                          "for this platform).")
    rd, comps = build_components(spec)
    name = setup.get("component")
    comp = next((c for c in comps if c.name == name), None) if name else comps[0]
    if comp is None:
        raise DesignError(f"No component named '{name}'.")
    if comp.mesh_scale > 1:
        raise DesignError(NO_FEA_ON_THREADS)
    return rd, comp


NO_FEA_ON_THREADS = ("FEA isn't available for parts with real threads: resolving the thread "
                     "teeth would need around a million elements. Analyse an unthreaded variant.")


def _mesh_for(shape: cq.Shape, quality: str, table: dict | None = None, min_curvature: int = 10,
              tries: int = 6, strict: bool = True) -> tuple:
    """Mesh `shape` at the size its quality level asks for, coarsening until it fits the vertex
    budget. Returns (X, tets, surf, h). `strict` refuses a mesh more than three times over
    budget; without it the caller checks the size itself."""
    table = table or QUALITY
    # mesh size from the target vertex count, refined on curvature; coarsen if too large
    vol = shape.Volume()
    scale, curvature, budget = table.get(quality, table["normal"])
    h = (vol * 6 * math.sqrt(2) / (5.5 * 4000)) ** (1 / 3) * scale
    bb = shape.BoundingBox()
    h = min(h, max(bb.xlen, bb.ylen, bb.zlen) / 6)
    best = None
    for _ in range(tries):
        try:
            X, tets, surf = _mesh(shape, h, curvature)
        except Exception:  # gmsh can fail when elements get coarse relative to small features
            break
        if best is None or len(X) < len(best[0]):
            best = (X, tets, surf, h)
        if len(X) <= budget * 1.25:
            break
        h *= 1.3
        curvature = max(min_curvature, int(curvature * 0.8))
    if best is None:
        raise DesignError("The mesher couldn't mesh this part for analysis.")
    if strict and len(best[0]) > budget * 3:
        raise DesignError("This part needs too many elements for an interactive analysis — try the coarse mesh.")
    return best


def _check_case(loads: list, grav: dict | None, fixtures: list[int], label: str = "") -> tuple[float, set[int]]:
    """Validate one load case. Returns (gravity multiple, loaded face ids)."""
    pre = f"{label}: " if label else ""
    g_mult = float(grav.get("g", 0)) if grav else 0.0
    if grav and not 0 <= g_mult <= 1000:
        raise DesignError(pre + "Acceleration must be between 0 and 1000 g.")
    has_force = any(abs(float(ld.get("force_n", 0))) > 0 and ld.get("faces") for ld in loads)
    if not has_force and not g_mult:
        raise DesignError(pre + "Add a load: pick the faces it acts on and a force in newtons.")
    load_faces = {int(i) for ld in loads for i in ld.get("faces") or []}
    if load_faces & set(fixtures):
        raise DesignError(pre + "A face can't be both fixed and loaded.")
    return g_mult, load_faces


def run_fea(spec: dict, setup: dict) -> dict:
    """Run a linear-static analysis. `setup`:
    {component?: name, fixtures: [face ids], sliders?: [face ids], loads: [{faces: [ids], force_n: N,
     direction: [x, y, z] | "normal"}], quality?: coarse|normal|fine,
     gravity?: {g: multiple of standard gravity, direction: [x, y, z]},
     cases?: [{name?, loads: [...], gravity?}]}

    `gravity` adds the part's own weight as a body force ρ·g·a on every element (a = 1 for
    self-weight; larger values model steady acceleration, e.g. 3 g in a vehicle).

    `sliders` are faces on sliding supports: held against moving in or out, free to slide in
    their own plane, without friction. A flat face rests on a surface; a bore sits on a pin.
    At least one fixed or sliding face is needed, and together they must hold the part.

    `cases` (up to 8) replaces `loads`/`gravity` with several load cases on the same supports
    and mesh. The result is then the governing case's (lowest p99 safety factor; its name is in
    results.case), plus `cases` (one entry per case with its own results and surface fields)
    and `envelope` (the worst value of any case at each point, and which case governs)."""
    t0 = time.perf_counter()
    rd, comp = _component(spec, setup)
    fixtures = [int(i) for i in setup.get("fixtures") or []]
    sliders = [int(i) for i in setup.get("sliders") or []]
    if not fixtures and not sliders:
        raise DesignError("Pick at least one fixed face — without supports the part would just fly away.")
    if set(fixtures) & set(sliders):
        raise DesignError("A face can't be both fixed and on a sliding support.")
    cases = setup.get("cases") or None
    if cases:
        if len(cases) > MAX_CASES:
            raise DesignError(f"At most {MAX_CASES} load cases per analysis.")
        defs = [(str(c.get("name") or f"Case {i + 1}")[:60], c.get("loads") or [], c.get("gravity") or None)
                for i, c in enumerate(cases)]
        if len({n for n, _, _ in defs}) != len(defs):
            raise DesignError("Load cases need different names.")
    else:
        defs = [("", setup.get("loads") or [], setup.get("gravity") or None)]
    load_faces: set[int] = set()
    g_of = []
    for n, loads, grav in defs:
        g_mult, lf = _check_case(loads, grav, fixtures, n)
        load_faces |= lf
        g_of.append(g_mult)
    if load_faces & set(sliders):
        raise DesignError("A face can't be both on a sliding support and loaded.")

    mat = get_material(comp.material or rd.spec.material)
    shape = comp.shape
    bb = shape.BoundingBox()
    X, tets, surf, h = _mesh_for(shape, setup.get("quality", "normal"))
    t_mesh = time.perf_counter() - t0

    fmap = _match_faces(shape, surf, sorted(set(fixtures) | set(sliders) | load_faces))

    def tris(ids) -> np.ndarray:
        return np.concatenate([surf[fmap[i]][2] for i in ids]) if ids else np.zeros((0, 3), np.int64)

    slides = _slide_specs(shape, sliders, tris)

    def mesh_loads(loads: list) -> list[dict]:
        out = []
        for ld in loads:
            ids = [int(i) for i in ld.get("faces") or []]
            if not float(ld.get("force_n", 0)) or not ids:
                continue
            out.append({"tri": tris(ids), "force_n": float(ld["force_n"]),
                        "direction": ld.get("direction", [0, 0, -1])})
        return out

    size = (bb.xlen, bb.ylen, bb.zlen)
    if cases:
        a = _analyse_mesh(X, tets, tris(fixtures), [], mat, None, size,
                          cases=[{"name": n, "loads": mesh_loads(loads), "gravity": grav if g else None}
                                 for (n, loads, grav), g in zip(defs, g_of)], slides=slides)
    else:
        a = _analyse_mesh(X, tets, tris(fixtures), mesh_loads(defs[0][1]), mat, defs[0][2] if g_of[0] else None, size,
                          slides=slides)
    vol_exact = float(engine_volume(shape, comp.adaptive_volume))
    geo = {"volume_mm3": vol_exact, "mass_g": float(vol_exact * mat["density"] / 1000)}
    out = {
        "component": comp.name,
        "material": a["material"],
        "mesh": {**a["mesh"], "size_mm": round(h, 3)},
        "results": {**geo, **a["results"]},
        "surface": a["surface"],
        "deform_scale": a["deform_scale"],
        "notes": a["notes"],
        "timing_ms": {"mesh": round(t_mesh * 1000), "solve": round(a["solve_s"] * 1000),
                      "total": round((time.perf_counter() - t0) * 1000)},
    }
    if cases:
        env = a["envelope"]
        out["cases"] = [{**c, "results": {**geo, **c["results"]}} for c in a["cases"]]
        out["envelope"] = env
        out["notes"] = [*a["notes"],
                        f"{len(defs)} load cases on the same supports. The headline numbers are the governing case, "
                        f"'{env['governing']}' (lowest safety factor). The envelope takes the highest stress of any "
                        f"case at each point: safety factor {env['safety_factor_p99']:.3g}. The cases are analysed "
                        "separately, not added together."]
    return out


# ----------------------------------------------------------------------------- modal
# Frequencies are a property of the whole part and settle on a coarser mesh than surface
# stresses do, and the eigen-solve needs a sparse factorisation whose cost grows roughly with
# the square of the mesh size (an AMG-preconditioned iterative eigen-solve was measured at
# 40–120 s where this takes 1–13 s). So the frequency analysis meshes more coarsely than the
# static one. Measured on the default bracket: the normal level is 2 % above the fine one and
# 3 % above the static analysis's fine mesh (a coarser mesh is stiffer, so frequencies come
# out slightly high); on a slender beam all three levels are within 0.4 % of beam theory.
# (× target size, curvature refinement, vertex budget)
MODAL_QUALITY = {"coarse": (3.5, 10, 800), "normal": (2.8, 10, 1200), "fine": (2.0, 12, 2000)}
MODAL_DOF_LIMIT = 75_000


def modal(spec: dict, setup: dict) -> dict:
    """Natural frequencies and mode shapes of a part. `setup`:
    {component?: name, fixtures?: [face ids], sliders?: [face ids], quality?: coarse|normal|fine, modes?: 1–12}

    Solves K φ = ω² M φ on the same quadratic-tetrahedron mesh as the static analysis, with the
    consistent mass matrix, by shift-invert Lanczos on a sparse factorisation. With no fixed
    faces the part is free in space: its six rigid-body modes (0 Hz) are left out.

    Per mode: frequency, the share of its motion along x/y/z, and the effective modal mass per
    direction as a fraction of the part's mass (how strongly a base vibration in that direction
    excites the mode; the fractions of all modes add up to 1 per direction). Mode shapes are
    returned on the surface, scaled to a largest displacement of 1 — a mode has a shape but no
    amplitude of its own."""
    t0 = time.perf_counter()
    rd, comp = _component(spec, setup)
    fixtures = [int(i) for i in setup.get("fixtures") or []]
    sliders = [int(i) for i in setup.get("sliders") or []]
    if set(fixtures) & set(sliders):
        raise DesignError("A face can't be both fixed and on a sliding support.")
    n_modes = int(setup.get("modes") or 6)
    if not 1 <= n_modes <= 12:
        raise DesignError("Ask for between 1 and 12 modes.")
    mat = get_material(comp.material or rd.spec.material)
    shape = comp.shape
    bb = shape.BoundingBox()
    X, tets, surf, h = _mesh_for(shape, setup.get("quality", "normal"), MODAL_QUALITY, min_curvature=6, tries=9,
                                 strict=False)
    t_mesh = time.perf_counter() - t0
    fmap = _match_faces(shape, surf, sorted(set(fixtures) | set(sliders)))

    def tris(ids) -> np.ndarray:
        return np.concatenate([surf[fmap[i]][2] for i in ids]) if ids else np.zeros((0, 3), np.int64)

    out = _modal_mesh(X, tets, tris(fixtures), mat, n_modes, (bb.xlen, bb.ylen, bb.zlen),
                      _slide_specs(shape, sliders, tris))
    return {
        "component": comp.name,
        "material": out["material"],
        "mesh": {**out["mesh"], "size_mm": round(h, 3)},
        "mass_g": float(engine_volume(shape, comp.adaptive_volume) * mat["density"] / 1000),
        "free": not fixtures and not sliders,
        "rigid_body_modes": out["rigid_body_modes"],
        "modes": out["modes"],
        "surface": out["surface"],
        "deform_scale": out["deform_scale"],
        "notes": out["notes"],
        "timing_ms": {"mesh": round(t_mesh * 1000), "solve": round(out["solve_s"] * 1000),
                      "total": round((time.perf_counter() - t0) * 1000)},
    }


def _modal_mesh(X: np.ndarray, tets: np.ndarray, fix_tris: np.ndarray, mat: dict, n_modes: int = 6,
                size: tuple[float, float, float] | None = None, slides: list[tuple] | None = None) -> dict:
    """Natural frequencies of any tetrahedral mesh (the core of `modal`); arguments as in
    `_analyse_mesh`."""
    from scipy.sparse.linalg import LinearOperator, eigsh, splu

    E, nu = float(mat["e_mpa"]), float(mat["nu"])
    rho = float(mat["density"]) * 1e-9  # g/cm³ → t/mm³: with N and mm, ω comes out in rad/s
    mdl = _Model(X, tets, E, nu)
    if mdl.ndof > MODAL_DOF_LIMIT:
        raise DesignError("This part needs too many elements for an interactive frequency analysis "
                          f"({mdl.ndof:,} unknowns even on the coarsest mesh that resolves its details).")
    M = mdl.mass(rho)
    fixed = mdl.fixed_dofs(fix_tris)
    free = np.setdiff1d(np.arange(mdl.ndof), fixed)
    Kt = mdl.K
    sliding = bool(slides)
    if sliding:
        h_el = float(np.cbrt(mdl.dx.sum() / mdl.m.nelements * 6 * math.sqrt(2)))
        Kt = (mdl.K + sum(mdl.sliding(t, SLIDE_STIFFNESS * E / h_el, ax) for t, ax in slides)).tocsr()
    A = Kt[free][:, free].tocsc()
    B = M[free][:, free].tocsc()
    is_free = not len(fixed)
    t1 = time.perf_counter()
    # shift-invert about σ ≤ 0: (K − σM)⁻¹ M has the lowest modes as its largest eigenvalues.
    # A small negative shift keeps the matrix positive definite when nothing is held (K alone
    # is singular then: six rigid-body modes).
    sigma = -1e-6 * A.diagonal().sum() / B.diagonal().sum() if is_free else 0.0
    lu = splu((A - sigma * B).tocsc() if sigma else A)
    k = min(n_modes + (6 if is_free else 0), len(free) - 2)
    w, V = eigsh(A, k=k, M=B, sigma=sigma, which="LM",
                 OPinv=LinearOperator(A.shape, matvec=lu.solve, dtype=float))
    order = np.argsort(w)
    w, V = w[order], V[:, order]
    rigid = int((np.abs(w) < 1e-6 * max(float(w.max()), 1e-300)).sum()) if is_free else 0
    w, V = w[rigid:rigid + n_modes], V[:, rigid:rigid + n_modes]
    t_solve = time.perf_counter() - t1

    total_mass = float(M[0::3][:, 0::3].sum())  # tonnes
    P, verts, btri = mdl.surface()
    sx, sy, sz = size if size is not None else tuple(float(v) for v in (X.max(axis=0) - X.min(axis=0)))
    modes = []
    for i in range(len(w)):
        phi = np.zeros(mdl.ndof)
        phi[free] = V[:, i]
        Mphi = M @ phi
        gen = float(phi @ Mphi)  # eigsh returns M-normalised vectors; don't rely on it
        gamma = np.array([Mphi[d::3].sum() for d in range(3)])
        motion = np.array([float(phi[d::3] @ Mphi[d::3]) for d in range(3)]) / gen
        res = float(np.linalg.norm(A @ V[:, i] - w[i] * (B @ V[:, i])) / max(np.linalg.norm(A @ V[:, i]), 1e-300))
        d = phi.reshape(-1, 3)[mdl.sb.nodal_dofs[0]]
        peak = float(np.linalg.norm(d, axis=1).max())
        d = d / peak if peak > 0 else d
        # a mode's sign is arbitrary: make the largest displacement point along a positive axis
        j = int(np.argmax(np.linalg.norm(d, axis=1)))
        if d[j][int(np.argmax(np.abs(d[j])))] < 0:
            d = -d
        f = math.sqrt(max(float(w[i]), 0.0)) / (2 * math.pi)
        modes.append({"index": i + 1, "frequency_hz": f, "period_ms": 1000 / f if f > 0 else math.inf,
                      "motion": motion.tolist(),
                      "effective_mass_fraction": (gamma ** 2 / gen / total_mass).tolist(),
                      "residual": res,
                      "displacement": _b64(d[verts].astype(np.float32))})
    fdm = "FDM" in mat["process"]
    return {
        "material": {"id": mat["id"], "name": mat["name"], "e_mpa": E, "nu": nu, "density": float(mat["density"])},
        "mesh": {"vertices": int(mdl.m.nvertices), "elements": int(mdl.m.nelements), "dofs": int(mdl.ndof),
                 "element": "10-node quadratic tetrahedron"},
        "rigid_body_modes": rigid,
        "modes": modes,
        "surface": {"positions": _b64(P[verts].astype(np.float32)), "indices": _b64(btri.astype(np.uint32)),
                    "count": int(len(verts))},
        "deform_scale": 0.08 * math.sqrt(sx ** 2 + sy ** 2 + sz ** 2),
        "notes": [n for n in (
            "Undamped linear vibration: stiffness and consistent mass of the solid part, isotropic material.",
            (f"Nothing is held, so the part is free in space: its {rigid} rigid-body modes at 0 Hz are left out."
             if is_free and not sliding else
             f"The sliding supports leave {rigid} rigid motion{'s' if rigid != 1 else ''} free (0 Hz), left out here."
             if is_free and rigid else
             "Supports are ideal: fixed faces are held rigidly and sliding ones have no friction; a real joint is "
             "softer, so real frequencies are a little lower." if sliding else
             "Fixed faces are held rigidly; a real joint is softer, so real frequencies are a little lower."),
            "A mode shape has no amplitude of its own: the animation shows the shape, not how far it moves.",
            "Frequencies settle within a few percent between mesh levels (coarser meshes read slightly high); "
            "the material's real stiffness is usually the larger uncertainty.",
            ("Printed parts are less stiff than solid plastic (infill, layer bonding), so expect lower frequencies "
             "than these.") if fdm else "",
            ("TPU's stiffness depends strongly on strain rate; treat these numbers as qualitative.") if mat["id"] == "tpu" else "",
        ) if n],
        "solve_s": t_solve,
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
    if c.mesh_scale > 1:  # say so now, not after proposing faces that Run then refuses (judge-pass log #51)
        raise DesignError(NO_FEA_ON_THREADS)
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
        bores = sorted([f for f in holes if f["radius"] > 4], key=lambda f: -f["area"])
        pocket = bores[0] if bores else None
        bolts = [f for f in holes if f["radius"] <= 4 and f is not pocket]
        fix = bolts or facing(2, -1, "min")
        load = [pocket] if pocket is not None else []
        direction = [0.0, 0.0, -1.0] if p["style"] == "pillow_block" else [1.0, 0.0, 0.0]
        text = (f"bolted through its {len(bolts)} mounting holes; a radial shaft load acts on the "
                "bearing pocket") + (" (downwards)" if p["style"] == "pillow_block" else " (sideways)")
    elif t == "motor_mount":
        fix = [f for f in holes if abs(f["axis"][2]) > 0.99]                           # the foot holes
        load = [f for f in holes if abs(f["axis"][0]) > 0.99 and f["radius"] < 5]      # the four motor screws
        text = (f"bolted down through its {len(fix)} foot holes; the motor's weight hangs on the "
                f"{len(load)} screw holes of the face plate")
    elif t == "snap_fit":
        fix = facing(2, -1, "min")                                                      # the base's underside
        x_land = p["thickness"] + p["undercut"]
        load = [f for f in planes if abs(f["normal"][0]) > 0.99 and abs(f["center"][0] - x_land) < 1e-6 and f["center"][2] > 0]
        direction = [-1.0, 0.0, 0.0]
        text = "held by its base; the hook is pushed sideways, as it is while the parts are pushed together"
    elif t == "sheet_metal_bracket":
        # holes in the base flange (it lies flat, from z = 0 to T); the load hangs on every other full
        # hole: the upright of an L, the middle and end flanges of a U or Z (not the inside of a bend)
        fix = [f for f in holes if abs(f["axis"][2]) > 0.99 and f["center"][2] < p["thickness"] + 1e-6]
        load = [f for f in holes if f not in fix and f.get("span", 0) > 6.2]
        text = (f"bolted down through the {len(fix)} holes of its base flange; the load hangs on the "
                f"{len(load)} holes of the " + ("upright" if p.get("form", "l_bracket") == "l_bracket" else "other flanges"))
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
    FEA; then confirm the winner on the fine mesh, which reads the safety factor a few percent
    lower than the coarser ones (on the default bracket 2.4 mm passes on the normal mesh at 2.12
    but not on the fine one at 1.92), stepping up 0.1 mm at a time if needed. The answer is the
    fine mesh's."""
    from .spec import resolve

    rd = resolve(spec)
    if not rd.ok:
        raise DesignError("The design is invalid.", rd.errors)
    t = rd.spec.template
    name = param or SIZING.get(t)
    if not name or name not in rd.params:
        from .templates import TEMPLATES

        raise DesignError(f"Sizing isn't available for a {rd.template.name}: it has no single thickness to size. "
                          "It works on: " + ", ".join(TEMPLATES[k].name for k in sorted(SIZING)) + ".")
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
    final = evaluate(best, "fine")
    for i in range(12):  # the fine mesh decides: 0.1 mm steps keep the answer minimal on the 0.1 mm grid;
        if final is None or ok(final) or best >= hi_bound:  # after 8, jumps sized to the shortfall (SF ∝ t²)
            break
        step = 0.1
        if i >= 8:
            short = max(target_sf / final["sf"],
                        (final["max_disp_mm"] / max_deflection_mm) ** 0.5 if max_deflection_mm else 1.0)
            step = max(0.1, round(best * (short ** 0.5 - 1) + 0.049, 1))
        best = min(round(best + step, 1), hi_bound)
        final = evaluate(best, "fine")
    if final is None or not ok(final):
        raise DesignError("The optimiser couldn't confirm a size on the fine mesh.")
    start_mass = start["mass_g"]
    return {"param": name, "label": prm.label, "unit": prm.unit, "from": x0, "to": best,
            "target_sf": target_sf, "max_deflection_mm": max_deflection_mm, "load_n": load_n,
            "final": final, "start": start, "size_mm": _size(variant(best)),
            "mass_change_pct": (final["mass_g"] - start_mass) / start_mass * 100,
            "evaluations": [r for r in log if r.get("valid") is not None], "spec": variant(best),
            "setup": final["setup"]}
