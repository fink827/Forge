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
  - `templates/`: 8 parametric families (wheel, bracket, enclosure, gear, gear_pair, coupler,
    plate, custom). Each has typed and bounded `Param`s, `validate`, `build`, `feature_tree`,
    `checks` and `derived`.
  - `spec.py`: DesignSpec plus resolve/validate.
  - `engine.py`: build, single-pass BRepMesh tessellation, analysis (exact bbox, ray-cast
    walls, print orientations), exports with re-import verification, HLR drawings.
  - `worker.py`: process pool with a hard timeout.
  - `ai.py`: Claude structured outputs with a validation-feedback repair loop, plus the
    offline `RuleInterpreter`.
  - `api.py`: FastAPI, rate limits, per-browser workspaces, BYOK header.
  - `db.py` (SQLite) and `report.py` (PDF/BOM).
- `backend/tests/`: 54 pytest tests (`.venv/bin/python -m pytest -q`).
- `frontend/src/`: Next.js 15, React Three Fiber, Zustand, Tailwind v4.
  - `lib/store.ts`, `lib/api.ts`.
  - `components/`: `Viewport` (Z-up, picking, measure, section, x-ray, ghost compare), HUD,
    `Toolbar` (export with verification), `Sidebar`, `Assistant`, `Parameters`, `Panels`,
    `ComparePanel`, `ApiKeySettings`.
- `frontend/e2e/`: 3 Playwright tests (`npm run test:e2e`), which passed 9/9 repeated.
- `docs/DEPLOY.md` (keyless hosting guide), `docs/DEVPOST.md` (submission draft),
  `README.md` (feature status and the measured/estimated breakdown).

## Hard constraints from the user
- **Never put the user's Anthropic key on a hosted deployment.** Public FORGE runs keyless.
  Visitors may paste their own key in Settings: it's sent in the `X-Anthropic-Key` header,
  used per request, and never persisted or logged. `backend/.env` should stay empty except for
  local recording.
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
- The folder is not a git repository yet.

## Verified
NL → CAD → conversational edit → measurements → verified exports through the HTTP API and the
real browser UI. Invalid edits are rejected with no new version. Gear-pair meshing has zero
interference. Workspace isolation, rate limits, and BYOK never touching the DB are tested. A
fake key reaches Anthropic and is rejected cleanly. The mobile layout fits 375×812 with a
working drawer.

## Not yet verified / open gaps (in priority order)
1. **Claude end to end with a real key.** Only auth rejection and stubbed-client tests exist.
   The user must paste their key in Settings on localhost and run the wheel demo. Watch
   latency (`FORGE_LLM_EFFORT=low` by default) and how often the repair loop is needed.
2. **Hosting.** Needs the user's Render/Vercel (or VM) accounts; follow `docs/DEPLOY.md`. The
   Dockerfiles and compose file are written but never built.
3. **GitHub repo for Devpost.** Needs `git init`, a review that `.env`, `.venv`,
   `node_modules` and `data/` are excluded, then a commit and push. Only do this when the user
   asks, under their account.
4. **Interop proof (demo step 7).** The user opens an exported STEP in FreeCAD/Fusion/Onshape
   and an STL in a slicer.
5. **Devpost personal sections and demo video.** The user records locally with their key.
6. **Product gaps you could build next:**
   - Clicking a feature-tree node highlights its parameters, not its faces; this would need
     OCC face history.
   - Custom parts have no revolve, loft, thread or linear pocket pattern.
   - Workspace IDs are not real auth.
   - The rate limiter is in-memory and trusts the first X-Forwarded-For hop.
   - No project thumbnails.

## User's to-do list (only the user can do these — don't block on them)
1. Test Claude with their own key: open localhost:3000, paste the key in the assistant key
   field ("remember" unticked), run the wheel prompt, then "Make the wheel 20% wider and add
   traction grooves", and confirm replies say "Claude · claude-opus-5-5".
2. Record the demo video with the key active: the steps above, plus Export → STEP and STL,
   then open the STL in a slicer on camera.
3. Ask Claude to "set up git and push to GitHub". Pushing needs their account and approval.
4. Fill in Devpost from `docs/DEVPOST.md` (bracketed parts, GitHub link, video link).
5. Optional: host a keyless live version per `docs/DEPLOY.md`.

## Definition of done (from the master prompt), current status
- NL part → genuine CAD ✅
- Shown in the browser ✅
- Conversational edits ✅
- Parameters and geometry stay in sync ✅
- Calculations use real model data ✅
- Valid STL/STEP ✅
- Save and reopen ✅
- Demo repeatable ✅ (9/9)
- Deployed app works without manual intervention ❌ (needs the user's hosting accounts)
