# Generative design: evidence

Produced by `backend/scripts/generative_evidence.py`; every number below is copied from `results.json`, which that script wrote from real runs on the machine named at the bottom. Nothing here is hand-edited.

## Textbook MBB beam (solver validation)

Unit modulus, ν = 0.3, unit load: a line load across the width at the top centre; both bottom end edges held vertically and across the width, free to slide along the beam (one node held in x). Volume fraction 0.3, filter radius 1.5 voxels, p = 3, β = 1→2→4→8.

![MBB beam](mbb.png)

| | |
|---|---|
| Grid | 120×20×40 = 96,000 voxels, 312,540 dofs |
| Run | 100 iterations, 154.0 s (mg-cg), stopped at the iteration cap |
| Compliance | 1.675 — 0.061 × the same material spread uniformly, 2.26 × the solid beam |
| Volume fraction | 0.3000 (target 0.3) |
| Mirror symmetry of the density | 1.6e-03 along the beam, 1.5e-03 across it |
| Grey level | 0.018 (0 = black and white) |
| Reconstructed mesh | 187,312 triangles, watertight: True, volume +0.05 % vs voxels |

## L-bracket, free to grow in its bounding box

Bolted to a wall through its two upright holes (fully fixed bore walls); 49.05 N (5 kg) pushing down on the whole shelf. PLA.

Target: 60 % of the original mass; design space: bounding box; minimum member 2.0 mm; 98,838 voxels of 0.80 mm.

![L-bracket, free to grow in its bounding box](bracket_box.png)

| | Original part | Generated |
|---|---|---|
| Mass | 11.08 g | **6.65 g (−40.0 %)** |
| Safety factor (p99 von Mises vs 50 MPa) | 5.34 | **21.73** |
| von Mises, 99th percentile | 9.36 MPa | 2.30 MPa |
| von Mises, peak | 37.6 MPa | 19.0 MPa |
| Max deflection | 1.215 mm | 0.05453 mm |
| Stiffness (same load, max deflection) | 1 | **× 22.3** |

- Verification: independent FEA: gmsh tetrahedra, 10-node quadratic elements; 33,727 elements, 182,226 dofs; reactions balance the load to 3e-13; mapped load area 82 % and fixed area 94 % of the originals.
- The optimiser's own voxel model predicted a max deflection of 0.06186 mm (-11.9 % in the independent FEA).
- Mesh: 82,084 triangles, watertight, 1 shell, volume +0.04 % vs the voxels, thinnest wall 1.27 mm (ray cast), 4 exact bores.
- Run: 105 iterations (iteration cap); 225 s optimise + 2 s mesh + 33 s verify = 260 s.
- Note: The optimiser stopped at its iteration cap (105); the design was still changing slightly (largest density change 0.066).
- Note: New material covers 18 % of a loaded face; the full load is applied to the rest of that face.

Files: `bracket_box.png`, `bracket_box.3mf`, `bracket_box.stl`

## L-bracket, material removed from the part only

Bolted to a wall through its two upright holes (fully fixed bore walls); 49.05 N (5 kg) pushing down on the whole shelf. PLA.

Target: 60 % of the original mass; design space: the part itself; minimum member 2.0 mm; 71,680 voxels of 0.50 mm.

![L-bracket, material removed from the part only](bracket_part.png)

| | Original part | Generated |
|---|---|---|
| Mass | 11.08 g | **6.42 g (−42.0 %)** |
| Safety factor (p99 von Mises vs 50 MPa) | 5.34 | **3.77** |
| von Mises, 99th percentile | 9.36 MPa | 13.25 MPa |
| von Mises, peak | 37.6 MPa | 137.2 MPa |
| Max deflection | 1.215 mm | 1.405 mm |
| Stiffness (same load, max deflection) | 1 | **× 0.864** |

- Verification: independent FEA: gmsh tetrahedra, 10-node quadratic elements; 46,450 elements, 231,330 dofs; reactions balance the load to 4e-12; mapped load area 99 % and fixed area 47 % of the originals.
- The optimiser's own voxel model predicted a max deflection of 1.437 mm (-2.2 % in the independent FEA).
- Mesh: 130,100 triangles, watertight, 1 shell, volume -0.15 % vs the voxels, thinnest wall 0.52 mm (ray cast), 3 exact bores.
- Run: 105 iterations (iteration cap); 138 s optimise + 4 s mesh + 34 s verify = 176 s.
- Note: 1 unconnected piece of the optimised design (0.20 g) carried no load and was removed.
- Note: 1 of the part's 4 holes is no longer in the design: the optimiser left the material around it unconnected. Raise the mass target if that hole is needed.
- Note: Thinnest measured wall: 0.52 mm — under two 0.4 mm nozzle lines. Raise the minimum member size for FDM.
- Note: The optimiser stopped at its iteration cap (105); the design was still changing slightly (largest density change 0.033).

Files: `bracket_part.png`, `bracket_part.3mf`, `bracket_part.stl`

## L-bracket, load on the tip, bounding box

Bolted to a wall through its two upright holes (fully fixed bore walls); 49.05 N (5 kg) pulling down on the end face of the shelf (the tip). PLA.

Target: 60 % of the original mass; design space: bounding box; minimum member 2.0 mm; 98,838 voxels of 0.80 mm.

![L-bracket, load on the tip, bounding box](bracket_tip.png)

