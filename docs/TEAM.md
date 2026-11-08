# Working together on FORGE

How 2–3 people (each probably working with their own Claude Code) build FORGE in parallel
without stepping on each other. The plan itself is in [`ROADMAP.md`](ROADMAP.md).

## Who owns what

Ownership means: you can change these files freely; anyone else asks first (a one-line message
is enough) or sends a small PR the owner reviews.

| Stream | Owner | Roadmap items | Owns (after the pre-split refactor) |
|---|---|---|---|
| **A. AI and simulation** | You (lead), with Claude | Design agent, photo/sketch → CAD, AI design review, requirements → verification, generative design, FEA depth, the Claude eval | `backend/forge/ai*.py`, `backend/forge/agent/`, `backend/forge/fea*.py`, `backend/forge/routes/{agent,fea}.py`, `frontend/src/components/{Assistant,Simulate,Agent*}.tsx`, `frontend/src/lib/store/{agent,sim}.ts`, `frontend/e2e/{agent,fea}.spec.ts` |
| **B. Parts and manufacturing** | Teammate 1 | Part library (hinges, snap-fits, standoffs, clamps, knobs, sheet metal + DXF flat pattern, fine/imperial threads, ISO 286 fits), assemblies (mates, fastener selection, interference, exploded view, BOM) | `backend/forge/templates/` (new files), `backend/forge/assembly*.py`, `backend/forge/manufacturing/`, `backend/forge/routes/parts.py`, `frontend/src/components/{Parameters,Assembly*}.tsx` and the Make tab (in `Panels.tsx` today; the refactor moves it to `Make.tsx`), `frontend/src/lib/store/parts.ts`, `frontend/e2e/parts.spec.ts` |
| **C. Ship and proof** | Teammate 2 (when they join; until then, teammate 1 in week 4) | Hosting, share links + AR, recorded agent replays page, physical load test, user testing, video, screenshots | `docs/DEPLOY.md`, `docker-compose.yml`, `*/Dockerfile`, `.github/`, `frontend/src/app/share/`, `frontend/shots/`, `frontend/video/`, `docs/demo/`, `docs/screenshots/`, `docs/evidence/` |

**Shared files** (touched rarely, by small PRs merged the same day): `backend/forge/engine.py`,
`backend/forge/spec.py`, `backend/forge/templates/base.py`, `backend/forge/templates/__init__.py`
(the registry, one line per new template), `backend/forge/api.py` (app setup only, after the
split), `frontend/src/lib/types/common.ts`, `frontend/src/lib/api.ts`, `requirements.txt`,
`package.json` / `package-lock.json`, `README.md`, `docs/HANDOFF.md`, `docs/DEVPOST.md`.

**Docs without conflicts:** each stream writes its notes in `docs/streams/<a|b|c>.md`. Once a
week, you fold them into README / HANDOFF / DEVPOST in one commit.

## Before the teammate starts: the pre-split refactor (1–2 days, Stream A)

Today a few files are touched by almost every feature: `ai.py` (1,449 lines), `api.py`,
`store.ts`, `types.ts` and the single `e2e/demo.spec.ts`. With two people they'd conflict
daily, so split them first, with no behaviour change and all tests green:

1. `api.py` → `api.py` (app, middleware, rate limits) + `routes/{projects,fea,parts,agent,export}.py`.
2. `store.ts` → `store/` slices (`core`, `sim`, `agent`, `parts`) combined in one store.
3. `types.ts` → `types/{common,fea,agent,parts}.ts`, re-exported from `types/index.ts`.
4. Offline parser: each template declares its own keywords and extraction rules (a method on
   `Template`), so **adding a part family never edits `ai.py`**.
