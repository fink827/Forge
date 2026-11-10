# Working together on FORGE

Two people, each working with their own Claude Code, building FORGE in parallel without stepping
on each other. The plan is in [`ROADMAP.md`](ROADMAP.md).

| Who | Has | Stream |
|---|---|---|
| **Matthew** (repo owner, submits on Devpost) | Claude Code; **no Anthropic API credits yet** | **A. Engineering, proof and submission** |
| **Preston** | Claude Max plan **and plenty of Anthropic API credits** | **B. AI and hosting** |

The split follows the credits: everything that needs real Claude API calls to build and test
goes to Preston; everything that can be built and verified without a key stays with Matthew.

## Who owns what

Ownership means: you can change these files freely; the other person asks first (a one-line
message is enough) or sends a small PR the owner reviews.

| Stream | Roadmap items | Owns |
|---|---|---|
| **A. Engineering, proof and submission** (Matthew) | Generative design (topology optimisation), FEA depth (modal, load-case envelopes, pin supports), part library (standoffs, hinges, snap-fits, clamps, knobs, sheet metal + DXF, fine/imperial threads, ISO 286 fits), assemblies, physical load test, user testing, video, screenshots, Devpost, weekly docs fold-in | `backend/forge/fea.py`, `backend/forge/templates/` (new families), `backend/forge/threads.py`, `backend/forge/assembly*.py` and `manufacturing/` (new), `backend/forge/routes/{fea,parts}.py`, `frontend/src/components/{Simulate,Parameters}.tsx` and new `Make*`/`Assembly*` components, `frontend/src/lib/store/{sim,parts}.ts`, `frontend/src/lib/types/{fea,parts}.ts`, `frontend/e2e/{fea,parts}.spec.ts`, `backend/tests/test_fea.py` and new `test_<family>.py`, `frontend/{shots,video}/`, `docs/{screenshots,demo,evidence}/`, `docs/DEVPOST.md`, `docs/SUBMISSION_CHECKLIST.md` |
| **B. AI and hosting** (Preston) | The Claude eval (first real-key run), **photo/sketch → CAD** and the design-agent core (first brief, written for an unattended overnight run: [`briefs/preston-01-vision-to-cad.md`](briefs/preston-01-vision-to-cad.md)), the design agent, AI design review, requirements → verification report, recorded agent replays, hosting + share links + AR | `backend/forge/ai.py`, `backend/forge/vision.py` and `backend/forge/agent/` (new), `backend/forge/routes/{chat,vision,agent}.py`, `backend/scripts/eval_claude.py`, `docs/eval/`, `frontend/src/components/{Assistant,ApiKeySettings}.tsx` and new `Vision*`/`Agent*` components, `frontend/src/lib/store/agent.ts`, `frontend/src/lib/types/agent.ts`, `frontend/e2e/agent.spec.ts`, `backend/tests/{test_ai,test_parser_corpus,test_eval_harness}.py` and new `test_vision.py`/`test_agent.py`, `docs/DEPLOY.md`, `docker-compose.yml`, `*/Dockerfile` |

**Shared files** (touched rarely, by small PRs merged the same day): `backend/forge/engine.py`,
`backend/forge/spec.py`, `backend/forge/parsing.py`, `backend/forge/templates/base.py`,
`backend/forge/templates/__init__.py` (the registry, one line per new template),
`backend/forge/api.py` (app, middleware, rate limits, router registration),
`backend/forge/routes/{common,meta,export,projects}.py`, `frontend/src/lib/store/{index,core,util}.ts`,
`frontend/src/lib/types/common.ts`, `frontend/src/lib/api.ts`,
`frontend/src/components/{Viewport,Workspace,Panels,Sidebar,Toolbar}.tsx`,
`frontend/e2e/{core.spec,helpers}.ts`, `.github/workflows/ci.yml`, `requirements.txt`,
`package.json` / `package-lock.json`, `README.md`, `docs/HANDOFF.md`, `CLAUDE.md`.

**The one real dependency between streams:** the design agent (B) calls stream A's engineering
functions as tools: `fea.run_fea`, `fea.suggest`, `fea.optimize`, `fea.convergence`, the build and
measurement results. Matthew keeps those signatures backward compatible (add optional
arguments, never rename or remove), and says so before changing a return shape.

**Docs without conflicts:** Matthew writes in `docs/streams/a.md`, Preston in `docs/streams/b.md`.
Once a week, Matthew folds both into README / HANDOFF / DEVPOST in one commit.

## API keys (Preston has them; the repo never does)

- Use your key **only on your own machine**: put `ANTHROPIC_API_KEY=…` in `backend/.env`
  (gitignored; check `git status` shows nothing before every commit), or paste it in the app's
  Settings, which keeps it in the browser.
- Never commit a key, paste it into an issue/PR/chat log, put it in a test fixture, or add it to
  GitHub Actions secrets. CI runs without a key: tests use the scripted stub client
  (`backend/tests/test_ai.py` shows how).
- The public deployment stays keyless. Visitors bring their own key.
- When you record real Claude responses as test fixtures, strip anything key-like and keep only
  the model's output plus the token usage.
- Watch spend: `eval_claude.py` prints the cost of each run. Put a monthly limit on your key in
  the Anthropic console.

## The pre-split refactor (done, 2026-11-08)

A few files used to be touched by almost every feature. They were split with no behaviour change
(same API routes and schemas, all tests green):

1. `api.py` keeps the app, middleware and rate limits; endpoints live in
   `backend/forge/routes/{meta,parts,fea,export,chat,projects}.py`, with shared models and helpers in
   `routes/common.py`. A new area adds its own module and one `include_router` line in `api.py`.
