"""Density field → smooth, watertight, printable triangle mesh.

1. Clean-up on the voxels (ρ > 0.5): keep only the pieces connected to both a support and a
   load; pieces that aren't (islands) are removed and *reported* (count, volume), never hidden.
   Fully enclosed voids are filled and reported too — a cavity no tool or resin could leave.
2. Pad with void, upsample 2× and blur slightly, then marching cubes at the iso level that
   preserves the cleaned design's volume (bisection on the level, measured on the mesh).
3. Taubin λ/μ smoothing: removes the voxel staircase without the shrinkage of plain Laplacian
   smoothing. Where it would push the surface through itself (walls a few cells thick), the
   vertices involved stay where marching cubes put them.
4. Checks, all returned with the mesh: watertight and consistently oriented (every edge used
   exactly twice, once in each direction), one shell, positive volume, volume within 3 % of
   the cleaned voxel volume, bounding box inside the design domain + 1 voxel, no edge passing
   through a triangle (self-intersection), measured minimum wall (ray cast).

The output is a **mesh, not B-rep** (the STEP download is a faceted solid made from this mesh
afterwards, `to_step.py`: planar faces, not smooth NURBS). Surfaces
the result shares with the original part (its faces, its round bores) are cut back in exactly
in the implicit field (see `reconstruct`); the new, free-form surfaces are reconstructed from
voxels, to about ± half a voxel.
"""
from __future__ import annotations

import base64
import io
import struct
import warnings
import zipfile

import numpy as np

from ..engine import DesignError, mesh_signed_volume, wall_thickness
from .solver import HEX, Problem

PAD = 2  # void voxels added on every side so the surface closes
UNCROSS_ROUNDS = 4  # tries at undoing the smoothing where it made the surface cross itself (see `reconstruct`)
VOLUME_TOL = 0.03
MIN_SHEET_MM = 0.8  # two 0.4 mm nozzle lines: a sheet of the design thinner than this is repaired (`_repair_sheets`) and reported (`thin_sheets`)
LEVEL_GUARD = 0.02  # second attempt only: no sample of the field closer to the iso level than this (see `reconstruct`)


def _b64(a: np.ndarray) -> str:
    return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()


# ----------------------------------------------------------------------------- voxel clean-up
def _touching(problem: Problem, nodes: np.ndarray) -> np.ndarray:
    """(nx, ny, nz) bool: voxels with at least one of the given grid nodes as a corner."""
    nx, ny, nz = problem.shape
    flag = np.zeros((nx + 1, ny + 1, nz + 1), bool)
    flag.ravel()[nodes] = True
    out = np.zeros(problem.shape, bool)
    for dx, dy, dz in HEX:
        out |= flag[dx:dx + nx, dy:dy + ny, dz:dz + nz]
    return out


def clean_density(problem: Problem, rho: np.ndarray, threshold: float = 0.5) -> tuple[np.ndarray, dict]:
    """Remove unconnected islands and fill enclosed voids. Returns (cleaned density, report)."""
    from scipy import ndimage

    h3 = problem.h ** 3
    mask = rho > threshold
    labels, n = ndimage.label(mask)  # face connectivity: voxels joined only at an edge don't carry load
    support = _touching(problem, np.flatnonzero(problem.fixed.any(axis=1)))
    loaded = np.zeros(problem.shape, bool)
    for lc in problem.loads:
        loaded |= _touching(problem, np.asarray(lc.nodes))
    ids = np.arange(1, n + 1)
    has_s = ndimage.maximum(support, labels, ids).astype(bool) if n else np.zeros(0, bool)
    has_l = ndimage.maximum(loaded, labels, ids).astype(bool) if n else np.zeros(0, bool)
    keep_ids = ids[has_s & has_l]
    if not len(keep_ids):
        raise DesignError("The optimised design doesn't connect a support to the load at this mass target — "
                          "raise the target mass or lower the minimum member size.")
    kept = np.isin(labels, keep_ids)
    vols = ndimage.sum(rho, labels, ids) * h3 if n else np.zeros(0)
    isl = [i for i in ids if i not in set(keep_ids.tolist())]
    islands = {"count": len(isl), "volume_mm3": float(sum(vols[i - 1] for i in isl)),
               "largest_mm3": float(max((vols[i - 1] for i in isl), default=0.0)),
               "with_support": int(sum(bool(has_s[i - 1]) for i in isl)),
               "with_load": int(sum(bool(has_l[i - 1]) for i in isl))}
    # keep the grey fringe around the kept body (it carries the sub-voxel surface position)
    near = ndimage.binary_dilation(kept, iterations=2)
    out = np.where(near, rho, 0.0)
    out[mask & ~kept] = 0.0
    # enclosed voids: empty regions of the padded grid that can't reach the outside
    solid = np.pad(out > threshold, 1)
    vl, vn = ndimage.label(~solid)
    outside = vl[0, 0, 0]
    cav = (vl != outside) & ~solid
    cav = cav[1:-1, 1:-1, 1:-1]
    ncav = len(np.unique(vl[1:-1, 1:-1, 1:-1][cav])) if cav.any() else 0
    filled = float((1.0 - out[cav]).sum() * h3)
    out[cav] = 1.0
    report = {"islands": islands, "cavities": {"count": int(ncav), "filled_mm3": filled},
              "voxel_volume_mm3": float(out.sum() * h3), "optimised_volume_mm3": float(rho.sum() * h3),
              "components_kept": int(len(keep_ids))}
    return out, report


# ----------------------------------------------------------------------------- surface
def taubin(P: np.ndarray, I: np.ndarray, iterations: int = 8, lam: float = 0.5, mu: float = -0.53) -> np.ndarray:
    """Taubin smoothing: alternate a shrinking (λ) and an inflating (μ) umbrella step."""
    from scipy import sparse

    n = len(P)
    e = np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    A = sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr()
    A.data[:] = 1.0  # each neighbour once
    deg = np.maximum(np.asarray(A.sum(axis=1)).ravel(), 1.0)
    X = P.astype(np.float64).copy()
    for _ in range(iterations):
        for f in (lam, mu):
            X += f * ((A @ X) / deg[:, None] - X)
    return X


