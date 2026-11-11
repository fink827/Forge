# Review guide for the unmerged branches

Eleven branches are waiting for review. They are stacked: each starts from the tip of the one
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
(Linux, Python 3.12). CI has never run on this code: the tests have only been run on this Mac
(macOS, Python 3.14), so expect to fix something on the first run.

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

Whole suites: `cd backend && .venv/bin/python -m pytest -q` (15 to 20 minutes) and
`cd frontend && npx playwright test` (about 11 minutes). Don't edit source while they run.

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

## What a review cannot settle here

- No physical part has been printed or tested.
- The Claude path has never run with a real key.
- The Docker image has never been built (this Mac has no Docker), and it now needs
  scikit-image.
- Devpost paragraphs for all of this are drafts, marked as such in `DEVPOST.md`.
