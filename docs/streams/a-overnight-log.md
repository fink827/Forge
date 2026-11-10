# Overnight run A3: Generative Design Studio — progress log

Brief: `docs/briefs/matthew-01-generative-design.md`. Branch: `matthew/generative-design`
(created from `matthew/generative-brief` @ `281ab1c`). Nothing is pushed or merged.

## Morning summary

**State:** every phase (0–9) and all five stretch items are done.
Everything is committed on `matthew/generative-design`; nothing is pushed or merged. Run time:
22:04 → 05:15 (≈ 7 h, including one 7-minute sleep of the Mac).

**Final checks** (Phase 0 baseline in brackets): backend `pytest` **392 passed** [299], about 10 min ·
`tsc --noEmit` 0 [0] · `eslint src e2e` 0 [0] · e2e **16 passed** [14], 8.6 min. No existing test
was changed or loosened; `tests/test_fea.py` is untouched.

### What works: a 3-minute demo script

1. Servers: `cd backend && nohup bash run.sh &` and `cd frontend && npm run dev`, open
   http://localhost:3000. (The backend running now already has the new code.)
2. Templates → **L-Bracket**. Open the **FEA** tab, switch to **Generative design**.
3. Press **Suggest** (two wall bolts fixed, 50 N on the shelf). Leave 60 % mass, Draft.
4. Press **Generate**. About 30 s: the phase bar and the compliance chart move and the orange
   shape forms inside a ghost of the bracket. Result card: about −42 % mass, verified safety
   factor ≈ 4, "Checked by a different solver…", one bolt hole reported as lost. This is the
   honest "carve the part as it is" case.
5. Now the wow case: set **Design space → Box**, resolution **Fast**, **Generate** (≈ 1½ min).
   Two tie struts grow from the upper bolt to the shelf: about −40 % mass, safety factor 5.3 →
   ≈ 21, stiffness ≈ ×22. Try **before + after**, tick **stress**, then **Download STL**.
6. Optional: **Mirror symmetry → across Y** (about twice as fast), **Print without supports →
   building along +X**, **Add a load case**.

### Validation: every gate, with its measured number

| Gate (brief) | Result | Measured |
|---|---|---|
| 1.1 Element patch test, 6 rigid-body modes, PSD | pass | exactly 6 zero modes for ν = 0, 0.3, 0.45; energy exact to 1e-10 |
| 1.2 Solid cantilever vs Timoshenko, within 5 %, converging | pass | −5.3 % / −3.1 % / −2.2 % / −1.6 % at 4 / 6 / 8 / 12 voxels through the depth |
| 1.3 Voxel solver vs the P2-tet `run_fea`, within 5 % | pass | −1.4 % |
| 1.4 Sensitivities vs finite differences, < 1e-4 | pass | through filter, projection, passive regions, 2 load cases; also through the overhang filter |
| 1.5 Volume within 1e-3, no NaN, MBB mirror symmetry to 1e-3 | pass | volume to 1e-7; symmetry 2.2e-5 on the tested grid (1.6e-3 on the 96k evidence run: reported, not asserted) |
| 1.6 Optimised far below uniform; picture saved | pass | compliance × 0.13 (MBB), × 0.07 (cantilever); `docs/evidence/generative/cantilever-64k.png`, `mbb.png` |
| 1.7 12k voxels < 30 s, 64k < 4 min | pass | 22.5 s and 129 s (optimiser alone); 96k MBB in 154 s |
| 2 Voxel volume of the default bracket within 3 % | pass | +0.05 % |
| 3 Mesh: watertight, one shell, volume within 3 %, in domain, wall measured | pass | all hero meshes; volume error ≤ 0.15 % |
| 3 stretch: exact bolt holes | pass | Ø8 bore within 0.02 mm; original faces are exact too |
| 4 Verified deflection vs the optimiser's prediction, within 15 % | pass | −5.3 % on the test cantilever; −0.3 % to −11.9 % on the four hero parts |
| 4 Verified mass = mesh volume × density | pass | exact |
| 5 Route streams iterations then a result; bad input refused | pass | 22 tests in `tests/test_generative_api.py` |
| 6 e2e under 90 s | pass | 78 s (first generative test); the second (symmetry + load cases) takes 96 s |

**Hero numbers** (`docs/evidence/generative/results.json`, high resolution, independent FEA):

| Demo | Mass | Safety factor (p99) | Stiffness vs original |
|---|---|---|---|
| L-bracket, 5 kg on the shelf, bounding box | 11.08 → 6.65 g (−40.0 %) | 5.34 → 21.73 | × 22.3 |
| Same, carving the part only | 11.08 → 6.42 g (−42.0 %) | 5.34 → 3.77 | × 0.86 |
| L-bracket, 5 kg on the tip, bounding box | 11.08 → 6.65 g (−39.9 %) | 2.93 → 15.20 | × 31.6 |
| NEMA 17 plate | 26.73 → 13.36 g (−50.0 %) | 144.4 → 114.6 | × 0.74 |
| Bracket designed to print along +x without supports | 11.08 → 6.64 g | 21.54 | × 21.2; 0 unsupported voxels (87 without the rule) |

### Timings on this M1 (idle machine, whole run = optimise + mesh + verify)

