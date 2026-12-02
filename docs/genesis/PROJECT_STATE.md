# FORGE: verified project state

Updated 2026-11-29 (brief 04 session). Every claim here was checked in that session or links to
the evidence that checks it. Where something was not checked, it says so. The day-by-day log is
`NEXT_CHAT_HANDOFF.md` at the repository root.

## In one paragraph

FORGE turns a plain-language part request into real OpenCascade B-rep CAD (17 parametric part
types plus a feature-based custom part), measures it, checks it with a validated linear FEA,
can carve it with a topology optimiser whose result is re-checked by a second, independent FEA,
and exports verified STEP/STL/3MF/PDF/DXF. It runs in a browser (keyless public website, once
the VM exists) or as a self-contained macOS app. It is a SLAY HACKS 2026 entry: deadline Mon
Dec 7, feature freeze Thu Dec 3, Matthew submits Sun Dec 6. One developer (Matthew) plus Claude
Code sessions. No Anthropic API key exists on this machine and none will be added: the Claude
path is implemented and unit-tested against a stand-in but has never run for real.

## Git and CI

Everything is on `main` and pushed (`git log origin/main` for the tip; Claude merges and pushes
fast-forwards itself since 2026-11-27). The repository is still private, so no one but Matthew
can read GitHub Actions: **CI was last confirmed green on 2026-11-12** (`068675b` backend +
frontend; `2b80a60` the Docker job). Every push since is unconfirmed until Matthew reads Actions
or makes the repository public.

## Tests (actually run)

| Suite | Result | When |
|---|---|---|
| Backend `pytest -q` | **1112 passed** (23 min 50 s) | 2026-12-01, the thin-wall integration (#42) |
| Browser `playwright test` | **43 passed** in one run (20.6 min) | 2026-12-01, the thin-wall integration (#42) |
| Desktop app smoke test (bare environment: start, part, FEA, STEP round trip, Draft generative, a clean stop by SIGTERM) | PASS | 2026-12-01, rebuilt clean on `3502a89` (521 MB; start 16 s, Draft generative 40 s, all 5 processes it started ended with it); on `84b230e` the whole backend suite passed on its own trimmed Python 3.12 (1072/1072, 24 min; none of `build.py`'s UNUSED packages was loaded) |
| Thread sweep: every size at 11 turn counts up to the cap, rods, bolts, nuts | 743 built, 0 failed | 2026-11-28, `ab05b2a` |
| `host_timing.py` against the local server (incl. sizing and the generative STEP download) | all rows within their limits | 2026-11-29, `6c39f97` |

## What works (verified by tests and evidence scripts)

- **Parts:** 17 templates, conversational edits with diffs and versions, feature → face
  highlighting, real ISO threads (≤ 52 turns, checked against the closed-form volume at any
  turn count), gears, pulleys, belt drives, hinge, snap-fit, standoff, sheet-metal bracket (L,
  U-channel or Z) with DXF, motor-mount assembly with measured mates, STEP import with bolt-pattern
  recognition and an adapter plate. Sweeps: `docs/evidence/features/`.
- **Offline parser:** three held-out sets of everyday requests read 48/59, 48/61 and 53/62
  completely right when first scored (`docs/evidence/parser/`); later rounds fixed what they
  found, so a fresh number needs a fresh set.
- **FEA:** linear static P2 tetrahedra validated against closed forms (`tests/test_fea.py`); load
  cases with an envelope, sliding supports, natural frequencies, mesh convergence; chat load
  checks answer from the fine mesh and state the normal mesh's difference; sizing searches on a
  coarse mesh and confirms on the fine mesh.
- **Generative design:** SIMP topology optimisation with multigrid CG, overhang rule, mirror
  symmetry, load cases, optional "Limit stress"; every result meshed and verified by the
  independent FEA; the design stays inside the original part by an exact signed distance
  (`reconstruct.PartSurface`, 2026-11-28); results saved beside the database (last 64) so links
  survive a restart; STL/3MF, and STEP as a verified faceted solid (`docs/evidence/generative/step.md`).
- **Design review:** each check warning or failure comes with its fix; a fix is kept only if the
  rebuilt part passes it and no other check is worse; fixes that change a fit are the user's call
  (`backend/forge/review.py`, `docs/evidence/review/`: in a 225-design sweep no kept fix failed its
  check and no design got worse). Chat questions are answered from measurements; "undo that" works.
- **Exports:** STEP/STL/3MF/PDF/BOM/JSON/DXF, each read back and checked before delivery.
- **Sharing and hosting guards:** read-only share links; anonymous per-browser workspaces, rate
  limits, a user's own key never stored or logged (`tests/test_public.py`).
- **Desktop app:** macOS arm64, about 520–530 MB, bundled CPython 3.12, one localhost port
  (`desktop/README.md`). Signing and notarisation are wired up and tested with an ad-hoc
  signature; a real signature needs Matthew's Developer ID certificate.
- **Deployment:** Docker Compose + Caddy for one x86-64 VM (`docs/DEPLOY_VM.md`), images built and
  started in CI (green on `2b80a60`).

## Implemented but not verified

- **The Claude path** (structured outputs, repair loop, bring-your-own-key): unit-tested against a
  stand-in only. No key; stated plainly in `docs/DEVPOST.md` §3.
- **The website:** live since 2026-12-01 at https://34-9-229-137.sslip.io (Google Cloud
  e2-standard-2, trial credit). It is 3–5× slower than the development Mac, so it sets its own
  limits (`docker-compose.prod.yml`; `docs/evidence/host-timing*.md`).
- **Windows and Linux desktop builds:** the manual "Desktop app" workflow exists; no run of it
  has been reported (Actions minutes are free once the repository is public).

## Not done

- Physical load test of a printed bracket (`docs/evidence/generative/print-test-plan.md`); user
  testing; the demo video (Matthew records it, `docs/demo/recording-guide.md`).
- One big helical gear pair (150:365 × 180 mm) exceeds the 45 s build limit (REVIEW decision 14:
  leave it, re-time on the host).
- Sheet metal beyond two bends with the same angle.

## Known limits (stated in the app and docs)

Linear-elastic isotropic FEA, ideal supports; a generative STEP is faceted (planar faces, not
smooth NURBS); the stress limit is a p-norm approximation and a target can be out of reach at low
mass; HTD grooves are an approximation; belts are drawn without teeth; FDM layer weakness is not
modelled. The full list: `docs/DEVPOST.md` §4.

## Where the detail lives

`docs/HANDOFF.md` (architecture), `docs/briefs/matthew-04-ship-it.md` (the plan to Dec 6),
`docs/SUBMISSION_CHECKLIST.md` (what the hackathon still needs), `docs/REVIEW.md` (older
branches and Matthew's decisions), `docs/streams/` (per-stream logs).
