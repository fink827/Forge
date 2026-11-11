# How FORGE is built

FORGE is built by **one person, Matthew** (repo owner; submits on Devpost), working with Claude
Code sessions. Several sessions can run at once (for example, an overnight run plus a daytime
session), so this file says how they avoid stepping on each other. The plan is in
[`ROADMAP.md`](ROADMAP.md).

**API credits:** Matthew has **no Anthropic API key** today. Everything is built and tested
against the scripted stub client, and the Claude path still needs its first real-key run. See
"API keys" below and the ⚿ items in the roadmap.

## Areas

The codebase splits into areas. A session works in one area per task, and touches shared files
only in small, separate commits.

| Area | Owns |
|---|---|
| **Engineering**: FEA, topology optimisation, part library, threads, assemblies | `backend/forge/fea.py`, `backend/forge/topopt/`, `backend/forge/templates/` (families), `backend/forge/threads.py`, `backend/forge/assembly*.py`, `backend/forge/routes/{fea,parts,generative}.py`, `frontend/src/components/{Simulate,Parameters,Generative}.tsx` and `Make*`/`Assembly*`, `frontend/src/lib/store/{sim,parts,generative}.ts`, `frontend/src/lib/types/{fea,parts,generative}.ts`, `frontend/e2e/{fea,parts,generative}.spec.ts`, `backend/tests/test_{fea,topopt}.py` and `test_<family>.py` |
| **AI** ⚿: the parser, Claude interpretation, eval, vision, the design agent | `backend/forge/ai.py`, `backend/forge/vision.py`, `backend/forge/agent/`, `backend/forge/routes/{chat,vision,agent}.py`, `backend/scripts/eval_claude.py`, `docs/eval/`, `frontend/src/components/{Assistant,ApiKeySettings}.tsx`, `Vision*`/`Agent*`, `frontend/src/lib/store/agent.ts`, `frontend/src/lib/types/agent.ts`, `frontend/e2e/agent.spec.ts`, `backend/tests/{test_ai,test_parser_corpus,test_eval_harness}.py` |
| **Hosting** | `docs/DEPLOY.md`, `docker-compose.yml`, `*/Dockerfile` |
| **Proof and submission** | `frontend/{shots,video}/`, `docs/{screenshots,demo,evidence}/`, `docs/DEVPOST.md`, `docs/SUBMISSION_CHECKLIST.md` |

**Shared files** (small, separate commits): `backend/forge/engine.py`, `spec.py`, `parsing.py`,
`templates/base.py`, `templates/__init__.py` (the registry, one line per template), `api.py`
(app, middleware, rate limits, router registration), `routes/{common,meta,export,projects}.py`,
`frontend/src/lib/store/{index,core,util}.ts`, `frontend/src/lib/types/common.ts`,
`frontend/src/lib/api.ts`, `frontend/src/components/{Viewport,Workspace,Panels,Sidebar,Toolbar}.tsx`,
`frontend/e2e/{core.spec,helpers}.ts`, `.github/workflows/ci.yml`, `requirements.txt`,
`package.json` / `package-lock.json`, `README.md`, `docs/HANDOFF.md`, `CLAUDE.md`.

**Stable engineering functions:** the design agent will call `fea.run_fea`, `fea.suggest`,
`fea.optimize`, `fea.convergence` and the build/measurement results as tools. Keep those
signatures backward compatible: add optional arguments, never rename or remove.

**Notes:** each session writes what it shipped and its limits in `docs/streams/a.md`. Once a
week, fold those notes into README / HANDOFF / DEVPOST in one commit.

## API keys (the repo never has one)

- Matthew has no key today. If he gets one, he puts `ANTHROPIC_API_KEY=…` in `backend/.env`
  himself (gitignored) or pastes it in the app's Settings. A Claude session never writes a key
  into a file.
- Never commit a key, paste it into an issue/PR/log, put it in a test fixture, or add it to
  GitHub Actions secrets. CI runs without a key (scripted stub client; `backend/tests/test_ai.py`
  shows how).