2. `store.ts` → `frontend/src/lib/store/` slices (`core`, `sim`, `agent`, `parts`) combined in
   `store/index.ts`. Components still `import { useForge } from "@/lib/store"`.
3. `types.ts` → `frontend/src/lib/types/{common,fea,agent,parts}.ts`, re-exported from
   `types/index.ts` (imports from `@/lib/types` are unchanged).
4. Offline parser: a template parses its own phrases in `Template.parse_text(ctx)` (see
   `backend/forge/parsing.py` and `tests/test_ai.py::test_templates_parse_their_own_phrases_through_the_hook`);
   it's picked by its `keywords`. **Adding a part family doesn't touch `ai.py`.**
5. `e2e/demo.spec.ts` → `e2e/{core,parts,fea}.spec.ts` plus `e2e/helpers.ts`.
6. GitHub Actions CI (`.github/workflows/ci.yml`): backend tests and lint, frontend typecheck and
   lint on every PR and push to `main`; the e2e suite runs when started by hand (Actions → CI →
   Run workflow).

## Git workflow

1. **Everyone works in their own clone**, never a shared folder. Each person runs their own
   backend (port 8000) and frontend (port 3000). `backend/data/` (the database) is gitignored,
   so your projects stay yours.
2. **`main` is always green, and nobody commits to it directly.** Branch per task:
   `git switch -c <name>/<topic>` (e.g. `preston/vision-to-cad`, `matthew/standoff-template`).
3. **Small PRs**, at most 1–2 days of work each. A big feature lands as a series of PRs behind a
   UI flag, not as one giant branch.
4. **Rebase on `main` every morning:** `git fetch && git rebase origin/main`. Conflicts are cheap
   when they're one day old and painful when they're a week old.
5. **Before opening a PR:** run the backend tests for your area (`pytest -k <area>`), `npx tsc
   --noEmit`, `npx eslint src e2e`, and the e2e spec for your area. CI runs the full backend suite.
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

- The repo's `CLAUDE.md` holds the project rules (no keys in the repo, run tests before commits,
  honest claims only, file ownership). Every Claude session reads it automatically.
- Start each session by naming your stream ("I'm Preston, stream B; only change stream-B files,
  and shared files only via small separate PRs"). For a defined task, hand Claude the brief from
  `docs/briefs/`.
- Never let two Claude sessions edit the same clone at the same time.

## Onboarding Preston

1. **Matthew:** github.com/fink827/Forge → Settings → Collaborators → Add people → Preston's
   GitHub username. On Devpost, add Preston to the team (the rules require every member to be
   credited).
2. **Preston:** `git clone https://github.com/fink827/Forge.git`, then `README.md` → Quick start
   (backend venv + `bash run.sh`, frontend `npm install && npm run dev`). Run the backend tests
   and `npm run test:e2e` once: if everything passes, the setup works.
3. **Preston:** read `CLAUDE.md`, `docs/HANDOFF.md` (architecture), this file and `ROADMAP.md`,
   then follow "Part 0" of `docs/briefs/preston-01-vision-to-cad.md` and start the overnight run.
   It covers P0, P1 and P2 below.

## Task queues, with done-criteria

Each row is its own PR.

**Preston (stream B)**

| # | Task | Done when |
|---|---|---|
| P0 | First real-key run of `scripts/eval_claude.py` | Report in `docs/eval/`; accuracy and cost per request noted in `docs/streams/b.md`; any failures turned into issues |
| P1 | **Photo/sketch → CAD** | Everything in [`briefs/preston-01-vision-to-cad.md`](briefs/preston-01-vision-to-cad.md) → "Definition of done" |
| P2 | Design agent, part 1: tool layer + loop | Claude calls build / measure / FEA / optimise as tools, at most N iterations and a cost cap, against a goal; stub-tested in CI; one recorded real run |
| P3 | Design agent, part 2: timeline UI + recorded replays | Each step visible (tool, input, result, reasoning summary); replays clearly labelled "recorded run" |
| P4 | AI design review with one-click fixes | Each finding cites the measured number it's based on; each fix is a real spec edit that rebuilds |
| P5 | Requirements → verification report | Requirements from a brief, each linked to the check that proves it, in the PDF |
| P6 | Hosting + share links + AR | Public keyless URL on an x86-64 host; read-only share page; GLB/USDZ AR on a phone |

**Matthew (stream A)**

| # | Task | Done when |
|---|---|---|
| A1 | Standoff/spacer template | Builds for every valid parameter combination; hand-calculated volume test; feature → face test; "M3 standoff 10 mm" parses via its own `parse_text` |
| A2 | Fine and imperial threads (M8×1, 1/4-20 UNC) | Thread tables cited; bolt + nut mate with zero interference (positive control collides) |
| A3 | Generative design (topology optimisation; overnight brief: [`briefs/matthew-01-generative-design.md`](briefs/matthew-01-generative-design.md)) | Density optimisation on the FEA mesh; validated on a textbook case (e.g. MBB beam shape); smoothed STL out, labelled as a mesh |
| A4 | FEA depth: modal + load-case envelope | Natural frequencies within 2 % of beam theory; envelope over ≥ 2 load cases |
| A5 | Snap-fits, hinges, sheet metal + DXF, ISO 286 fits | Each with its closed-form check (snap strain, K-factor flat length, ISO 286 tables) |
| A6 | Assemblies: mates, fastener selection, interference, exploded view | Motor mount + coupler + shaft builds with zero interference; a deliberate clash is detected |
| A7 | Physical load test, user testing, video, Devpost | Data and photos in `docs/evidence/`; DEVPOST sections 1–8 final |
