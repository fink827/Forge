# Generative design: STEP export — measured

Regenerate with `cd backend && .venv/bin/python scripts/generative_step_evidence.py` (this file is its output).

A generative result is a triangle mesh. `GET /api/generative/{job}/export.step` turns it into a STEP file holding one solid body. **The solid is faceted**: planar faces that approximate the generated surface, not smooth NURBS. It is made by deterministic geometry code (`backend/forge/topopt/to_step.py`), not by AI:

1. the mesh's flat faces are found (exactly coplanar, connected triangles) and their planes kept;
2. the mesh is simplified by quadric-error edge collapse to about 6,000 triangles — closed and manifold throughout (link condition), no flipped triangles, and vertices of a flat face never leave its plane;
3. an OpenCascade solid is built on shared vertices and straight edges (no sewing): one planar face per triangle, and one planar face, with its holes, per flat face;
4. the STEP file is written, read back, and delivered only if every check below passes.

## Checks before delivery

| Check | Limit | Why this limit |
| --- | --- | --- |
| Solids in the re-read file | exactly 1, valid (BRepCheck), closed shell | it has to open as one body |
| Volume, re-read STEP vs the simplified mesh | < 0.001 % | the same polyhedron: both volumes are exact, so only round-off separates them |
| Volume, re-read STEP vs the result's `volume_mm3` | < 0.5 % | the faceting allowance FORGE's STL export of a B-rep part also uses |
| Distance between the faceted surface and the generated mesh, both ways | ≤ 0.5 × the mesh's median edge length | the median edge is half a voxel, which is how well a new free-form surface is known at all; the faceting stays within half of that |
| Facets passing through other facets | 0 | a solid may not cut through itself |

