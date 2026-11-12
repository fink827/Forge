# FORGE: future failure register

Risks that the current design or the plan to Dec 7 makes likely. Ordered by (probability ×
impact). "Guard" is what catches it early; "Prevent" is what to do before it bites.

| # | Risk | Prob. | Impact | Trigger | Early warning | Prevent | Guard |
|---|---|---|---|---|---|---|---|
| R1 | **The first real Claude run fails** (schema drift, repair loop never converges, latency over the UI's patience) and there's no time left to fix it | High | High (15 % of judging) | First run with a key, late | `scripts/eval_claude.py` pass rate | Run the eval as soon as a key exists; budget a day for fixes | The eval script; `tests/test_ai.py` stub contract |
| R2 | **Hosting on Linux arm64** (cheap VMs) silently disables FEA and generative design: gmsh/pyamg have no arm64 Linux wheels | Medium | High | Choosing an ARM host | `/api/health` → `"fea": false` | Pick x86-64 (`DEPLOY.md` says so) | Health endpoint; e2e `fea` spec |
| R3 | **Requests that build here time out on the host** (slower CPU, shared vCPUs): 45 s CAD timeout, 52-turn threads, gear pairs near the limit | High | Medium | Deploying | Sweep on the host: `sweep_templates.py --older --near` | Re-time on the host; set `FORGE_CAD_TIMEOUT`; decide REVIEW 14 | Sweep reports list "slow" sets |
| R4 | **One visitor's timeout kills another's job** (worker pool reset) | Medium on a public demo | Medium | Two visitors at once, one heavy request | "CAD worker crashed" in logs | Separate pool for long streamed jobs (audit A4) | A test that times out a build while a streamed job runs |
| R5 | **macOS vs Linux numerical differences** fail CI after merges (happened twice on 2026-11-11) | Medium | Low–medium | New tests with sorts or tight limits | CI red after a merge | Total orders (break ties), margins away from measured values | CI on every push |
| R6 | **Generative download links vanish** after an API restart or with several uvicorn workers | Low (single process) | Medium | Scaling the API | 404 on `export.stl` | Keep one worker, or move `_jobs` to disk/SQLite | e2e generative download test |
| R7 | **Feature creep past the freeze** (Dec 3) leaves the video and Devpost unfinished | Medium | High | Starting new features in week 4 | Checklist rows still ⚠️ on Dec 1 | Freeze means freeze; video and Devpost first | `SUBMISSION_CHECKLIST.md` |
| R8 | **OpenCascade boolean edge cases** (aligned helical seams, near-tangent faces) report wrong overlaps | Low | Medium | New assemblies with threads or gears | `unverified` pairs in assembly results | The vertex sanity check in `assembly._overlap`; screw-motion placement in tests | `tests/test_assembly.py`, `tests/test_overlap_clip.py` |
| R9 | **gmsh hangs** on new surfaces | Low (contained) | Low | Generative verification | Verify phase slow | Already in a child process with a timeout; keep it there | `tests/test_topopt_verify.py` |
| R10 | **Doc numbers drift** from the evidence after code changes | Medium | Medium (honesty rules) | Changing solver defaults | Evidence script diff | Regenerate evidence in the same branch; quote only `docs/evidence/` | `tests/test_feature_evidence.py` |
| R11 | **Licence conflict** if the repo goes public without a GPL-compatible licence (gmsh) | Medium | Medium | Making the repo public | — | Decide the licence first (audit A3) | Submission checklist |

## Architectural decisions to make now (cheap now, expensive later)

1. **Hosting architecture** (x86-64, one API process, one Next.js server): decides R2, R3,
   R6. Without it, every timing in the app is this Mac's.
2. **Where long jobs run** (R4): a second, small pool for generative/optimiser streams, before
   the demo is public.
3. **What the AI path's first job is**: the brief-to-part interpreter (exists) or the design
   agent (planned). The eval needs to target the one the video shows.
