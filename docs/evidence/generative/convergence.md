# Generative design: is the iteration cap the right place to stop?

Produced by `backend/scripts/convergence_evidence.py`; every number is copied from `convergence.json`.

A generative run ends when the largest density change of an iteration falls below 0.01, or after 105 iterations. The demo runs end at the cap. Here each one is run twice through the whole pipeline: as the app runs it, and with the last stage allowed to continue until that tolerance is met (300 iterations at most). "Settled" is what the app reports for a capped run: over the last 10 iterations the compliance changed by less than 0.5 % and fewer than 0.5 % of the voxels changed by more than 0.01 in any one of them.

| Demo | Stopped at the cap | Run on | Verified mass | Verified safety factor (p99) | Verified max deflection | Optimiser time |
|---|---|---|---|---|---|---|
| L-bracket, free to grow in its bounding box (98,838 voxels) | 105 iterations; settled: no (compliance 0.66 % over the last 10, at most 432 voxels = 0.44 % moving) | 300 iterations, tolerance still not met | 6.65 g → 6.65 g (+0.10 %) | 21.73 → 22.46 (+3.33 %) | 0.05453 mm → 0.05064 mm (-7.13 %) | 208 s → 539 s |
| L-bracket, material removed from the part only (71,680 voxels) | 105 iterations; settled: yes (compliance 0.07 % over the last 10, at most 216 voxels = 0.30 % moving) | 163 iterations, tolerance met | 6.42 g → 6.44 g (+0.22 %) | 3.77 → 3.86 (+2.25 %) | 1.405 mm → 1.396 mm (-0.69 %) | 123 s → 198 s |
| L-bracket, load on the tip, bounding box (98,838 voxels) | 105 iterations; settled: yes (compliance 0.29 % over the last 10, at most 258 voxels = 0.26 % moving) | 300 iterations, tolerance still not met | 6.65 g → 6.65 g (-0.05 %) | 15.20 → 14.97 (-1.45 %) | 0.0808 mm → 0.07619 mm (-5.71 %) | 198 s → 480 s |
| NEMA 17 motor-mount plate (127,764 voxels) | 105 iterations; settled: yes (compliance 0.05 % over the last 10, at most 514 voxels = 0.40 % moving) | 260 iterations, tolerance met | 13.36 g → 13.35 g (-0.06 %) | 114.59 → 116.96 (+2.07 %) | 0.004503 mm → 0.004208 mm (-6.56 %) | 224 s → 512 s |

Compliance in the optimiser's own model, cap → run on: L-bracket, free to grow in its bounding box: -4.26 %; L-bracket, material removed from the part only: -0.19 %; L-bracket, load on the tip, bounding box: -2.10 %; NEMA 17 motor-mount plate: -0.21 %.

MBB beam, 120×20×40: 100 iterations at the cap (settled: yes; compliance 0.02 % over the last 10, at most 20 voxels moving), 150 when run on (tolerance met); compliance 1.675 → 1.674 (-0.05 %); 141 s → 198 s.

Resolution: high; verification mesh: fine. Machine: macOS-15.6.1-arm64-arm-64bit-Mach-O, 8 cores, Python 3.14.3; commit `81f6773`; written 2026-11-12 00:35. Times are from runs made one after another on a machine that was also doing other work: read them as rough.
