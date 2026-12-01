# Design review: verified fixes for warnings and failures (stream E)

Branch `matthew/next-level`, base `17dff2d` (main on 2026-11-30), handed back rebased onto `950bb31`
as `matthew/next-level-on-main`. Built 2026-11-30 in the worktree `~/forge-wt-next` (servers on
8100 / 3100). No API key; nothing here is AI.

## What it is

Every build already ran engineering checks (wall thickness, hole edge distances, print orientation,
thread engagement, …) and showed pass / warn / fail. The design review makes FORGE act on them:

1. **With every build**, `build["review"]` lists each warning and failure with the ways to cure it: the
   exact change ("Wall thickness 1 → 1.6 mm"), why it works, and whether it needs the user's decision.
   A check nothing can cure says why in one sentence.
2. **Fix** (one option of one check) or **Fix all** applies the change, rebuilds the part with the CAD
   kernel and runs every check again, measured ones included.
3. **The rule:** a fix is kept only if, on the rebuilt part, its check reads what it promised **and no
   other check is worse than before**. If curing one check makes another worse, the cure for that one
   is tried on top, and the pair is kept only if together they leave nothing worse. Anything else is
   listed as "tried, not kept" with what the rebuilt part measured, and the design stays as it was.
4. A kept fix is an ordinary version in Design History (source "Review"), so undo, compare and
   restore work on it.

