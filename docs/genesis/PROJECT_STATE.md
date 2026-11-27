# FORGE: verified project state

Updated 2026-11-12 (overnight autonomous session). Every claim here was checked in that session
or links to the evidence that checks it. Where something was not checked, it says so.

## In one paragraph

FORGE turns a plain-language part request into real OpenCascade B-rep CAD (17 parametric part
types plus a feature-based custom part), measures it, checks it with a validated linear FEA,
can carve it with a topology optimiser whose result is re-checked by a second, independent FEA,
and exports verified STEP/STL/3MF/PDF/DXF. It is a SLAY HACKS 2026 entry: deadline Mon Dec 7,
feature freeze Thu Dec 3. One developer (Matthew) plus Claude Code sessions. No Anthropic API
key exists on this machine; the Claude path is implemented and unit-tested against a stub but
has never run for real.

## Git (2026-11-12, morning)

`origin/main` = `main` = `068675b`: everything above, including the three overnight branches
(`matthew/gt2-volume` → `matthew/gear-timeouts` → `matthew/genesis`), which Matthew merged and
pushed on 2026-11-12. **Linux CI (backend + frontend) green on `068675b`**, confirmed by Matthew.
Matthew merges and pushes himself (`docs/briefs/matthew-03-hard-problems.md`, "How Matthew works").

## Tests (actually run)

| Suite | Result | When, where |
|---|---|---|
| Backend `pytest -q` | 715 passed (22 min) | `matthew/gt2-volume` |
| Backend `pytest -q` | 721 passed (20 min) | `matthew/gear-timeouts` |
| Backend `pytest -q` | **746 passed** (20.7 min) | `matthew/genesis` at `015e35e`, 04:37 |
| Browser `playwright test` | **32 passed** (15.6 min) | `matthew/genesis` tip, 04:52 |
| `tsc --noEmit`, `eslint src e2e shots`, `pyflakes forge scripts tests` | clean | `matthew/genesis` |
| `next build` (production, `.next-build`) | succeeds | `matthew/genesis` |
| Random sweeps (older near-default 330 sets, newer 88, sheet metal 60, gear pair 30) | 0 failed except 1 gear pair over the timeout | `matthew/genesis` / `gear-timeouts` |
| Linux CI (backend + frontend jobs) | green | `068675b` (all overnight work), confirmed by Matthew 2026-11-12 |

## What works (verified by tests and evidence scripts)

- **Parts:** 17 templates, conversational edits with diffs and versions, feature → face
  highlighting, real ISO threads (≤ 52 turns), gears, pulleys, belt drives, hinge, snap-fit,
  standoff, sheet-metal bracket (L, U-channel or Z) with DXF, motor-mount assembly with fastener
  selection, measured mates and an exact overlap check. Random sweeps: `docs/evidence/features/`.
- **Measurement:** exact B-rep volume, area, centre of mass, bounding box; GT2 pulleys now
  integrated exactly; wall thickness by ray casting; print orientation.
- **FEA:** linear static P2 tetrahedra, validated against closed forms (`tests/test_fea.py`),
  load cases with an envelope, sliding supports, natural frequencies, mesh convergence,
  sizing optimiser.
- **Generative design:** SIMP topology optimisation with multigrid CG, overhang rule, mirror
  symmetry, load cases, optional "Limit stress" (p-norm, adjoint sensitivities); every result is
  meshed and verified by the independent P2 FEA. Evidence: `docs/evidence/generative/`.
- **Exports:** STEP/STL/3MF/PDF/BOM/JSON/DXF, each read back and checked before delivery.
- **Sharing:** read-only share links.
- **Public-hosting guards:** anonymous per-browser workspaces, rate limits, BYOK key never
  stored or logged (`tests/test_public.py`).

## What is implemented but not verified

- **The Claude path** (structured outputs, repair loop, BYOK): unit-tested with a mocked API
  only. Never run with a real key. Blocked on a key (Matthew's decision).
- **Docker images / hosting:** hosting decided 2026-11-12 (one x86-64 VM with Docker Compose
  and Caddy, `docs/DEPLOY_VM.md`). A CI job builds and starts the images, with and without
  Caddy, on push to `main`: **green on `2b80a60`** (2026-11-12, confirmed by Matthew; its first
  run found FEA off in the image, fixed by installing `libgomp1`). No VM rented, no hosted demo yet.
- **Wall times on an idle machine** for tonight's speedups: the machine was shared all night
  (load 5–23), so the times quoted are upper bounds.

## Incomplete or not started

- Big helical gear pair 150:365 × 180 mm still exceeds the 45 s timeout; the user gets advice
  with the timeout. Matthew decided to leave it (REVIEW decision 14, 2026-11-12); re-time on the host.
- Sheet metal: two bends done (U, Z); different angles per bend and more than two bends are not.
- Physical load test of a printed bracket; user testing; a new demo video (the current one
  predates the 2026-11-10 features).
- Repository licence: MIT (chosen 2026-11-27, `LICENSE`); gmsh stays GPL-2.0+ as a separate dependency. Making the repo public: Matthew, in GitHub's settings.

## Known limits (stated in the app and docs)

Linear-elastic isotropic FEA, ideal supports; generative output is a mesh (no STEP); the stress
limit is a p-norm approximation and a target can be out of reach at low mass; HTD grooves are an
approximation; belts are drawn without teeth; FDM layer weakness not modelled.

## Where the detail lives

`docs/HANDOFF.md` (architecture), `docs/REVIEW.md` (every branch, "Try it", decisions),
`docs/streams/c-hard-problems-log.md` (brief 03 work, numbers, what failed),
`docs/SUBMISSION_CHECKLIST.md` (what the hackathon still needs).
