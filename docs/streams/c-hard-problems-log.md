# Stream C: the hard problems (brief 03)

Log for `docs/briefs/matthew-03-hard-problems.md`. Newest task last. Every number here was
measured in this session on the Mac (8 cores, other work running: times are rough).

## Summary

- **Task 1 (stress-constrained generative design): shipped as "Limit stress", honestly labelled.**
  Branch `matthew/stress-constraint`. Sensitivities and the L-bracket benchmark meet their finish
  lines. The bracket target (verified safety factor ≥ 5.0 at 60 % mass, part only) is **not met
  and cannot be**: evidence run 3.77 → 3.90, peak stress 137 → 56 MPa, deflection +32 %.
  Matthew chose to ship it as a best-effort option (2026-11-11).
- **Task 2 (runs stop at the iteration cap): answered with numbers, cap kept.** Branch
  `matthew/topopt-convergence`. The runs do not converge in the same time (it takes 1.6–2.6×
  the optimiser time, and two of four still miss the tolerance at 300 iterations). Running on
  changes the verified results by a few per cent, always towards stiffer. No design or hero
  number changes; a capped run now says whether it had settled, with the numbers.
- **Task 3 (exact GT2 pulley volume): done.** Branch `matthew/gt2-volume`. OpenCascade's own
  adaptive integrator on the native shape, only for GT2 pulleys: within 2e-6 of the NURBS volume
  on every GT2 pulley tested, +15–30 ms per pulley on the default belt drive. REVIEW decision 13
  resolved.
- **Task 4 (big helical gear pairs time out): partly done.** Branch `matthew/gear-timeouts`.
  Same answers, faster: 130:392 now 27.5 s (was 50); 150:365 helical 48 s (was 64), still over
  the 45 s timeout. Sweep: 1 failure instead of 2. REVIEW decision 14: Matthew chose to leave it (option a).
- **Stretch (two-bend sheet metal): done** on `matthew/genesis`: U-channel and Z, closed-form checks for every number.

## Needs Matthew

1. `matthew/stress-constraint`: merged and pushed, CI green on 9198e5b (2026-11-12).
2. Heads-up on a number: before the evidence run I quoted a verified safety factor of 4.15 for
   the high-resolution stress-limited bracket. That was with the "normal" verification mesh. The
   evidence script uses the "fine" mesh, as for every other evidence run, and reads **3.90**.
   Every doc quotes 3.90.
3. `matthew/topopt-convergence`: merged and pushed (main = 1dd6c02, 2026-11-12).
4. `matthew/gt2-volume`, `matthew/gear-timeouts` and `matthew/genesis`: merged and pushed,
   CI green on 068675b (2026-11-12).
5. REVIEW decision 14: decided 2026-11-12, option (a), leave the one gear pair over the timeout;
   re-time it on the host.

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

### Shipped in the app (finish lines 4–6)

- `problem_from_part(options["target_sf"])` → `Problem.stress_limit = strength / target_sf`,
  99th percentile, last two β stages. API field `target_sf` (1–50). The result's `stress_limit`
  = {target_sf, limit_mpa, optimiser_mpa, optimiser_sf, verified_sf, reached, …}; the notes say
  "below the target you set" or "Stress limit reached"; `limits` swaps the "does not constrain
  stress" line for one that says what is and isn't constrained.
- UI (`Generative.tsx`): a tick box "Limit stress: safety factor ≥ [4]" under Mirror symmetry,
  a one-line caveat when it is on, and a green/amber box in the result with the target, the
  verified figure and the optimiser's own figure. Changing it marks a result as out of date.
- Texts changed: `pipeline.py` (limits, `stress_check` advice), `solver.py` docstring, the UI
  footer, README (two places), DEVPOST (§ limits, the feature paragraph, the tech paragraph),
  `streams/a.md` known limits, HANDOFF, the evidence README's closing line.
