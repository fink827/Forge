# Brief B1 afternoon run: log

<!-- The Summary goes here in Task 6. -->

## Run log

- **Start:** Tue 2026-11-10 19:22:49 EST (hard stop for new work: 23:37 EST).
- Model: Opus 5.5, medium effort, auto mode, unattended.

### Task 0 · Set up

- `caffeinate -dims -t 21600` started.
- `git status` clean on `matthew/voice-and-discovery` at `5916f9d` (the brief commit; one
  commit ahead of origin, not pushed).
- Backend health OK (17 templates, LLM not configured, BYOK); frontend dev server answered 200.
- Baseline `pytest -q tests/test_parser_corpus.py tests/test_fits.py tests/test_assembly.py`:
  **164 passed in 15.06 s**.

### Task 1 · Evidence for every quoted number (19:24 to 19:42) · `matthew/evidence`

- New `backend/scripts/feature_evidence.py` (14 groups: vibration, vibration_bracket,
  vibration_timing, load_cases, supports, assembly, overlap_timing, sheet_metal, snap_fit, fits,
  threads, step_import, standoff, hinge). Writes `docs/evidence/features/results.json` and a
  README generated from it. Full run 342 s on the Apple M1 (threads 92 s, the bracket on the
  static fine mesh 134 s).
- The committed run's `git_commit` reads `c43f233+uncommitted backend changes`: Task 2's first
  edits (`forge/report.py`, `forge/routes/fea.py`) were in the tree. No evidence group imports
  either file, so the numbers are unaffected; I kept the flag rather than hide it.
- To get the "static analysis's fine mesh" frequency (433 Hz) the script lifts
  `fea.MODAL_DOF_LIMIT` for that one call (the app refuses that mesh: 145,887 unknowns). The
  limit is restored afterwards; nothing in the app changed.
- New `backend/tests/test_feature_evidence.py` (8 tests, about 15 to 24 s): imports the cheap
  groups and checks them against closed forms. **8 passed.**
- Doc corrections (the docs were wrong, the code was right):
  1. `a.md` vibration table: 75.61 → 75.66 Hz (+0.30 → +0.36 %), 113.20 → 113.26 Hz
     (+0.11 → +0.15 %), 471.35 → 471.90 Hz (−0.23 → −0.12 %), 477.8 → 477.9 Hz
     (−0.40 → −0.38 %), 713.1 → 713.2 Hz (−0.90 → −0.89 %). The modal analysis is
     deterministic (two runs identical), so the old table predates a later code change.
  2. `a.md`: second-mode effective mass 18.9 % → 18.8 % (18.84 %).
  3. `a.md`: "all three levels within 0.4 % of theory" → within 0.5 % (+0.34 % to +0.42 %).
  4. `README.md` and `DEVPOST.md` (draft): "within 0.4 % of beam theory on a test beam" →
     0.9 %: the free–free wide-direction mode is −0.89 %.
  5. `a.md`: load cases "7.1 s of solving against 4.1 s" → 6.5 s against 3.9 s (timing).
  6. `a.md`: vibration run times bracket 4 → 3 s, bearing housing 1.5 → 1 s, enclosure 9 → 6 s,
     wheel 2.5 → 2 s, timing pulley 19 → 13 s, shaft coupler 11.5 → 7.5 s, spur gear 40 → 25 s
     (60,780 unknowns unchanged). Labelled "one run, wall-clock".
  7. `a.md`: overlap check "0.1 s to a motor-mount build (0.9 s in all)" → 0.06 s (0.55 s);
     spur pair 2.5 s → 2.1 s in all; helical 6.7 s → 6.0 s in all (the 0.25 s and 0.5 s held).
  8. `a.md`: "the 50-odd prompts of the create corpus" → 31 prompts. `DEVPOST.md` (draft):
     "54-prompt offline-parser corpus" → 52-prompt (31 create, 21 edit).
  9. `REVIEW.md`: "frequencies read about 3 % above the fine-mesh value" → the first frequency
     reads about 3 % above the static analysis's fine mesh (447 against 433 Hz). Against the
     frequency analysis's own fine level it is 2.1 %.
