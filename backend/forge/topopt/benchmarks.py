"""Textbook topology-optimisation problems on a plain box of voxels, used by the validation
tests, the benchmark script and the MBB evidence run.

Grid axes: x along the beam, y across its width, z vertical."""
from __future__ import annotations

import numpy as np

from .solver import LoadCase, Problem, node_coords


def _edge_weights(idx: np.ndarray, n: int) -> np.ndarray:
    """Consistent-load weights along a line of n elements: end nodes carry half."""
    return np.where((idx == 0) | (idx == n), 0.5, 1.0)


def cantilever(nx: int, ny: int, nz: int, h: float = 1.0, E: float = 1.0, nu: float = 0.3, force: float = 1.0,
               load: str = "bottom_edge", **kw) -> Problem:
    """Face x = 0 clamped. The load (−z, total `force`) acts on the free end: as a line along its
    bottom edge (the "top3d" cantilever), along its mid-height, or as a uniform traction on the
    whole end face (`load="face"`, the beam-theory case)."""
    shape = (nx, ny, nz)
    X = node_coords(shape, h)
    ijk = np.rint(X / h).astype(np.int64)
    fixed = np.zeros((len(X), 3), bool)
    fixed[ijk[:, 0] == 0] = True
    end = ijk[:, 0] == nx
    if load == "bottom_edge":
        sel = end & (ijk[:, 2] == 0)
        w = _edge_weights(ijk[sel, 1], ny)
    elif load == "mid_edge":
        if nz % 2:
            raise ValueError("mid_edge needs an even number of voxels in z")
        sel = end & (ijk[:, 2] == nz // 2)
        w = _edge_weights(ijk[sel, 1], ny)
    elif load == "face":
        sel = end
        w = _edge_weights(ijk[sel, 1], ny) * _edge_weights(ijk[sel, 2], nz)
    else:
        raise ValueError(load)
    nodes = np.flatnonzero(sel)
    forces = np.zeros((len(nodes), 3))
    forces[:, 2] = -force * w / w.sum()
    kw.setdefault("volfrac", 0.3)
    kw.setdefault("rmin", 1.5 * h)
    return Problem(shape=shape, h=h, E=E, nu=nu, fixed=fixed, loads=[LoadCase(nodes, forces)], **kw)


def mbb(nx: int, ny: int, nz: int, h: float = 1.0, E: float = 1.0, nu: float = 0.3, force: float = 1.0,
        roller: bool = True, **kw) -> Problem:
    """The full MBB beam: a line load (−z) across the width at the top centre, both bottom end
    edges held vertically and across the width. With `roller=True` (the textbook beam) the ends
    are free to slide along x — only one node is held in x, which removes the rigid translation
    without carrying any force — and with `roller=False` both edges are pinned in x as well,
    which turns the beam into a stiffer arch. nx must be even so the load sits on a node line.
    Both variants are mirror symmetric about the mid-plane x = L/2 and across the width."""
    if nx % 2:
        raise ValueError("nx must be even")
    shape = (nx, ny, nz)
    X = node_coords(shape, h)
    ijk = np.rint(X / h).astype(np.int64)
    fixed = np.zeros((len(X), 3), bool)
    left = (ijk[:, 0] == 0) & (ijk[:, 2] == 0)
    right = (ijk[:, 0] == nx) & (ijk[:, 2] == 0)
    fixed[left | right, 1:] = True
    if roller:
        fixed[int(np.flatnonzero(left)[ny // 2]), 0] = True
    else:
        fixed[left | right, 0] = True
    sel = (ijk[:, 0] == nx // 2) & (ijk[:, 2] == nz)
    nodes = np.flatnonzero(sel)
    w = _edge_weights(ijk[sel, 1], ny)
    forces = np.zeros((len(nodes), 3))
    forces[:, 2] = -force * w / w.sum()
    kw.setdefault("volfrac", 0.3)
    kw.setdefault("rmin", 1.5 * h)
    return Problem(shape=shape, h=h, E=E, nu=nu, fixed=fixed, loads=[LoadCase(nodes, forces)], **kw)
