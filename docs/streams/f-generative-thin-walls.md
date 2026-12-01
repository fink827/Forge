# Generative design: paper-thin walls on thin-walled parts (stream F, judge-pass log #42)

Branch `matthew/gen-thin-walls`, from `main` = `e353d27` (2026-12-01), built in the worktree
`~/forge-wt-next` (servers on 8100 / 3100). No API key, nothing here is AI: it is geometry code.

Numbers below are from `docs/evidence/generative/thin-walls.json`, written by
`backend/scripts/thin_wall_evidence.py`; the tables are in `thin-walls.md` beside it.

## The problem, measured

Judge-pass log #42: an enclosure with 2 mm walls, generated at Draft, said "Thinnest measured wall:
0.03 mm", and so did the spur gear (0.05 mm). Measured on every triangle of that enclosure mesh
(not the 400 sampled rays the result used): 561 mm² (2.4 %) of its surface was wall under 0.8 mm, the
thinnest 0.002 mm, most of it in a few flat panels up to 12 × 20 mm.

Where it comes from:

1. At Draft the voxels are 1.51 mm and the walls 2 mm, so a wall is one or two voxel layers. The
   optimiser removes the inner layer of a two-layer wall in places and keeps the outer one.
2. The reconstruction blurs the density (σ = half a voxel) and meshes it at the iso level that
   preserves the volume. One solid voxel layer peaks at about 0.70 after the blur.
3. On this part that level is 0.686: just under the peak. Marching cubes puts the surface where
   the interpolated field crosses the level, so the layer comes out c·2·(0.70 − 0.686)/(0.70 − 0.32)
   = 0.06 mm thick (c = the 0.756 mm fine cell), although the voxels it stands for are 1.5 mm of
   solid material. The exact cut-back to the part's own face does not help: it only limits the
   field from above.

The thinness is not in the optimiser's design (its voxels are solid there) and not a property of
the mesh checks (the mesh is closed, one shell, inside the part). It is the meshing step turning
"a little above the level" into "almost no thickness".

## What changed

`backend/forge/topopt/reconstruct.py`

- **`_run_thickness`, `_repair_sheets`**: before marching cubes, the field is measured along the
  three grid axes: the run of samples above the level through each sample, with its two
  interpolated ends, is exactly as long as marching cubes will make it. A flat sheet of thickness T
  with normal n reads T/|n_a| along axis a, so T = (Σ t_a⁻²)^(−½) whatever its direction. Where
  T < 0.8 mm (two 0.4 mm nozzle lines) **and the optimiser's voxel is solid**, the sample is set
  to 1; if the sheet is still too thin, the sample beyond each end of its short runs is set to 1 as
  well, where that voxel is solid too. The exact surfaces limit the field afterwards as before, so
  nothing grows past the original part, and a sheet gets at most the thickness of its own voxels.
  Nothing is raised where the voxel is not solid, and no value is left near the level.
- **`thin_sheets`**: the delivered mesh's walls measured on every triangle. From each triangle's
  centroid a ray goes in along the inward normal; if it leaves the solid within 0.8 mm through a
  face within 30° of parallel, that is a thin wall. A sharp edge is not (any solid reads as thin as
  you like right beside an edge sharper than 90°), and a wall where the original part itself is
  under 0.8 mm along the same line is counted apart. Result: `checks["thin_walls"]` with area,
  thinnest reading, the part's own thin walls and the area beside sharp edges. The pipeline's note
  and the panel's checks line use it instead of the sampled reading.
- **Smoothing**: where the smoothed surface has a thin wall, its vertices go back to where marching
  cubes put them if that makes the wall thicker (`sheet_vertices_unsmoothed`).