5. `e2e/demo.spec.ts` → one spec file per area.
6. GitHub Actions CI: backend tests + typecheck + lint on every PR (e2e nightly or on demand,
   because it's slow).

## Git workflow

1. **Everyone works in their own clone**, never a shared folder. Each person runs their own
   backend (port 8000) and frontend (port 3000). `backend/data/` (the database) is gitignored,
   so your projects stay yours.
2. **`main` is always green, and nobody commits to it directly.** Branch per task:
   `git switch -c <name>/<topic>` (e.g. `sam/standoff-template`).
3. **Small PRs**, at most 1–2 days of work each. A big feature lands as a series of PRs behind a
   UI flag, not as one giant branch.
4. **Rebase on `main` every morning:** `git fetch && git rebase origin/main`. Conflicts are cheap
   when they're one day old and painful when they're a week old.
5. **Before opening a PR:** run the backend tests for your area (`pytest -k <area>`), `npx tsc
   --noEmit`, `npx eslint src`, and the e2e spec for your area. CI runs the full backend suite.
6. **Review:** the other person skims every PR that touches a shared file. PRs that touch only
   your own files can be merged by you once CI is green. Squash-merge.
7. **Dependencies:** only one person changes `requirements.txt` or `package.json` at a time. Say
   so in chat first. Never hand-merge `package-lock.json`: take `main`'s copy and re-run
   `npm install`.
8. **No drive-by reformatting** of files you don't own, and no mass renames without warning.
9. **Daily 5-minute sync** (a message is fine): what I merged, what I'm touching today, what's
   blocking me. Mention any shared file you're about to edit.

GitHub's free plan doesn't enforce branch protection on private repos, so rules 2 and 6 are a
team agreement. CI still shows a red ✗ on a broken PR.

## If you both use Claude Code

- The repo's `CLAUDE.md` holds the project rules (no API keys in the repo, run tests before
  commits, honest claims only, file ownership). Every Claude session reads it automatically.
- Tell your Claude which stream you're on at the start of a session ("I'm on stream B; only
  change stream-B files and shared files via small PRs").
- Never let two Claude sessions edit the same clone at the same time.

## Onboarding a teammate (do this once the repo is on GitHub)

1. **You:** on github.com → the repo → Settings → Collaborators → Add people → their GitHub
   username. On Devpost, add them to the team (the rules require every member to be credited).
2. **Them:** clone, then follow `README.md` → Quick start (backend venv + `bash run.sh`,
   frontend `npm install && npm run dev`). Run `pytest` and `npm run test:e2e` once: if
   everything passes, the setup works.
3. **Them:** read `CLAUDE.md`, `docs/HANDOFF.md` (architecture), this file and `ROADMAP.md`.
4. **First task (half a day, a good tour of the code):** a **standoff / spacer** template
   (round or hex, length, thread or through-hole). It touches one new file in `templates/`,
   one registry line, its own tests, and nothing else.

## First two weeks for teammate 1 (stream B), with done-criteria

| # | Task | Done when |
|---|---|---|
| B1 | Standoff/spacer template | Builds for every valid parameter combination; hand-calculated volume test; feature → face test passes; offline parser understands "M3 standoff 10 mm" |
| B2 | Fine and imperial threads (M8×1, 1/4-20 UNC) | Thread tables cited in code; bolt + nut mate with zero interference (positive control collides) |
| B3 | Snap-fit clip / cantilever snap | Deflection and strain from the standard cantilever snap formulas; DFM warning when strain exceeds the material limit |
| B4 | Hinge (print-in-place and two-part pin hinge) | Clearance checked by interference test; motion preview of the leaf |
| B5 | Sheet-metal bracket + **DXF flat pattern** | Bend allowance from K-factor; the flat length matches the hand calculation; DXF opens in a viewer (LibreCAD/online) |
| B6 | ISO 286 fit advisor (H7/g6 etc.) | Limits match the ISO 286 tables for 3 sizes; shown on holes/shafts in the Make tab |
| B7 | Assemblies, part 1: mates (coaxial, coincident) + interference check across parts | A motor-mount + coupler + shaft assembly builds with zero interference; a deliberate clash is detected |

Each of these is a separate PR.
