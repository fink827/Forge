"""Density field → smooth, watertight, printable triangle mesh.

1. Clean-up on the voxels (ρ > 0.5): keep only the pieces connected to both a support and a
   load; pieces that aren't (islands) are removed and *reported* (count, volume), never hidden.
   Fully enclosed voids are filled and reported too — a cavity no tool or resin could leave.
2. Pad with void, upsample 2× and blur slightly, then marching cubes at the iso level that
   preserves the cleaned design's volume (bisection on the level, measured on the mesh).
3. Taubin λ/μ smoothing: removes the voxel staircase without the shrinkage of plain Laplacian
   smoothing.
4. Checks, all returned with the mesh: watertight and consistently oriented (every edge used
   exactly twice, once in each direction), one shell, positive volume, volume within 3 % of
   the cleaned voxel volume, bounding box inside the design domain + 1 voxel, measured minimum
   wall (ray cast).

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
VOLUME_TOL = 0.03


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


def reconstruct(problem: Problem, rho: np.ndarray, holes: list[dict] | None = None, boundary: dict | None = None,
                upsample: int | None = None, smooth_iters: int = 8, wall_samples: int = 400, coarsen: int = 1) -> dict:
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
    for the verification's tetrahedral mesh when the fine surface can't be re-meshed."""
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

    field = ndimage.gaussian_filter(fine(field), sigma=0.5 * f, mode="nearest" if kind == "box" else "constant")
    f_origin = origin - PAD * h + 0.5 * c  # world position of fine cell (0, 0, 0)'s centre

    # ramp: (signed distance into the allowed side) / 2c near every exact surface, +inf where
    # nothing limits the field, −inf where no material may be at all
    ramp = None
    tree = None
    if kind == "part":
        from scipy.spatial import cKDTree

        ins = fine(np.pad(np.asarray(boundary["inside"], bool), PAD))
        ramp = np.where(ins, np.inf, -np.inf)
        band = fine(ndimage.binary_dilation(np.pad(boundary["inside"], PAD), iterations=2)
                    & ~ndimage.binary_erosion(np.pad(boundary["inside"], PAD), iterations=2, border_value=1))
        idx = np.argwhere(band)
        pts = idx * c + f_origin
        tree = cKDTree(boundary["points"])
        dist, j = tree.query(pts, distance_upper_bound=3 * c)
        ok = np.isfinite(dist)
        sd = np.einsum("ij,ij->i", pts[ok] - boundary["points"][j[ok]], boundary["normals"][j[ok]])  # > 0 outside
        ii = idx[ok]
        ramp[ii[:, 0], ii[:, 1], ii[:, 2]] = -sd / (2 * c)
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

    def surface(level: float):
        fld = field if ramp is None else np.minimum(field, np.clip(level + ramp, 0.0, 1.0))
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
    if bores:
        before = P.copy()
        P, _ = snap(P, 0.5 * c)
        wall = np.abs(P - before).sum(axis=1) > 0
    exact = wall.copy()  # vertices that already lie on an exactly known surface: not smoothed
    if kind == "part":
        dist, j = tree.query(P, distance_upper_bound=1.5 * c)
        ok = np.isfinite(dist)
        sd = np.einsum("ij,ij->i", P[ok] - boundary["points"][j[ok]], boundary["normals"][j[ok]])
        exact[np.flatnonzero(ok)[np.abs(sd) < 0.3 * c]] = True
    elif kind == "box":
        exact |= ((np.abs(P - lo_bx) < 0.3 * c) | (np.abs(P - hi_bx) < 0.3 * c)).any(axis=1)
    S = taubin(P, I, smooth_iters)
    S[exact] = P[exact]
    P = S
    snapped = int(wall.sum())

    topo = mesh_topology(I, len(P))
    vol = mesh_signed_volume(P, I)
    lo_b = origin - h
    hi_b = origin + (grid_shape + 1) * h
    wt = wall_thickness(P.astype(np.float32), I, samples=wall_samples)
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
        "boundary_vertices": int(exact.sum()) - snapped,
    }
    checks["ok"] = bool(checks["watertight"] and checks["oriented"] and checks["shells"] == 1
                        and checks["positive_volume"] and checks["volume_ok"] and checks["inside_domain"])
    report.update(shells)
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

    verts = "".join(f'<vertex x="{x:.5f}" y="{y:.5f}" z="{z:.5f}"/>' for x, y, z in P.tolist())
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
           "read_threemf"]
