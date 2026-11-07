# Brief for the next Claude Code session

Paste everything below the line into a new session opened on `Slay Hacks/`.

---

Continue work on **FORGE** (`Slay Hacks/forge/`), our hackathon entry (Devpost; aiming for
Best Overall / Technical Innovation). Read `forge/docs/HANDOFF.md` and `forge/README.md` first,
then this brief.

## Where we are (2026-11-07, end of session 5)

FORGE turns plain-language part requests into real OpenCascade B-rep CAD. It is
feature-complete for the demo, and everything is committed locally on `main` in `forge/` (no
remote; nothing pushed). Built and tested so far:

- 12 parametric families + a feature-based custom part. These include real ISO threads (bolts,
  rods, nuts, tapped holes), helical gears, loft and sweep, belt drives, bearing housings and
  GT2/HTD pulleys.
- Conversational edits with diffs, versions, compare, undo/redo, verified STEP/STL/3MF/PDF/BOM
  exports, and dimensioned hidden-line drawings.
- **Linear-static FEA** (`backend/forge/fea.py`), validated against closed-form cases. It runs
  from the FEA tab or from chat ("will it hold 5 kg?"), uses physical presets per part type,
  and stores results with the version so they appear in the PDF.
- **Load-driven sizing optimiser**: "as light as possible for 5 kg at SF 2 (and deflect < 1 mm)".
- Motion preview for gears, pulleys and belt drives; a guided 60-second demo tour; and a
  Claude eval harness (`backend/scripts/eval_claude.py`).
- Tests: 295 backend (~7 min) and 13 Playwright e2e (~6 min). Devpost screenshots are in
  `docs/screenshots/` (`npm run screenshots`); the demo video is in `docs/demo/`.

## Rules (from the user — keep following them)

- Work autonomously; keep quality high; never fake functionality; be honest about limits.
- Never add or use an API key. Don't type keys into the app. `backend/.env` stays empty.
  The public deployment must stay keyless (visitors bring their own key).
- After each item, run `pytest` (backend) and `npm run test:e2e` (frontend), fix failures,
  then make a local commit (end commit messages with the Co-Authored-By line). Don't push or
  create anything online unless the user asks.
- Keep `README.md`, `docs/HANDOFF.md` and `docs/DEVPOST.md` up to date as you go.
- When done: a short summary and an updated to-do list for the user.

## How to run (this Mac)

- Backend: `cd forge/backend && nohup bash run.sh &` (port 8000; no auto-reload — restart with
  `pkill -f uvicorn` after Python changes, *before* running e2e).
- Frontend: `cd forge/frontend && npm run dev` (port 3000; it is usually already running).
- Never `next build` into `.next` while dev runs; use `NEXT_DIST_DIR=.next-build`.
- Don't open `.pdf` URLs in the browser pane (it pops a save dialog for the user); render
  PDFs with `pypdfium2` instead.
- Run the long suites in the background (they take more than 5 minutes).

## The user's own to-do list (don't block on these)

1. When their API credits arrive: run `scripts/eval_claude.py` and the wheel demo with their key.
2. Record or upload the final demo video, then fill in Devpost from `docs/DEVPOST.md`.
3. Create a GitHub repo and push (only if they ask us to).
4. Optional: hosting per `docs/DEPLOY.md` (use an x86-64 host so FEA is available).

## Suggested next work (highest value first)

1. **Polish the demo path**: walk through the guided tour and the demo video script on a fresh
   browser and fix anything slow or rough. The optimiser takes ~30–40 s, so consider a live
   progress list of FEA runs streamed to the UI.
2. **FEA depth**: gravity/self-weight; multiple load cases; bolted supports as compression-only
   rings; a mesh-convergence check button (coarse vs normal vs fine) shown in the results.
3. **Optimiser**: more than one parameter (e.g. bracket thickness and gusset), and a
   mass-versus-safety-factor chart from the runs.
4. **Image or sketch to CAD** via Claude vision (only testable once the user has credits; build
   it behind the key and keep the offline path honest).
5. **Per-instance selection** in patterns; **fine/imperial threads**; **standard HTD groove data**
   (if a verifiable source is found).
6. **Hosting** dry run once the user creates accounts (FORGE_TRUSTED_PROXIES, x86-64 for FEA).

Known limits to keep stating honestly:
- FEA is linear and isotropic, with a single load case, fixed supports only, and no threads.
- Belts are drawn as their back band, without teeth; HTD grooves are an approximation.
- Smooth-loft shells don't have uniform walls.
- The Claude path is untested with a real key, and the Docker images have never been built.