def mesh_topology(I: np.ndarray, n_vertices: int) -> dict:
    """Closedness, orientation and shell count of a triangle mesh."""
    from scipy import sparse
    from scipy.sparse.csgraph import connected_components

    d = np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]).astype(np.int64)
    und = np.sort(d, axis=1)
    _, counts = np.unique(und[:, 0] * n_vertices + und[:, 1], return_counts=True)
    closed = bool(len(counts)) and bool((counts == 2).all())
    oriented = len(np.unique(d[:, 0] * n_vertices + d[:, 1])) == len(d)  # no directed edge twice
    g = sparse.coo_matrix((np.ones(len(d)), (d[:, 0], d[:, 1])), shape=(n_vertices, n_vertices))
    ncomp, lab = connected_components(g, directed=False)
    used = np.zeros(n_vertices, bool)
    used[I.ravel()] = True
    return {"watertight": closed, "oriented": bool(oriented), "shells": int(len(np.unique(lab[used]))),
            "labels": lab}


def _largest_shell(P: np.ndarray, I: np.ndarray) -> tuple[np.ndarray, np.ndarray, dict]:
    """Keep the outer shell with the largest volume; report what else there was."""
    topo = mesh_topology(I, len(P))
    lab = topo["labels"][I[:, 0]]
    ids = np.unique(lab)
    if len(ids) == 1:
        return P, I, {"dropped_shells": 0, "dropped_volume_mm3": 0.0}
    vols = np.array([mesh_signed_volume(P, I[lab == i]) for i in ids])
    best = ids[int(np.argmax(vols))]
    keep = lab == best
    I2 = I[keep]
    used, inv = np.unique(I2.ravel(), return_inverse=True)
    return P[used], inv.reshape(-1, 3), {"dropped_shells": int(len(ids) - 1),
                                         "dropped_volume_mm3": float(np.abs(vols).sum() - vols.max())}