- Evidence: `generative_evidence.py --only bracket_part_stress` → the "Limit stress" section of
  `docs/evidence/generative/README.md` (run stamped with its own commit and date; the earlier
  runs' numbers and stamp are untouched: the results.json diff is additions only).

| Evidence run, high resolution, fine verification | Stiffness only | With the limit (target 5) |
|---|---|---|
| Verified safety factor (p99) | 3.77 | **3.90** (target not reached) |
| p99 von Mises | 13.25 MPa | 12.80 MPa |
| Peak von Mises | 137.2 MPa | **56.3 MPa** |
| Max deflection | 1.405 mm | 1.851 mm (+32 %) |
| Mass | 6.42 g | 6.47 g (target 6.65 g) |
| Optimiser time | 133 s | 155 s |

Run time (finish line 4), draft, whole run timed alone: 30.7 s → 36.9 s (optimise 14.1 → 21.8 s,
verify unchanged). Still inside the draft budget; the UI says "adds about half to the
optimising time".

Percentile floor on the evidence grid (71,680 voxels, from the script): 100 % mass 4.92,
60 % mass 4.40. So on that grid even the solid part reads under 5 in the voxel model.

### One more comparison, after the evidence run

The two-phase run loses the top bolt hole (as the stiffness-only run does): the optimiser leaves
the material around it unconnected, so the whole moment goes through the lower bolt. With the
limit on from iteration 1 the hole survives. Verified with the fine mesh (three runs side by
side, so times are not comparable):

| Run | Verified SF | Peak MPa | Holes lost | Mass |
|---|---|---|---|---|
| Fast, two-phase (default) | 4.06 | 101.0 | 1 | 6.45 g |
| Fast, limit from iteration 1 | 4.19 | 61.5 | 0 | 6.66 g |
| High, two-phase (the evidence run) | 3.90 | 56.3 | 1 | 6.47 g |
| High, limit from iteration 1 | 4.03 | 166.8 | 0 | 6.65 g |

No clear winner: from-the-start keeps the hole and reads 0.13 higher, but its peak at high
resolution is worse than with no limit at all (166.8 vs 137.2 MPa) and it costs about 60 % more
optimiser time. The default stays two-phase. The safety factors here differ by less than the
verification mesh moves them (4.15 "normal" vs 3.90 "fine" for the same design family).

### Tests added with the app option

- `tests/test_generative_api.py` (+4): a streamed run with `target_sf`, the wording with and
  without the limit, the problem builder (including the mirrored half), refusals.
- `tests/test_topopt_stress.py` (+1, 13 in all): the default bracket through the whole pipeline
  at draft: verified safety factor with the limit > 1.04 × without (measured 4.36 vs 3.96), same
  mass, result says the target wasn't reached.
- `frontend/e2e/generative.spec.ts` (+1): tick the box, target 5, run, read the box, the note,
  the limits text; un-tick marks the result out of date.

### Left open

- The corner of the L-bracket benchmark is not cut away; the peak falls by moving material.
- A limit that is reachable is met in the voxel model, but the voxel model and the P2 check
  differ by up to ~15 % at high resolution, so "target X → verified ≥ X" is not promised and
  the UI doesn't promise it.
- Keeping bolt holes connected would help the stress more than the constraint does on this
  part; that is a separate change (a connectivity or minimum-load-path rule for kept holes).

## Task 2 · The generative runs stop at the iteration cap

Branch `matthew/topopt-convergence`.

### What the iterations after the cap look like (draft, measured first)

Bracket part-only (9,501 voxels) and bounding box (7,056), last stage allowed 160 iterations:
both meet the tolerance (largest density change < 0.01) at iteration 178–179 instead of 105.
From iteration ~95 on, 1–25 voxels move by more than 0.01 per iteration, every one of them a
grey boundary voxel, and the compliance keeps falling slowly and steadily (33.226 → 33.177,
−0.15 %; 2.1748 → 2.1569, −0.8 %). So it is a boundary creeping, not a flip-flop.

### Tried and dropped

- **Lower floor on the adaptive move limit** (`move_min` 0.01 → 0.002 and 0.0005): identical
  runs to the last digit. The floor is never reached; the moving voxels are drifting one way,
  which the oscillation rule doesn't damp.
- **Stopping early when the design has settled**: it would end some runs before 105 and save
  time, but it changes every result, including the hero numbers, for no gain in what a user
  reads. Not done; the settle figures are reported instead.
- MMA at high β was not tried on the stiffness-only runs: the Task 1 runs with MMA in the last
  two stages (move 0.1) also end at the cap, with a larger last change (0.047–0.088).

### What changed in the code (report only)

- `solver.optimize`: every history row has `moving` (voxels whose density changed by more than
  `tol`); the result has `settle` = {window 10, compliance_change, moving, moving_share,
  settled}. `settled` = converged, or compliance change < 0.5 % and moving share < 0.5 % over the
  last 10 iterations of the final β stage. It never stops a run: the cap runs of the comparison
  below reproduce the evidence numbers exactly (21.73, 3.77, 15.20, 114.59).
- `pipeline.run`: a capped run that had settled says so with its numbers; one that hadn't keeps
  the old "still changing slightly" note. UI: "(iteration cap; settled)" or "(iteration cap)".
- `problem_from_part(options["stage_iters"])` for scripts.
- `scripts/convergence_evidence.py` → `docs/evidence/generative/convergence.{json,md}`.
- Tests (+3 in `tests/test_topopt.py`, one block added to the bracket test in
  `tests/test_topopt_stress.py`): the settle figures are recomputed from the history; a run cut
  short is neither converged nor settled; thresholds change the label and nothing else (the
  densities are bit-identical).

### The comparison (high resolution, fine verification, whole pipeline twice per demo)

| Demo | At the cap (105) | Run on | Verified SF | Verified deflection | Mass | Optimiser time |
|---|---|---|---|---|---|---|
| Bracket, bounding box (the hero) | not settled: compliance 0.66 % over the last 10, 0.44 % of voxels moving | 300, tolerance still not met | 21.73 → 22.46 (+3.3 %) | 0.0545 → 0.0506 mm (−7.1 %) | +0.10 % | 208 → 539 s |
| Bracket, part only | settled (0.07 %, 0.30 %) | 163, tolerance met | 3.77 → 3.86 (+2.3 %) | −0.7 % | +0.22 % | 123 → 198 s |
| Bracket, tip load, box | settled (0.29 %, 0.26 %) | 300, not met | 15.20 → 14.97 (−1.5 %) | −5.7 % | −0.05 % | 198 → 480 s |
| Motor-mount plate | settled (0.05 %, 0.40 %) | 260, met | 114.59 → 116.96 (+2.1 %) | −6.6 % | −0.06 % | 224 → 512 s |
| MBB beam 120×20×40 | settled (0.02 %, 20 voxels) | 150, met | compliance −0.05 % | | | 141 → 198 s |

Reading: the goal's first form (converge within the same wall time) is not reachable: the
tolerance costs 1.4–2.6× the optimiser time where it is met at all. The second form holds with
these limits: stopping at the cap moves the verified safety factor by 1.5–3.3 % and the mass by
0.2 % or less; the deflection is 1–7 % higher than it would be if the run went on, in every
demo, so the stiffness numbers quoted from the cap runs are on the low side (the hero's ×22.3
would be about ×24). The hero run is the one the app would label "iteration cap" rather than
"settled". At draft with the coarse check the safety factor moved by −9 % and +6 % on two
brackets; that is the verification mesh's own scatter (Task 1 saw 4.15 vs 3.90 between mesh
qualities), which is why the table above uses the fine mesh.

