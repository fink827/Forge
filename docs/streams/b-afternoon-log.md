# Brief B1 afternoon run: log

## Summary (read this first)

**Run:** started 19:22 EST, Task 6 finished 21:11 EST (1 h 49 min of the 4 h 15 min allowed).
Everything is committed on six new stacked branches on top of `matthew/voice-and-discovery`
(the five tasks, then the optional mobile check).
**Nothing was pushed or merged.** `git status` is clean.

| Task | State | Branch | Commit(s) |
|---|---|---|---|
| 1 Evidence for every quoted number | done | `matthew/evidence` | `c43f233`, `818ae1a` |
| 2 PDF report catches up | done | `matthew/pdf-report` | `6792384` |
| 3 Sweep the new part types | done | `matthew/robustness` | `4733290` |
| 4 Three UI rough edges | done | `matthew/ui-fixes` | `b3b7784` |
| 5 Fold the notes into the docs | done | `matthew/docs-fold` | `c2f197b` |
| 6 Verify and summarise | done | `matthew/docs-fold` | `33cd2f2` |
| Optional: mobile layout check | done | `matthew/mobile-check` | the commit that adds this line (`git log -1 matthew/mobile-check`) |

**Final test runs (Task 6, on `matthew/docs-fold`, backend restarted first, nothing edited while
they ran; the optional branch after it touched only frontend files and was checked with
`core.spec.ts`, 12 passed, plus `tsc` and `eslint`):**
- Backend `pytest -q`: **677 passed in 873.67s (0:14:33)**.
- Browser `npx playwright test`: **30 passed (10.9m)**.
- `NEXT_DIST_DIR=.next-build npx next build`: compiled, routes `/`, `/_not-found`, `/s/[token]`.

**Doc numbers corrected (the code was right, the docs were wrong), all in Task 1 below:**
the vibration table in `a.md` (five frequencies and errors, e.g. 75.61 → 75.66 Hz), the
second-mode effective mass (18.9 → 18.8 %), "all three mesh levels within 0.4 %" (→ 0.5 %),
"within 0.4 % of beam theory" in README and DEVPOST (→ 0.9 %: the free–free wide mode is
−0.89 %), five timing figures (load-case solve, vibration run times, overlap-check cost), the
parser corpus size (a.md "50-odd" → 31; DEVPOST "54" → now 104), REVIEW's "3 % above the
fine-mesh value" (it is 2.1 % above the frequency fine mesh, 3.2 % above the static one), and
`main`'s test count in the checklist (298 → 299). Every quoted number now comes from
`docs/evidence/features/results.json` (`scripts/feature_evidence.py`).

**Bugs the sweep found and how they were fixed** (Task 3):
1. Real helical threads past about 64 turns can't be built by the kernel (an M2 rod 35 mm long,
   an M24 bolt 500 mm): accepted, then a kernel error. → validation rule.
2. Threads that build but take longer than the app's 45 s CAD timeout. **An M3 bolt at the
   default 30 mm length returned 504 from the running app before any change.** → real threads
   capped at 52 turns per part (timed: ≤ 22.5 s at 52), with a message giving the longest
   length that fits; one test that built that M3 × 30 bolt now uses 12 mm (assertions unchanged).
3. Not a bug: a hand-set motor-mount screw length that runs into the motor is the documented
   clash demo; the sweep reports it as "flagged".
Final sweep: 360 sets, 175 refused, 179 ok, 6 flagged, **0 failed**. Plus: 52 parser phrasings
added to the corpus after small `parse_text` fixes, and clumsy refusal messages reworded.

**Needs a human** (details at the end of this log):
- ~~Decide whether bolts should get an ISO 4014 thread length by default instead of being refused
  when the full-length thread would exceed 52 turns (REVIEW.md decision 11).~~ Decided by
  Matthew on 2026-11-10: keep refusing.
- The 52-turn limit was timed on this M1 only; the hosted demo may need a lower limit or a
  longer `FORGE_CAD_TIMEOUT`.