- **`level_guard`**: a mesh that still cuts through itself with every vertex back where marching
  cubes put it used to be refused. It is now rebuilt once with no field sample within 0.02 of the
  iso level (such a sample makes triangles a few micrometres across, which the step that puts
  vertices on the part's face can turn inside out). The enclosure at Fast needs it: one sample
  in the sliver between a corner post and the wall sits 0.005 under the level. The result says so.

Two side effects of a different mesh, found by running the old code on the same cases, and fixed:

- **`verify.py`**: the Draft enclosure was verified by the tetrahedral FEA before, and fell back to
  the voxel check on the new mesh. Cause: the size ladder jumps from 1.4 mm straight to 4.2 mm (to
  reach the vertex budget), three times the wall thickness, where gmsh succeeds on one surface and
  fails on another. After a failed size the ladder now tries sizes between it and the one that
  worked (2.4, 3.2, 3.6 mm here).
- **`to_step.py`**: two Fast results (enclosure, gear) converted to STEP before and were refused
  on the new meshes. (1) The one retry at the same size counted as one of the three sizes, so a
  result that needed it stopped at 12k triangles; it no longer counts. (2) That retry only spared
  places that strayed too far; places where the simplified surface cuts through itself are now
  spared too. The largest size is still 24k triangles.

`frontend`: the result's checks line reads "no wall under 0.8 mm (every triangle measured)" or
"walls under 0.8 mm: 5.9 mm², thinnest 0.59 mm (every triangle measured)", and how many thin spots
were given their voxels' thickness. `pipeline.LIMITS` has a line about walls.

## Results

Every case below is one optimiser run whose density was meshed twice, by the code at `e353d27` and
by the new code, and measured by the same function. 2026-12-01, this Mac (8 cores), load average 3
to 14 (other sessions' work on the same machine).

**The judge's cases** (Suggest, 50 N, 60 % of the mass, 2 mm minimum member; whole runs):

| Case | Walls under 0.8 mm, before | after | Under 0.4 mm, before → after |
|---|---|---|---|
| Enclosure, Part, Draft (1.51 mm voxels) | 561 mm², thinnest 0.002 mm | 5.9 mm², thinnest 0.59 mm | 428 mm² → none |
| Enclosure, Part, Fast (1.01 mm) | 1.0 mm², 0.024 mm | 0.2 mm², 0.47 mm | 0.4 mm² → none |
| Enclosure, Box, Draft | refused before and after (the mass target is below the kept shells) | | |
| Enclosure, Box, Fast (1.96 mm) | none | none | |
| Spur gear, Part, Draft (1.01 mm) | 9.2 mm², 0.23 mm | 14 mm², 0.45 mm | 6.6 mm² → none |
| Spur gear, Part, Fast (0.66 mm) | 11 mm², 0.15 mm | 11 mm², 0.36 mm | 9.0 mm² → 0.2 mm² |
| L-bracket (control), Part, Draft | none | none | |
| L-bracket (control), Part, Fast | 2.6 mm², 0.63 mm | 3.5 mm², 0.66 mm | none → none |

The thinnest wall is thicker in every case that had one. The area under 0.8 mm does not always
fall: a sheet that was 0.2 mm and is now 0.5 mm is still under 0.8 mm, and the level that preserves
the volume moves up a little when samples are set to solid, which thins marginal walls elsewhere.
What disappears is the paper: the area under 0.4 mm (one nozzle line).

All seven delivered meshes pass every mesh check before and after (watertight, one shell, volume
within 3 % of the voxels, 0.000 mm outside the original part, no self-intersections). Mass saved
changes by at most 0.2 points (39.9 → 40.0 % on the enclosure). The verifying solver is the same
before and after in every case (tetrahedral FEA in six, the voxel model for the Fast enclosure),
and all seven convert to STEP before and after (the Draft enclosure at the first size instead of the
second; the Fast gear at the third instead of the second).

**Every part type at Draft, Part domain** (17 types): 12 delivered, 5 refused with their reasons,
the same before and after (plate, pulley, belt drive: mass target below the kept shells; hinge:
nothing left to optimise; bolt: real threads). All 12 pass every mesh check before and after, are
verified by the tetrahedral FEA before and after, and convert to STEP at the first size. One is
identical vertex for vertex (the custom block: no sample changed); in the other eleven the repair set
between 23 and 2,798 samples to solid. Besides the enclosure and the gear, the snap-fit clip has
thin walls (9.2 mm² down to 0.43 mm before, 9.4 mm² down to 0.53 mm after: its hook, at 0.5 mm
voxels), and the motor mount keeps a speck: 0.09 mm² (four triangles) reading 0.003 mm, before and
after, beside a field sample 0.0004 under the level on the part's own face. That one is not a sheet
of the design and the repair does not touch it; the checks line shows it, no note is written under
1 mm².

**The seven part demos of `docs/evidence/generative/`**, at High as their evidence was made
(optimised and meshed; not verified again): all pass every mesh check before and after. The old
code reproduces the committed evidence meshes (130,140 triangles for `bracket_part`, 245,916 for
`plate`, as in that folder's README). With the new code every one of them changes a little (250 to
2,796 samples set to solid; 130,120 and 245,892 triangles; mass within 0.02 g): `bracket_part`
2.4 mm² down to 0.53 mm → 3.0 mm² down to 0.55 mm; `plate` 43 mm² down to 0.35 mm (1.5 mm² under
0.4 mm) → 45 mm² down to 0.60 mm (none under 0.4 mm); `bracket_part_stress` none → 0.05 mm² at
0.62 mm; the four bounding-box demos none → none. **The committed evidence files in that folder
were made by the old reconstruction and have not been regenerated here.**

## What is not fixed (say this wherever the fix is described)

- Walls under 0.8 mm still occur, between about 0.35 and 0.8 mm: where the voxel is not solid (the
  grey fringe), and where a voxel layer cut by the part's face is itself under 0.8 mm. They are
  measured and stated in the result. Under 0.4 mm, the evidence has 0.2 mm² left on the Fast gear
  (0.36 mm) and the motor mount's speck (0.09 mm², 0.003 mm, not a sheet of the design).
- On a part whose walls are one or two voxels thick the design is still crude: the run says so
  before it starts, and a higher resolution is the remedy. The Draft enclosure's verified deflection
  went **up**, from 0.053 mm to 1.22 mm at the worst vertex (the median over the surface is the
  same: 0.0029 and 0.0024 mm). The worst vertex is in the wall panel that used to be a 0.1 mm
  flake: it is now a real 1 mm wall that carries load, attached to the floor by a single voxel
  layer, and the independent FEA shows how soft that is. The optimiser's voxel model had called it
  stiff (0.011 mm). The higher number is the honest one.
- Which solver verifies a thin-walled result, and whether its STEP converts, still depends on the
  mesh. The Fast enclosure is checked by the voxel model before and after (no tetrahedral mesh
  within the budget); the result says so.
- The second attempt (`level_guard`) moves field samples by at most 0.02, which moves an exact
  face by at most 0.04 of a fine cell (0.02 mm at a 0.5 mm cell) at those samples. The mesh is
  measured against the original part afterwards, as always.
- Reconstruction takes longer: the field is measured at each of the up to ten level-bisection
  steps and the mesh is scanned two or three times. Measured: 1.2 to 2.2 times
  the old time in total over each group of cases (judge cases 55 → 119 s for seven, of which the
  Fast enclosure's second attempt is 11 → 63 s; the twelve Draft part types 78 → 94 s; the seven
  High demos 114 → 213 s), at load averages of 3 to 13.

## Tests

`backend/tests/test_topopt_thin_walls.py` (21 tests, about 2 s, no optimiser, no CAD kernel, no
tetrahedral mesher, so the same on Linux CI):

- `thin_sheets` on shapes with known walls: a 0.5 mm plate (area of both faces, thinnest 0.5 mm
  exactly, the sampled ray cast agrees), plates at 0.7999 / 0.8001 / 1 / 3 mm, a 45° wedge (edges,
  no wall: 2 × limit / tan α per edge), a 20° wedge (a feather: wall), the part's own thin wall
  against a design's thin wall inside a thick part, the mask, independence of the chunk size.
- `_through`: the thickness of a box along lines from inside, from a face and from outside.
- `_run_thickness`: the closed form c·((n − 1) + two interpolated ends) on all three axes.
- The enclosure's numbers as a synthetic field: 0.70 between 0.32 at level 0.686 → 0.0557 mm on
  the field and on the marching-cubes mesh; after the repair 0.698 mm; with the voxel's second
  sample 1.355 mm and no wall under 0.8 mm left; nothing changed where the voxel is not solid; a
  cap (exact surface) is never passed and the wall ends exactly on it; an oblique sheet is measured
  across, not along the grid.
- `reconstruct` on a solid bar: no thin wall, no sample changed, and the mesh is identical, vertex
  for vertex, to the one made with the repair switched off; with the level guard every check and
  the volume hold.
- `wall_notes`: what the result says for each case.

`backend/tests/test_generative_step.py`: the same-size retry does not use up a size; the places
where a simplification cuts through itself are found on the original mesh.

`backend/tests/test_judge_pass.py`, on the stored optimiser output of the judge's run (the default
enclosure at Draft; no optimisation in the test): the regression test of #42 described under "Runs",
and the #40 test adapted as described there.

`frontend/e2e/generative.spec.ts`: the checks line states the walls measured on every triangle.

## Runs (2026-12-01, this Mac, shared with other sessions' work)

- Backend, the one full run (on the code of the patches, rebased on `main` = `d483994`):
  **1107 passed, 1 failed** in 34 min 02 s (load average 9 at the start, 2 to 6 after). The failure
  was `tests/test_judge_pass.py::test_smoothing_never_leaves_the_generated_surface_crossing_itself`,
  the regression test of #40: it asserts that the smoothing *does* make crossings on the stored
  enclosure density (so that undoing them is exercised), and with the flakes repaired it makes none
  there any more (46 → 0). The test now runs that scenario with the repair switched off
  (`min_sheet_mm=None`), every assertion kept, and asserts the new default beside it (no crossings
  made, none delivered); a second test on the same two meshes is the regression test of #42
  (over 300 mm² of wall under 0.8 mm and a thinnest reading under 0.05 mm before; under a tenth of
  that area, nothing under 0.4 mm and a thinnest reading over 0.3 mm after). After that change:
  `tests/test_judge_pass.py` and `tests/test_topopt_thin_walls.py` alone, **77 passed** (1 min; the
  two enclosure meshes take 17 s to make, once). The full suite was not run a second time; the
  expected total is 1109 passed (1085 on `main` + 24 new).
- Generative browser tests (`e2e/generative.spec.ts`, 3 tests) against this worktree's servers
  (8100 / 3100): the first run, with the evidence script and an Xcode build on the same machine
  (load average 11 to 14), timed out in all three waiting 120 s for a result. Run again: the
  first passed (2.5 min) with the load at 5; the other two timed out again as the load went back
  to 14, and passed alone at load 3 to 10 (1.3 and 1.4 min). Timed through the pipeline under the
  same load, old and new code take the same time on those two set-ups (105 against 108 s with the
  load at 7, 87 against 87 s at 5), so the timeouts are the machine, not the change.
- In the browser, on the judge's case (enclosure, Suggest, Draft): "walls under 0.8 mm: 5.9 mm²,
  thinnest 0.59 mm (every triangle measured) · 2,798 thin spots given their voxels' thickness",
  the wall note, and "Checked by a different solver": 14,172 quadratic tetrahedra.
- `npx tsc --noEmit`, `npx eslint src e2e`, pyflakes on the changed Python files: clean.
- Evidence: `scripts/thin_wall_evidence.py --step --sweep`, then `--demos`: 32 cases, 26 delivered,
  about 1 h 50 min in all.
- Not run: the full browser suite (only the generative spec), the Mac app build, the suite on the
  app's own Python, Linux. The new tests use no optimiser, no CAD kernel and no gmsh.
