# Review guide for the unmerged branches

**Status 2026-11-12: every branch in the table below (rows 1–25) is merged into `main` and
pushed; CI green on `068675b`.** The "Try it" column still works as a feature checklist, and the
decisions at the end that are not marked resolved are still open.

Seventeen branches are waiting for review: eleven from the 2026-11-10 day session and six from
that evening's hardening run (brief B1, log in [`streams/b-afternoon-log.md`](streams/b-afternoon-log.md)). They are stacked: each starts from the tip of the one
before, so they can be reviewed and merged one at a time, in this order, and every merge is a
fast-forward. This file says what to look at in each, in about 30 seconds per feature.
Details, numbers and limits are in [`streams/a.md`](streams/a.md).

Start the app first (`cd backend && nohup bash run.sh &`, `cd frontend && npm run dev`), and
restart the backend after switching branches: it has no auto-reload.

## How to merge

```bash
git switch main
git merge --ff-only matthew/<branch>     # the last branch you have reviewed
```

Merging a later branch brings every earlier one with it. Pushing `main` starts CI on GitHub
(Linux, Python 3.12). Rows 1 to 19 are merged and pushed (2026-11-11). CI's first run failed
before any test, on the runner's package mirrors (fixed in row 18); the next run reached the
tests: 675 passed, 2 failed on Linux/3.12, both fixed in row 19 (`streams/b-2026-11-11-log.md`).
**CI is green** on `main` at 7e2db0d (row 19): backend and frontend jobs pass; the e2e job is
started by hand and has not been run on GitHub.

## The branches