- Review and merge the six branches (REVIEW.md rows 12 to 17); push them if you want them on
  GitHub.
- In the in-app browser's local workspace, an existing "Spur / Helical Gear" project gained a
  v3 (a motor mount) during the phone check; delete or ignore it.
- Unchanged from before: real-key Claude eval, hosting, Docker build, LICENSE, video, team info.

---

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

### Task 3 · Sweep the new part types (19:46 to 20:30) · `matthew/robustness`

- New `backend/scripts/sweep_templates.py`: 60 seeded random parameter sets per template inside
  each `Param`'s min/max (the threaded fastener: every size × kind once, 84 sets cut to 60 that
  still cover all 28 sizes and 3 kinds), checked with `resolve`, `build_design`, single valid
  solids, overlaps and mates for assemblies, a verified STEP export, and the build time against
  the app's 45 s CAD timeout. 4 worker processes; a build over the timeout is timed again alone.
  Tally in `docs/evidence/features/sweep.md`.
- **First sweep: 360 sets, 167 refused, 168 ok, 25 failed.** What failed and what I did:
  1. **Threaded rods and bolts past about 64 turns can't be built** (validation gap, a kernel
     limit): OpenCascade's helical sweep (`extrudeLinearWithRotation`) fails between 64 and 80
     turns for every size tried (M2, M6, M16, M24, 1/4-28; M24 already at 70). Examples: an M2
     rod 34.89 mm long, an M24 bolt 500 mm, a 1/4-28 rod 246 mm. A geometry fix would mean
     fusing helix segments whose seams line up, which is exactly the boolean artefact the
     threads branch guards against, so I added a validation rule instead.
  2. **Threads that build but take longer than the app's 45 s timeout** (validation gap). Timed
     alone: meshing a helical face grows steeply with its turns, whole builds take up to 18 to
     24 s at 45 turns, 22.5 s at 52, 23 to 37 s at 55 and 47 to 62 s at 60. **An M3 bolt at the
     template's default 30 mm length (60 turns) already returns 504 "CAD operation exceeded 45 s"
     from the running app** (checked with `curl` before any change of mine was loaded).
     Fix: `forge/threads.py` `MAX_TURNS = 52` real helical turns per part, with the reason and
     the longest length that fits in the message; enforced for bolts (thread length), rods,
     standoffs (holes and stud share the budget) and custom tapped holes. 52, not 50, because
     the existing test "a 1/2-13 threaded rod 100 mm long" (51.2 turns) must stay valid; its
     build takes 17.5 s.
  3. **Motor mount (15 sets): a hand-set screw length that runs into the motor.** This is the
     documented clash demo (REVIEW.md: "Motor screw length 12 (red clash)"): the overlap is drawn
     red and the screw check fails. Not a bug, so the sweep now counts these as **flagged**
     (built, problem reported by the app) instead of failed. Decision rule: honest and
     reversible; refusing them would remove a demonstrated feature.
  4. The first sweep drew `screw_length` and `thread_length` uniformly, so their "0 =
     automatic" value was almost never tried. They now draw 0 half the time.
- **Final sweep: 360 sets, 175 refused, 179 ok, 6 flagged, 0 failed (154 s).** Slowest accepted
  build 33 s with the workers sharing the CPU (a male-female M8 helical standoff at 51.6 turns).
- Clumsy refusal messages tidied (each a one-line change): negative walls ("would be −1.85 mm")
  now say the bore or hole is wider than the knuckle or body; "1 holes … don't" → "1 hole …
  doesn't"; the motor mount's "coupler would start −22.1 mm in front of the plate" → "… 22.1 mm
  behind the plate's front face".