def _hole_coords(hole: dict, pts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(distance from the hole's axis, position along it) of points."""
    o, ax = np.asarray(hole["origin"], float), np.asarray(hole["axis"], float)
    d = pts - o
    s = d @ ax
    return np.linalg.norm(d - s[..., None] * ax, axis=-1), s


def _block_mean(a: np.ndarray, k: int) -> np.ndarray:
    """Average over k×k×k blocks (the array is zero-padded up to a multiple of k)."""
    pad = [(0, (-n) % k) for n in a.shape]
    a = np.pad(a.astype(np.float64), pad)
    s = a.shape
    return a.reshape(s[0] // k, k, s[1] // k, k, s[2] // k, k).mean(axis=(1, 3, 5))


def _closest_on_triangles(Q: np.ndarray, A: np.ndarray, B: np.ndarray, C: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Closest point on triangle ABC to Q, row by row (Ericson, *Real-Time Collision Detection*
    5.1.5), and where it lies: 0–2 at corner A, B, C; 3–5 on edge AB, BC, CA; 6 inside."""
    ab, ac = B - A, C - A
    ap, bp, cp = Q - A, Q - B, Q - C
    d1, d2 = (ab * ap).sum(-1), (ac * ap).sum(-1)
    d3, d4 = (ab * bp).sum(-1), (ac * bp).sum(-1)
    d5, d6 = (ab * cp).sum(-1), (ac * cp).sum(-1)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2

    def div(n, d):
        return n / np.where(d == 0, 1.0, d)

    conds = [(d1 <= 0) & (d2 <= 0), (d3 >= 0) & (d4 <= d3), (vc <= 0) & (d1 >= 0) & (d3 <= 0),
             (d6 >= 0) & (d5 <= d6), (vb <= 0) & (d2 >= 0) & (d6 <= 0),
             (va <= 0) & (d4 - d3 >= 0) & (d5 - d6 >= 0)]
    where = np.select(conds, [0, 1, 3, 2, 5, 4], default=6)  # Ericson's order: first test that holds wins
    s = va + vb + vc
    t = np.select(conds[2:3] + conds[4:6], [div(d1, d1 - d3), div(d2, d2 - d6), div(d4 - d3, (d4 - d3) + (d5 - d6))], 0.0)
    X = np.select([where[:, None] == k for k in (0, 1, 2, 3, 5, 4)],
                  [A, B, C, A + t[:, None] * ab, A + t[:, None] * ac, B + t[:, None] * (C - B)],
                  A + div(vb, s)[:, None] * ab + div(vc, s)[:, None] * ac)
    return X, where


class PartSurface:
    """Signed distance to the original part's tessellated surface (> 0 outside), exact within
    `reach` of the surface; points further away get ±inf (the caller decides their side).

    The sign comes from the angle-weighted pseudo-normal of the nearest feature — the face, edge
    or corner the closest point lies on — which is correct everywhere on a closed, oriented
    mesh (Bærentzen & Aanæs 2005). The plane of the nearest surface sample alone is not: just
    past a sharp edge it can be the other face's plane, whose side the point is on (that let
    a 0.05 mm sheet of the design stand 0.8 mm out below a bracket's base, along its edge).
    Each B-rep face is tessellated on its own, so coincident vertices are welded first. The
    nearest triangle is searched among every triangle whose box, grown by `reach`, holds the
    point (a grid of cells a third of `reach` wide), so none within reach is ever missed."""

    def __init__(self, boundary: dict, reach: float, cells_per_reach: int = 3):
        P, I = boundary["tess"]
        self.P = np.asarray(P, np.float64)
        self.I = np.asarray(I, np.int64)
        self.reach = float(reach)
        size = float(np.ptp(self.P, axis=0).max()) or 1.0
        _, weld = np.unique(np.round(self.P / (1e-9 * size)).astype(np.int64), axis=0, return_inverse=True)
        W = weld.reshape(-1)[self.I]
        A, B, C = (self.P[self.I[:, i]] for i in range(3))
        n = np.cross(B - A, C - A)
        ln = np.linalg.norm(n, axis=1)
        self.N = n / np.where(ln > 0, ln, 1.0)[:, None]
        # corner angles weight the corner normals
        ang = np.zeros(self.I.shape)
        for i, (u, v) in enumerate(((B - A, C - A), (C - B, A - B), (A - C, B - C))):
            cos = (u * v).sum(1) / np.maximum(np.linalg.norm(u, axis=1) * np.linalg.norm(v, axis=1), 1e-300)
            ang[:, i] = np.arccos(np.clip(cos, -1.0, 1.0))
        self.VN = np.zeros((int(weld.max()) + 1 if weld.size else 0, 3))
        for i in range(3):
            np.add.at(self.VN, W[:, i], ang[:, i, None] * self.N)
        # edge k of a triangle runs from its corner k to corner k + 1 (AB, BC, CA)
        e = np.sort(np.stack([W, np.roll(W, -1, axis=1)], axis=-1), axis=-1).reshape(-1, 2)
        _, eid = np.unique(e[:, 0] * (len(self.VN) + 1) + e[:, 1], return_inverse=True)
        self.edge = eid.reshape(-1, 3)
        self.EN = np.zeros((int(self.edge.max()) + 1 if self.edge.size else 0, 3))
        np.add.at(self.EN, self.edge.reshape(-1), np.repeat(self.N, 3, axis=0))
        self.W = W
        self.bmin, self.bmax = np.minimum(np.minimum(A, B), C), np.maximum(np.maximum(A, B), C)
        # any point of the surface bounds the distance from above: the nearest sample
        from scipy.spatial import cKDTree
        self.tree = cKDTree(np.concatenate([np.asarray(boundary.get("points", np.zeros((0, 3))), float), self.P]))
        # every triangle in every grid cell its box (grown by `reach`) touches; cells smaller
        # than `reach` list fewer triangles that are out of reach
        g = self.cell = self.reach / cells_per_reach
        r = self.reach
        self.lo = self.P.min(axis=0) - r - 2 * g
        tmin = np.floor((self.bmin - r - self.lo) / g).astype(np.int64)
        tmax = np.floor((self.bmax + r - self.lo) / g).astype(np.int64)
        self.dims = tmax.max(axis=0) + 2
        ext = tmax - tmin + 1
        cnt = ext.prod(axis=1)
        tri = np.repeat(np.arange(len(self.I)), cnt)
        local = np.arange(int(cnt.sum())) - np.repeat(np.cumsum(cnt) - cnt, cnt)
        ez, ey = ext[tri, 2], ext[tri, 1]
        cell = tmin[tri] + np.stack([local // (ez * ey), (local // ez) % ey, local % ez], axis=1)
        key = (cell[:, 0] * self.dims[1] + cell[:, 1]) * self.dims[2] + cell[:, 2]
        order = np.argsort(key, kind="stable")
        self.cell_tri = tri[order]
        self.keys, self.start, self.count = np.unique(key[order], return_index=True, return_counts=True)

    def signed(self, Q: np.ndarray) -> np.ndarray:
        """Signed distance of each point to the surface (±inf beyond `reach`)."""
        return self.closest(Q)[0]

    def closest(self, Q: np.ndarray, chunk: int = 8_000) -> tuple[np.ndarray, np.ndarray]:
        """(signed distance, closest point on the surface) of each point; ±inf and NaN beyond
        `reach`, with the sign left at +."""
        Q = np.asarray(Q, np.float64)
        out = np.full(len(Q), np.inf)
        foot = np.full((len(Q), 3), np.nan)
        cell = np.floor((Q - self.lo) / self.cell).astype(np.int64)
        inside = ((cell >= 0) & (cell < self.dims)).all(axis=1)
        key = (cell[:, 0] * self.dims[1] + cell[:, 1]) * self.dims[2] + cell[:, 2]
        pos = np.clip(np.searchsorted(self.keys, key), 0, max(len(self.keys) - 1, 0))
        hit = inside & (self.keys[pos] == key) if len(self.keys) else np.zeros(len(Q), bool)
        idx = np.flatnonzero(hit)
        for s in range(0, len(idx), chunk):
            pts = idx[s:s + chunk]
            n = self.count[pos[pts]]
            rep = np.repeat(np.arange(len(pts)), n)
            local = np.arange(int(n.sum())) - np.repeat(np.cumsum(n) - n, n)
            tt = self.cell_tri[self.start[pos[pts]][rep] + local]
            # only triangles whose box is no further than the nearest surface sample can be nearest
            r0 = self.tree.query(Q[pts])[0]
            qq = Q[pts][rep]
            box = np.maximum(np.maximum(self.bmin[tt] - qq, qq - self.bmax[tt]), 0.0)
            keep = (box ** 2).sum(1) <= (r0[rep] * (1 + 1e-9) + 1e-12) ** 2
            rep, tt, qq = rep[keep], tt[keep], qq[keep]
            n = np.bincount(rep, minlength=len(pts))
            X, where = _closest_on_triangles(qq, *(self.P[self.I[tt, i]] for i in range(3)))
            d2 = ((qq - X) ** 2).sum(1)
            order = np.lexsort((d2, rep))
            got = n > 0
            pts, n = pts[got], n[got]
            best = order[np.cumsum(n) - n]  # the nearest triangle of each point
            tb, wb, xb = tt[best], where[best], X[best]
            pn = np.where((wb == 6)[:, None], self.N[tb],
                          np.where((wb < 3)[:, None], self.VN[self.W[tb, np.minimum(wb, 2)]],
                                   self.EN[self.edge[tb, np.clip(wb - 3, 0, 2)]]))
            d = np.sqrt(d2[best])
            sd = np.where(np.einsum("ij,ij->i", Q[pts] - xb, pn) < 0, -d, d)
            far = d > self.reach  # in the cell, but not within reach: no exact answer
            out[pts] = np.where(far, np.inf, sd)
            foot[pts] = np.where(far[:, None], np.nan, xb)
        return out, foot


def _run_thickness(fld: np.ndarray, level: float, c: float, ax: int) -> dict:
    """Along grid axis `ax`, for every sample above the level: the run of such samples it belongs
    to, as marching cubes will mesh it. `t`: its length, (n − 1) cells plus the two interpolated
    ends `e_lo` and `e_hi` (inf where there is no run, or it reaches the border of the grid);
    `lo`, `hi`: the indices of the samples just before and just after the run; `first`, `last`:
    the values of its end samples. All in `fld`'s own layout."""
    a = np.moveaxis(fld, ax, -1)
    above = a > level
    size = a.shape[-1]
    idx = np.arange(size)
    lo = np.maximum.accumulate(np.where(above, -1, idx), axis=-1)
    hi = np.minimum.accumulate(np.where(above, size, idx)[..., ::-1], axis=-1)[..., ::-1]
    ok = above & (lo >= 0) & (hi < size)
    lo, hi = np.clip(lo, 0, size - 1), np.clip(hi, 0, size - 1)
    first = np.take_along_axis(a, np.clip(lo + 1, 0, size - 1), -1)
    last = np.take_along_axis(a, np.clip(hi - 1, 0, size - 1), -1)
    with np.errstate(divide="ignore", invalid="ignore"):
        e_lo = c * (first - level) / (first - np.take_along_axis(a, lo, -1))
        e_hi = c * (last - level) / (last - np.take_along_axis(a, hi, -1))
        t = np.where(ok, c * (hi - lo - 2) + e_lo + e_hi, np.inf)
    return {k: np.moveaxis(v, -1, ax) for k, v in
            (("t", t), ("lo", lo), ("hi", hi), ("e_lo", e_lo), ("e_hi", e_hi), ("first", first), ("last", last))}


def _repair_sheets(field: np.ndarray, cap: np.ndarray | None, level: float, c: float, solid: np.ndarray,
                   t_min: float, rounds: int = 4) -> tuple[np.ndarray, int]:
    """Give sheets of the implicit solid {min(field, cap) > level} that are thinner than `t_min`
    the thickness of the voxels they came from. Returns (the field to mesh, samples changed).

    Marching cubes puts the surface between a sample above the level and one below it, at the
    point where the linear interpolation crosses the level. A layer of the design that holds only
    one or two samples across (a single voxel layer of a thin wall) and whose blurred value is
    only just above the level therefore becomes a sheet a few hundredths of a millimetre thick,
    although the voxels it came from are a whole layer of solid material (judge-pass log #42: a
    12 × 20 mm sheet 0.1 mm thick in an enclosure's 2 mm wall, where one 1.5 mm voxel layer was
    left and the level that preserves the volume, 0.686, was just under the layer's blurred peak,
    0.70).

    The thickness is measured on the field, before meshing: along each grid axis the run of
    samples above the level through a sample is t_x, t_y, t_z long (`_run_thickness`), and a flat
    sheet of thickness T with unit normal n has t_a = T / |n_a|, so T = (Σ t_a⁻²)^(−½) whatever
    its direction. A sample with T < `t_min` where the design is solid (`solid`: the optimiser's
    voxel, or the continuation of the design up to an exact surface) is set to 1 in the
    *design's* field: the design is decidedly there, so the level no longer decides how much of
    the voxel is left. If the sheet is still too thin, the samples just beyond the ends of its
    short runs are set to 1 as well, where the design is solid there too (the blur had put them
    under the level). Nothing else is touched:

    - the exact surfaces limit the field afterwards (`cap`), so the part's own faces and bores
      stay exactly where they are and nothing can grow past them; a wall of the original part
      that is itself thinner than `t_min` stays as it is;
    - a sample is only ever raised, to 1, and only where the design is solid: the sheet gets at
      most the thickness of its own voxels, and no value is left close to the level (which is
      what makes paper-thin sheets in the first place);
    - a thin sheet where the design is *not* solid (the grey fringe) is left alone. It is
      measured on the finished mesh like every other wall (`thin_sheets`) and reported.

    A field without such a sample is returned unchanged (the same array)."""
    out = field
    for _ in range(rounds):
        fld = out if cap is None else np.minimum(out, cap)
        runs = [_run_thickness(fld, level, c, ax) for ax in range(3)]
        with np.errstate(divide="ignore"):
            inv2 = sum(1.0 / (r["t"] * r["t"]) for r in runs)
        idx = np.nonzero((inv2 > 1.0 / (t_min * t_min)) & solid)
        if not len(idx[0]):
            break
        new = out.copy()
        done = out[idx] >= 1.0  # already decidedly there, and still too thin
        new[idx] = 1.0
        if done.any():
            sub = tuple(i[done] for i in idx)
            for ax, r in enumerate(runs):
                short = r["t"][sub] < 2.0 * t_min  # the runs that make this sample thin
                for end in ("lo", "hi"):
                    cell = tuple(r[end][sub][short] if d == ax else i[short] for d, i in enumerate(sub))
                    cell = tuple(i[solid[cell]] for i in cell)
                    new[cell] = 1.0
        if np.array_equal(new, out):
            break
        out = new
    return out, (0 if out is field else int((out != field).sum()))


def _through(tess: tuple, O: np.ndarray, D: np.ndarray, chunk: int = 2_000_000) -> np.ndarray:
    """How thick a closed triangle mesh `tess` = (P, I) is along the line through each point O in direction
    D (unit): from the first place the line leaves it behind O to the first place it leaves it ahead.
    inf where the line doesn't pass through it on both sides. For a handful of lines: every pair is tried."""
    Pp, Ip = np.asarray(tess[0], np.float64), np.asarray(tess[1], np.int64)
    A = Pp[Ip[:, 0]]
    e1, e2 = Pp[Ip[:, 1]] - A, Pp[Ip[:, 2]] - A
    out = np.full(len(O), np.inf)
    step = max(1, chunk // max(len(Ip), 1))
    for s in range(0, len(O), step):
        o, d = O[s:s + step][:, None, :], D[s:s + step][:, None, :]
        h = np.cross(d, e2[None])
        det = (h * e1[None]).sum(-1)
        ok = np.abs(det) > 1e-14
        f = 1.0 / np.where(ok, det, 1.0)
        sv = o - A[None]
        u = f * (sv * h).sum(-1)
        q = np.cross(sv, e1[None])
        v = f * (np.broadcast_to(d, q.shape) * q).sum(-1)
        t = f * (q * e2[None]).sum(-1)
        hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)
        ahead = np.where(hit & (t > 1e-6), t, np.inf).min(axis=1)
        behind = np.where(hit & (t <= 1e-6), -t, np.inf).min(axis=1)
        out[s:s + step] = ahead + np.maximum(behind, 0.0)
    return out


def thin_sheets(P: np.ndarray, I: np.ndarray, limit: float, part: tuple | None = None,
                angle_deg: float = 30.0, chunk: int = 20_000, mask: bool = False) -> dict:
    """Walls of a closed, outward-oriented triangle mesh that are thinner than `limit`, measured
    on **every** triangle (the sampled `engine.wall_thickness` casts a few hundred rays).

    From each triangle's centroid a ray goes in along the inward normal; the first triangle it
    leaves the solid through, if that is within `limit`, is the other side of the wall there. It
    counts as a *wall* (a sheet) when the two sides are within `angle_deg` of parallel. Where
    they are not, the place is an edge: any solid with an edge sharper than 90° measures as thin
    as you like next to that edge, and a sharp edge is not a thin wall. `part` is the original
    part's own closed surface (P, I): where the part itself, measured along the same line, is
    thinner than `limit`, the design could not be thicker; those walls are counted apart.

    Returns {limit_mm, surface_mm2, area_mm2, min_mm, triangles, own_area_mm2, own_min_mm,
    edge_area_mm2}: the mesh's whole area, area and thinnest reading of the thin walls, of the
    part's own thin walls, and the area next to sharp edges that reads under the limit. With `mask`, also `mask`: the thin-wall triangles
    (both sides of each wall)."""
    from scipy.spatial import cKDTree

    P = np.asarray(P, np.float64)
    A, B, C = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]
    e1, e2 = B - A, C - A
    cr = np.cross(e1, e2)
    a2 = np.linalg.norm(cr, axis=1)
    live = a2 > 1e-12
    N = cr / np.where(live, a2, 1.0)[:, None]
    cen = (A + B + C) / 3.0
    reach = float(np.sqrt(np.maximum(np.maximum(((A - cen) ** 2).sum(1), ((B - cen) ** 2).sum(1)),
                                     ((C - cen) ** 2).sum(1)).max())) if len(I) else 0.0
    eps = 1e-4
    O = cen - N * eps
    D = -N
    tree = cKDTree(cen)
    dist = np.full(len(I), np.inf)
    hit = np.full(len(I), -1, np.int64)
    todo = np.flatnonzero(live)
    for s in range(0, len(todo), chunk):
        rows = todo[s:s + chunk]
        near = cKDTree(O[rows] + D[rows] * (0.5 * limit)).sparse_distance_matrix(tree, 0.5 * limit + reach,
                                                                                output_type="ndarray")
        i, j = rows[near["i"]], near["j"]
        keep = live[j] & ((N[i] * N[j]).sum(1) < 0)  # a ray can only leave the solid through a face that faces away
        i, j = i[keep], j[keep]
        # Möller–Trumbore, one row per (ray, triangle) pair
        d, o = D[i], O[i]
        h = np.cross(d, e2[j])
        det = (e1[j] * h).sum(1)
        okd = np.abs(det) > 1e-14
        f = 1.0 / np.where(okd, det, 1.0)
        sv = o - A[j]
        u = f * (sv * h).sum(1)
        q = np.cross(sv, e1[j])
        v = f * (d * q).sum(1)
        t = f * (e2[j] * q).sum(1)
        good = okd & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-3) & (t + eps < limit)
        i, j, t = i[good], j[good], t[good]
        order = np.lexsort((t, i))
        i, j, t = i[order], j[order], t[order]
        firsts = np.ones(len(i), bool)
        firsts[1:] = i[1:] != i[:-1]
        dist[i[firsts]] = t[firsts] + eps  # from the surface itself, not from the ray's start just inside it
        hit[i[firsts]] = j[firsts]
    area = 0.5 * a2
    got = hit >= 0
    partner = np.maximum(hit, 0)
    wall = got & ((N * N[partner]).sum(1) < -np.cos(np.radians(angle_deg)))
    mine = np.zeros(len(I), bool)
    if part is not None and wall.any():
        w = np.flatnonzero(wall)
        mine[w] = _through(part, cen[w] - N[w] * (0.5 * dist[w, None]), D[w]) < limit  # through the middle of the wall
    thin, own = wall & ~mine, wall & mine
    out = {"limit_mm": float(limit), "surface_mm2": float(area.sum()), "area_mm2": float(area[thin].sum()),
           "min_mm": float(dist[thin].min()) if thin.any() else None, "triangles": int(thin.sum()),
           "own_area_mm2": float(area[own].sum()), "own_min_mm": float(dist[own].min()) if own.any() else None,
           "edge_area_mm2": float(area[got & ~wall].sum())}
    if mask:
        both = thin.copy()
        both[hit[thin]] = True
        out["mask"] = both
    return out


def reconstruct(problem: Problem, rho: np.ndarray, holes: list[dict] | None = None, boundary: dict | None = None,
                upsample: int | None = None, smooth_iters: int = 8, wall_samples: int = 400, coarsen: int = 1,
                min_sheet_mm: float | None = MIN_SHEET_MM, level_guard: float = 0.0) -> dict:
    """Mesh the density field `rho` (nx, ny, nz). Returns {P, I, checks, report, …} with P in mm
    in the part's coordinates.

    Voxels can only place a surface to about half a cell, and blurring rounds every edge. Where
    the design reaches a surface that is known exactly, that surface is therefore cut back in
    exactly — in the *implicit* field, before meshing, so no mesh-mesh boolean is ever needed:
    the density is first extended across the known surface, blurred, and then limited by a
    linear ramp in the signed distance to that surface (min of two fields = intersection of
    two solids; marching cubes interpolates a linear ramp exactly).

    - `holes` (`PartProblem.holes`: bores with origin, axis, radius and extent along the axis):
      the exact cylinder is removed and wall vertices are snapped to the true radius.
    - `boundary` (`PartProblem.boundary()`): the limit of the design domain. `{"kind": "part",
      points, normals, inside}` — dense samples of the original part's surface with outward
      normals, plus its voxel mask — keeps the original faces flat and its edges sharp;
      `{"kind": "box", min, max}` does the same for a bounding-box domain.

    `coarsen` = k > 1 meshes the same design on cells k voxels wide (the cleaned density is
    block-averaged first): a much lighter mesh of the same shape, with the same exact surfaces,
    for the verification's tetrahedral mesh when the fine surface can't be re-meshed.

    `min_sheet_mm`: sheets of the design thinner than this are given the thickness of their
    voxels before meshing (`_repair_sheets`), and the walls of the finished mesh are measured on
    every triangle (`thin_sheets`, in `checks["thin_walls"]`). None switches both off.

    `level_guard`: a sample of the field that is almost exactly at the iso level makes marching
    cubes put vertices almost on top of that sample, and triangles a few micrometres across
    that the later steps can turn inside out (an enclosure's corner post leaves a slot thinner
    than a cell beside the wall; one sample in it sat 0.005 under the level). With a guard g,
    samples within g of the level are moved to g from it, on their own side, before meshing. It
    is 0 on the first attempt, so a mesh that passes is exactly what it was without it; if that
    mesh still cuts through itself with every vertex back where marching cubes put it, the
    whole reconstruction is done once more with `LEVEL_GUARD`, and `checks["level_guard"]`
    says so. The exact surfaces move by at most g × 2 cells × the ramp's slope = 0.04 cell
    there, and the mesh is measured against the original part afterwards as always."""
    args = dict(holes=holes, boundary=boundary, upsample=upsample, smooth_iters=smooth_iters,
                wall_samples=wall_samples, coarsen=coarsen, min_sheet_mm=min_sheet_mm)
    from scipy import ndimage
    from skimage.measure import marching_cubes

    h = problem.h
    rho = np.asarray(rho, dtype=np.float64)
    clean, report = clean_density(problem, rho)
    target = report["voxel_volume_mm3"]
    origin = np.asarray(problem.origin, float)
    grid_shape = np.array(problem.shape)
    if coarsen > 1:  # the same design on cells `coarsen` voxels wide
        clean = _block_mean(clean, coarsen)
        h = h * coarsen
        grid_shape = np.array(clean.shape)
        upsample = upsample or 1
        if (boundary or {}).get("kind") == "part":
            boundary = {**boundary, "inside": _block_mean(np.asarray(boundary["inside"], float), coarsen) >= 0.5}
    f = int(upsample or (2 if clean.size <= 400_000 else 1))
    c = h / f  # fine cell
    bores, lost = [], []
    filled = clean
    if holes:  # fill each bore over its own length so the blurred wall is smooth, not a staircase
        filled = clean.copy()
        g = np.stack(np.meshgrid(*[np.arange(n) for n in clean.shape], indexing="ij"), axis=-1)
        C = (g + 0.5) * h + origin
        for b in holes:
            radial, s = _hole_coords(b, C)
            along = (s >= b["extent"][0]) & (s <= b["extent"][1])
            ring = along & (radial >= b["radius"]) & (radial < b["radius"] + 1.5 * h)
            if not ring.any() or (clean[ring] > 0.5).mean() < 0.5:
                lost.append(b)  # the material around this hole is not part of the design any more
                continue
            if b.get("full", True):
                bores.append(b)
                filled[along & (radial < b["radius"] + 0.87 * h)] = 1.0
    report["holes"] = {"total": len(holes or []), "kept": len(holes or []) - len(lost),
                       "lost": [int(b.get("id", -1)) for b in lost]}

    kind = (boundary or {}).get("kind")
    if kind == "box":  # continue the design through the box faces; they are cut back exactly below
        field = np.pad(filled, PAD, mode="edge")
    elif kind == "part":  # continue it through the part's own surface, layer by layer
        field = np.pad(filled, PAD)
        known = np.pad(np.asarray(boundary["inside"], bool), PAD)
        for _ in range(PAD + 1):
            num = ndimage.uniform_filter(field * known, size=3, mode="constant")
            den = ndimage.uniform_filter(known.astype(float), size=3, mode="constant")
            new = ~known & (den > 1e-9)
            field[new] = num[new] / den[new]
            known |= new
    else:
        field = np.pad(filled, PAD)

    def fine(a: np.ndarray) -> np.ndarray:
        return a.repeat(f, axis=0).repeat(f, axis=1).repeat(f, axis=2) if f > 1 else a

    # where the design is solid: the optimiser's voxels, the bores filled above and the continuation past the exact surfaces
    solid_f = fine(field > 0.5)
    field = ndimage.gaussian_filter(fine(field), sigma=0.5 * f, mode="nearest" if kind == "box" else "constant")
    f_origin = origin - PAD * h + 0.5 * c  # world position of fine cell (0, 0, 0)'s centre

    # ramp: (signed distance into the allowed side) / 2c near every exact surface, +inf where
    # nothing limits the field, −inf where no material may be at all
    ramp = None
    surf = None
    if kind == "part":
        ins = fine(np.pad(np.asarray(boundary["inside"], bool), PAD))
        ramp = np.where(ins, np.inf, -np.inf)
        band = fine(ndimage.binary_dilation(np.pad(boundary["inside"], PAD), iterations=2)
                    & ~ndimage.binary_erosion(np.pad(boundary["inside"], PAD), iterations=2, border_value=1))
        idx = np.argwhere(band)
        pts = idx * c + f_origin
        surf = PartSurface(boundary, reach=3 * c)
        sd = surf.signed(pts)  # > 0 outside; exact, also just past the part's sharp edges
        ok = np.abs(sd) < 3 * c  # further away the ramp is saturated: the voxel mask's ±inf stands
        ii = idx[ok]
        ramp[ii[:, 0], ii[:, 1], ii[:, 2]] = -sd[ok] / (2 * c)
    elif kind == "box":
        lo_bx, hi_bx = np.asarray(boundary["min"], float), np.asarray(boundary["max"], float)
        axes = [np.arange(n) * c + f_origin[i] for i, n in enumerate(field.shape)]
        sd = np.maximum.reduce(np.meshgrid(*[np.maximum(lo_bx[i] - axes[i], axes[i] - hi_bx[i]) for i in range(3)],
                                           indexing="ij"))
        ramp = -sd / (2 * c)
    if bores:
        if ramp is None:
            ramp = np.full(field.shape, np.inf)
        for b in bores:
            # only the fine cells near this bore
            ax = np.asarray(b["axis"], float)
            o = np.asarray(b["origin"], float)
            ends = np.stack([o + ax * (b["extent"][0] - 2 * h), o + ax * (b["extent"][1] + 2 * h)])
            pad = b["radius"] + 3 * c
            lo = np.clip(np.floor((ends.min(axis=0) - pad - f_origin) / c).astype(int), 0, np.array(field.shape))
            hi = np.clip(np.ceil((ends.max(axis=0) + pad - f_origin) / c).astype(int) + 1, 0, np.array(field.shape))
            if (hi <= lo).any():
                continue
            g = np.stack(np.meshgrid(*[np.arange(lo[i], hi[i]) for i in range(3)], indexing="ij"), axis=-1)
            radial, s = _hole_coords(b, g * c + f_origin)
            d = (radial - b["radius"]) / (2 * c)
            near = (s >= b["extent"][0] - 2 * h) & (s <= b["extent"][1] + 2 * h) & (radial < b["radius"] + 3 * c)
            sl = tuple(slice(lo[i], hi[i]) for i in range(3))
            # min = intersection: the analytic cylinder is the tighter limit on the bore wall (the
            # tessellated one is an inscribed polygon, a hair smaller)
            ramp[sl] = np.where(near, np.minimum(ramp[sl], d), ramp[sl])

    sheets = {"samples": 0}

    def surface(level: float):
        cap = None if ramp is None else np.clip(level + ramp, 0.0, 1.0)
        design = field
        if min_sheet_mm:
            design, sheets["samples"] = _repair_sheets(field, cap, level, c, solid_f, float(min_sheet_mm))
        fld = design if cap is None else np.minimum(design, cap)
        if level_guard:
            d = fld - level
            near = np.abs(d) < level_guard
            if near.any():
                fld = np.where(near, level + np.where(d > 0, level_guard, -level_guard), fld)
        with warnings.catch_warnings():  # scikit-image 0.26 trips a NumPy 2.5 deprecation internally
            warnings.simplefilter("ignore", DeprecationWarning)
            v, t, _, _ = marching_cubes(fld, level=level, spacing=(c,) * 3, allow_degenerate=False)
        return v, t, abs(mesh_signed_volume(v, t))

    # Bisect the iso level on the *mesh* volume (it falls monotonically as the level rises).
    # Counting cells above the level is not enough: a blurred flat face has no sample near 0.5,
    # so the count doesn't move while the surface does.
    lo_i, hi_i = 0.15, 0.85
    verts, faces, vol_i = surface(0.5)
    iso = 0.5
    for _ in range(9):
        if abs(vol_i / target - 1) < 0.002:
            break
        if vol_i > target:
            lo_i = iso
        else:
            hi_i = iso
        iso = 0.5 * (lo_i + hi_i)
        verts, faces, vol_i = surface(iso)
    P = verts.astype(np.float64) + f_origin
    I = faces.astype(np.int64)
    if mesh_signed_volume(P, I) < 0:
        I = I[:, [0, 2, 1]]
    P, I, shells = _largest_shell(P, I)

    def snap(X: np.ndarray, tol: float) -> tuple[np.ndarray, int]:
        """Put vertices lying on a bore wall exactly on its cylinder."""
        n = 0
        for b in bores:
            o, ax = np.asarray(b["origin"], float), np.asarray(b["axis"], float)
            d = X - o
            s = d @ ax
            rad = d - s[:, None] * ax
            r = np.linalg.norm(rad, axis=1)
            on = (np.abs(r - b["radius"]) < tol) & (s > b["extent"][0] - 2 * h) & (s < b["extent"][1] + 2 * h) & (r > 1e-9)
            X[on] = o + s[on, None] * ax + rad[on] * (b["radius"] / r[on])[:, None]
            n += int(on.sum())
        return X, n

    wall = np.zeros(len(P), bool)
    raw = P  # exactly where marching cubes put the vertices
    if bores:
        P, _ = snap(raw.copy(), 0.5 * c)
        wall = np.abs(P - raw).sum(axis=1) > 0
    exact = wall.copy()  # vertices that already lie on an exactly known surface: not smoothed
    sd_mc = foot_mc = sd_s = foot_s = sd_raw = foot_raw = None
    if kind == "part":
        sd_mc, foot_mc = surf.closest(P)
        exact |= np.abs(sd_mc) < 0.3 * c
    elif kind == "box":
        exact |= ((np.abs(P - lo_bx) < 0.3 * c) | (np.abs(P - hi_bx) < 0.3 * c)).any(axis=1)
    mc = P  # the same with the bore walls on their cylinders
    S = taubin(mc, I, smooth_iters)
    S[exact] = mc[exact]
    if kind == "part":  # the smoothed vertices have moved since they were measured
        sd_s, foot_s = sd_mc.copy(), foot_mc.copy()
        sd_s[~exact], foot_s[~exact] = surf.closest(S[~exact])
        sd_raw, foot_raw = sd_mc.copy(), foot_mc.copy()  # and so have the bore-wall ones, if they go back
        if wall.any():
            sd_raw[wall], foot_raw[wall] = surf.closest(raw[wall])

    def place(held: np.ndarray) -> tuple[np.ndarray, dict | None]:
        """The final vertex positions: smoothed, with the exact vertices where they were made
        exact, except those in `held`, which are exactly where marching cubes put them."""
        X = np.where(held[:, None], raw, np.where(exact[:, None], mc, S))
        if kind != "part":
            return X, None
        # Marching cubes interpolates linearly between samples, and where the design's own field
        # (not the part's surface) decides the inner sample, a vertex on a shared face can land
        # up to ~0.2 cell outside it: put such vertices on the face. Then measure.
        sd = np.where(held, sd_raw, np.where(exact, sd_mc, sd_s))
        foot = np.where(held[:, None], foot_raw, np.where(exact[:, None], foot_mc, foot_s))
        far = ~np.isfinite(sd)  # more than 3 cells from the part's surface: its voxel says which side
        if far.any():
            v = np.floor((X[far] - origin) / h).astype(np.int64)
            ins = np.asarray(boundary["inside"], bool)
            inb = ((v >= 0) & (v < np.array(ins.shape))).all(axis=1)
            vin = np.zeros(len(v), bool)
            vin[inb] = ins[tuple(v[inb].T)]
            sd[far] = np.where(vin, -np.inf, np.inf)
        on = (sd > 0) & (sd < 0.5 * c)
        X[on] = foot[on]
        rep = np.minimum(sd, 3 * c)  # beyond 3 cells: reported as 3 cells (a lower bound)
        return X, {"before_mm": float(max(rep.max(), 0.0)), "moved_onto_part": int(on.sum()),
                   "after_mm": float(max(np.where(on, 0.0, rep).max(), 0.0))}

    # Two steps move vertices after marching cubes, and both can push the surface through
    # itself where features are only a few cells across. Smoothing moves the free vertices and
    # leaves the exact ones where they are (the enclosure's 2 mm walls at the draft grid: 46
    # crossings). Putting bore-wall vertices on their cylinder moves them up to half a cell (a
    # coupler's Ø2.5 set-screw holes at the draft grid: 9). Marching cubes' own surface had none
    # in either case. So the surface is tested, and the vertices of every edge and triangle that
    # cross go back to exactly where marching cubes put them, with their neighbours, until
    # nothing crosses; as a last resort every vertex does. A surface without a crossing is
    # unchanged.
    from .to_step import crossing_vertices, self_intersections

    def delivered(X: np.ndarray) -> np.ndarray:
        """The coordinates as they leave: 32-bit floats (the viewer, the stored result every
        download is made from, and the STL itself)."""
        return X.astype(np.float32).astype(np.float64)

    held = np.zeros(len(mc), bool)
    P, outside = place(held)
    # Smoothing also thins a sheet that is only a cell or two across (it pulls the free side
    # towards the pinned one). Where the smoothed surface has a wall under the limit, its vertices
    # and their neighbours go back to where marching cubes put them, if the wall is thicker there.
    part_tess = boundary["tess"] if kind == "part" else None  # the original part's own surface
    sheet_held = 0
    if min_sheet_mm and smooth_iters:
        scan = thin_sheets(delivered(P), I, float(min_sheet_mm), part=part_tess, mask=True)
        if scan["triangles"]:
            ring = np.zeros(len(mc), bool)
            ring[I[scan["mask"]].ravel()] = True
            ring[I[ring[I].any(axis=1)].ravel()] = True
            ring &= ~exact  # only vertices the smoothing moved (a bore-wall vertex stays on its cylinder)
            P2, outside2 = place(ring)
            again = thin_sheets(delivered(P2), I, float(min_sheet_mm), part=part_tess)
            if again["area_mm2"] < scan["area_mm2"]:
                held, P, outside = ring, P2, outside2
                sheet_held = int(ring.sum())
    for_walls = held.copy()  # left unsmoothed for a thin wall's sake, not to undo a crossing
    crossings, cuts_before = 0, None
    for attempt in range(UNCROSS_ROUNDS + 1):
        bad = crossing_vertices(delivered(P), I)
        if cuts_before is None:
            cuts_before = self_intersections(delivered(P), I) if len(bad) else 0
        if not len(bad):
            break
        if attempt == UNCROSS_ROUNDS:  # still crossing with every vertex put back: reported, and the result is refused
            crossings = self_intersections(delivered(P), I)
            break
        if attempt == UNCROSS_ROUNDS - 1:
            held[:] = True
        else:
            ring = np.zeros(len(mc), bool)
            ring[bad] = True
            ring[I[ring[I].any(axis=1)].ravel()] = True
            held |= ring
        P, outside = place(held)
    snapped = int((wall & ~held).sum())  # bore-wall vertices that are on their cylinder

    topo = mesh_topology(I, len(P))
    vol = mesh_signed_volume(P, I)
    lo_b = origin - h
    hi_b = origin + (grid_shape + 1) * h
    wt = wall_thickness(P.astype(np.float32), I, samples=wall_samples)
    thin = thin_sheets(delivered(P), I, float(min_sheet_mm), part=part_tess) if min_sheet_mm else None
    checks = {
        "watertight": topo["watertight"],
        "oriented": topo["oriented"],
        "shells": topo["shells"],
        "volume_mm3": float(vol),
        "positive_volume": bool(vol > 0),
        "voxel_volume_mm3": target,
        "volume_error_pct": float(100 * (vol / target - 1)),
        "volume_ok": bool(abs(vol / target - 1) <= VOLUME_TOL),
        "inside_domain": bool((P.min(axis=0) >= lo_b - 1e-9).all() and (P.max(axis=0) <= hi_b + 1e-9).all()),
        "min_wall_mm": None if wt is None else wt["min"],
        "wall_p05_mm": None if wt is None else wt["p05"],
        "wall_median_mm": None if wt is None else wt["median"],
        "iso_level": float(iso),
        "upsample": f,
        "cell_mm": float(c),
        "exact_holes": len(bores),
        "hole_vertices": snapped,
        "exact_boundary": kind or "none",
        "boundary_vertices": int((exact & ~wall).sum()),
        # how far the mesh reaches outside the original part (part domain only; 0 = nowhere)
        "outside_part_mm": None if outside is None else outside["after_mm"],
        "outside_part_before_mm": None if outside is None else outside["before_mm"],
        "moved_onto_part": None if outside is None else outside["moved_onto_part"],
        # places where the surface cuts through itself as delivered (edge through triangle, in the
        # 32-bit coordinates every download is made from; 0 = nowhere), how many the smoothing had
        # made (with putting bore walls on their cylinders), and how many vertices were left
        # unsmoothed, or off their cylinder, to undo them
        "self_intersections": int(crossings),
        "self_intersections_before": int(cuts_before or 0),
        "unsmoothed_vertices": int((held & ~exact & ~for_walls).sum()),
        "unsnapped_hole_vertices": int((held & wall).sum()),
        # samples of the field that the thin-sheet repair set to solid (`_repair_sheets`; 0 = the field was meshed as it was)
        "sheet_samples": int(sheets["samples"]),
        # vertices of thin walls left where marching cubes put them, because smoothing made the wall thinner
        "sheet_vertices_unsmoothed": sheet_held,
        "level_guard": float(level_guard),
        # every triangle of the delivered mesh measured: walls thinner than MIN_SHEET_MM (`thin_sheets`)
        "thin_walls": thin,
    }
    checks["ok"] = bool(checks["watertight"] and checks["oriented"] and checks["shells"] == 1
                        and checks["positive_volume"] and checks["volume_ok"] and checks["inside_domain"]
                        and checks["self_intersections"] == 0)
    report.update(shells)
    if crossings and not level_guard:  # see `level_guard` above: once more, with no sample almost at the level
        again = reconstruct(problem, rho, level_guard=LEVEL_GUARD, **args)
        if not again["checks"]["self_intersections"]:
            return again
    return {"P": P, "I": I, "checks": checks, "report": report, "vertices": int(len(P)), "triangles": int(len(I)),
            "bbox": {"min": P.min(axis=0).tolist(), "max": P.max(axis=0).tolist()}}


def mesh_payload(P: np.ndarray, I: np.ndarray) -> dict:
    """The mesh as base64 buffers for the viewer."""
    return {"positions": _b64(P.astype(np.float32)), "indices": _b64(I.astype(np.uint32)),
            "vertex_count": int(len(P)), "triangle_count": int(len(I))}


# ----------------------------------------------------------------------------- export
def stl_bytes(P: np.ndarray, I: np.ndarray, name: str = "FORGE generative mesh (not B-rep)") -> bytes:
    v = P[I].astype(np.float32)  # (T, 3, 3)
    n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20)
    rec = np.zeros(len(I), dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", 9), ("a", "<u2")]))
    rec["n"] = n
    rec["v"] = v.reshape(-1, 9)
    return name.encode("ascii", "replace")[:80].ljust(80, b" ") + struct.pack("<I", len(I)) + rec.tobytes()


def threemf_bytes(P: np.ndarray, I: np.ndarray, title: str = "FORGE generative mesh (not B-rep)") -> bytes:
    from xml.sax.saxutils import escape

    # the STL's own 32-bit coordinates, written with enough digits to come back bit for bit (9 significant
    # digits): with 5 decimals the rounding alone made 6 self-crossings on a generated enclosure where a
    # wall is pinched to zero thickness, while the STL had none (judge-pass log #52)
    verts = "".join(f'<vertex x="{x:.9g}" y="{y:.9g}" z="{z:.9g}"/>' for x, y, z in P.astype(np.float32).astype(np.float64).tolist())
    tris = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in I.tolist())
    model = ('<?xml version="1.0" encoding="UTF-8"?>'
             '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<metadata name="Title">{escape(title)}</metadata><metadata name="Application">FORGE</metadata>'
             f'<resources><object id="1" type="model"><mesh><vertices>{verts}</vertices>'
             f'<triangles>{tris}</triangles></mesh></object></resources><build><item objectid="1"/></build></model>')
    types = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
             '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
            '</Relationships>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", types)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)
    return buf.getvalue()


def read_threemf(data: bytes) -> tuple[np.ndarray, np.ndarray]:
    """Parse a 3MF's first mesh (used to verify our own exports)."""
    import re

    with zipfile.ZipFile(io.BytesIO(data)) as z:
        model = next(n for n in z.namelist() if n.endswith(".model"))
        body = z.read(model).decode()
    V = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', body), dtype=np.float64)
    T = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', body), dtype=np.int64)
    return V, T


__all__ = ["clean_density", "reconstruct", "taubin", "mesh_topology", "mesh_payload", "stl_bytes", "threemf_bytes",
           "read_threemf", "thin_sheets", "MIN_SHEET_MM", "LEVEL_GUARD"]