- Checked and right: every assembly number (9 parts, 36 pairs, 0 overlaps, 17/17 mates, M3×8,
  4 × 24.4113 mm³ = π/4·2.98²·3.5, M3×6 2.8 mm, M3×10, 0.094 mm gear gap), sheet metal
  (BA 4.5239, BD 3.4761, L 66.5239, DXF read-back), snap-fit (1.125 %, 6.30 N, 6.69 N, 2.38 %,
  1.43 %), the ten fits, threads (0 mm³ in phase, ~10 mm³ half a pitch off, 668.56 mm³ artefact,
  39.2 / 36.6 mm²), STEP import (4 × Ø3 on a 31 mm square, 4.5 deep, Ø22 boss, 44.6 × 44.6 × 5
  plate, all checks pass), standoff 171.2 mm³, hinge 0.3 mm / 0.3 mm, bracket 447 / 438 / 433 Hz,
  sliding supports (confined bar +0.01 %, fixed–guided −1.36 %, frequency +0.27 %), Al/PLA ratio
  −0.15 %, every test count quoted in `a.md`, the 128-bit share token.
- Not regenerated: "an AMG-preconditioned iterative eigen-solve was measured at 40–120 s"
  (that solver is no longer in the code; marked so in `a.md`). STEP-import numbers for the
  mounting plate, bearing housing, wrong-plate controls and the turned plate are asserted by
  `tests/test_step_import.py`, not stored in the JSON.
- Commits `c43f233` (script, test, doc fixes) and `818ae1a` (results).

### Task 2 · The PDF report catches up (19:40 to 19:45) · `matthew/pdf-report`

- `forge/report.py`: three new sections, printed only when the build has them.
  - **Assembly**: one overlap line ("No two parts overlap (36 pairs checked)." or each pair
    with its volume), pairs the kernel could not check, and a mates table (title, measured
    detail, holds yes/NO). Over 20 mates: the first 20 and "… and N more mates (all hold / k do
    not hold)". A long measurement is set smaller, then cut with "…".
  - **Flat pattern**: blank size, bend line position, angle, inside radius, K-factor, bend
    allowance, deduction, setback, holes, cut length, and a drawing at the largest of 1:1, 1:2,
    1:5 … that fits (outline and holes in black, bend line dashed orange), drawn from the
    build's `flat_pattern` summary fields.
  - **Load cases** in the FEA section: a table of each case (safety factor, p99 stress, max
    deflection) plus the envelope's safety factor. A run without cases prints as before.
- `forge/routes/fea.py`: a stored run with cases now also stores `cases` (name, safety factor,
  p99 stress, deflection) and `envelope_safety_factor_p99`. A single-case run stores exactly
  what it stored before.
- `bom_rows` untouched; no restyling.
- New `tests/test_report_sections.py` (5 tests): motor mount (mates, "No two parts overlap");
  `screw_length=12` (four overlaps of 24.41 mm³); sheet metal (66.52 mm, BA 4.524, BD 3.476,
  scale 1:1); a stored two-case run prints both names and the envelope, and a following
  single-case run stores no cases and prints no table; a bracket prints none of the sections.
  **5 passed.** Existing PDF tests: `test_fea.py::test_fea_run_stored_with_version_and_in_pdf`
  and `test_api_demo.py` (13): **all passed**.
- Looked at the rendered pages (pypdfium2 → PNG): the flat pattern measures 1:1 on the page;
  the mates table fits after shrinking long measurements.
- Backend restarted; `curl` of `/api/export/pdf` for the motor mount on port 8000 and through
  the frontend proxy on port 3000: 200, `application/pdf`, 87,858 bytes, all 17 mates in the
  text. The first `curl` right after the restart returned nothing (old server still shutting
  down); the retry worked.

## Needs a human