- **Parser (step 4):** 53 phrasings for the six part types. 39 parsed correctly at first. Fixed
  in the templates' own `parse_text`: motor mount coupler length and "M5 base screws";
  sheet-metal "no holes"; hinge "3-knuckle" and "N holes per leaf"; standoff "M3 x 10";
  fastener lengths after a fine or inch size ("M8 x 1 hex bolt, 25 mm", "M24x2 bolt 80mm");
  a new `SnapFitTemplate.parse_text` for "a 45 degree lead-in" and return angles. One line in
  `ai.py`: "degree" and "degrees" added to the everyday words (they were reported as "Not
  understood" even when the angle was read). **52 of 53 now parse and were added to
  `tests/test_parser_corpus.py`.** Not fixed: "I need an assembly that mounts a NEMA17 motor,
  60 mm wide" builds a mounting plate (the subject is "assembly"; a parser-rule change in
  `ai.py`, out of scope).
- Test changed that I didn't write: `tests/test_threads_helical.py::
  test_clearance_capped_for_fine_threads` built an M3 bolt at the default 30 mm (60 turns, the
  spec that times out in the app). It now uses `length=12`; every assertion is unchanged and
  the test is about clearance capping, not length.
- New tests: `tests/test_template_sweep.py` (12 sets per template for the five non-helical
  templates, helical standoffs filtered out, as its docstring says; regressions with the exact
  failing parameters; the suggested length is accepted; a 52-turn rod builds), about 20 s.
- Tests run: the eleven touched files (sweep, hinge, standoff, sheet metal, assembly, snap-fit,
  parser corpus, fine/inch threads, custom ops, feature evidence, ai): **360 passed** in 256 s.
  `test_threads_helical.py` + `test_threads_fine_inch.py` + `test_standoff.py` +
  `test_custom_ops.py` with the first (60-turn) limit: 119 passed.
- Commit `4733290`.

### Task 4 · Three UI rough edges (20:31 to 20:41) · `matthew/ui-fixes`

1. **Tab row.** Measured first: at 1600 px the six tabs needed 410 px in a 391 px row, so
   "Make" ended 13 px past the panel. Now the buttons size to their label (`flex-auto`, no
   shrinking below it), with tighter padding (2 px), a 3 px icon gap, 11 px text and 12 px
   icons. At 768 to 1279 px the panel is 340 px and still overflowed by about 17 px, so the
   icons are hidden in that range only (`md:max-xl:hidden`); phones keep icons (their labels
   are hidden below 400 px) and 1280 px and up keep both. New e2e test in `core.spec.ts`
   checks every tab at 1100, 1280, 1440, 1600 and 1920 px: label text shown in full, not
   clipped (`scrollWidth <= clientWidth`), inside the panel. **I ran it against the old code
   too: it fails there** (first at 1100 px), and passes with the fix.
2. **STEP import screw size.** A "Screw: as detected / M2 … M12" select on the card
   (`Workspace.tsx`), stored as `imp.screw` and passed as `screw` by `importStep`
   (`lib/store/parts.ts`); a new file resets it to "as detected". The STEP-import e2e test now
   chooses M4 ("M4 as requested; the plate gets Ø4.5 clearance holes", still measured clean),
   goes back to "as detected" (Ø3.4) and builds the plate as before.
3. **Mates table.** `groupMates` in `Panels.tsx`: mates whose titles differ only in one
   number and that all hold with the same measured text share a row ("Screws 1 to 4, each
   through its clearance hole"; non-consecutive numbers read "1, 2 and 4"). A mate that does
   not hold is never grouped. The motor mount's 17 mates show as 8 rows. Checked the rule on a
   list with a failing "Screw 3" (node, outside the app): it stays on its own row and the
   other three group. The assembly e2e test expects 8 rows and 8 ticks.
- `npx tsc --noEmit` and `npx eslint src e2e shots`: clean after each change.
- e2e: `core.spec.ts` **11 passed**; `parts.spec.ts` **10 passed**.
- Screenshots retaken with `shots/assembly.spec.ts` and `shots/step-import.spec.ts`
  (23, 24, 25, 29, 30) and looked at: 23 shows all six tab labels ("Make" whole) and the
  8-row mates table; 24 the exploded view with the same table; 25 the four red 24.41 mm³
  overlaps with every mate still holding; 29 the new "Screw: as detected" select beside the
  thickness; 30 the plate on the ghosted motor. The other screenshots also show the tab row
  but were not retaken (their tab icons and text are 0.5 px smaller now; nothing else changed).

### Task 5 · Fold the notes into the main docs (20:41 to 20:44) · `matthew/docs-fold`

Nothing was removed from `docs/streams/a.md`.
1. **README.md**: template table gains the motor mount, sheet-metal bracket, snap-fit clip,
   hinge and standoff, and the fastener row now lists fine and inch sizes; new short sections
   for vibration / load cases / sliding supports, generative design, assemblies / fits / STEP
   import, and requests / sharing / reports (parser refusals, voice input, share links, the PDF
   sections); feature list: 16 part families + custom (was "10"), assemblies of up to nine
   parts (was "2-part and 3-part"), parser refusals and voice input added. "Not supported"
   still listed fine-pitch and non-metric threads and sheet-metal unfolding, which are now
   supported: replaced by what really isn't (multi-start, NPT, left-hand, #4 to #10 threads;
   threads over 52 turns; more than one bend). Test counts from `pytest --co -q`: **677**
   backend (was 596) and `grep -c "^test("`: **30** browser (was 16 in README); corpus 104
   (83 create, 21 edit; was "54"); the two new scripts listed.
   Caught myself twice while writing and fixed it before committing: the vibration analysis
   uses its own coarser mesh (I had written "the same mesh"), and the hinge has no overlap at
   the six angles tested (I had written "at any angle").
2. **HANDOFF.md**: a table of every module, script and component added on 2026-11-10 with its
   purpose and its tests, plus the changed files worth reading; counts updated (17 templates,
   677 / 30 tests, 31 screenshots). Every path checked with `ls`.
3. **DEPLOY.md**: new section. `scikit-image==0.26.0` (checked in `requirements.txt`; the
   Dockerfile installs that file), `/s/[token]` (calls `/api/share/<token>`), share links in
   SQLite vanish without a persistent disk (with every project), and the Docker image has
   still never been built. **Correction to the brief:** there *is* one new environment
   variable, optional: `FORGE_GENERATIVE_TIMEOUT` (default 600 s, `routes/generative.py`). The
   doc says "no new required variables, one optional" and why a proxy must allow long
   streamed responses. Also notes the 52-turn limit against `FORGE_CAD_TIMEOUT`.
4. **SUBMISSION_CHECKLIST.md**: re-dated (2026-11-10, 20:44 EST) and re-checked row by row.
   Changed: screenshot row (31 counted; which were retaken), source row (sixteen branches, no
   LICENSE), video row (the 2026-11-07 video shows none of the 2026-11-10 features), the
   credentials rule (the old text said the only `sk-ant-` string was a test fake; `git grep`
   also finds placeholders and the key regex, none real), the limits rule, and the judging
   row (677 + 30; `main` counted in a temporary worktree: **299** backend + 14 browser, the
   file said 298). The 🔲 rows only Matthew can do are unchanged.
5. `DEVPOST.md`: every `<!-- draft … -->` marker kept. One addition inside the draft-marked
   limits paragraph: real threads are capped at 52 turns per part (a limit, rule 7).
- Not touched: `docs/ROADMAP.md` says "298 backend + 14 browser tests" for day 0; `main` has
  299 today, and I can't tell what day 0 had.

### Task 6 · Verify and summarise (20:44 to 21:11) · `matthew/docs-fold`

- Backend restarted at 20:44. Full backend suite 20:44:50 to 20:59:25: **677 passed in
  873.67s**. Full browser suite 20:59:35 to 21:10:29: **30 passed (10.9m)**. No failures, so
  nothing had to be undone.
- `NEXT_DIST_DIR=.next-build npx next build`: compiled successfully.
- `docs/REVIEW.md`: rows 12 to 16 with "try it" lines and their tests, and decisions 10 to 12
  (the 52-turn cap, refusing rather than defaulting a bolt's thread length, "flagged" in the
  sweep). `docs/streams/a.md`: rows 12 to 16 in the branch table and a "try them" paragraph;
  the line saying all eleven were pushed now says 12 to 16 have not been. Checked the try-it
  line for branch 14 ("an M3 bolt 30 mm long" → refused with "at most 26 mm").
- Counts: README, HANDOFF and the checklist already had 677 / 30 from Task 5; the DEVPOST
  draft line updated 596 / 29 → 677 / 30 and the corpus 52 → 104 prompts (83 create, 21 edit).

### Optional · Mobile layout check (21:12 to 21:22) · `matthew/mobile-check`

Chosen over the hinge motion as the smaller, lower-risk of the two. At 390 × 844 in the in-app
browser I opened the motor mount, the sheet-metal bracket (and its Make tab) and a shared design
page, took a screenshot of each and measured every element's box. No page scrolls sideways.
Found and fixed:
1. **Motor mount: the components list covered most of the model.** On a phone the camera row
   wraps to two lines and the list (nine parts, fixed at `top-14`) sat on the second line,
   hiding "Reset" and much of the view. `ViewportHud.tsx`: the list folds to one line
   ("Components 9 ›", `aria-expanded`), starts folded below 640 px, and sits below the wrapped
   camera row on phones. Unchanged from 640 px up.
2. **The Share popover ran off the left edge** (x = −76 px; title, link and "Stop sharing" cut
   off): it was `absolute right-0` under a button in the middle of the phone toolbar.
   `Toolbar.tsx`: pinned to the screen edges on phones, as before from 640 px.
3. **Shared page header:** "Open a copy in FORGE" wrapped to three lines and spilled out of the
   header; the two download buttons were identical icons with no label on phones. `Share.tsx`:
   "Open a copy" on phones (full text from 640 px), STEP / STL always labelled (icons from
   640 px), so the design's name keeps about 58 px. While retaking the desktop screenshot I
   saw "Open a copy  in FORGE" with a double gap (the hidden part had become its own flex
   item) and fixed that too.
- The sheet-metal bracket and its Make tab (flat pattern) fit with nothing to fix.
- New e2e test in `core.spec.ts` ("phone, 390 × 844"): motor mount with no sideways overflow,
  the components list folded and opening on a tap, "Reset camera" not covered; the share
  popover inside the screen; the shared page's buttons inside the screen and on one line, the
  name readable. **Checked that it fails on the old code**: with the old toolbar (popover at
  −76 px) and with the old shared header. My first version of the one-line check compared
  box heights and *passed* on the old header (the button's height is fixed); it now compares
  `scrollHeight` with `clientHeight`. Also narrowed an over-broad filter that would have
  ignored the very overlays being checked.
- `core.spec.ts`: **12 passed**. `tsc` and `eslint`: clean. Retook `31-share-page.png` and looked
  at its header.
- Side effects in the in-app browser's local workspace (dev database only): typing "Make a
  NEMA 17 motor mount assembly" while an existing "Spur / Helical Gear" project was open added
  a v3 to that project (the existing behaviour of a create request in an open project), and I
  made a "Sheet-Metal Bracket" project. Its share links were revoked afterwards (the link now
  says "not shared any more").

## Needs a human

- **Long bolts are now refused unless a thread length is set** (Task 3). An "M8 x 80 bolt"
  (64 turns) or an "M3 x 30 bolt" (60 turns) used to time out or fail in the kernel; now the
  message says to set a thread length of at most 65 mm or 26 mm. A friendlier behaviour would
  be a default thread length from ISO 4014 (b = 2d + 6 for L ≤ 125 mm), which makes a real
  bolt shank plain under the head. That changes what an unspecified bolt looks like, so it is
  your call; I didn't do it. **Decided by Matthew on 2026-11-10: keep refusing.**
- The 52-turn limit was timed on this M1. A slower host (or the hosted demo) may need a lower
  limit or a longer `FORGE_CAD_TIMEOUT`.

