# FORGE — rules for Claude Code sessions

FORGE turns plain-language part requests into real OpenCascade B-rep CAD, with measured analysis,
validated FEA and verified exports. It is a SLAY HACKS 2026 entry (Devpost closes submissions 2026-12-25, 5:00 PM EST; the written rules say 2026-12-07).

Read first: `docs/HANDOFF.md` (architecture), `docs/TEAM.md` (areas, parallel sessions and the git
workflow), `docs/ROADMAP.md` (the plan), `docs/HACKATHON_RULES.md` (what judges require).

## Hard rules

- **API keys never enter the repo.** Never commit, print, log or paste a key, never put one in a
  test fixture, a doc, or GitHub Actions secrets, and never write one into a file yourself. A
  developer may use their *own* key on their own machine: they put it in `backend/.env`
  (gitignored) or the app's Settings themselves. Check `git status` before every commit. CI
  and tests run without a key (scripted stub client). A public deployment must stay keyless:
  visitors bring their own key. Matthew has no key today: don't add one.
- **Spend real API credits deliberately.** Real-key runs (evals, recording fixtures, manual checks)
  are fine on the key owner's machine when they ask for them; use the stub for everything else
  and cap agent loops (iterations and tokens).
- **Never fake functionality.** No canned results, no mocked geometry presented as real. A
  recorded agent run must be labelled as a recording. Every engineering number needs a
  closed-form or physical check in the tests. State limits in the UI and docs.
- **Never call deterministic code "AI".** Claude interprets requests and (soon) drives tools;
  the CAD kernel, measurements, FEA and optimisers are engineering code.
- **One area per task, one session per checkout** (`docs/TEAM.md`). Shared files get small, separate commits.
- Work on a branch, never directly on `main`. For Matthew's sessions: merge into `main` and push
  yourself, **fast-forward only** (`git fetch . <branch>:main`, `git push origin main`), after the
  tests for what changed pass, and tell him afterwards what went up (decided 2026-11-27; the
  current brief has the details). Never force-push or rewrite history; no PRs unless asked.

## Running things

- Backend: `cd backend && .venv/bin/python -m pip install -r requirements.txt`, then
  `nohup bash run.sh &` (port 8000). **No auto-reload:** restart it (`pkill -f "uvicorn forge.api"`)
  after Python changes and before e2e tests.
- Frontend: `cd frontend && npm run dev` (port 3000). Never `next build` into `.next` while dev is
  running; use `NEXT_DIST_DIR=.next-build npx next build`.
- Tests: `cd backend && .venv/bin/python -m pytest -q` (~6–11 min; run in the background) and
  `cd frontend && npm run test:e2e` (~5–7 min). Before a commit: the tests for your area, plus
  `npx tsc --noEmit` and `npx eslint src`.
- Don't open `.pdf` URLs in a browser preview (it triggers a save dialog); render PDFs with
  `pypdfium2` in the venv.

## Code conventions that tests enforce

- A template's `build()` must record `History` steps named exactly like its `FeatureNode`s
  (feature → face highlighting depends on it).
- Threaded parts keep a `display_shape` (ISO 6410 simplified) plus `mesh_scale=3` and
  `wall_exclude`: hidden-line removal on real helices takes over 10 minutes.
- FEA tolerances in `tests/test_fea.py` are honest; never loosen them to make a test pass.
- Pulley HTD grooves are an approximation (no verifiable ISO 13050 data); don't invent numbers.