- The public deployment stays keyless. Visitors bring their own key.
- Real-key work (the first eval, recording agent runs) waits until there's a key. Put a monthly
  spend limit on it in the Anthropic console; `eval_claude.py` prints each run's cost.

## Git workflow

1. **`main` is always green, and nobody commits to it directly.** Branch per task:
   `git switch -c matthew/<topic>` (e.g. `matthew/generative-design`).
2. **One session per checkout.** Never let two Claude sessions edit the same folder at the same
   time. A second session gets its own git worktree (the desktop app can make one) or its own
   clone, and works in a different area.
3. **Small branches**, at most 1–2 days of work each. A big feature lands as a series of
   branches behind a UI flag.
4. **Before merging:** the backend tests (`pytest -q`, or `-k <area>` while iterating),
   `npx tsc --noEmit`, `npx eslint src e2e`, and the e2e specs. CI runs backend tests and lint on
   every push to GitHub.
5. Merge into `main` only after reviewing the branch (`git log main..<branch>`, the tests, and a
   look at the app). Push only when Matthew asks.
6. **Dependencies:** only one branch changes `requirements.txt` or `package.json` at a time.
   Never hand-merge `package-lock.json`: take `main`'s copy and re-run `npm install`.

## Briefs for long runs

Unattended runs get a brief in `docs/briefs/`:
[`matthew-01-generative-design.md`](briefs/matthew-01-generative-design.md) (A3, done) and
[`matthew-02-afternoon-hardening.md`](briefs/matthew-02-afternoon-hardening.md) (evidence for
quoted numbers, PDF report, parameter sweeps, UI fixes, docs; no new features).

## Task queue, with done-criteria

Each row is its own branch. ⚿ = needs an API key for its real-key check.

**Status on 2026-11-10:** A1 to A6 and P1 are built, each on its own branch, stacked in the order listed in
[`streams/a.md`](streams/a.md); none is reviewed or merged into `main` yet. A7, P0, P2 to P5 and P6 are not started.

| # | Task | Done when |
|---|---|---|
| A1 | Standoff/spacer template | Builds for every valid parameter combination; hand-calculated volume test; feature → face test; "M3 standoff 10 mm" parses via its own `parse_text` |
| A2 | Fine and imperial threads (M8×1, 1/4-20 UNC) | Thread tables cited; bolt + nut mate with zero interference (positive control collides) |
| A3 | **Generative design** (topology optimisation) | Everything in the [brief](briefs/matthew-01-generative-design.md) → "Definition of done" |
| A4 | FEA depth: modal + load-case envelope | Natural frequencies within 2 % of beam theory; envelope over ≥ 2 load cases |
| A5 | Snap-fits, hinges, sheet metal + DXF, ISO 286 fits | Each with its closed-form check (snap strain, K-factor flat length, ISO 286 tables) |
| A6 | Assemblies: mates, fastener selection, interference, exploded view | Motor mount + coupler + shaft builds with zero interference; a deliberate clash is detected |
| A7 | Physical load test, user testing, video, Devpost | Data and photos in `docs/evidence/`; DEVPOST sections 1–8 final |
| P0 ⚿ | First real-key run of `scripts/eval_claude.py` | Report in `docs/eval/`; accuracy and cost per request noted in `docs/streams/a.md` |
| P1 | Offline parser: refuse unrecognised requests instead of matching one stray word ("…segmented plates…" built a plate from an alligator prompt) | The alligator-statue prompt and "make a gator bracket" are regression tests; the parser says what it ignored |
| P2 ⚿ | Design agent, part 1: tool layer + loop | Claude calls build / measure / FEA / optimise as tools, capped iterations and cost; stub-tested in CI; one recorded real run |
| P3 ⚿ | Design agent, part 2: timeline UI + recorded replays | Each step visible; replays clearly labelled "recorded run" |
| P4 ⚿ | Photo/sketch → CAD | Claude vision proposes a spec; the user confirms every dimension before building; eval on synthetic sketches |
| P5 ⚿ | AI design review with one-click fixes | Each finding cites a measured number; each fix is a real spec edit |
| P6 | Hosting + share links | Public keyless URL on an x86-64 host; read-only share page |
