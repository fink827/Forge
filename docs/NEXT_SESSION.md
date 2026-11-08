# Brief for Matthew's next Claude Code session

Open a new session on `Slay Hacks/forge/` and paste everything below the line.

---

Continue work on **FORGE**: our SLAY HACKS 2026 entry (deadline **Mon Dec 7, 2026**; feature
freeze Thu Dec 3, submit Sun Dec 6). I'm **Matthew, stream A: engineering, proof and
submission**. Read, in this order: `CLAUDE.md`, `docs/TEAM.md`, `docs/ROADMAP.md`,
`docs/HANDOFF.md`. The rules judges use are in `docs/HACKATHON_RULES.md`; what's still missing
for the submission is in `docs/SUBMISSION_CHECKLIST.md`.

## Where things stand (end of session 6, 2026-11-08)

- FORGE turns plain-language part requests into real OpenCascade B-rep CAD: 12 parametric
  families plus a feature-based custom part, real ISO threads, gears, pulleys, belt drives.
  It has conversational edits with diffs and versions, verified STEP/STL/3MF/PDF exports and
  dimensioned drawings.
- Validated linear FEA, with **self-weight/acceleration loads**, a **mesh-convergence check**,
  and a **sizing optimiser that streams every FEA run live** onto a mass-vs-safety-factor chart.
- Repo: **https://github.com/fink827/Forge** (private; `main` pushed 2026-11-08). Pushing uses
  an HTTPS token stored in macOS Keychain. There's no `gh` CLI on this Mac.
- **The pre-split refactor is done on the branch `claude/pre-split-refactor`**:
  - API routes in `backend/forge/routes/`;
  - store slices in `frontend/src/lib/store/`;
  - types per area in `frontend/src/lib/types/`;
  - templates parse their own phrases via `Template.parse_text`;
  - e2e split into `core`/`parts`/`fea` specs;
  - GitHub Actions CI;
  - the two-person team docs and Preston's first brief.

  **First job: make sure it's merged into `main` and pushed**, because Preston starts from it.
  CI has never run on GitHub yet, so watch the first run and fix whatever the Linux runner
  needs.
- Team: **Preston** (stream B: AI and hosting) has a Claude Max plan and API credits, and owns
  everything Claude-dependent. His first task is `docs/briefs/preston-01-vision-to-cad.md`.
  **I have no API credits**, so my sessions never use a key.

## Rules (keep following them)

- Work autonomously; keep quality high; never fake functionality; be honest about limits;
  never describe deterministic code (CAD, FEA, optimisers, the offline parser) as AI.
- Work on a branch per task (`matthew/<topic>`), small PRs, and stay in stream A files
  (`docs/TEAM.md`). Shared files get small, separate changes.
- After each item: the backend tests (`cd backend && .venv/bin/python -m pytest -q`, ~6–11 min,
  run in the background), `npx tsc --noEmit`, `npx eslint src e2e`, and `npm run test:e2e`
  (~5–7 min). Fix failures, then make a local commit, ending the message with the
  Co-Authored-By line. **Ask me before pushing** or creating anything online.
- Restart the backend after Python changes (`pkill -f "uvicorn forge.api"`, then
  `cd backend && nohup bash run.sh &`). It has no auto-reload. The frontend is usually already
  running on port 3000. Never `next build` into `.next` while dev runs.
- Don't open `.pdf` URLs in the browser pane; render PDFs with `pypdfium2` instead.
- Keep `docs/streams/a.md` up to date; once a week, fold `docs/streams/{a,b}.md` into README /
  HANDOFF / DEVPOST.

## My task queue (stream A, from `docs/TEAM.md`)

1. **Merge the refactor and get CI green on GitHub** (see above).
2. **A1: standoff/spacer template.** This is also the reference example of a template with its
   own `parse_text`.
3. **A2: fine and imperial threads** (M8×1, 1/4-20 UNC). Cite the tables; prove a bolt and nut
   mate with zero interference, with a positive control that collides.
4. **A3: generative design.** SIMP topology optimisation on the existing FEA mesh. Validate on a
   textbook case; output a smoothed STL, labelled honestly as a mesh. This is the headline
   engineering feature.
5. **A4: FEA depth.** Natural frequencies within 2 % of beam theory; a load-case envelope.
6. **A5–A6:** snap-fits, hinges, sheet metal + DXF flat pattern, ISO 286 fits; then assemblies.
7. **A7:** physical load test (print, load to failure, compare with FEA), user testing, video,
   screenshots, Devpost.

## Known limits to keep stating honestly

- FEA is linear and isotropic: one load case (a face load plus optional self-weight), fixed
  supports only, no threads.
- Belts are drawn without teeth; HTD grooves are an approximation; smooth-loft shells don't have
  uniform walls.
- The Claude path has never run with a real key (Preston's P0 eval will be the first time).
  The Docker images have never been built.