| | Original part | Generated |
|---|---|---|
| Mass | 11.08 g | **6.65 g (−39.9 %)** |
| Safety factor (p99 von Mises vs 50 MPa) | 2.93 | **15.20** |
| von Mises, 99th percentile | 17.05 MPa | 3.29 MPa |
| von Mises, peak | 67.1 MPa | 14.0 MPa |
| Max deflection | 2.551 mm | 0.0808 mm |
| Stiffness (same load, max deflection) | 1 | **× 31.6** |

- Verification: independent FEA: gmsh tetrahedra, 10-node quadratic elements; 35,429 elements, 190,281 dofs; reactions balance the load to 3e-13; mapped load area 92 % and fixed area 95 % of the originals.
- The optimiser's own voxel model predicted a max deflection of 0.08942 mm (-9.6 % in the independent FEA).
- Mesh: 83,156 triangles, watertight, 1 shell, volume +0.13 % vs the voxels, thinnest wall 1.10 mm (ray cast), 4 exact bores.
- Run: 105 iterations (iteration cap); 222 s optimise + 2 s mesh + 32 s verify = 256 s.
- Note: The optimiser stopped at its iteration cap (105); the design was still changing slightly (largest density change 0.038).

Files: `bracket_tip.png`, `bracket_tip.3mf`, `bracket_tip.stl`

## NEMA 17 motor-mount plate

80 × 60 × 5 mm plate, 22 mm pilot hole and a 31 mm NEMA 17 pattern. Bolted at its four M4 corner holes; on the four M3 motor holes a 60 N side load in the plate's plane (belt tension) plus the motor's 3.5 N weight normal to the plate. PLA.

Target: 50 % of the original mass; design space: the part itself; minimum member 2.0 mm; 127,764 voxels of 0.55 mm.

![NEMA 17 motor-mount plate](plate.png)

| | Original part | Generated |
|---|---|---|
| Mass | 26.73 g | **13.36 g (−50.0 %)** |
| Safety factor (p99 von Mises vs 50 MPa) | 144.40 | **114.59** |
| von Mises, 99th percentile | 0.35 MPa | 0.44 MPa |
| von Mises, peak | 0.9 MPa | 1.6 MPa |
| Max deflection | 0.003317 mm | 0.004503 mm |
| Stiffness (same load, max deflection) | 1 | **× 0.737** |

- Verification: independent FEA: gmsh tetrahedra, 10-node quadratic elements; 37,939 elements, 202,869 dofs; reactions balance the load to 1e-13; mapped load area 97 % and fixed area 96 % of the originals.
- The optimiser's own voxel model predicted a max deflection of 0.004516 mm (-0.3 % in the independent FEA).
- Mesh: 246,020 triangles, watertight, 1 shell, volume -0.04 % vs the voxels, thinnest wall 0.69 mm (ray cast), 9 exact bores.
- Run: 105 iterations (iteration cap); 262 s optimise + 6 s mesh + 48 s verify = 316 s.
- Note: Thinnest measured wall: 0.69 mm — under two 0.4 mm nozzle lines. Raise the minimum member size for FDM.
- Note: The optimiser stopped at its iteration cap (105); the design was still changing slightly (largest density change 0.035).

Files: `plate.png`, `plate.3mf`

## Designed for the printer: the overhang rule

The same bracket and load as above (bounding-box design space, 60 % mass), printed with its wall face on the bed so the layers stack along +x. Left: no print rule, overhangs only measured. Right: the 45° overhang rule (Langelaar's additive-manufacturing filter) is part of the optimisation, so every voxel has to rest on material in the layer below. The material kept around supports, loads and holes is exempt from the rule.

| No print rule | With the overhang rule |
|---|---|
| ![no print rule](print_free.png) | ![with the overhang rule](print_ready.png) |

| | No print rule | With the overhang rule |
|---|---|---|
| Solid voxels with nothing below them (kept regions excluded) | 87 of 10,559 | **0 of 10,482** |
| Kept (exempt) voxels with nothing below them | 79 | 79 |
| Mesh area facing down within 40° of horizontal, off the bed | 180 mm² (3.5 % of the surface) | **113 mm² (2.2 %)** |
| Bed contact | 75 mm² | 69 mm² |
| Mass | 6.65 g | 6.64 g |
| Verified max deflection | 0.05453 mm | 0.05733 mm |
| Verified safety factor (p99) | 21.73 | 21.54 |
| Stiffness vs the original part | × 22.3 | × 21.2 |
| Optimiser run | 244 s | 243 s |

The voxel rule is exact on the optimised voxels. The mesh figure is measured on the smoothed, exported surface with a 5° margin, so it also counts the exempt kept regions and faces that sit right at the limit.

## Solver benchmarks

`benchmarks.json`, `cantilever-12k.png` and `cantilever-64k.png` come from `backend/scripts/topopt_bench.py`: the run times of the optimiser alone on the two reference grids.

## Where these numbers come from

Machine: macOS-15.6.1-arm64-arm-64bit-Mach-O, 8 cores, Python 3.14.3; commit `ff7ea61`; written 2026-11-10 03:05.

Limits that apply to every result: linear-elastic isotropic material, small deflections, ideal fixed supports, stiffness-driven optimisation (no stress constraint), triangle-mesh output (no STEP), print orientation and layer direction not considered.