| # | Branch | Try it | Its tests |
|---|---|---|---|
| 1 | `matthew/generative-design` | L-Bracket → FEA → Generative design → Suggest → Generate | `pytest tests/test_topopt*.py tests/test_generative_api.py` |
| 2 | `matthew/fea-depth` | L-Bracket → FEA → Suggest → *Add a load case* → Run; then *Vibration* → Suggest → Find natural frequencies | `pytest tests/test_fea_depth.py` |
| 3 | `matthew/assemblies` | Type "Make a NEMA 17 motor mount assembly" → Analysis (mates) → Explode slider → Params: Motor screw length 12 (red clash) | `pytest tests/test_assembly.py` |
| 4 | `matthew/real-parts` | Start-screen examples for the sheet-metal bracket (Make tab, Export → DXF), the snap-fit clip and the hinge; Analysis → *Shaft and hole fits* → "40 H7/p6" | `pytest tests/test_sheet_metal.py tests/test_snap_fit.py tests/test_hinge.py tests/test_fits.py` |
| 5 | `matthew/threads` | "Make a 1/4-20 bolt 1 inch long"; Params → Thread size → M8×1 | `pytest tests/test_threads_fine_inch.py` |
| 6 | `matthew/standoff` | "male-female M4 standoff 12 mm long" | `pytest tests/test_standoff.py` |
| 7 | `matthew/parser-refusals` | "Create a lifelike alligator statue with segmented plates" (refused); "make a gator bracket" (built, "gator" reported) | `pytest tests/test_parser_corpus.py` |
| 8 | `matthew/fea-supports` | Any block → FEA → *Sliding faces (rollers, pins)* → click faces | `pytest tests/test_fea_supports.py` |
| 9 | `matthew/step-import` | Export any part as STEP, then start screen → *Import a STEP part…* → pick it → Build the plate | `pytest tests/test_step_import.py` |
| 10 | `matthew/share-links` | Toolbar → Share → open the link in a private window | `pytest tests/test_share.py` |
| 11 | `matthew/voice-and-discovery` | Microphone button in the prompt box (Chrome, Edge or Safari); the longer list of examples on the start screen | `npx playwright test e2e/core.spec.ts -g "voice"` |
| 12 | `matthew/evidence` | `cd backend && .venv/bin/python scripts/feature_evidence.py --only fits snap_fit`, then read `docs/evidence/features/README.md`; the doc corrections are listed in the log | `pytest tests/test_feature_evidence.py` |
| 13 | `matthew/pdf-report` | Motor mount → Export → PDF (mates and overlaps); sheet-metal bracket → PDF (flat pattern at 1:1); bracket → FEA with two load cases → PDF (case table) | `pytest tests/test_report_sections.py` |
| 14 | `matthew/robustness` | Params of a threaded fastener: M3, length 30 → refused with "at most 26 mm"; set Thread length 26 → builds. `docs/evidence/features/sweep.md` | `pytest tests/test_template_sweep.py tests/test_parser_corpus.py` |
| 15 | `matthew/ui-fixes` | Right-hand tabs at any desktop width ("Make" whole); STEP import card → Screw → M4; motor mount → Analysis → 8 mate rows | `npx playwright test e2e/core.spec.ts -g "tab labels"` and `e2e/parts.spec.ts` |
| 16 | `matthew/docs-fold` | README feature list and templates, HANDOFF module table, DEPLOY's new section, the re-checked submission checklist | (docs only) |
| 17 | `matthew/mobile-check` | Narrow the window to a phone (390 px): open the motor mount (components list folded), Share (popover on screen), open the link (one-line header) | `npx playwright test e2e/core.spec.ts -g "390"` |
| 18 | `matthew/ci-apt` | GitHub → Actions: the run for 111c2bd gets past "System libraries" and "OpenCascade imports" | (CI only) |
| 19 | `matthew/sweep-older` | Params of a spur gear: bore 60 → "use a bore of at most Ø27.7 mm", type 27.7 → builds. A belt drive with 138:280 GT2 teeth, 44.5 mm belt, 380 mm centres: builds in about 15 s (was 55 s, over the timeout). `docs/evidence/features/sweep-older.md` | `pytest tests/test_template_sweep.py` |
| 20 | `matthew/sweep-near` | `cd backend && .venv/bin/python scripts/sweep_templates.py --older --near --n 30 --seed 20261111` (about 2 minutes): 150 of 330 sets build, 0 failures; `docs/evidence/features/sweep-near.md` | `pytest tests/test_template_sweep.py -k near` |
| 21 | `matthew/stress-constraint` | L-Bracket → FEA → Generative design → Suggest → tick *Limit stress*, set 5 → Generate (draft, about 40 s): the amber box says "aimed for ≥ 5 … not reached at this mass target", safety factor about 4.4 (about 4.0 without the tick). `docs/evidence/generative/README.md`, section "Limit stress" | `pytest tests/test_topopt_stress.py tests/test_generative_api.py` and `npx playwright test e2e/generative.spec.ts -g "limit stress"` |
| 22 | `matthew/topopt-convergence` | L-Bracket → FEA → Generative design → Suggest → Generate (draft): the grey line under the result ends "105 iterations … (iteration cap; settled)" and the notes say how little was still changing. `docs/evidence/generative/convergence.md` | `pytest tests/test_topopt.py -k "settle or cut_short"` |
| 23 | `matthew/gt2-volume` | Belt drive (default) → Analysis: the driver pulley reads 1,637.03 mm³ (was 1,637.83: OpenCascade's plain rule, 0.05 % high); the driven one 5,125.91 (was 5,130.45). Any other part: same numbers as before | `pytest tests/test_volume.py tests/test_template_sweep.py -k "gt2 or volume"` |
| 24 | `matthew/gear-timeouts` | "Make a gear pair, module 4.13, 130 and 392 teeth, 8° helix, 59 mm face" builds (was over the timeout). Any assembly: same overlap result as before. `docs/evidence/features/sweep-gear-pair.md` | `pytest tests/test_overlap_clip.py tests/test_assembly.py tests/test_hinge.py` |
| 25 | `matthew/genesis` | Start screen → *Run the 2-minute guided demo*: it ends with a generative run on the bracket, verified. Type "sheet metal u-channel from 2 mm aluminium, 30, 50 and 30 mm flanges, 60 mm wide" → Export → DXF (two bend lines). `docs/genesis/` and `NEXT_CHAT_HANDOFF.md` | `pytest tests/test_worker_isolation.py tests/test_sheet_metal_two_bends.py`, `npx playwright test e2e/core.spec.ts -g "guided demo"` |

Whole suites: `cd backend && .venv/bin/python -m pytest -q` (15 to 20 minutes) and
`cd frontend && npx playwright test` (about 11 minutes). Counts and results of the last full run
are at the top of `streams/b-afternoon-log.md`. Don't edit source while they run.

## Decisions that are yours

Each of these is a choice a session made so the work could continue. Change any of them.

1. **Generative design:** Draft is the default resolution (Fast takes about 1½ minutes);
   sealed internal voids are filled, so a result can be heavier than its target; a bolt hole
   the load doesn't need can be dropped and reported; plates and pulleys are refused at coarse
   resolution with a 60 % target.
2. **Vibration analysis** uses its own, coarser mesh to stay interactive. On the default
   bracket its first frequency reads about 3 % above the static analysis's fine mesh (447 Hz
   against 433 Hz). The alternative is a
   finer mesh and 20 to 90 second runs.