| | Voxels | Time |
|---|---|---|
| Optimiser alone, cantilever | 12k / 64k | 22.5 s / 129 s |
| Draft, bracket | 9.5k | 33 s |
| Fast: bracket carving the part / growing into the box; the plate | 30k budget | 81 s / 92 s; 71 s |
| High, the hero demos | 72k–128k | 176–316 s |
| Verification alone | — | 10–50 s (gmsh, the P2 solve and the original part's FEA) |
| Peak memory, 64k voxels | — | 0.93 GB |

**One miss against the brief's machine limits:** a Fast run takes 81–92 s, not ≤ 60 s. The panel
therefore starts on **Draft** (33 s), and the labels show the measured times. Mirror symmetry
brings Fast under a minute on symmetric parts.

### What was cut, changed or fell back, and why

- **pyamg → my own geometric multigrid** for the optimiser's linear solves (pyamg took 147 s for
  the 12k case, the target was 30 s; same answer). pyamg stays as a cross-check in the tests.
- **CG tolerance 1e-6 during iterations** (1e-8 for every reported number); the brief said about
  1e-8. Measured: identical final design.
- **Winding number → ray parity on three axes** for the inside test (same idea, vectorised).
- **Self-weight in generative runs: refused** with a message (the brief's allowed option).
- **Generate is a mode of the FEA tab**, not a new tab: the tab row had no room.
- **A third resolution, Draft**, was added (for the e2e test and as the under-a-minute default).
- **Export:** meshes live in the API process's memory (last 16 jobs); a link dies on restart.
- **gmsh could not re-mesh every surface** (it never returned on the plate at draft
  resolution): it now runs in a child process with a 25 s limit, with a coarser-cell surface
  as the second route. The brief's voxel fallback exists, is labelled as weaker evidence, and
  was needed once in the sweep (the enclosure at draft resolution).
- **Bounding-box runs** may cover part of a loaded face with new material; the full load is
  then applied to the rest and the result says how much is covered (the 10 % rule would
  always fail there).
- **MMA (stretch 5)** exists and matched OC on the MBB beam (compliance 2.762 vs 2.805, 86 vs 99
  iterations), but **OC stays the default**: MMA has only been run on three benchmark problems.

### Needs a human

1. **Look at the pictures before believing me:** `docs/evidence/generative/bracket_box.png`,
   `plate.png`, `mbb.png`, `cantilever-64k.png`, and `docs/screenshots/18…20-*.png`. In 3D the
   benchmark beams come out as chords with thin shear webs rather than discrete truss bars.
2. **No physical test has been done.** `docs/evidence/generative/print-test-plan.md` has the
   predictions and blank columns; `bracket_box.stl` is the part to print.
3. **Devpost:** every paragraph I added to `docs/DEVPOST.md` is marked
   `<!-- draft from overnight run; verify numbers -->`. `docs/SUBMISSION_CHECKLIST.md` still
   says "298 backend + 14 browser tests" (now 392 + 16) — I didn't edit it.
4. **Decisions that are yours to confirm:** Draft as the default resolution; sealed internal
   voids are filled (the result is then heavier than the target, and says so); a bolt hole the
   load doesn't need may be dropped and reported (supports are ideal, so one fixed hole can
   carry a moment); the default set-up on a plate or pulley is refused at coarse resolution
   because the keep shells outweigh a 60 % target (the message says which target works).
5. **New dependency:** `scikit-image==0.26.0` (BSD-3). Wheels were checked with `pip download`
   for Python 3.12 on Linux x86-64/arm64 and macOS arm64, but the Docker image has still never
   been built (no Docker on this Mac). matplotlib is needed only by the two evidence scripts.
6. **Pre-existing, not touched:** the right-hand tab row overflows at 1440 px and narrower — the
   "Make" label is cut off (it already is in the committed screenshot 13).
7. **Keep the Mac awake** for long runs: it slept once tonight (`caffeinate -dims` was not
   running), which is why you saw my reply cut off.
8. The API key rule was kept: nothing here uses or needs a key, and nothing is called AI.

### How to review

```bash
cd "Slay Hacks/forge"
git log --oneline main..matthew/generative-design      # what was added, phase by phase
git diff --stat main..matthew/generative-design
cd backend && .venv/bin/python -m pytest -q tests/test_topopt.py tests/test_topopt_problem.py \
  tests/test_topopt_reconstruct.py tests/test_topopt_verify.py tests/test_topopt_overhang.py \
  tests/test_topopt_symmetry.py tests/test_generative_api.py     # the new tests (≈ 5 min)
.venv/bin/python -m pytest -q                                    # everything (≈ 10 min)
cd ../frontend && npx playwright test e2e/generative.spec.ts     # the two browser tests (≈ 3 min)
```

Restart the backend first if it was started before these commits (it has no auto-reload):
`pkill -f "uvicorn forge.api"; cd backend && nohup bash run.sh &`.
Read next: `docs/streams/a.md` (use, validation, limits), `docs/evidence/generative/README.md`
(every hero number), then the running log below for the decisions and the bugs found.


---

## Running log

### 2026-11-09 22:04 EST — Phase 0 started

- Branch `matthew/generative-design` created from `281ab1c`. Working tree clean at start.
- Disk: 533 GB free. Machine: Apple M1, 8 cores, 16 GB. Python 3.14.3 venv (numpy 2.5.4,
  scipy 1.18.1, pyamg 5.4.1, gmsh 4.15.2). Backend (:8000) and frontend (:3000) were running.
