# Autonomous work log (2026-11-12, overnight)

Times are America/New_York. The machine was shared with another workload all night (an iOS
simulator app; load average 5–23), so wall times are upper bounds.

## Before the autonomous window (with Matthew, 2026-11-11 evening)

- Brief 03 Task 1 (stress-constrained generative design) and Task 2 (convergence evidence)
  built, tested, merged and pushed by Matthew; `main` = `1dd6c02`; CI green on `9198e5b`.

## 01:30–02:10 · Task 3, exact GT2 pulley volume (`matthew/gt2-volume`)

- Reproduced: `Volume()` 4e-4 to 4e-3 high on GT2 pulleys vs `nurbs_volume`.
- Tried and dropped (with reasons in `docs/streams/c-hard-problems-log.md`): per-face
  corrections (OpenCascade's per-face contributions don't add up to the solid), the divergence
  theorem along the extrusion axis, NURBS conversion of single faces, adaptive Gauss.
- Chose OpenCascade's adaptive Gauss–Kronrod volume (1e-5 tolerance) for GT2 pulleys only.
- Tests: `tests/test_volume.py` (5); full backend suite **715 passed**.
- Commits `d2079a2`, `7f30c20`. REVIEW decision 13 resolved; README "Measured" bullet updated.
- Correction made on the way: the log first said the sweep re-draw checks 12 pulleys; counted,
  it is 10. Fixed in the log and the test now asserts exactly 10.

## 02:10–02:40 · Task 4, big helical gear pairs (`matthew/gear-timeouts`)

- Profiled the sweep's two failing sets; changed per-face integration, the exact bounding box
  and the overlap check (all same-answer; bit-for-bit on 37 components).
- Dropped: a second clipping round (slower), looser distance precision (no gain).
- 130:392 now 27.5 s (was 50); 150:365 helical 48 s (was 64), still over 45 s.
- Tests: `tests/test_overlap_clip.py` (6, including a clash control and a swallowed-part case);
  77 existing assembly/hinge/belt/thread/geometry tests pass. Gear-pair sweep: 1 failure (was 2).
- Commit `c534b3a`.

## 02:40– · Project Genesis documents (`docs/genesis/`)

- Wrote PROJECT_STATE, TECHNICAL_AUDIT, FUTURE_RISKS, PROJECT_VISION, MASTER_ROADMAP,
  ARCHITECTURE, DECISIONS, this log, NEXT_ACTIONS.
- Audit: no P0; three P1s all blocked on Matthew (key, hosting, licence); P2/P3 items listed
  with evidence.

(continued below as work proceeds)

## 03:00–03:07 · Fixes on `matthew/genesis`

- **Audit A4, fixed:** `tests/test_worker_isolation.py` first reproduced the defect (a build
  timing out in the shared pool ended a running generative job with "CAD worker crashed"), then
  generative runs moved to their own pool (`worker.POOL_LONG`, `FORGE_LONG_WORKERS`, default 1).
  Isolation + generative API tests: 28 passed. `DEPLOY.md` documents the extra worker (idle,
  warmed worker measured at ~125 MB; a working one not measured).
- **Audit A6/A11, fixed:** availability probes via `importlib`, dead `pocket_r`, unused imports.
  `pyflakes forge scripts tests` clean; CI now lints the whole backend.
- **Guided demo:** reordered (belt drive before the bracket) and a 7th step runs real draft
  generative design on the bracket and load the FEA step just used; the result is verified by
  the separate FEA as always. Browser test updated and passing (2.0 min). Button and docs say
  "2-minute guided demo".
- Commits `0b45edf`, `9eb5887`. Full backend and browser suites started at 03:07.
- 03:28: full backend suite on `matthew/genesis` (`9eb5887`): **723 passed** (20.7 min, load ~6).
  Browser suite started right after.

## 03:43–04:15 · Two-bend sheet metal, checks across everything

- Browser suite on `9eb5887`: **32 passed** (15.1 min).
- Brief 03 stretch done: U-channel and Z (`form`), 22 tests (closed forms, volume at K = 0.5 to
  1e-9, DXF with two bend lines, face attribution, refusals); sheet-metal sweep of 60 random sets
  0 failed. Form values renamed to `l_bracket` / `u_channel` / `z_bracket` so the panel reads
  "u channel"; the second flange is labelled "Second flange" (it is the middle of a U or Z).
  Checked in the running app: the prompt "sheet metal u-channel from 2 mm aluminium, 30, 50 and
  30 mm flanges, 60 mm wide" builds a U with holes in all three flanges.
- Full backend suite after the feature: **745 passed** (20.6 min).
- Frontend production build (`NEXT_DIST_DIR=.next-build npx next build`): succeeds; first load
  162 kB for `/`. (CI only type-checks and lints; this had not been run on these changes.)
- Regression sweeps with all of tonight's engine changes: older templates near their defaults,
  330 sets: 150 ok / 180 refused / **0 failed** (the same counts as the committed report); newer
  templates, 88 sets: **0 failed**, 1 flagged (the documented motor-mount clash demo).
- Screenshots 01 and 16 regenerated (they showed the old "60-second" button).
- Commits `7e07d1e`, `f01df62`, `ad4f947`.

## 04:15–04:25 · Small UX fixes

- A build that overruns the timeout now says what to change ("Make it smaller or simpler and try
  again", with the kinds of parts that take longest); test in `tests/test_worker_isolation.py`.
- Accessibility pass in the running app (main view, FEA tab, generative panel): every visible
  control has an accessible name except the design-name field in the toolbar; labelled it
  ("Design name"). Checked again in the app: 0 unnamed controls. (A script over the DOM, not a
  full WCAG audit: contrast and keyboard order were not checked.)

## 04:37–04:52 · Final verification at the tip of `matthew/genesis`

- Backend `pytest -q`: **746 passed** (20.7 min). Browser `playwright test`: **32 passed** (15.6 min).
- `tsc`, `eslint src e2e shots`, `pyflakes forge scripts tests`: clean. Production `next build`: succeeds.
- Conversation renamed "PROJECT GENESIS | Complete Audit, Architecture & Autonomous Development".

## Where the session stopped, and why

Stopped at about 04:55 ET, well before 10:00. Everything that remains is either Matthew's
decision (merges, REVIEW decision 14, key, hosting, licence), needs hardware or people (print
test, user testing, video), or is low value without those (persisting generative results on disk
matters only for a multi-process host that doesn't exist yet). Piling more unreviewed changes
onto three unmerged branches would cost Matthew more review time than it would save.

## After the session (2026-11-12, morning)

Matthew fast-forwarded `main` through `matthew/gt2-volume` (`7f30c20`), `matthew/gear-timeouts`
(`dd056b5`) and `matthew/genesis` (`068675b`), pushed, and reported both CI jobs (backend,
frontend) green on `068675b`: the first Linux run of the 36 new backend tests.
