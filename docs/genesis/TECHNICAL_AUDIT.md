# FORGE technical audit (2026-11-12)

Scope: the whole repository at `1dd6c02` plus the overnight branches. Method: reading the code
paths named below, whole-backend `pyflakes`, `pip check`, `git grep` for credentials, profiling
(cProfile) and the existing test suites. No security scanner or dependency-vulnerability audit
was run (no network audit tools were used). Severity: **P0** critical, **P1** high, **P2**
medium, **P3** low.

Nothing at P0 was found.

## Findings

| # | Sev | Finding | Evidence | Status |
|---|---|---|---|---|
| A1 | P1 | **The AI path has never run with a real key.** It is 15 % of the judging and the product's headline. | `SUBMISSION_CHECKLIST.md` row 3; `tests/test_ai.py` uses a stub. | Blocked: needs a key (Matthew). `scripts/eval_claude.py` is ready. |
| A2 | P1 | **No hosted demo; Docker images never built.** A working demo link is a required submission item. | `SUBMISSION_CHECKLIST.md` row 4; `docs/DEPLOY.md`; no Docker on this Mac. | Hosting chosen 2026-11-12 (one x86-64 VM); CI now builds and starts the images, with Caddy (green on `2b80a60`, after fixing FEA being off in the image: missing `libgomp1`); runbook `docs/DEPLOY_VM.md`. Blocked: renting the VM (Matthew). |
| A3 | P1 | **No LICENSE; repo private.** Source access is a required item; gmsh is GPL-2.0+. | `ls LICENSE*` finds nothing. | Decided 2026-11-27: MIT (`LICENSE`, README "Licence"); Matthew makes the repo public. |
| A4 | P2 | **One timed-out job kills every in-flight job.** `CadPool._reset()` kills all worker processes when any job times out; a `ProcessPoolExecutor` also breaks every pending future when one worker dies. On a shared host, a visitor's runaway build ends another visitor's 5-minute generative run with "CAD worker crashed". | `backend/forge/worker.py` (`run_sync`, `_relay`, `_reset`). | **Fixed** on `matthew/genesis`: generative runs have their own pool (`worker.POOL_LONG`, `FORGE_LONG_WORKERS`). Reproduced first: `tests/test_worker_isolation.py` shows the shared pool killing the run, and the separate pool keeping it. |
| A5 | P2 | **One large helical gear pair still exceeds the 45 s CAD timeout** (150:365, 30° helix, 180 mm face: 48 s). | `docs/evidence/features/sweep-gear-pair.md`; `docs/streams/c-hard-problems-log.md`, Task 4. | Partly fixed (`matthew/gear-timeouts`); accepted by Matthew (REVIEW decision 14, option a, 2026-11-12). Any timeout now tells the user what to change (`api.TIMEOUT_ADVICE`, tested). |
| A6 | P2 | **CI lints only three backend files.** Whole-backend `pyflakes` finds 12 warnings, all unused imports or variables (no undefined names). Six are deliberate availability-probe imports (`gmsh`, `skfem`, `pyamg`, `skimage`, `cadquery`). | `pyflakes forge scripts tests`. | **Fixed** on `matthew/genesis`: probes use `importlib`, dead code removed; `pyflakes forge scripts tests` is clean and CI now runs it. |
| A7 | P2 | **Timing-based limits depend on the machine.** The 45 s timeout, the 52-turn thread cap and the "draft ≈ ½ min" UI hints were measured on this Mac; a slower host turns accepted requests into timeouts. | `worker.TIMEOUT_S`; `threads.MAX_TURNS`; `Generative.tsx` header. | Open: re-time on the hosting machine before launch. |
| A8 | P2 | **Generative results live only in one API process's memory** (last 16 jobs). A restart, or more than one uvicorn worker, loses the download links. | `routes/generative.py` `_jobs`. | **Fixed** 2026-11-28: results are also saved beside the database (`generative/<job>.npz`, the last 64) and read back on export, owner-checked; `tests/test_generative_api.py` clears the memory and downloads again. |
| A9 | P3 | **`docs/NEXT_SESSION.md` is stale** (describes 2026-11-08: "merge the refactor first"). A new session reading it first would be misled. | The file's own date. | **Fixed** on `matthew/genesis`: marked out of date, points to `NEXT_CHAT_HANDOFF.md`. |
| A10 | P3 | **Rate limiting trusts one `X-Forwarded-For` hop by default.** Right for the shipped set-up (browser → Next.js rewrite → API), but exposing port 8000 directly lets a client rotate the header to dodge the limit. | `api.py` `TRUSTED_PROXIES`; `docs/DEPLOY.md` explains the setting. | Accepted, documented. Not changed: the default matches the architecture. |
| A12 | P3 | **One unlabelled control:** the design-name field in the toolbar had no accessible name (DOM scan of the main view, FEA tab and generative panel; contrast and keyboard order not checked). | `components/Toolbar.tsx` | **Fixed** on `matthew/genesis` (`aria-label`). |
| A11 | P3 | Small dead code: unused `pocket_r` in `fea.suggest` (assigned, then deleted), a placeholder-less f-string in `ai.py`, unused imports in `engine.py`, `pipeline.py` and two tests. | `pyflakes`. | **Fixed** on `matthew/genesis`. |

## Checked and found sound

- **Credentials:** `git grep` finds only placeholders, the key-format check and a test fake;
  `backend/.env` is ignored. BYOK keys are validated for shape, used per request, never stored
  or logged (`tests/test_public.py`).
- **Workspace isolation:** every project route goes through `_project_or_404(pid, owner)`;
  share tokens are matched against a strict pattern and expose one version read-only.
- **SQL:** every query uses parameters; the only f-string SQL is a `PRAGMA`/`ALTER` over a fixed
  table list in the migration.
- **Uploads:** STEP import is size-capped (12 MB) and parsed in the worker pool with a timeout.
- **Hangs:** CAD jobs run in worker processes with a hard timeout; gmsh runs in a child process
  with its own timeout.
- **Numerical honesty:** every number the docs quote comes from a script (`docs/evidence/`);
  tonight's speedups were checked to give bit-for-bit the same measurements.
- **Dependencies:** `pip check`: no broken requirements.

## Product and UX observations (not defects)

- The strongest demo (generative design, verified by a second solver) is three clicks deep
  (FEA tab → Generative design → Suggest). The guided demo and the start screen should lead
  there; see `PROJECT_VISION.md`.
- The app is honest about limits everywhere; keep it that way.