- Note: the request named `docs/briefs/…` relative to `Slay Hacks/`; the brief lives in
  `forge/docs/briefs/` and the session was started one directory up. Worked from `forge/`.

### ≈ 22:30 — Phase 0 done: baseline (the floor for the night)

| Check | Result |
|---|---|
| Backend `pytest -q` | **299 passed** in 6 min 25 s |
| `npx tsc --noEmit` | exit 0 |
| `npx eslint src e2e` | exit 0 |
| `npm run test:e2e` | **14 passed** in 5.6 min |

Read: HANDOFF, `fea.py`, `worker.py`, `routes/fea.py`, `routes/common.py`, `Simulate.tsx`,
`store/sim.ts`, `lib/api.ts`, `e2e/fea.spec.ts`.

### 22:55 — Phase 1 done: the 3D SIMP solver (commit `fbaad3f`; ≈ 50 min, box 2.5 h)

New: `backend/forge/topopt/{__init__,solver,multigrid,benchmarks}.py`,
`backend/tests/test_topopt.py` (15 tests, 18 s), `backend/scripts/topopt_bench.py`,
`docs/evidence/generative/{benchmarks.json,cantilever-12k.png,cantilever-64k.png}`.

**Validation gates (all pass):**

| # | Gate | Measured |
|---|---|---|
| 1 | Element: symmetric, PSD, exactly 6 zero modes; patch test | zero-energy modes = 6 for ν = 0, 0.3, 0.45; interior out-of-balance < 1e-9 of the boundary force; strain energy exact to 1e-10 |
| 2 | Solid cantilever (100×10×10 mm PLA, 100 N) vs Timoshenko 11.522 mm | −5.3 % (4 voxels through the depth), −3.1 % (6), −2.2 % (8), −1.6 % (12): monotone, from the stiff side |
| 3 | Voxel H8 solver vs FORGE's P2-tet `run_fea`, same box | 11.267 mm vs 11.424 mm: **−1.4 %** (limit 5 %) |
| 4 | Analytic sensitivities vs central differences (through filter + projection, passive regions, a hole in the domain, 2 weighted load cases, β = 1 and 4) | relative error < 1e-4 on 10 random voxels each (volume gradient < 1e-6) |
| 5 | Volume constraint; no NaN; MBB mirror symmetry | final volume fraction within 1e-7 of target; MBB 48×4×12 symmetric to 2.2e-5 (x) and 2.1e-5 (y) with the iterative solver, 3.5e-10 with the direct solver |
| 6 | Optimised vs the same material spread uniformly | MBB: c/c_uniform = 0.130 (c/c_solid = 2.02 with 40 % of the material); cantilever 32×4×16: 0.071; 12k bench: 0.057; 64k bench: 0.062 |
| 7 | Run time on this M1 | **12k voxels (60×10×20): 22.5 s**, 98 iterations (target < 30 s). **64k (80×20×40): 129 s**, 100 iterations (target < 4 min). Peak memory 0.93 GB at 64k |

Picture for a human to judge: `docs/evidence/generative/cantilever-64k.png`. It shows the top
and bottom chords and the diagonal load path; in 3D, with a 20-voxel-wide domain, the
optimiser fills between them with thin shear webs rather than discrete truss bars (a known
property of 3D compliance designs). The 12k picture is the narrower case.

**Decisions (and why):**

1. **Linear solver: geometric multigrid instead of pyamg, as the gate-7 fix.** The brief's
   pyamg smoothed-aggregation CG worked but took **147 s** for the 12k case (target 30 s):
   profiling showed the AMG setup (0.35 s) had to be redone almost every iteration because a
   stale hierarchy stopped working once the densities moved, and each V-cycle cost 26 ms. I
   wrote `topopt/multigrid.py`: 2:1 geometric coarsening with trilinear interpolation, where
   each coarse *element* matrix is the sum of its eight children's `E·PᵀK₀P` (eight fixed
   24×24 matrices). The coarse operators are exact Galerkin products (tested to 1e-15 against
   `PᵀKP` on random domains with rollers) but cost a dense product instead of a sparse
   triple product, so a fresh hierarchy every iteration costs 25 ms. Result: 147 s → 22.5 s
   with the identical final compliance (25.44839). pyamg stays available
   (`linear_solver="amg"`) and a test checks direct, multigrid and pyamg agree to 1e-6.
2. **CG tolerance 1e-6 during iterations, 1e-8 for the final analysis** (brief: "about 1e-8").
   Measured on the 12k case: 1e-8 → 30.8 s, 1e-6 → 22.5 s, 1e-5 → 18.0 s, and all three end
   at the same compliance to 7 digits (25.44839) in the same 98 iterations. Every reported
   number (final compliance, displacement) comes from the 1e-8 solve.
3. **Adaptive per-voxel move limit** (base 0.2 as in the brief; ×0.7 when a variable reverses
   direction, ×1.2 otherwise, floor 0.01). Plain OC with a fixed 0.2 limit flip-flopped at
   β = 8 (max change stuck at 0.06, never converging); with the rule the MBB converges
   (change < 0.01) in 86 iterations to a slightly better compliance (11.608 vs 11.661).
4. **Partial supports** (per-component fixity) were added beyond the brief's "all 3 DOFs": the
   textbook MBB needs rollers, and symmetry planes (stretch 2) need them too.
5. A fully "pinned + plain roller" MBB turned out *not* to be mirror symmetric in 3D (holding x
   along the whole left edge restrains it; asymmetry 6e-4 after one iteration). The benchmark
   now holds both edges in y and z and removes the x translation at a single node, which is
   exactly symmetric.