Open for Matthew (no action needed unless wanted): raising the cap for the high resolution
would make the hero about 7 % stiffer for about 2.6× the optimiser time, and would change every
hero number. Not recommended before the deadline.

**Update 2026-11-29.** The table above is from `81f6773`. `convergence.md` was regenerated on
`148a1b4` (the design kept inside the part by an exact distance, 2026-11-28). The direction
holds and the spread is wider: the verified safety factor moves by −0.8 % to +9.5 % when run on
(the hero: 21.60 → 23.65, deflection −8.2 %, mass +0.09 %, still not settled at the cap and
still short of the tolerance at 300 iterations); the part-only bracket now settles at 102
iterations and moves by −0.4 %. Every deflection is again lower when run on (−0.2 % to −8.2 %),
so the stiffness numbers quoted from the capped runs remain on the low side. Cap kept.

## Task 3 · Exact GT2 pulley volume, cheaply

Branch `matthew/gt2-volume`.

### What was tried

| Idea (from the brief and my own) | Result |
|---|---|
| Per-face sum of OpenCascade's volume contributions, correcting only the extrusion faces | **Wrong.** OpenCascade's per-face numbers don't add up to the solid's volume (a box with a hole sums to −251 mm³ for 5,623 mm³), so they can't be corrected face by face. Dropped. |
| Divergence theorem along the extrusion axis (extrusion faces contribute zero) | Not applicable as built: the pulley has cylinders whose axes are *across* the extrusion direction (the D-shaft flat's set-screw boss and the bore), so the planar faces alone don't close the integral. Would need a special case per feature. Dropped. |
| My own 1-D Gauss integral of each groove face (c·(t×d)·h/3) | Gave a different, larger total because of the same per-face bookkeeping problem (each face's contribution depends on the origin and on what OpenCascade does for the others). Dropped. |
| NURBS-convert only the extrusion faces | Per-face again; and 0.1–1.3 s. Dropped. |
| `BRepGProp.VolumeProperties` with an `eps` (adaptive Gauss) on the native shape | **Worse** than the plain rule: 0.4–4.4 % off. Not usable. |
| `BRepGProp.VolumePropertiesGK` (adaptive Gauss–Kronrod) on the native shape | **Chosen.** Tolerance 1e-5: within 1e-5 to 4e-8 of the NURBS volume on the five reference pulleys, 14–40 ms on a 20–60 tooth pulley. (1e-4 is faster but up to 1e-5 off; 1e-6 is slower and no closer.) |

Why only GT2 pulleys: over every swept parameter set (`sweep_templates.py` seed 20261111, 30
per older template and 10 per newer one; 281 components), gears also have spline extrusion
faces but the plain rule is within 3e-5 there, and GK on a big gear pair cost up to 2.4 s, so
gears keep `Volume()`. HTD pulleys have circular grooves (cylinders) and are exact already.
Every part without the flag is bit-for-bit unchanged (asserted for every template's defaults).

### What changed

- `Component.adaptive_volume` (`templates/base.py`), set by `pulley.py` and `belt_drive.py` for
  the GT2 profile only.
- `engine.volume(shape, adaptive)`: GK integration when asked, else `Volume()`. Used by
  `engine.analyse` (reported volume and mass), `verify_export` (STEP read-back compares like with
  like), `fea` (the mass in an FEA result) and `topopt.problem` (the original part's mass in
  generative design).
- The mesher's re-mesh guard (`engine._mesh`) now compares against the GK volume instead of the
  NURBS one: the same decision, 1.6–3 s cheaper on big pulleys.
- `tests/test_volume.py` (5 tests, 98 s): the default pulley, both default belt-drive pulleys
  and the 138-tooth `BIG_BELT` pulley; every GT2 pulley the older-template sweep accepted
  (re-drawn with the same seed: 10 pulleys, 2 single ones and 4 belt drives' 8); against `nurbs_volume` (1e-5) and a 0.01 mm mesh
  (1e-3); only GT2 pulleys flagged; reported volume and mass; STEP read-back.

### Numbers (re-timed at load ~5; medians of 7)

| | `Volume()` | Now reported | NURBS reference | Extra time |
|---|---|---|---|---|
| Driver pulley | 1,637.83 mm³ (+4.9e-4) | 1,637.03 mm³ (7e-7) | 1,637.03 mm³ | 14.5 ms |
| Driven pulley | 5,130.45 mm³ (+8.9e-4) | 5,125.91 mm³ (2e-9) | 5,125.91 mm³ | 27 ms |
| 280-tooth driven (BIG_BELT) | 1,085,960 mm³ (+1.6e-3) | 1,084,261 mm³ (4e-7) | 1,084,261 mm³ | 262 ms |
| 138-tooth driver (BIG_BELT) | 105,851 mm³ (+3.8e-3) | 105,446 mm³ (5e-7) | 105,446 mm³ | 145 ms |

Tests on the branch: full backend suite 715 passed (22 min, machine shared); no frontend change, so the browser suite was not re-run.

## Task 4 · Very large helical gear pairs time out

Branch `matthew/gear-timeouts` (stacked on `matthew/gt2-volume`).

**The machine was not idle tonight.** Another workload (an iOS simulator app) kept the load
average between 5 and 23. Every time below is therefore an upper bound, and the profile
*shares* were used to choose what to change. The two sets are the sweep's own
(`sweep_templates.py --older --only gear_pair --n 30 --seed 20261111`, re-drawn).

### Profile of the 150:365 helical pair before (cProfile on `build_design`, load ~11: 106 s)

| Where | Time | Why |
|---|---|---|
| Overlap check (`assembly._overlap`): the B-rep boolean common of the two whole gears | 40 s | OpenCascade intersects all ~2,000 flank faces against each other |
| `tessellate`: `face.Area()` and `face.Center()` | 25 s | two identical surface integrations per face, 2,074 faces |
| `analyse`: `shape.Area()` | 8 s | a third integration of every face |
| `exact_bbox`: refinement of every B-spline face | 12 s | each flank touches the end planes, so each was "at an extreme" |
| Build and meshing | 10 + 6 s | |

### What changed (all same-answer)

1. `tessellate`: one `SurfaceProperties` call per face gives both area and centre. It also returns
   the summed area (`_area`), which `analyse` uses instead of `shape.Area()` (falls back if a
   face had no mesh).
2. `exact_bbox`: a face is refined only in the directions where its mesh comes within
   10 × its measured deflection of the box so far (mesh nodes lie on the exact surface). Faces
   that can't reach the box are skipped in those directions.
3. `assembly._overlap` for pairs with ≥ 400 faces: both parts are cut to the overlap of their
   bounding boxes (+1 % pad); if the exact minimum distance between the pieces (BRepExtrema,
   multithreaded) exceeds 1e-3 mm and no solid of one lies inside the other, they are apart
   and no boolean runs. Otherwise the boolean runs on the clipped pieces.

Checks that the answers are the same:
- Every template's defaults plus a helical pair, a helical spur gear and a threaded fastener
  (37 components): bounding box, every face's area and centre, and the total area are
  **bit-for-bit** what the old code gives (compared against the previous `engine.py` in one
  process).
- `tests/test_overlap_clip.py` (6 tests): meshed gears are apart and the plain boolean agrees;
  gears turned half a pitch into each other clash with **the same volume as the plain boolean**
  (1e-6); a gear swallowed whole by a block is still reported (the case a distance test alone
  would miss); the template pair still has no clash.
- Existing assembly, hinge, belt-drive, helical-thread and geometry tests: 77 passed.

### Tried and dropped

- **Clipping a second time** to the overlap of the clipped pieces' own boxes: the second-round
  booleans on near-touching pieces cost 17 s; slower overall. Reverted.
- **Looser distance precision** (1e-4, 1e-3 mm) and the tree algorithm: 13–16 s whatever the
  settings.
- Containment tested against the whole parts: 0.5 s per point on a 2,000-face gear; now against
  the clipped pieces.
- Not tried (judged too much special-case code for the gain): a 2D transverse-section certificate
  for twisted-extrusion gear pairs (every section of a correctly phased helical pair is a
  meshing position of the spur pair, so no-overlap over one pitch of rotation would prove it).

### Result

| Set | Before (timed alone, 2026-11-11) | After (alone, load ~13–22) | In the sweep (3 in parallel) |
|---|---|---|---|
| 130:392, module 4.13, 8.35° helix, 58.7 mm face | 50 s | **27.5 s** | 34.5 s, ok |
| 150:365, module 1.85, 30.18° helix, 180.6 mm face | 64 s | **48 s** | 48.6 s, **over 45 s** |

Gear-pair sweep, seed 20261111, 30 sets: 21 ok, 8 refused (each with a message a user can act
on), **1 failed** (the 150:365 set). Report: `docs/evidence/features/sweep-gear-pair.md`. Slowest
accepted build in the sweep: 44.2 s (103:297, 38.8° helix), with three builds sharing the CPU.
What is left in the 150:365 build: the exact distance 13–16 s, meshing 11 s, build 8 s, bounding
box 4 s. The finish line ("both under 30 s timed alone, sweep 0 failures") is **not met**; the
choice between leaving it, a measured refusal and a longer timeout is REVIEW decision 14.

Tests on the branch: full backend suite **721 passed** (20 min, machine shared). No frontend change.

## Stretch · Sheet metal with two bends

On `matthew/genesis` (the overnight branch). `form` = "l_bracket" (unchanged: the one-bend code path is
untouched and its tests and evidence numbers are the same), "u_channel" (both bends the same
way) or "z_bracket" (second bend the other way); both bends share the angle and radius. The
parameter panel shows them as "l bracket", "u channel", "z bracket".

- Flanges dimensioned to the outside mould lines of the bends they touch: flat parts
  A − OSSB, B − 2·OSSB, C − OSSB; blank L = A + B + C − 2·BD; a bend line per bend at the middle
  of each allowance.
- The bent profile is built by walking the base's underside as lines and arcs (left turn: centre
  R + T away; right turn: R away) and offsetting by T; holes go along each flange's normal.
- `tests/test_sheet_metal_two_bends.py` (22 tests, 5 s): the L unchanged; **bent volume = L × W × T
  at K = 0.5 to 1e-9** for U and Z at 45° and 90° with two T/R pairs; outside dimensions of a 90°
  U (B tall, A across) and Z (A + C − T across, B tall); hole positions on the blank and removed
  volume; DXF read back with **two bend lines** at the computed positions; refusals that say what
  to change (U past 90°, flanges too short for their bends, middle-flange holes that don't fit);
  checks, derived values and feature tree; every face traced to its node; the offline parser
  reads "u-channel" / "z bracket" and three flange lengths; the FEA preset fixes the base and
  loads the other flanges.
- Random sweep, seed 20261112, 60 sets: 21 built (5 U, 9 Z, 7 L), 39 refused with actionable
  messages, **0 failed**. Existing sheet-metal, parser-corpus, feature-face and evidence tests:
  236 passed with the new file.
- Not done: different angles or radii per bend, more than two bends, hems, flanges along the
  other edges.
