# Overnight run A3: Generative Design Studio — progress log

Brief: `docs/briefs/matthew-01-generative-design.md`. Branch: `matthew/generative-design`
(created from `matthew/generative-brief` @ `281ab1c`). Nothing is pushed or merged.

<!-- MORNING-SUMMARY (written by Phase 9) -->

---

## Running log

### 2026-11-09 22:04 EST — Phase 0 started

- Branch `matthew/generative-design` created from `281ab1c`. Working tree clean at start.
- Disk: 533 GB free. Machine: Apple M1, 8 cores, 16 GB. Python 3.14.3 venv (numpy 2.5.4,
  scipy 1.18.1, pyamg 5.4.1, gmsh 4.15.2). Backend (:8000) and frontend (:3000) were running.
- Note: the request named `docs/briefs/…` relative to `Slay Hacks/`; the brief lives in
  `forge/docs/briefs/` and the session was started one directory up. Worked from `forge/`.

### 22:35 — Phase 0 done: baseline (the floor for the night)

| Check | Result |
|---|---|
| Backend `pytest -q` | **299 passed** in 6 min 25 s |
| `npx tsc --noEmit` | exit 0 |
| `npx eslint src e2e` | exit 0 |
| `npm run test:e2e` | **14 passed** in 5.6 min |

Read: HANDOFF, `fea.py`, `worker.py`, `routes/fea.py`, `routes/common.py`, `Simulate.tsx`,
`store/sim.ts`, `lib/api.ts`, `e2e/fea.spec.ts`.

### 22:58 — Phase 1 done: the 3D SIMP solver (≈ 55 min, inside the 2.5 h box)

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

### 23:25 — Phase 2 done: a FORGE part becomes a design problem (≈ 25 min, box 1.5 h)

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