6. Timing asserts are not in the test suite (flaky on CI); gate 7 is recorded by
   `scripts/topopt_bench.py` in `benchmarks.json`. matplotlib (pictures) is a dev-only extra.

**Known limits found:** fully integrated H8 elements are 2–5 % too stiff in bending at 4–8
voxels through a member, more for 1–2 voxel members — the reason Phase 4 exists.

### 23:07 — Phase 2 done: a FORGE part becomes a design problem (commit `928d8b6`; ≈ 12 min, box 1.5 h)

New: `backend/forge/topopt/problem.py` (`problem_from_part`), `backend/tests/test_topopt_problem.py`
(20 tests, 9 s). `fea._faces_info` gained two extra keys per cylinder (`origin`, `span`);
`tests/test_fea.py` re-run: 24 passed, untouched.

- **Voxelisation:** ray parity along x, y and z against the engine's tessellation, majority
  vote, fully vectorised (the brief suggested a winding number; parity on three axes is the
  same idea at a fraction of the cost: 0.1–0.3 s for a 160k-cell grid). Checked against
  OpenCascade's exact solid classifier on 300 random voxel centres (≤ 1 may differ) and on a
  sphere (volume within 1 %).
- **Volume gate:** default L-bracket at the default ("fast", 30k) budget: voxel volume
  **+0.05 %** vs the exact B-rep (limit 3 %). The cell size is nudged within ±10 % of the
  budget value to the best volume match — a 4 mm plate needs a whole number of cells.
- Supports and loads use the FEA setup verbatim. Each face is sampled every h/2 on its
  tessellation and every sample hands its share of the traction to the nearest grid node:
  the net nodal force equals the requested load exactly (tested: [0, 0, −49] N).
- Keep shells max(1.5 voxels, 2 mm) behind fixed faces, loaded faces and holes; holes are
  outside the domain (part mode) or void (bbox mode, plus a bolt-head column of 2× the hole
  radius outside the original material); user keep-out boxes and cylinders; mass target as a
  fraction of the original mass or in grams; `min_member_mm` → filter radius (≥ 0.8 mm and
  ≥ 1.5 voxels, at most 4 voxels by coarsening the grid).

**Decisions:**

1. **Self-weight is rejected in generative runs** with a clear message (the brief's allowed
   option): design-dependent body forces need RAMP to be trustworthy. Not implemented.
2. **A "hole" is a concave cylinder spanning ≥ 180°.** The bracket's 90° inside bend fillet is
   concave too, and the first version put a bolt-clearance column through it. Limit: the
   straight middle of a *slotted* hole isn't kept clear in bbox mode (stated in the module).
3. Multiple load cases are accepted by the backend now (`setup.load_cases`); the UI for them
   is stretch 4.

**Observations worth knowing (first real runs, default bracket, PLA, 49 N on the shelf, 60 %
mass):**

- *Part domain* (30k voxels, 96 iterations, **43 s**): the optimiser thins the underside of the
  shelf and cuts the upright off above the lower bolt — the upper bolt's keep ring is left
  floating. That is correct for the model (a fully fixed hole wall carries a moment on its
  own, so the second bolt adds little stiffness) and Phase 3 reports such islands instead of
  hiding them. 32 % of the domain is locked in keep shells because the suggested load face is
  the whole shelf top.
- *Bounding-box domain* (42k voxels, 100 iterations, 106 s): two tie struts grow from the upper
  bolt down to the shelf — compliance 2.18 N·mm against 33.8 for the part domain at the same
  mass (15× stiffer). This is the organic shape the feature is about.

### 23:18 — Phase 3 done: density field → printable mesh (≈ 11 min, box 1.5 h) — stretch landed

New: `backend/forge/topopt/reconstruct.py`, `backend/tests/test_topopt_reconstruct.py` (8 tests,
8 s). `requirements.txt`: `scikit-image==0.26.0` (wheels checked with `pip download` for
Python 3.12 on manylinux_2_28 x86-64 and aarch64 and macOS arm64, and installed here for 3.14).

- Clean-up on voxels: keeps the pieces connected to **both** a support and a load (face
  connectivity); islands are removed and reported (count, volume, whether they touched a
  support or a load); enclosed voids are filled and reported.
- Pad → 2× upsample → Gaussian blur → marching cubes → largest shell → Taubin (8 passes).
- Checks returned with every mesh and tested: watertight + consistently oriented, one shell,
  positive volume, volume within 3 % of the cleaned voxel volume, inside domain + 1 voxel,
  ray-cast minimum wall. STL and 3MF writers; both read back identical in the tests.
- **Stretch landed: bolt holes are re-cut exactly**, without a mesh boolean. The bore is filled,
  the field blurred, and the exact cylinder removed from the *implicit* field (min with a
  linear ramp in the distance from the axis, which marching cubes interpolates exactly);
  vertices on the wall are then snapped to the radius. Test: on an Ø8 hole with 0.9 mm
  voxels the wall is within 0.02 mm of the true cylinder (the plain voxel reconstruction
  wanders > 5× more), and reconstructing an untouched solid part returns its B-rep volume
  within 1 %. So the UI wording is "round bores are exact; other surfaces ± half a voxel".
- Holes whose surrounding material the optimiser dropped are reported as `holes.lost`.

