# Print-test plan: does the generated bracket do what FORGE says?

Written by `backend/scripts/generative_evidence.py` from `results.json`. Nothing below has been measured on a real part yet: the tables hold **predictions** from FORGE's linear FEA, and blank columns for Matthew to fill in. This is roadmap item A7.

## What to print

1. The **original** default L-bracket (40 × 40 × 30 mm, 4 mm thick, PLA): in FORGE, Templates → L-Bracket → Export → STL.
2. The **generated** bracket: `docs/evidence/generative/bracket_box.stl` (the same bracket, 60 % mass target, free to grow in its bounding box).
3. Optional: `bracket_part.stl` (material only removed from the original shape).

Print all of them with the **same** settings, on the same printer, from the same spool:

- PLA, 0.4 mm nozzle, 0.2 mm layers, **100 % infill** (the FEA assumes solid material), 4 perimeters.
- Same orientation for all: wall face (the upright's back) on the bed, so the layers run along the tie struts and the shelf's bending direction. Supports as the slicer needs; note where they were.
- Weigh each part on a 0.01 g scale before testing. The printed mass against the predicted mass is the first check (a part printed at 100 % infill usually comes out a few percent light).

## Set-up (match the model)

- Bolt the bracket to a rigid vertical plate (steel or ≥ 18 mm plywood clamped to a bench) with two M4 bolts and washers through the two upright holes. The model holds the walls of those two holes rigidly and has **no wall behind the bracket**; a real wall also props the upright, which helps the original more than the generated part (see "Why the numbers may differ").
- Load: the model presses on the whole shelf. Put a flat, stiff pad (about 30 × 30 mm) on the shelf and hang the weights from it with a strap or wire, so the load is spread and its centre is at the middle of the shelf.
- Deflection: a dial indicator under the shelf's free edge, or a phone on a tripod photographing a steel rule next to the edge (read the edge's position in pixels; 0.05 mm is realistic with a macro shot).

## Test 1: stiffness (non-destructive, do this first)

Load 1, 2, 3, 4, 5 kg, read the deflection at each step, unload and check it returns. Plot load against deflection; the slope is the stiffness.

| Part | Predicted mass | Predicted deflection at 5 kg (49.05 N) | Predicted stiffness | Predicted deflection per kg | Predicted first-yield load, p99 stress | Predicted first-yield load, peak stress |
|---|---|---|---|---|---|---|
| original | 11.08 g | 1.215 mm | 40 N/mm | 0.2430 mm | 262 N (26.7 kg) | 65 N (6.7 kg) |
| generated, bounding box (`bracket_box.stl`) | 6.65 g | 0.055 mm | 899 N/mm | 0.0109 mm | 1060 N (108.0 kg) | 124 N (12.6 kg) |
| generated, part only (`bracket_part.stl`) | 6.43 g | 1.404 mm | 35 N/mm | 0.2809 mm | 186 N (18.9 kg) | 26 N (2.6 kg) |

The headline prediction is a **ratio**: the generated bracket should be about **22× stiffer** than the original at 40 % less mass. Ratios are much more trustworthy than the absolute numbers, because the unknown properties of the printed PLA cancel.

| Load | Original: deflection | Generated: deflection |
|---|---|---|
| 1 kg | | |
| 2 kg | | |
| 3 kg | | |
| 4 kg | | |
| 5 kg | | |
| Measured stiffness (N/mm) | | |
| Measured mass (g) | | |

## Test 2: failure (destructive)

Add weight in 0.5 kg steps (1 kg steps above 10 kg), hold each step for 30 s, until the part cracks, a bolt hole tears out, or the deflection keeps growing under a constant load. Record the last load held and photograph where it failed. Wear eye protection and keep feet clear of the weights.

Predicted: the generated bracket's first-yield load is **4.0×** the original's by the 99th-percentile stress and **1.9×** by the peak stress. The peak sits at sharp corners and support edges, where linear elasticity over-predicts stress, so the real ratio should lie between the two. The absolute loads in the table use the material table's 50 MPa for PLA.

| | Original | Generated |
|---|---|---|
| Last load held (kg) | | |
| Where it failed | | |
| Highest-stress region in the FEA (write it down *before* testing: FEA tab for the original, `bracket_box.png` or the stress view for the generated part) | | |

## Why the numbers may differ (decide before testing what counts as agreement)

- **Supports.** The FEA fixes the bore walls completely and has no wall contact. Bolted against a real wall the original's upright is propped and will be stiffer and stronger than predicted; the generated part has little upright left, so it changes less. Expect the measured stiffness ratio to be **lower** than predicted. To get closer to the model, put a 2 mm washer between the bracket and the wall at each bolt so the upright stands clear.
- **Material.** Printed PLA is typically 2.3–3.5 GPa in stiffness and weaker across layers (often 50–70 % of the in-plane strength); FORGE uses E = 3500 MPa and 50 MPa, isotropic.
- **Linearity.** The original is predicted to deflect 1.21 mm at 5 kg; near its failure load that is several millimetres, beyond small-deflection theory. PLA also creeps under a held load.
- **The optimiser maximised stiffness, not strength.** Its strength is a by-product that the verification FEA reports; nothing constrained it.

A reasonable bar: the generated part is clearly stiffer (at least several times, in the predicted direction), holds at least as much as the original before failing, and weighs within 5 % of its predicted mass. If it fails *earlier* than the original, that is a real finding: record it and the failure location in `docs/streams/a.md`, and do not quote the strength prediction on Devpost.
