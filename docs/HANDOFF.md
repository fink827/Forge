# FORGE — handoff brief for the next Claude Code session

## What FORGE is
A hackathon entry (Devpost; the target is Best Overall / Best Technical Innovation). You type a
mechanical part in plain language and get **real parametric B-rep CAD** from CadQuery 2.8 on
OpenCascade 7.9. You can edit it conversationally or through its parameters, see measured
engineering analysis, and export verified STEP/STL/3MF/PDF/BOM/JSON. The governing spec is the
user's original "FORGE master prompt". The rules from it that matter most:

- No fake functionality, no canned demo responses.
- The LLM must never generate geometry or code.
- Clearly separate measured values, estimates and rules.
- Never claim FEA or safety certification.
- Explain unsupported requests instead of fabricating a part.

The user has no vision beyond that prompt. Keep building toward it, and tell them about any
gaps you find.

## Layout (repo root: `Slay Hacks/forge/`)
- `backend/forge/`
  - `templates/`: 17 templates: wheel, bracket, enclosure, gear (spur/helical), gear_pair
    (spur/helical), coupler, plate, timing_pulley, belt_drive, bearing_housing,
    threaded_fastener, motor_mount, sheet_metal_bracket, snap_fit, hinge, standoff, custom. Rotating templates implement `kinematics()` for the motion
    preview.
  - `assembly.py`: interference between components (exact boolean common, per pair) and
    measured mates (`Mate` in `templates/base.py`: coaxial, fit, contact, clearance);
    `fasteners.py`: ISO 4762 / 273 / 888 tables and screw-length selection. A template opts in
    with `check_interference`, `mates()` and `explode()`; `engine._assembly` runs them after
    the build and `build["assembly"]` / `build["explode"]` carry the result
    (`templates/motor_mount.py` is the example; `tests/test_assembly.py`).
  - `templates/sheet_metal.py` (+ `dxf.py`: R12 writer and reader; `export_bytes(spec, "dxf")`
    verifies by reading back), `templates/snap_fit.py`, `templates/hinge.py`, `fits.py`
    (ISO 286 tables, `/api/fits`). A template with `flat_pattern()` gets a DXF export and no
    print/machining estimates; one with `checks_for(p, material)` gets material-aware checks.
  - `importer.py`: STEP import, hole and bolt-pattern recognition, adapter-plate design and its
    measured fit check (`/api/import/step`); `routes/share.py` + `db.shares`: read-only share
    links, shown by `frontend/src/app/s/[token]` (`components/Share.tsx`).
  - `fea.py`: linear-static FEA (gmsh → P2 tets → vectorised stiffness → pyamg-preconditioned
    CG, direct fallback); faces matched to gmsh surfaces by centroid/area; validated in
    `tests/test_fea.py`. `/api/fea` runs it in the worker pool (90 s timeout). `_Model` holds
    the mesh, stiffness and mass; `run_fea(setup["cases"])` adds load cases with an envelope
    and `modal()` (`/api/fea/modal`) natural frequencies by shift-invert Lanczos on its own
    coarser mesh levels (`tests/test_fea_depth.py`; notes in `docs/streams/a.md`). Each has typed and bounded `Param`s,
    `validate`, `build`, `feature_tree`, `checks` and `derived`. `build` records a `History`:
    the solid after each named step, whose names must equal `FeatureNode` names. The engine
    uses it for feature → face attribution, and a test enforces that every face maps to a node.
    Assembly components without history set `Component.feature`.
  - `templates/custom.py`: ops hole, threaded_hole, circular/grid holes, pocket, slot, boss,
    revolve / loft / sweep (add or cut, or the base body when `base_shape` names them),
    linear_pattern (repeats an earlier hole/threaded hole/pocket/slot/boss), shell (top/bottom/
    both/none; lofts are hollowed by a shrunk-section cavity because OCC can't offset them),
    fillet and chamfer.
  - `threads.py`: ISO metric threads as the twisted extrusion of the exact transverse section
    (`threaded_cylinder`), cached fused tap tools, ISO 6410 simplified stand-ins for drawings.
    `Component` has `mesh_scale`, `wall_exclude`, `display_shape` and `drawing_note` for them.
  - `spec.py`: DesignSpec plus resolve/validate.
  - `engine.py`: build; single-pass BRepMesh tessellation with per-face `feature` tags
    (`attribute_face`); analysis (exact bbox — OCC optimal bounds on analytic faces, surface
    sampling around extreme mesh nodes on B-spline faces — ray-cast walls, print orientations); BOM rows
    in the build result; exports with re-import verification; HLR drawings; `thumbnail_svg`.
  - `worker.py`: process pool with a hard timeout. A pool can't stop one task, so a job that
    overruns kills the pool; `CadPool.run_sync` runs the other jobs that were in it once more in
    the new pool (streamed jobs, such as sizing, are not re-run), and `_reset` replaces only the
    pool a job really ran in.
  - `ai.py`: Claude structured outputs with a validation-feedback repair loop, plus the
    offline `RuleInterpreter`.
  - `api.py`: FastAPI app, rate limits, error handlers; endpoints in `routes/` (`meta`, `parts`,
    `fea`, `export`, `chat`, `projects`; shared models/helpers and the BYOK header in `common`).
  - `parsing.py`: shared offline-parser pieces; templates parse their own phrases via
    `Template.parse_text`.
  - `db.py` (SQLite, including the `thumbnails` cache keyed by spec hash) and `report.py`
    (PDF/BOM, including purchased hardware per template).
- `backend/tests/`: 1217 pytest tests (30–45 min; optimiser tests run real FEA and topology-optimisation loops).
- `backend/scripts/eval_claude.py`: Claude vs offline-parser eval (needs the user's key). (`.venv/bin/python -m pytest -q`).
- `frontend/src/`: Next.js 15, React Three Fiber, Zustand, Tailwind v4.
  - `lib/store/` (Zustand slices: `core`, `sim`, `agent`, `parts`), `lib/types/` (per area),
    `lib/api.ts`.
  - `components/`: `Viewport` (Z-up, picking, measure, section, x-ray, ghost compare), HUD,
    `Toolbar` (export with verification), `Sidebar`, `Assistant`, `Parameters`, `Panels`,
    `ComparePanel`, `ApiKeySettings`.
- `frontend/e2e/`: 47 Playwright tests in `core`, `parts`, `fea`, `generative`, `judge`, `review`, `ar` and `llm-providers` spec files (one of them runs only against `e2e/stub-openai.mjs`) (`npm run test:e2e`).
- `.github/workflows/ci.yml`: CI on every PR (see `docs/TEAM.md`).
- `frontend/shots/` + `shots.config.ts`: `npm run screenshots` regenerates
  `docs/screenshots/*.png` (31 Devpost images, 3200×1920, real headless WebGL).
- `docs/DEPLOY.md` (keyless hosting guide), `docs/DEVPOST.md` (submission draft),
  `README.md` (feature status and the measured/estimated breakdown).

## Modules added on 2026-11-10, and where their tests are

Everything here was merged into `main` on 2026-11-11 (branches listed in `docs/REVIEW.md`); per-feature
notes, numbers and limits are in `docs/streams/a.md`.

| File | What it is for | Tests |
|---|---|---|
| `backend/forge/topopt/` | Generative design (topology optimisation, mesh reconstruction, verification); see the next section | `tests/test_topopt*.py`, `tests/test_generative_api.py` |
| `backend/forge/routes/generative.py` | `POST /api/generative/stream` (a streamed run, NDJSON) and `GET /api/generative/{job_id}/export.{fmt}` (the result as STL/3MF, or STEP as a faceted solid, built once and kept) | `tests/test_generative_api.py`, `tests/test_generative_step.py` |
| `backend/forge/assembly.py` | Overlap between parts (exact boolean) and measured mates | `tests/test_assembly.py`, `tests/test_hinge.py` |
| `backend/forge/fasteners.py` | ISO 4762 / 273 / 888 tables, screw-length selection | `tests/test_assembly.py` |
| `backend/forge/templates/motor_mount.py` | NEMA 17 motor-mount assembly (the assembly example) | `tests/test_assembly.py` |
| `backend/forge/templates/sheet_metal.py` | Sheet-metal bracket with a flat pattern: one bend (L), or two (`form` U or Z, added 2026-11-12) | `tests/test_sheet_metal.py`, `tests/test_sheet_metal_two_bends.py` |
| `backend/forge/dxf.py` | R12 DXF writer and independent reader (flat-pattern export and its check) | `tests/test_sheet_metal.py` |
| `backend/forge/templates/snap_fit.py` | Cantilever snap-fit clip, beam formulas | `tests/test_snap_fit.py` |
| `backend/forge/templates/hinge.py` | Butt hinge assembly | `tests/test_hinge.py` |
| `backend/forge/fits.py` | ISO 286 hole-basis fits, `/api/fits` | `tests/test_fits.py` |
| `backend/forge/templates/standoff.py` | Standoff / spacer, parses its own phrases | `tests/test_standoff.py` |
| `backend/forge/importer.py` | STEP import, hole and bolt-pattern recognition, adapter plate and its measured check | `tests/test_step_import.py` |
| `backend/forge/routes/share.py` | Read-only share links (`db.shares`) | `tests/test_share.py` |
| `backend/scripts/generative_evidence.py` | Regenerates `docs/evidence/generative/` | (script; numbers checked by the topopt tests) |
| `backend/scripts/feature_evidence.py` | Regenerates `docs/evidence/features/results.json` and its README: every number the docs quote for the 2026-11-10 features | `tests/test_feature_evidence.py` |
| `backend/scripts/sweep_templates.py` | Random parameter sweep of the newer part types; writes `docs/evidence/features/sweep.md` | `tests/test_template_sweep.py` |
| `backend/scripts/topopt_bench.py` | Benchmarks for the topology-optimisation solver | (script) |
| `frontend/src/components/Generative.tsx` | FEA tab → Generative design mode | `e2e/generative.spec.ts` |
| `frontend/src/lib/store/generative.ts`, `lib/types/generative.ts` | Its state, stream handling and types | `e2e/generative.spec.ts` |
| `frontend/src/components/Share.tsx` | Share button, dialog and the shared page's viewer | `e2e/core.spec.ts` ("share link") |
| `frontend/src/app/s/[token]/page.tsx` | The `/s/<token>` route | `e2e/core.spec.ts` ("share link") |

Changed rather than added, with tests to look at: `fea.py` (vibration `modal`, load cases,
sliding supports: `tests/test_fea_depth.py`, `tests/test_fea_supports.py`), `threads.py` (fine
and inch sizes, the 52-turn limit: `tests/test_threads_fine_inch.py`,
`tests/test_template_sweep.py`), `ai.py` (refusals and ignored words:
`tests/test_parser_corpus.py`), `report.py` (assembly, flat-pattern and load-case sections:
`tests/test_report_sections.py`), `components/Panels.tsx` (grouped mates) and
`components/Workspace.tsx` (tab row, STEP import card, voice input: `e2e/core.spec.ts`,
`e2e/parts.spec.ts`).

## Generative design (`backend/forge/topopt/`, added 2026-11-10)
Deterministic topology optimisation of a part: the user picks fixed and loaded faces and a mass
target, an optimiser carves the part, the result becomes a watertight mesh, and FORGE's existing
FEA checks it. None of it is AI. Read `docs/streams/a.md` for use, numbers and limits.

- `solver.py`: 3D SIMP on a voxel grid. H8 elements (stiffness by Gauss quadrature), density
  filter + tanh projection with β-continuation, optimality-criteria update with adaptive
  per-voxel move limits, passive solid/void regions, per-component supports, multiple load
  cases, events and a cancel flag. `optimize(problem, on_event, cancel)`, `analyse(problem, ρ)`.
- `multigrid.py`: the linear solver's preconditioner. Geometric multigrid whose coarse operators
  are exact Galerkin products built element-wise (a coarse voxel = the sum of its eight
  children), so a fresh hierarchy per iteration costs milliseconds. `BlockPattern` is the
  assembly pattern (one sparse-times-dense product per assembly). CG's matvec is threaded.
- `problem.py`: `problem_from_part(spec, setup, options)`. Ray-parity voxelisation of the
  tessellation, faces → grid nodes (same face ids as the FEA), keep shells around supports,
  loads and holes, keep-outs, mass target, minimum member → filter radius.
- `reconstruct.py`: density → mesh. Reports removed islands and filled cavities, marching cubes
  (scikit-image) at the volume-preserving level, Taubin smoothing, and exact surfaces: the
  original part's faces (or the bounding box) and round bores are intersected back in the
  *implicit* field before meshing. The part's surface there is an exact signed distance to its
  tessellation (`PartSurface`: nearest triangle from a grid of triangle boxes, side from the
  angle-weighted pseudo-normal), so nothing leaks out past a sharp edge; vertices within half a
  cell outside are put on the face, and `checks.outside_part_mm` says how far the mesh reaches
  out (0 on the default bracket at the draft and fast grids, measured 2026-11-28). The finished
  surface is tested for self-intersection in the 32-bit coordinates it is delivered in, and the
  vertices of any edge and triangle that cross go back to where marching cubes put them, with
  their neighbours (`checks.self_intersections`, `self_intersections_before`,
  `unsmoothed_vertices`, `unsnapped_hole_vertices`; a result that still crosses is refused).
  Thin walls (judge-pass log #42, 2026-12-01): before meshing, the field is measured along the
  three grid axes (`_run_thickness`); where a sheet is under 0.8 mm and the optimiser's voxel is
  solid, the sample is set to solid (`_repair_sheets`), so a single voxel layer keeps its
  voxels' thickness instead of whatever the iso level leaves of it. The delivered mesh's walls
  are then measured on every triangle (`thin_sheets`: two sides within 30° of parallel; a sharp
  edge is no wall; the original part's own thin walls are counted apart) and reported in
  `checks.thin_walls`, the panel's checks line and a note. A mesh that still crosses itself with
  every vertex put back is rebuilt once with no field sample within 0.02 of the iso level
  (`level_guard`). Evidence: `scripts/thin_wall_evidence.py` →
  `docs/evidence/generative/thin-walls.md`; log: `docs/streams/f-generative-thin-walls.md`.
  Mesh checks, STL and 3MF writers.
- `to_step.py`: mesh → faceted STEP solid (plane-preserving quadric simplification to ~6,000
  triangles, a shared-topology OpenCascade solid with whole flat faces, and checks before
  delivery: one valid closed solid, volume, two-way distance to the mesh, no self-intersection;
  on a failed check three sizes are tried, 6k, 12k, 24k, plus one retry at the same size when
  only a few small places are off).
- `verify.py`: gmsh tet mesh of the result (a ladder of crease angles, each with coarser sizes
  until the vertex budget is met and, after a size fails, sizes between it and the one that
  worked; then a coarser surface, then a labelled voxel fallback), supports and loads mapped by
  geometry, then
  `fea._analyse_mesh`, the solver core that `fea.run_fea` also calls.
- `pipeline.py`: `run(spec, setup, options, on_event, cancel)` chains the four and emits the
  stream's events; `stress_check` reads the verification (report only). `benchmarks.py`:
  cantilever and MBB test problems.
- Options beyond the basics: `amfilter.py` (print direction: Langelaar's overhang filter inside
  the optimisation), mirror symmetry (`problem.half_problem`: half the part is solved), several
  load cases (`setup.load_cases`; each verified, the worst is the headline), and an MMA update
  (`Problem(update="mma")`; OC is the default).
- How a run ended: `optimize` returns `converged` (largest density change under `tol`) and
  `settle` (the last 10 iterations of the final stage: compliance change, voxels still moving
  by more than `tol`, and `settled` when both are under 0.5 %). Report only; it never stops a
  run. The pipeline's note and the UI say "settled" or "iteration cap" accordingly.
  `scripts/convergence_evidence.py` → `docs/evidence/generative/convergence.md` compares every
  demo at the cap with the same run continued to the tolerance.
- "Limit stress" (`options.target_sf`, API `target_sf`, added 2026-11-11): `Problem.stress_limit` =
  strength ÷ safety factor on the 99th percentile. `Simp.stress` (relaxed centre stress, p-norm,
  adjoint sensitivity), `Simp.responses`, `mma.py` (`mma_step`: several constraints, elastic
  variables, dual solved with L-BFGS-B). On only in the last two β stages (`stress_stage = -2`);
  the first two are the unchanged OC iterations. The result's `stress_limit` says target,
  optimiser figure and verified outcome. Tests: `tests/test_topopt_stress.py`. What was tried,
  and why a target can be out of reach: `docs/streams/c-hard-problems-log.md`.
- `_gmsh_worker.py`: gmsh runs in a child process with a time limit (it can hang on some
  surfaces and can't be interrupted in-process).
- API: `routes/generative.py`. `POST /api/generative/stream` (NDJSON) and
  `GET /api/generative/{job}/export.stl|3mf|step` (finished meshes stay in the API process's
  memory, last 16 jobs, and are saved beside the database as `generative/<job>.npz`, last 64, so
  links survive a restart; a STEP is built once in a CAD worker (`generative_step`) and kept as
  `<job>.step` with its report and SHA-256). Worker job kind `generative`;
  `CadPool.stream(..., cancellable=True)`.
- UI: the FEA tab has two modes, Analyse and Generative design (`components/Generative.tsx`,
  `lib/store/generative.ts`, `lib/types/generative.ts`). Supports and loads are shared with the
  FEA mode (`SupportsAndLoad` in `Simulate.tsx`). The viewport draws the live shape, the
  result, the original as a ghost and the verification stress map (`GenerativeMesh`).
- Tests: `tests/test_topopt*.py` (solver, problem, reconstruct, verify, overhang, symmetry),
  `tests/test_generative_api.py`, `frontend/e2e/generative.spec.ts`.
  Evidence: `backend/scripts/topopt_bench.py`, `backend/scripts/generative_evidence.py` →
  `docs/evidence/generative/`.
- Gotchas: gmsh hangs if a re-parametrised STL surface is meshed twice in one session, and its
  surface classification never returns on some meshes (a plate with nine holes) — hence the
  child process, one attempt per session, and the coarse-cell fallback in `verify.py`; two R3F meshes that swap in one slot need distinct `key`s or the
  second inherits the first's compiled material; scikit-image is a new dependency.

## Design review (`backend/forge/review.py`, added 2026-11-30)
Verified fixes for the engineering checks' warnings and failures. Deterministic rules and a search;
none of it is AI. Read `docs/streams/e-design-review.md` for the rule, the limits and the tests.

- `review(spec, checks)` runs with every build (`build["review"]`): per warning or failure, the options
  that cure it (`text`, `changes`, `ask`, `verify`) or the `reason` there is none. No geometry is built.
- `REMEDIES[template][check] = [Move, …]`: which dimension cures which check. `_search` finds the
  smallest change on a grid for which the template's own check passes (`evaluate` is the oracle).
  `MEASURED_REMEDIES`: cures for measured checks, known to work only after a rebuild
  (`_search_measured` rebuilds step by step). A `Move` with `ask=True` changes how the part fits
  others: offered, never applied by "fix all".
- `run(spec, check_ids, option)` (worker job `review_fix`): build, then one rebuild per fix; a fix is
  kept only if its check reads as promised on the rebuilt part and no other check is worse.
  `routes/review.py`: `POST /api/projects/{id}/fix`, `POST /api/review/fix`; `routes/chat.py` sends
  "fix the warnings" / "make it printable" (`is_fix_request`) there before any interpreter.
- A new part type or check needs an entry in `REMEDIES` (or a sentence in `NO_FIX`);
  `tests/test_design_review.py` fails when a parameter named there is renamed, and its random sweep
  fails when a warning has neither a fix nor a specific reason.
- UI: `components/Review.tsx` (card in the Analysis tab, strip in the chat tab), state in
  `lib/store/agent.ts` (`fixChecks`, `lastFix`), types in `lib/types/agent.ts`.
- Evidence: `backend/scripts/review_evidence.py` → `docs/evidence/review/`.

## MCP server, model providers and the design-brief benchmark (added 2026-12-03 to 12-05)
- `backend/forge/routes/mcp.py`: `/api/mcp`, Streamable HTTP, stateless JSON-RPC, 14 tools
  (`list_part_types`, `describe_part_type`, `build_part`, `check_strength`, `fix_warnings`,
  `save_design`, `check_requirements`, `size_for_load`, `start_generative`, `generative_status`,
  `check_assembly`, `flat_pattern`, `compare_designs`, `natural_frequencies`). Every tool wraps
  the same engineering code the app uses; FORGE calls no model here. Tests: `test_mcp.py`,
  `test_mcp_full.py`.
- `backend/forge/requirements.py`: `evaluate(spec, requirements)`, the deterministic checker
  behind `check_requirements` and the benchmark's grader (mass, size, fine-mesh FEA, FORGE's own
  checks, parameters, derived values). An unknown key or check id is refused, never ignored.
  Tests: `test_requirements.py`.
- `backend/forge/llm_compat.py`: `CompatInterpreter`, the in-app interpreter over an
  OpenAI-compatible API for a user's own Gemini, Groq or OpenRouter key (headers
  `X-LLM-Provider` + `X-LLM-Key`; a fixed allowlist of addresses; a custom endpoint only from the
  server's `FORGE_LLM_BASE_URL`/`FORGE_LLM_MODEL`). Same schema, validation and repair loop as
  the Claude path. Tests: `test_llm_compat.py` (stand-in provider). Real runs:
  `docs/evidence/assistant/`.
- `backend/forge/bench/` + `backend/scripts/agent_bench.py` (`run`, `status`, `grade`,
  `evidence`): a model gets a written brief and the MCP tools; the grader checks the saved design
  through its share link. Briefs in `backend/scripts/agent_briefs/` (`dev.json` 10, `test.json`
  30, with witness designs checked by `agent_brief_witness.py`); they were committed before any
  model ran: don't edit them after the fact. Transcripts and results: `docs/evidence/agent/`.
  Tests: `test_agent_bench.py` (scripted model, no network). Design: `docs/briefs/matthew-07-design-agent.md`.

## Hard constraints from the user
- **Never put a user's key on a hosted deployment.** Public FORGE runs keyless.
  Visitors may paste their own key in Settings: it's sent in the `X-Anthropic-Key` header (or
  `X-LLM-Provider` + `X-LLM-Key` for Gemini, Groq, OpenRouter),
  used per request, and never persisted or logged. `backend/.env` is git-ignored and holds only
  the developer's own key for local runs (since 2026-12-04: Matthew's free Gemini key, used by
  the benchmark and eval scripts; never print it, never copy it anywhere).
- Don't type API keys into the app's UI while testing. BYOK forwards them to api.anthropic.com.

## Environment gotchas (this Mac)
- `preview_start` by name fails because macOS denies the launcher access to ~/Desktop. Start
  servers with Bash in the background (`backend/run.sh`; `npm run dev` in `frontend/`), then
  `preview_start` with url `http://localhost:3000`.
- The browser pane is often hidden, which stops WebGL from rendering. Verify through the DOM or
  JS, or use Playwright.
- Never run `next build` into `.next` while dev is running; dev then returns 500. Use
  `NEXT_DIST_DIR=.next-build npx next build`.
- The backend has no auto-reload. Restart it after Python changes:
  `lsof -ti tcp:8000 | xargs kill`, then run `backend/run.sh` again.
- Python 3.14 venv at `backend/.venv`. Docker is not installed.
- `forge/` is now a local git repo (branch `main`) with no remote. The original Create-Next-App
  `frontend/.git`, which held a single scaffold commit, was moved out of the tree so the repo
  isn't nested.

## Verified
NL → CAD → conversational edit → measurements → verified exports through the HTTP API and the
real browser UI. Invalid edits are rejected with no new version. Gear-pair meshing has zero
interference. Workspace isolation, rate limits, and BYOK never touching the DB are tested. A
fake key reaches Anthropic and is rejected cleanly. The mobile layout fits 375×812 with a
working drawer.

## Not yet verified / open gaps (in priority order)
1. **Claude end to end with a real key.** Only auth rejection and stubbed-client tests exist.
   When the user has credits: run `scripts/eval_claude.py` (asks before spending, ~$1–3 on
   Opus 5.5) and the wheel demo in the browser. Watch latency (`FORGE_LLM_EFFORT=low`) and
   repair attempts; check Claude uses the `simulate` action for load questions.
2. **Hosting.** Needs the user's Render/Vercel (or VM) accounts; follow `docs/DEPLOY.md`. The
   Dockerfiles and compose file have never been built (no Docker here). Session 3 checked
   wheels, the 3.12 grammar, the musl lockfile entries and the production build, fixed the
   fresh-clone `.env` bug, and added a build-time smoke test. The X/GL library list for VTK is
   CadQuery's usual set, not verified on a real build.
3. **GitHub repo for Devpost.** Done: `github.com/fink827/Forge`, private, CI green on `main`
   since 2026-11-11. Still to decide by the user: make it public (or give judges access) and
   add a LICENSE.
4. **Interop proof (demo step 7).** The user opens an exported STEP in FreeCAD/Fusion/Onshape
   and an STL in a slicer.
5. **Devpost personal sections and demo video.** The user records locally with their key.
6. **Product gaps you could build next:**
   - Threads: ISO coarse and fine, UNC/UNF; no multi-start or NPT. Threaded parts take
     2–9 s to analyse (dense meshes); a tapped-hole pattern of 3 is ≈1.7 s to build.
   - HTD grooves are still an approximation (no ISO 13050 data); GT2 uses the
     community-measured droftarts profile. Pitch and OD are exact.
   - Smooth-loft shells have non-uniform walls (exact for ruled lofts); the measured wall is
     reported.
   - The custom template keeps per-build state on the singleton (`_display`, `_base_loft`);
     fine in the single-threaded worker processes, not thread-safe.
   - Workspace IDs are not real auth.
   - The rate limiter is in-memory per process. `FORGE_TRUSTED_PROXIES` (default 1) must
     match the real proxy chain on the chosen host, which hasn't been verified on Vercel/Render.
   - Feature highlight works per template step. Custom-part patterns highlight all instances
     as one node; there is no per-instance selection.
   - Optimiser: one sizing parameter per template, monotonic bisection (no multi-parameter or
     shape optimisation); ~30–40 s per request.
   - FEA: uniform traction or pressure on faces plus optional self-weight/acceleration along
     −Z; several load cases are analysed separately with an envelope (no factored
     combinations); natural frequencies are undamped; supports are fixed faces or
     frictionless sliding faces and pins (no friction, lift-off, contact or bolt preload).
   - Motion is a rigid-rotation preview; belts are a back band without teeth.

## Done in session 2 (2026-11-07)
Devpost screenshots, feature → face highlight, custom revolve/linear pattern/shell, timing
pulley and bearing housing templates, sidebar thumbnails, hardware in the BOM, and
spoof-resistant rate-limit IPs. Each item is a separate local commit. The mobile layout
(375×812) was re-checked after the thumbnails: no horizontal scroll, and the drawer rows fit.

## Done in session 3 (2026-11-07)
1. Offline parser hardening: a 54-case corpus of realistic prompts and the fixes it found
   (`tests/test_parser_corpus.py`).
2. Real ISO threads (fastener template, tapped holes) and helical gears/pairs.
3. Custom loft and sweep.
4. Docker review and fixes (see gap 2).
5. Measured GT2 groove profile.

Each is its own local commit. Devpost screenshots were regenerated, and three were added:
bolt, helical pair, duct.

## Done in session 4 (2026-11-07)
Real FEA (tab + "will it hold 5 kg?" in chat), motion preview, belt-drive template, GT2
pulleys 25× faster (single-wire rim + glue fusion; adaptive mesher surface control), drawing
views re-oriented to convention + dimensions (app and PDF), guided 60-second demo tour,
suggestion chips for every template (all parsed offline, tested), Claude eval harness,
elapsed-time indicators. New deps: gmsh, scikit-fem, pyamg (no Linux-arm64 wheels for gmsh/
pyamg → FEA reports itself unavailable there; x86-64 hosts are fine).

## Done in session 5 (2026-11-07)
FEA presets per part type (`fea.suggest`), load-driven sizing optimiser (`fea.optimize`, chat
`optimize` action, FEA-tab section; optional deflection limit), large-deflection warning, FEA
runs stored per version (`fea_runs` table) and printed in the PDF, PDF superscript/disclaimer
fixes.

## Done in session 6 (2026-11-07)
Live sizing progress: `fea.optimize(on_event=…)` emits `start` + one `eval` per FEA run (with
phase bracket/bisect/confirm and `ok`); `CadPool.stream()` relays them from the worker process via
a multiprocessing Manager queue; `POST /api/optimize/stream` serves NDJSON (verified unbuffered
through the Next.js proxy). The FEA tab shows the runs and a mass-vs-safety-factor chart while the
search runs and after it finishes.

Demo video: `npm run demo-video` (Playwright records the real app on the Metal GPU —
SwiftShader lost its WebGL context on heavy meshes) then `video/postprocess.py` (backend venv,
needs dev-only `imageio-ffmpeg`) speeds up only the logged computation waits 4× with an on-screen
label → `docs/demo/forge-demo.mp4` (~3:20). Raw `.webm` and `waits.json` are git-ignored.

## Done in session 6, part 2
Self-weight/acceleration body force (`setup.gravity = {g, direction}`; validated on a cantilever
under its own weight) and a streamed mesh-convergence study (`fea.convergence`,
`POST /api/fea/convergence`, "Mesh convergence · Check" in the FEA tab).

## User's to-do list (only the user can do these — don't block on them)
1. Test Claude with their own key: open localhost:3000, paste the key in the assistant key
   field ("remember" unticked), run the wheel prompt, then "Make the wheel 20% wider and add
   traction grooves", and confirm replies say "Claude · claude-opus-5-5".
2. Record the demo video with the key active: the steps above, plus Export → STEP and STL,
   then open the STL in a slicer on camera.
3. ~~Create a GitHub repo and push.~~ Done (`fink827/Forge`, private). Make it public or give
   judges access, and choose a LICENSE.
4. Fill in Devpost from `docs/DEVPOST.md` (bracketed parts, GitHub link, video link) and
   upload the images in `docs/screenshots/` (order listed in DEVPOST.md).
5. Optional: host a keyless live version per `docs/DEPLOY.md`.

## Definition of done (from the master prompt), current status
- NL part → genuine CAD ✅
- Shown in the browser ✅
- Conversational edits ✅
- Parameters and geometry stay in sync ✅
- Calculations use real model data ✅
- Valid STL/STEP ✅
- Save and reopen ✅
- Demo repeatable ✅ (15 screenshot scenes, 12/12 browser tests, guided demo tour)
- Deployed app works without manual intervention ❌ (needs the user's hosting accounts)