**Bug found and fixed on the way:** bisecting the iso level by *counting cells* above it gave a
+19.7 % volume error on a plain bar (a blurred flat face has no sample near 0.5, so the count
doesn't move while the surface does). The level is now bisected on the mesh volume itself;
the same bar is within 0.2 %.

Measured on the default bracket (60 % mass): part domain → 72k triangles, volume −0.57 %,
min wall 1.01 mm, 1 island (the unconnected upper bolt ring, 155 mm³) and 1 of 4 holes lost,
2.1 s; bbox domain → 33k triangles, volume +0.03 %, min wall 1.06 mm, 4 exact holes, 1.1 s.

### 23:53 — Phase 4 done: independent verification (≈ 35 min, box 2 h)

Changed: `backend/forge/fea.py` — `run_fea` now calls a new `_analyse_mesh(X, tets, fix_tris,
loads, mat, gravity, size)` holding the solver core unchanged. **`run_fea`'s signature and
result are the same; `tests/test_fea.py` (24 tests) passes untouched, run straight after.**
New: `backend/forge/topopt/verify.py`, `backend/tests/test_topopt_verify.py` (7 tests, 34 s).

- The reconstructed surface goes to gmsh (`classifySurfaces` → `createGeometry` → surface loop
  → volume → `generate(3)`), then the validated P2-tet FEA. Fallback 1: keep the surface's own
  triangles as the boundary. Fallback 2 (`verify_voxels`): the thresholded voxel model with the
  optimiser's solver, labelled "same solver family — weaker evidence". **gmsh meshed every
  shape tried tonight, so fallback 2 has not been needed.**
- Supports and loads are mapped by geometry: boundary triangles whose centroid lies on the
  original face's samples with a matching normal. The mapped load area must be within 10 % of
  the original, else verification fails with a reason (tested).
- The original part is analysed under the same load for the comparison.

**Test (brief): verified deflection vs the optimiser's own prediction, cantilever
60×12×24 mm PLA, 30 N, 50 % mass.** SIMP 0.0855 mm; P2 FEA on the reconstructed mesh
**0.0809 mm (−5.3 %)** on the coarse verification mesh and 0.0820 mm (−4.0 %) on the normal
one; thresholded 0/1 voxel model 0.0793 mm. Limit 15 %. Verified mass = mesh volume × density
exactly; mass saved 50.5 %; load area ratio 0.97, fixed area ratio 1.00; equilibrium error
< 1e-8. The solid original deflects 0.0512 mm (beam theory 0.0505), so half the material
keeps 62–63 % of the stiffness.

**Default bracket, 49 N on the shelf, PLA, 60 % mass target, verified (normal mesh):**

| | Original | Generated in the part | Generated in the bounding box |
|---|---|---|---|
| Mass | 11.08 g | 6.38 g (−42.4 %) | 6.58 g (−40.6 %) |
| Max deflection | 1.2135 mm | 1.331 mm (stiffness × 0.91) | 0.0514 mm (stiffness × 23.6) |
| von Mises p99 | 9.35 MPa | 12.2 MPa | 2.14 MPa |
| Safety factor (p99) | 5.35 | 4.09 | 23.3 |
| Voxel cross-check (0/1 model) | — | 1.387 mm, 12.9 MPa | 0.0529 mm, 2.18 MPa |

The two solvers agree within 4.2 % on deflection and 5.4 % on p99 stress in both cases.

**Decisions / things found:**

1. **Exact original surfaces (went beyond the brief because verification needed it).** With
   plain blurred voxels every edge of the part came out rounded by about half a voxel. That
   made the face mapping fragile: on a coarse verification mesh the triangles cut the rounded
   corner and only 59–78 % of the loaded face's area was found. Fix, in `reconstruct`: the
   density is extended across the original surface, blurred, and then intersected *in the
   implicit field* with the exact part (signed distance to dense samples of the B-rep
   tessellation, sign from the sample normals) or, for a bbox domain, with the box. Original
   faces now come out flat with sharp edges (25k of 36k vertices on the default bracket lie
   exactly on the original surface and are excluded from smoothing), mounting faces still
   mate, and the mapped areas are 0.97–1.00 of the originals.
2. **Bbox domain: new material may cover part of a loaded face** (the struts land on the shelf
   they support). The brief's 10 % rule would always fail there, so in bbox mode the full
   load is applied to the exposed rest of the face (at least 50 % must remain) and the result
   carries a note saying how much is covered (10–12 % on the bracket).
3. The surface sampler produced 11 million points on the bracket (the mesher's long, thin
   triangles each got a square grid). Now each triangle gets a lattice sized to its two
   shorter edges: 243k points, reconstruction 2.7 s instead of 16 s.
4. gmsh hangs if `mesh.clear()` is followed by a second `generate(3)` on a re-parametrised
   STL surface (found the hard way; the test run had to be killed). Each mesh attempt now
   uses its own gmsh session.
5. Verification mesh budget: 2.5k / 4.5k / 10k vertices for coarse / normal / fine.
   Typical cost on the bracket: 5–7 s gmsh, 7–8 s P2 solve (≈ 90k dofs), ≈ 5 s for the
   original part's FEA → about 20 s.

### 00:14 — Phase 5 done: API and worker (≈ 20 min of work, box 1 h)

(The Mac slept from about 23:55 to 00:02 in the middle of this phase — `caffeinate` was not
running. Nothing was lost; the uncommitted files were intact.)

New: `backend/forge/topopt/pipeline.py` (`run`: problem → optimise → reconstruct → verify, with
events), `backend/forge/routes/generative.py`, `backend/tests/test_generative_api.py` (20 tests,
45 s). Changed: `worker.py` (job kind `generative`; `CadPool.stream(..., cancellable=True)`),
`api.py` (one `include_router` line), `routes/meta.py` (`/api/health` gains `generative`).

- `POST /api/generative/stream` (NDJSON): `phase`, `voxelise`, `start`, `iter` (one per
  iteration), `shape` (a small iso-surface of the current design every 2–3 iterations, made
  server-side with marching cubes), `reconstruct`, `verify`, then `result` or `error`.
  Pydantic limits on every field; cheap checks (no fixtures, fixture = load face, target out
  of range) are refused with 422 before any work starts.
- **Export decision:** `GET /api/generative/{job}/export.stl|3mf`. The finished mesh stays in
  the API process's memory under a random job id (last 16 jobs, private to the workspace that
  made it). Chosen over "send the mesh back for export" because it gives a plain download
  link like the other exports. Each file is re-read and checked (watertight, triangle count,
  volume within 0.1 %) before it leaves, with the report in `X-Forge-Verification`. `.step`
  answers 400 with the reason (mesh, not B-rep). Limit: a job is gone after a server restart
  (404 "generate it again").