Where it shows: the **Design review** card at the top of the Analysis tab (issues, fix buttons,
"Fix all and re-check", the last run's before → after), a one-line strip in the chat tab and the
Params tab whenever a design has checks that need attention, a count on the Analysis tab, step 4 of
the guided demo, and the chat sentences "fix the warnings", "make it printable", "fix it"
(`review.is_fix_request`).

## How a fix is found

`backend/forge/review.py`.

- **A table of remedies** (`REMEDIES`): for each part type and check, which dimension cures it, in
  order of preference. This is the engineering knowledge, written down once; it holds no thresholds.
- **A search with the check as its oracle** (`_search`): the dimension is moved on a grid (0.1 mm;
  1 for counts and degrees; ISO 54 modules for gear modules) away from its current value, in both
  directions, until the template's *own* check function passes on a valid design. The first 64 steps
  are tried one by one, then doubling and bisection. Because the oracle is the check itself, a remedy
  can never disagree with the check it cures, and it is the smallest change on its grid (tested).
- **Measured checks** cannot be predicted from the parameters, so they are judged by rebuilding:
  - print orientation on a wheel: set the web flush, rebuild, read the overhang area again;
  - the web between a coupler's two bores (the ray-cast wall): lengthen the body step by step,
    doubling then bisecting, rebuilding each time, until the measured wall passes
    (`_search_measured`, at most 10 builds);
  - on any part type, a thinnest measured wall that equals a thickness parameter to 0.01 mm (a
    0.9 mm bearing lip or gusset, which no dimension check covers): that parameter is the wall, so it
    is raised to 1.2 mm and the wall measured again. Not for sheet metal (its thickness is the
    sheet's), and not for a dimension that a flagged check already cures with its own limit;
  - a round feature under Ø2 mm: a diameter parameter the smallest measured cylinder could belong
    to (the same size, or up to 0.6 mm larger for a clearance) is raised to 2 mm (a decision);
  - overlapping parts and mates have no cure of their own but are measured again after every fix:
    a motor mount whose hand-set 12 mm screws run into the motor is cured by the screw check's fix
    (the ISO 4762 length), and the exact boolean then finds no overlap.
- **Decisions.** A move marked `ask` changes how the part fits other parts or what it does (a bore, a
  tooth count, a module, an outside size, a hole position, a standoff's length). It is offered with
  its numbers and applied only when the user clicks that option; "Fix all" never applies it.
- **Stale clicks.** The browser sends the text of the option it showed; if the design has changed
  since (another tab), the option now reads differently and nothing is applied.
- **Strength.** When a finite-element run exists for exactly the current design and its safety factor
  is under 2, the card lists it and offers the existing sizing search (`fea.optimize`: repeated FEA,
  confirmed on the fine mesh) for the five part types it supports. No new solver code.

## One change outside the feature

`engine.analyse`: the measured-wall check is now judged to the micrometre (`round(min, 3)`). A wall of
exactly 1.2 mm measured 1.1999 (the ray starts 0.1 µm inside the surface; mesh coordinates are 32-bit)
and failed the "≥ 1.2 mm" limit it met, so a floor fixed to exactly 1.2 mm still warned. The reported
number is unchanged; only the comparison is. No tolerance was loosened: 1.199 mm still warns.

## Files

| File | What |
|---|---|
| `backend/forge/review.py` | Remedy tables, the search, `review()` (with every build), `run()` (fix, rebuild, verify), `describe()`, `is_fix_request()` |
| `backend/forge/routes/review.py` | `POST /api/projects/{id}/fix`, `POST /api/review/fix` (stateless) |
| `backend/forge/routes/chat.py` | "fix the warnings" goes to the review, not to an interpreter |
| `backend/forge/engine.py` | `build["review"]`; the micrometre comparison above |
| `backend/forge/worker.py`, `api.py` | job kind `review_fix`; router |
| `backend/tests/test_design_review.py` | 108 tests |
| `backend/scripts/review_evidence.py` | scenarios + random sweep → `docs/evidence/review/` |
| `frontend/src/components/Review.tsx` | `ReviewCard`, `ReviewStrip`, `FixOptions`, `FixTable` |
| `frontend/src/lib/store/agent.ts`, `lib/types/agent.ts` | `fixChecks`, `lastFix`; the types |
| `frontend/src/components/{Panels,Assistant,Parameters,Workspace,Sidebar}.tsx`, `lib/api.ts`, `lib/types/common.ts` | where the card, strip, count and label are mounted |
| `frontend/src/lib/store/core.ts` | the guided demo's new step 4 of 8 |
| `frontend/e2e/review.spec.ts` | 5 browser tests; `e2e/core.spec.ts` asserts the tour's new step |
| `frontend/shots/review.spec.ts` | `docs/screenshots/32-design-review-warnings.png`, `33-design-review-fixed.png` |

## Tests

`backend/tests/test_design_review.py`:

- **Closed forms (37 cases):** the value each fix proposes equals the number the rule gives by hand,
  written out in the test (4 perimeters × 0.4 mm; R = 0.5·t; hub = bore + clearance + 2 × 2 mm;
  L = √(1.5·h·y ÷ (strength ÷ modulus)); the next ISO 54 module above 0.83; …).
- **Smallest change:** for every searched fix on the closed-form cases and 80 random designs per
  part type, one grid step less does not pass.
- **Random sweep without the kernel:** 300 random designs per part type; every warning has a fix or a
  specific reason, every fix yields a valid design whose check passes, and the side effects a fix
  announces are exactly the checks it makes worse.
- **Rebuilds:** wheel (overhang area measured again), thin enclosure (ray-cast wall measured again),
  bracket, coupler (the search stops at the first passing length: one step shorter does not pass),
  standoff, bearing housing, snap-fit, plate, sheet metal, motor mount (assembly still sound; and the
  12 mm screw clash: four overlaps before, none after), pulley, custom block and a custom shell
  feature, a thin lip and a thin gusset, a hinge pin under Ø2 mm; all 17 part types as first built.
- **The rule:** with the real build but one check's status overwritten on the rebuilt part, a fix whose
  check does not pass is not kept, and neither is one that makes another check worse; "fix all" applies
  no decision on five designs that have one; a fix offered for an older state of the design is not
  applied to a changed one; sheet metal is never thickened to meet a printing limit.
- **Chat phrases:** 22 accepted, 13 left to the interpreter, and none of the app's suggestion chips,
  example prompts or parser eval sets is taken for a fix request.
- **HTTP:** the chat path, one check/one option, "fix all", no design, another workspace.

`frontend/e2e/review.spec.ts`: enclosure fixed from the card (before → after rows, parameters,
history, undo); "fix the warnings" in the chat on a wheel, then a bracket whose only cures are
decisions; a 15 kg load on the bracket sized from the card; the Motor Wheel template's warning fixed
from the Params tab; the motor mount's screw clash cured, overlaps measured again.

Runs on 2026-11-30 (this Mac, shared with another session's suites; load average 4 to 15):

- Backend, full suite: **1004 passed** in 30 min 06 s on `2604c0b` (897 existing + 107 new; load
  average 4 to 10). After it, one edit to `review.py` (an overlap "is measured again after the fix")
  and one more test: `tests/test_design_review.py` alone, **108 passed** (1 min 54 s). The full suite
  was not run a second time; the expected total is 1005.
- Backend, earlier targeted run: 489 existing tests in 19 files that touch builds, the API, the
  parser, reports and assemblies passed on the first backend commit (9 min 17 s).
- Browser, one full run of all 42 tests (37 existing + 5 new) on `19a314d`: **38 passed, 4 timed
  out** waiting for a computation (the guided demo's generative step, two generative tests, the new
  sizing test). The other session's browser suite was running on the same Mac; the load average went
  from 17 to 215 during the run. Re-run on their own at load 8 to 30: all four passed (guided demo
  3.5 min, sizing 5.0 min, the two generative tests 1.3 min each). The sizing test's own wait was
  also corrected: it now waits for the follow-up FEA before reading the chat, as the existing sizing
  test does. A generative draft run that takes 63 s in the browser at load 7 took over 120 s at
  load 17, which is those tests' limit.
- The series was then put on top of `main` = `950bb31` (branch `matthew/next-level-on-main`; one
  line of `Assistant.tsx` merged by hand, both engine labels kept). On that code: backend full suite
  **1043 passed** in 28 min 47 s (935 existing + 108 new; load average 10 to 17); 11 browser tests
  passed (the 5 new ones and 6 neighbours, 4.1 min). The full browser suite was not run again.
- `npx tsc --noEmit`, `npx eslint src e2e`: clean. `NEXT_DIST_DIR=.next-build npx next build`: compiles.
- Not run: the Mac app build and its smoke test; the suite on the app's own Python.

## Limits (say these wherever the feature is described)

- One dimension per fix, except the standoff's hole depth, which takes the length with it when a
  web must stay between the holes. A check that needs two dimensions changed together has no
  automatic fix and says so.
- The search assumes a check improves steadily as its dimension moves. The result is confirmed by the
  check itself, so a wrong assumption costs a missed fix, never a wrong one.
- Measured remedies exist for: the wheel's overhang, the coupler's web, a thinnest wall that is one
  thickness parameter, and as decisions a round feature under Ø2 mm, a pulley's flanges and a
  standoff's length. Other measured warnings are re-measured after every fix but have no cure of
  their own.
- Walls are ray-cast on the first component only (as before this work): a thin enclosure lid is not
  measured, so it is neither flagged nor fixed.
- No fix for: thread pitch too fine to print (it belongs to the thread size), GT2/HTD lands (the belt
  profile), a snap-fit hook's taper, the tessellation check, overlapping parts and mates.
- The checks are design-for-printing rules and rules of thumb. Passing them is not a strength
  guarantee; strength is the FEA tab's answer, and only for the load the user analysed.
- With a Claude key the fix phrases are still handled by the review's rules (deterministic), and are
  labelled "Design review · rules, verified by rebuild". The Claude path has still never run with a
  real key.
