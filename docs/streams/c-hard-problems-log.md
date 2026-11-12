# Stream C: the hard problems (brief 03)

Log for `docs/briefs/matthew-03-hard-problems.md`. Newest task last. Every number here was
measured in this session on the Mac (8 cores, other work running: times are rough).

## Needs Matthew

1. **Task 1, finish line 3 can't be met as written.** "Default bracket, part-only design space,
   60 % mass, verified p99 safety factor ≥ 5.0" is out of reach for any optimiser, not only this
   one: see "Why 5.0 is out of reach" below. What the stress limit does reach on that case:
   verified safety factor 3.77 → 4.15 and peak stress 137 → 56 MPa at high resolution
   (3.96 → 4.4 at draft), for about 30 % more deflection. Decision needed: ship it with honest
   wording as a "lower the stress" option, or keep it out of the app. Nothing is in the UI or the
   API yet.

## Task 1 · Stress-constrained generative design

Branch `matthew/stress-constraint`.

### What is built and tested

- `backend/forge/topopt/solver.py`
  - `stress_matrix`: von Mises stress at a voxel's centre from its eight corner displacements.
  - `Simp.stress`: relaxed stress η(ρ)·σ (η ≈ √ρ, smooth at ρ = 0), p-norm over the counted
    voxels and load cases, and its adjoint sensitivity (one extra linear solve per load case,
    reusing the factorisation or the multigrid preconditioner of the same iteration:
    `Simp.solve_rhs`).
  - `Simp.stress_stat`: the figure the limit applies to (largest value, or a density-weighted
    percentile; `Problem.stress_quantile`).
  - `optimize`: with `Problem.stress_limit` set, the β stages from `stress_stage` on minimise
    compliance subject to the volume target and `cn·pn ≤ limit` (cn: the damped rescaling of the
    p-norm to the measured figure, Le et al. 2010). Earlier stages are the unchanged
    stiffness-only OC iterations. Result gains `stress` {limit, measured, met, solid, …}.
  - New `Problem` fields: `stress_limit` (None = off, the default), `stress_p` 8, `stress_q` 0.5,
    `stress_quantile` 1.0, `stress_exclude`, `stress_damping` 0.5, `stress_move` 0.1,
    `stress_stage` −2.
- `backend/forge/topopt/mma.py`: MMA for several constraints with elastic variables, solved
  through its dual (L-BFGS-B on the multipliers). Per-constraint prices: the mass target outranks
  the stress limit when one step can't meet both.
- `backend/forge/topopt/benchmarks.py`: `lbracket`, the L-bracket stress benchmark.
- `backend/forge/topopt/problem.py`: `half_problem` carries `stress_exclude` through symmetry.
- `backend/tests/test_topopt_stress.py`, 12 tests, 38 s:
  - centre stress vs closed forms (uniaxial E·ε, pure shear √3·G·γ, zero for hydrostatic strain
    and rigid motion); a pulled bar through the solver has F/A in every voxel to 1e-8;
  - p-norm bounds: max ≤ pn ≤ N^(1/P)·max, tightening with P;
  - **sensitivities vs central differences** on 12×4×6 with passive voxels, left-out voxels and
    two load cases, 40 random voxels, β = 1 and 4: median relative error 1.3e-7 and 2.0e-7;
    every voxel under 1e-4 except one whose gradient is 3e-6 of the largest (there the
    difference quotient is rounding noise: its error grows as the step shrinks, 1.6e-4 → 7e-4 →
    1.4e-2 for steps 1e-3 → 1e-4 → 1e-5; that voxel is compared on the scale of the largest
    gradient instead, and the test says so);
  - the iterative solver's sensitivity equals the direct solver's to 1e-5;
  - MMA against a two-constraint problem with a closed-form optimum (2e-4), and two
    contradictory constraints (the dearer one is met, the other reports its violation);
  - **L-bracket benchmark** (50×1×50, 40 % volume): see the table.

### L-bracket benchmark (finish line 2)

| | Stiffness only | Stress limit = 0.75 × that peak |
|---|---|---|
| Peak von Mises (solid voxels, clamp rows left out) | 1.487, in the voxel at the inside corner | **1.115 (−25 %)**, limit 1.116: met |
| Peak ÷ 99th percentile | 1.42 | 1.30 |
| Compliance | 223.7 | 227.8 (+1.8 %) |
| Volume fraction | 0.4000 | 0.4000 |
| Iterations, time | 105, 8.7 s | 92 (converged), 13.9 s |