3. **Assemblies:** the motor is a mounting envelope with no mass, left out of the totals. The
   overlap check now also runs on gear pairs (+0.25 s per build) and enclosures.
4. **Screw selection** picks the longest standard screw that fits a blind hole, and only
   warns when that gives less than one diameter of engagement.
5. **Snap-fit** strain is judged against strength ÷ modulus, the cautious end.
6. **Offline parser:** a request is refused when its subject names no part type and contains
   an unknown word. Unknown words elsewhere are reported, not refused.
7. **STEP import:** Ø5 holes are read as M6 tap-drill holes, not M5 threads.
8. **Share links** never expire and expose the project name and one version's specification.
9. **Voice input** never sends by itself: the text waits for Enter.
10. **Real helical threads are capped at 52 turns per part** (`forge/threads.py`). Past about
    64 turns the kernel's helical sweep fails; from about 55 turns a build gets close to the
    app's 45 s timeout (an M3 × 30 bolt already timed out). Timed on this M1 only.
11. **A long bolt without a thread length is refused**, with the longest thread that fits,
    instead of getting an ISO 4014 thread length (b = 2d + 6) automatically. The automatic
    length would be friendlier but changes what every unspecified bolt looks like.
    Matthew decided on 2026-11-10 to keep refusing.
12. **The sweep counts a hand-set motor-mount screw length that runs into the motor as
    "flagged", not failed**: it is the documented clash demo, and the app reports it.
13. ~~GT2 pulley volume and mass are reported from OpenCascade's `Volume()`, which reads up to
    0.4 % high on them.~~ **Resolved without a trade-off (row 23, 2026-11-12):** GT2 pulleys are
    now integrated with OpenCascade's adaptive Gauss–Kronrod rule (`engine.volume`), which
    agrees with the NURBS volume to 2e-6 and with a 0.01 mm mesh to 1e-3 on every GT2 pulley
    tested, for 15–30 ms more per pulley on the default belt drive (0.15–0.26 s on the
    138:280-tooth one). Every other part type is bit-for-bit unchanged.
14. **Very large helical gear pairs: one still times out** (row 24, 2026-11-12). The build and
    its checks got faster with the same answers: 130:392 at module 4.1 now builds in 27.5 s
    (was 50 s); 150:365 with a 30° helix and a 180 mm face takes 48 s (was 64 s), still over
    the 45 s timeout, and the full-range gear-pair sweep has 1 failure (that set) instead of 2.
    What is left in it: the exact distance between the two helical tooth zones (13–16 s, whatever
    OpenCascade's settings), meshing 11 s, the build 8 s. **Your decision:** (a) leave it (the
    user gets "CAD operation exceeded 45 s"), (b) refuse helical pairs past a measured
    teeth × face-width limit with the largest size that builds (needs timing on the hosting
    machine), or (c) raise the CAD timeout for gear pairs to 90 s. Recommendation: (a) until
    hosting exists; it affects only sizes far beyond hobby gears.
    **Decided (Matthew, 2026-11-12, option a):** leave it. The timeout message says what to
    change (`api.TIMEOUT_ADVICE`). Re-time the pair on the hosting machine once it exists; the
    48 s was measured on a heavily loaded Mac.
15. **Decided (Matthew, 2026-11-11, option A):** the generative-design test that checks the
    mapped load area now uses the limit `verify()` enforces (10 % plus the half-cell bevel)
    instead of a flat ±10 %, after Linux CI got 0.847 against macOS's 0.926.

## What a review cannot settle here

- No physical part has been printed or tested.
- The Claude path has never run with a real key.
- The Docker image has never been built (this Mac has no Docker), and it now needs
  scikit-image.
- Devpost paragraphs for all of this are drafts, marked as such in `DEVPOST.md`.