If the distance or self-intersection check fails, the simplification is redone (up to 3 tries in all), then the export is refused. A result that is only off in a few small places (a thin fin, which quadrics can't see) is redone once at the same size with those places left untouched; otherwise with twice the triangles. The distance is exact point-to-triangle distance: from every vertex of the generated mesh to the faceted surface, and from the faceted surface's vertices and a grid of points on its facets back to the generated mesh.

## The four bracket results at the default setting (6,000 triangles)

| Mesh | Triangles in | Triangles out | Faces in the STEP | of them whole flat faces | Max distance (mm) | Mean distance (mm) | Limit (mm) | Volume vs result | STEP vs simplified mesh | File | Time (wall / CPU) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `bracket_box` | 82,084 | 6,000 | 5,913 | 7 (94 triangles) | 0.105 | 0.0106 | 0.199 | 0.069 % | 8.3e-13 % | 6.28 MB | 13.4 s / 11.1 s |
| `bracket_part` | 130,100 | 6,000 | 5,459 | 14 (555 triangles) | 0.036 | 0.0010 | 0.125 | 0.003 % | 2.8e-12 % | 5.83 MB | 19.4 s / 16.8 s |
| `bracket_part_stress` | 147,828 | 6,000 | 5,529 | 14 (485 triangles) | 0.046 | 0.0018 | 0.125 | 0.011 % | 1.4e-12 % | 5.92 MB | 18.4 s / 17.1 s |
| `bracket_tip` | 83,156 | 6,000 | 5,861 | 3 (142 triangles) | 0.124 | 0.0136 | 0.197 | 0.135 % | 8.2e-12 % | 6.23 MB | 17.7 s / 13.0 s |

Every row: 1 solid, valid, closed shell, 0 self-intersections, delivered at the first attempt: yes.

"Max distance" is the larger of the two directions; "mean" is over the generated mesh's vertices. "Volume vs result" compares the re-read STEP with `checks.volume_mm3` of the run in `results.json`.

Where the time goes (seconds):

| Mesh | Find flat faces | Simplify | Measure distance | Self-intersection | Build solid | Write STEP | Read back and check |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `bracket_box` | 0.09 | 3.35 | 3.32 | 0.75 | 0.18 | 1.07 | 4.31 |
| `bracket_part` | 0.23 | 7.20 | 5.09 | 0.93 | 0.21 | 0.93 | 4.04 |
| `bracket_part_stress` | 0.22 | 6.09 | 5.10 | 0.69 | 0.19 | 0.92 | 4.44 |
| `bracket_tip` | 0.15 | 4.01 | 3.07 | 0.69 | 0.28 | 2.04 | 7.00 |

## Read by a second program

The same files read by gmsh, which ships its own build of the OpenCascade kernel (not the one that wrote them):

| Mesh | Volumes found | Faces | Volume (mm³) | vs FORGE's re-read |
| --- | --- | --- | --- | --- |
| `bracket_box` | 1 | 5,913 | 5357.390 | 4.4e-14 % |
| `bracket_part` | 1 | 5,459 | 5181.580 | 2.2e-14 % |
| `bracket_part_stress` | 1 | 5,529 | 5215.707 | 0.0e+00 % |
| `bracket_tip` | 1 | 5,861 | 5358.313 | 2.2e-14 % |

gmsh 4.15.2. Both readers are OpenCascade; no other CAD kernel has read these files (see Limits).

## Why 6,000 triangles

The same four meshes at other targets (max distance in mm, both ways / file size / CPU time):

| Target | `bracket_box` | `bracket_part` | `bracket_part_stress` | `bracket_tip` |
| --- | --- | --- | --- | --- |
| 3,000 | 0.105 / 6.3 MB / 22 s (2 tries, 6,000 triangles) | 0.066 / 2.8 MB / 14 s | 0.099 / 2.9 MB / 14 s | 0.124 / 6.2 MB / 18 s (2 tries, 6,000 triangles) |
| 6,000 | 0.105 / 6.3 MB / 11 s | 0.036 / 5.8 MB / 17 s | 0.046 / 5.9 MB / 17 s | 0.124 / 6.2 MB / 13 s |
| 12,000 | 0.068 / 12.8 MB / 20 s | 0.018 / 11.9 MB / 23 s | 0.025 / 12.2 MB / 24 s | 0.077 / 12.8 MB / 18 s |
| 24,000 | 0.028 / 25.7 MB / 34 s | 0.004 / 23.6 MB / 34 s | 0.009 / 24.2 MB / 34 s | 0.031 / 25.8 MB / 25 s |

The file grows by about 1 MB per 1,000 faces (each face is written as a plane, a loop and its lines). 6,000 keeps every one of these within its limit at the first try with a 6 MB file; below that a result can exceed the limit and is redone (the number of tries is shown).

## Limits, stated plainly

- **Faceted, not smooth.** Every face is a plane. Curved surfaces, including the round bores, are polygons in the STEP file; a CAD tool will not recognise a bore as a cylinder. Flat faces of the original part are single planar faces, with holes as inner loops.
- **Deviation.** The faceted surface is within the distances in the table of the generated mesh, which itself follows the voxels to about half a voxel. The STEP file is not more accurate than the mesh.
- **Size.** About 6 MB at the default; large for a part of this size, because a faceted solid has thousands of faces. FORGE's own STEP import (12 MB, 6,000 faces) is at its limit with these files.
- **Time.** The conversion runs on one core, so CPU time is the guide (wall time is longer when the machine is busy with other work, as it was here: 1-minute load average 11.3 on 8 cores). On the 2-vCPU server expect roughly two to three times the CPU times above; that is an estimate, not a measurement.
- **Readers.** The files were written by OpenCascade and read back by OpenCascade (FORGE's kernel, and gmsh's own build). They have not been opened in SolidWorks, Fusion, Onshape, NX or FreeCAD here. They use only the most common STEP entities (AP214 advanced B-rep: planes, lines, vertex points).
- **Not parametric.** It is a solid to measure, mate, section or cut in CAD, not a model to edit by parameters.

## Machine

```json
{
 "platform": "macOS-15.6.1-arm64-arm-64bit-Mach-O",
 "machine": "arm64",
 "python": "3.14.3",
 "cpus": 8,
 "load_average_1m": 11.3,
 "ocp": "7.9.3.1"
}
```