What it does **not** show: the corner being cut away. The member still runs along the inside
corner; the peak falls because material is moved around it. Asking for much less than the
bulk stress level (limit 0.6 × the peak = below the design's own 99th percentile, 0.87) is not
reachable: the runs then settle at 1.00–1.10 whatever the schedule (up to 300 iterations tried).

### What was tried and dropped

- **Stress limit active from the first iteration** (the textbook set-up): both constraints are
  violated for ~65 of 105 iterations (uniform grey start), the volume only arrives at its
  target late, and at each β step half-dense members report high relaxed stress and take over
  the p-norm (83 % of the sum came from voxels with ρ < 0.5 at one point). Ends no better than
  the two-phase run and costs more: on the L-bracket peak 1.13–1.17 vs 1.115 and compliance
  +19–26 % vs +1.8 %. Longer runs (160–300 iterations) reach the same peak as two-phase.
- **Measuring the limit on thresholded voxels (ρ > 0.5) while the p-norm sums relaxed stress**:
  the two disagree at grey voxels, the rescaling factor chases the difference and the limit is
  never met. The optimiser now measures the same relaxed quantity it aggregates; the thresholded
  figure is reported next to it (`solid_mpa`).
- **Leaving voxels out of the aggregate without keeping them solid**: they turn grey for free
  (the clamp row of the L-bracket emptied). Left-out voxels must be kept regions.
- P = 4, 6, 12, 16, move limits 0.05 and 0.2, β schedules 1-2-4, 2-4-8, 1-4-8: no better than
  P = 8, move 0.1, 1-2-4-8 with the limit on for the last two stages.

### FORGE's bracket (finish line 3): measured

Default bracket, PLA, 49.05 N on the shelf, part-only design space, 60 % mass. Independent P2
check of each result. Limit on the 99th percentile (`stress_quantile=0.99`).

| Run | Verified SF (p99) | p99 MPa | Peak MPa | Max deflection | Mass |
|---|---|---|---|---|---|
| Original part | 5.34 | 9.36 | 37.6 | 1.215 mm | 11.08 g |
| Draft, stiffness only | 3.96 | 12.63 | 56.8 | — | 6.39 g |
| Draft, limit 10 MPa (SF 5) | 4.36 | 11.47 | 55.4 | 1.791 mm | 6.37 g |
| Draft, limit 11.36 MPa (SF 4.4) | 4.47 | 11.18 | 42.7 | 1.747 mm | 6.39 g |
| Draft, limit 10 MPa, on from iteration 1 | 4.40 | 11.37 | 47.5 | 1.808 mm | 6.52 g |
| High, stiffness only (the evidence run) | 3.77 | 13.25 | 137.2 | 1.405 mm | 6.42 g |
| High, limit 10 MPa (SF 5) | 4.15 | 12.04 | 55.7 | 1.840 mm | 6.42 g |
| High, limit 12.5 MPa (SF 4) | 3.94 | 12.71 | 75.1 | 1.868 mm | 6.40 g |

The mass target is met in every run (volume fraction within 2e-4 of the target). None of the
runs meets a 10 MPa limit. Draft optimise time 14 s → about 30 s (timed with other jobs running).
At high resolution the voxel model reads higher than the P2 check (voxel p99 14.1–14.8 MPa vs
12.0–12.7), so a limit set in voxel terms is conservative there; at draft the two agree
(11.5–11.6 vs 11.2–11.5).

### Why 5.0 is out of reach on that case

The safety factor uses the 99th percentile of stress **over the material that is left**. The
highest stress in the bracket is at the root of the upright wall (around x 0–5, y 15, z 5–10),
where the shelf's bending moment passes into the bolted wall. In the part-only design space the
optimiser can't add material there. Remove 40 % of the part's lightly stressed material and the
same hot voxels are a bigger share of what remains, so the percentile rises even if no stress
anywhere goes up. From the solid part's own voxel stresses, leaving its hottest voxels exactly
as they are:

| Mass kept | Draft grid (9.5k voxels) | Fast grid (30k voxels) |
|---|---|---|
| 100 % | SF 5.38 | SF 5.04 |
| 80 % | 5.12 | 4.75 |
| 70 % | 4.99 | 4.62 |
| 60 % | **4.81** | **4.49** |
| 50 % | 4.64 | 4.35 |

So at 60 % the best possible p99 safety factor is about 4.5–4.8 in the voxel model, reached only
if the wall root keeps its full section and nothing else gets hotter. The stress-limited runs
get 4.15–4.47 verified; stiffness-only gets 3.77–3.96.

### Not done yet (waiting on the decision above)

Pipeline option, API field, UI control, the changed "does not constrain stress" texts,
evidence run, REVIEW row. Finish lines 4–6.