- **Limits:** one generative run per workspace, and at most `workers − 1` at once on the server
  (1 with the default 2 workers), so builds and exports always have a free worker; 429 with a
  message otherwise. Worker timeout 600 s (`FORGE_GENERATIVE_TIMEOUT`).
- **Cancellation:** when the client stops reading, the stream sets a flag the optimiser checks
  between iterations. Checked for real against the running server through the Next.js proxy:
  11 `iter` events arrived in the first 8 s (so the proxy doesn't buffer), and 4 s after the
  connection was dropped the worker was at 0 % CPU and the workspace's slot was free again.

Timing through the API, tiny test grid (2.5k voxels, 14 iterations, coarse verification): 11 s.

### 01:32 — Phase 6 done: the Generate UI and its e2e test (commit `f42108b`; ≈ 1 h 15 min, box 2 h)

New: `frontend/src/components/Generative.tsx`, `frontend/src/lib/store/generative.ts`,
`frontend/src/lib/types/generative.ts`, `frontend/e2e/generative.spec.ts`,
`frontend/shots/generative.spec.ts`. Changed: `Simulate.tsx` (the supports-and-load section
is now the shared `SupportsAndLoad` component), `Viewport.tsx` (live shape, result, ghost,
stress map), `Workspace.tsx`, `lib/api.ts` (`generativeStream`, abortable NDJSON),
`store/index.ts`, `store/sim.ts`, `types/common.ts` (`Health.generative`), `e2e/helpers.ts`
(`orangePixels`), `next.config.ts` (proxy idle timeout 2 → 10 min).

Checks after this phase: **backend 369 passed** (299 baseline + 70 new, 7 min 36 s),
`tsc` 0, `eslint` 0, e2e `fea.spec.ts` 4/4 and `generative.spec.ts` 1/1 (78 s; limit 90 s).

**What the UI does.** FEA tab → "Generative design": the same fixed/loaded-face picking and
Suggest as the FEA mode (one shared set-up), a mass-target slider in grams and % of the
original, minimum member, design space (Part / Box), resolution (Draft 8k / Fast 30k /
High 120k voxels). Generate streams the run: phase bar, iteration counter, a live
compliance-and-material chart with the β steps marked, and the viewport shows the shape
forming (server-side iso-surface every 2–3 iterations) inside a ghost of the original.
The result card shows mass before → after, the **verified** safety factor, p99 stress,
deflection and stiffness ratio against the original under the same load, which solver
checked it, the optimiser's own prediction next to it, original / before + after / generated
views, the verification stress map, STL and 3MF downloads, mesh checks, and the notes (removed
islands, lost holes). Always visible on a result: "Generated mesh, not B-rep: STL and 3MF
only, no STEP…".

**Decisions:**

1. **Generate is a mode inside the FEA tab, not a seventh tab.** A seventh tab did not fit:
   the tab row already overflows with six (the "Make" label is cut off at 1440 px in the
   committed screenshots too — a pre-existing layout issue, see "Needs a human").
2. **A third resolution, Draft (8k voxels)**, so there is a ~30 s preview and the e2e test
   runs a real optimisation without mocks. Draft runs are verified on the coarse FEA mesh.
3. Part problems use stage caps 25/20/20/40 (the solver default is 25 each) so the last
   stage usually settles instead of stopping at its cap.

**Bugs found by running the real thing (all fixed, each with a test or a check):**

1. **The surface sampler left the tips of thin fan triangles unsampled.** The kernel
   triangulates a plane with holes as fans of needle triangles (0.13 mm × 18 mm on the
   bracket's back face); my lattice stopped half-way along each, leaving a ~9 mm corner of
   that face without samples. The exact-surface cut then took its sign from the wrong face
   there and material leaked 1.3 mm out of the part, which the `inside_domain` mesh check
   caught ("failed its mesh checks… was not delivered") on the first Draft run in the
   browser. The sampler now cuts every triangle into rows and fills each row to its own
   width; a test checks no point of a needle triangle is farther than the spacing from a
   sample.
2. **Verification could take minutes or hang.** gmsh's patch parametrisation refused the
   Draft mesh at a 40° crease angle ("Wrong topology of boundary mesh"); the fallback kept
   all 34k reconstruction triangles as the boundary, the P2 system became huge, CG failed
   and `run_fea`'s direct-solver fallback ran for 10+ minutes at 3 GB. Now: a ladder of
   crease angles (40°, 60°, 80°, 25°; 60° works on that mesh), then a coarser
   reconstruction as the boundary, then the labelled voxel check; and the verification call
   never falls back to a direct solve above 60k unknowns (`_solve`/`_analyse_mesh` gained
   optional `maxiter` / `direct_limit` arguments; `run_fea` passes neither, so its
   behaviour is unchanged). Same mesh now: 15.6 s.
3. The verification stress map rendered black: React reused the plain mesh's material when
   the stress mesh took its place, and a compiled shader doesn't pick up vertex colours.
   Fixed with distinct keys.
4. The backend has no auto-reload: the first browser run returned 422 because the server
   still had the old request model. (Restarted; nothing to fix.)

Timings on this M1, default bracket, part domain, through the pipeline: Draft 33 s
(optimise 12 s, mesh 1 s, verify 18 s). Fast and High are measured in Phase 7.

### 02:56 — Phases 7 and 8 done: hero demos, evidence, docs (≈ 1 h 25 min together; boxes 1.5 h + 45 min)

Commits `35bb954`, `1311bce`, `0120f10` (evidence), `1b70106` (docs).

New: `backend/scripts/generative_evidence.py` → `docs/evidence/generative/` (`results.json`,
`README.md`, `print-test-plan.md`, a PNG and a 3MF per demo, STL for the brackets),
`backend/forge/topopt/_gmsh_worker.py`, `backend/forge/topopt/amfilter.py` (stretch 1, see below).

**Hero numbers** (high resolution, fine verification mesh, commit `1311bce`; all from
`results.json`, "verified" = the independent P2-tet FEA):

| Demo | Mass | Verified SF (p99) | Verified deflection | Stiffness | Voxels, total time |
|---|---|---|---|---|---|
| MBB beam (validation) | 30 % volume | — | — | compliance 0.061 × uniform | 96,000; 154 s |
| L-bracket, 5 kg on the shelf, **bounding box** | 11.08 → 6.65 g (−40.0 %) | 5.34 → **21.73** | 1.215 → 0.0545 mm | **× 22.3** | 98,838; 260 s |
| Same, removing from the part only | 11.08 → 6.42 g (−42.0 %) | 5.34 → 3.77 | 1.215 → 1.405 mm | × 0.86 | 71,680; 176 s |
| L-bracket, 5 kg on the tip, bounding box | 11.08 → 6.65 g (−39.9 %) | 2.93 → 15.20 | 2.551 → 0.0808 mm | × 31.6 | 98,838; 256 s |
| NEMA 17 plate, 60 N side load + motor weight | 26.73 → 13.36 g (−50.0 %) | 144.4 → 114.6 | 0.00332 → 0.00450 mm | × 0.74 | 127,764; 316 s |

The optimiser's own prediction of the deflection vs the independent FEA: −11.9 %, −2.2 %,
−9.6 %, −0.3 % (the same order as the part rows).

**Decisions:**

1. **"5 kg at the tip"** (brief) is ambiguous for this bracket. The hero is the one-click
   set-up a user gets from Suggest (5 kg on the whole shelf); a second demo applies the load to
   the shelf's end face, the literal tip. Both are in the evidence.
2. **Both design spaces are shown, including the unflattering one.** Carving the bracket as it
   is saves 42 % but lowers the safety factor (5.34 → 3.77) and loses one bolt hole; growing
   into the bounding box is 22× stiffer. That contrast is the honest story.
3. The print-test plan's prediction table is computed by the evidence script from
   `results.json`, not typed. It leaves the measured columns blank.
4. Phase 8: draft paragraphs in `DEVPOST.md` are each marked
   `<!-- draft from overnight run; verify numbers -->`. `SUBMISSION_CHECKLIST.md` still says
   "298 backend + 14 browser tests" — not touched (see "Needs a human").

**Bugs found by the demos (all fixed, with tests):**

1. **gmsh never returned on the plate** (surface classification for re-parametrisation, nine
   holes) and can't be interrupted in-process — even `SIGTERM` didn't stop it; a stuck run sat
   at 100 % CPU for 25 minutes until `kill -9`. gmsh now runs in a child process
   (`_gmsh_worker.py`) with a 25 s limit per attempt. If re-meshing fails or times out, the
   same design is meshed on coarser cells (marching cubes with the same exact surfaces) and
   those triangles bound the tet mesh; the result names which route was used.
2. **Face mapping picked up neighbours.** A fillet next to the 104 mm² tip face added 11 % to
   its mapped area, so verification refused the tip demo. Each boundary triangle is now
   assigned to its *nearest* original face, using fine samples whose spacing no longer depends
   on the voxel size. The evidence was re-run from scratch after each mapping change (three
   full runs); the numbers above are from the last, on a clean tree.
3. The MBB mirror symmetry at 96k voxels is 1.6e-3 with the iterative solver (the 1e-3 gate
   is tested at a smaller size, where it is 2.2e-5). Reported as measured.

**Timings on this M1 (whole run through the pipeline):** Draft 33 s; Fast about 70 s (plate
71 s); High 176–316 s. The UI labels say "≈ ½ min / ≈ 1 min / ≈ 3–5 min".

Still to do from Phase 7: the UI screenshots (`frontend/shots/generative.spec.ts`); they wait
for the machine to be free so the evidence timings stay honest.

### 03:55 — Stretch list and a robustness sweep (≈ 1 h; commits `b312259` … `898fc3c`)

All of Phases 0–8 were committed first. Then, in the brief's order:

| # | Stretch | Status |
|---|---|---|
| 1 | FDM overhang constraint | **Done.** `topopt/amfilter.py` (Langelaar's AM filter) inside the optimisation, six print directions, UI option "Print without supports". |
| 2 | Symmetry planes | **Done.** Half the part is optimised when the request is mirror-symmetric; otherwise refused with the reason. |
| 3 | Stress-aware result check | **Done** (report only): target met or not, share of the surface above strength, hotspot marker, what to change. |
| 4 | Load-case envelope in the UI | **Done** in a simple form: up to three extra cases on the same loaded faces; each verified; the governing one marked. |
| 5 | MMA instead of OC | **Done** after the sweep (see the 05:15 entry): `Problem(update="mma")`, compared with OC on the MBB beam. OC stays the default. |

**Stretch 1 numbers** (`docs/evidence/generative/README.md`, "Designed for the printer"; the
bounding-box bracket printed with its wall face on the bed, layers along +x, high resolution):

| | No print rule | With the overhang rule |
|---|---|---|
| Solid voxels with nothing below them (kept regions excluded) | 87 of 10,559 | **0 of 10,482** |
| Mesh area facing down within 40° of horizontal, off the bed | 180 mm² (3.5 %) | 113 mm² (2.2 %) |
| Verified max deflection / stiffness vs original | 0.0545 mm / × 22.3 | 0.0573 mm / × 21.2 |
| Verified safety factor (p99) | 21.73 | 21.54 |

So the brief's "no generated face exceeds the overhang angle" holds **on the voxels**, exactly;
on the smoothed mesh a small area (2.2 %) still faces down more steeply, most of it on the kept
shells, which are exempt from the rule (79 kept voxels have nothing below them in both runs).
That is stated in the UI note, the evidence README and `a.md`. The "no print rule" run
reproduced the hero run to every digit, which also shows the pipeline is deterministic.
Test: on an optimised cantilever, 102 of 824 solid voxels are unsupported without the rule and
0 with it; the filter's gradient matches finite differences (< 1e-5).

**Stretch 2 numbers:** solid beam, half model vs full model: compliance and deflection equal to
0.2 %. Optimised beam (9k voxels): optimiser 9.9 s vs 21.1 s, mass 10.72 g both, verified
deflection 0.0823 vs 0.0817 mm.

**Robustness sweep (not in the brief; it found three real bugs).** A draft generative run on
the default spec of all 12 templates, both design spaces, with the suggested supports:
14 runs finished and verified, 10 were refused with a clear reason (8 × "the mass target is
below what the keep shells weigh at this resolution", 2 × real threads), 0 crashed or hung.
Fixed on the way:

1. **A blind recess was taken for a bolt hole.** The default wheel's dished hub has a concave
   cylindrical wall; it got a 55 mm "bolt clearance" column and its hub was cut away (caught
   by the volume check: −12.8 %). Holes are now bores that are open past both ends, tested
   next to the wall (the axis of a recess around a through bore is empty too).
2. **Narrow loaded faces failed the 10 % area check at draft resolution** because marching cubes
   bevels a face's outline by half a cell. The check now allows for that bevel.
3. Refusals now say which mass target would work ("Raise the target above 71 % …"), and a note
   warns when the voxels are coarse for the part's walls.

Known and left: on thin-walled parts at coarse resolution (the enclosure) the optimiser can
disconnect part of a loaded face, and verification then refuses the result with that reason.
A box standing on its base comes out as a closed shell whose internal void is filled, so its
mass ends above the target (reported in the result).

### 05:15 — Phase 9: wrap-up

- **Final evidence run on the final code** (commit `8bc4cb6`, clean tree, idle machine): all
  seven demos reproduced the earlier numbers **digit for digit** (mass, safety factors,
  deflections, triangle counts, iteration counts, mapped areas). So the numbers in `a.md`,
  the README and the Devpost draft are the ones the committed code produces.
- **Stretch 5, MMA** (`docs/evidence/generative/mma-vs-oc.md`): MBB 72×12×24, same continuation,
  only the update differs. OC: compliance 2.8045, 99 iterations, 43.0 s. MMA: 2.7616, 86
  iterations, 40.9 s. Both end at volume fraction 0.30000 and symmetric to 9e-5. Kept behind
  `Problem(update="mma")`; not exposed in the UI.
- **Draft is the UI's default resolution** (decision): measured on the idle machine, Fast takes
  81 s (carving the bracket) to 92 s (growing into the box), over the brief's 60 s limit for an
  interactive run; Draft takes 33 s.
- UI screenshots 18–20 retaken with the final panel. The first "live" shot had been taken at
  iteration 7: my wait matched "iteration 7" + "12 s" as "iteration 71". The shot now waits on
  the iteration counter itself (iteration 38).
- Final checks: backend 392 passed; `tsc` 0; `eslint` 0; e2e 16 passed (full run before the
  last UI tweak; the FEA and generative specs re-run after it).
