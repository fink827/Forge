# Brief P1 — overnight autonomous run: real-key eval, photo/sketch → CAD, design-agent core

**For:** Preston's Claude Code session, running unattended overnight (8–10 hours)
**Stream:** B (AI and hosting) · **Owner:** Preston · **Repo:** https://github.com/fink827/Forge

---

## Part 0 — for Preston (5 minutes, before you go to sleep)

1. **Check the refactor is on `main`.** `git pull` on `main`; the folder `backend/forge/routes/`
   must exist. If it doesn't, Matthew hasn't merged it yet, and this brief won't work. Message
   him.
2. **Set up once** (if you haven't):
   ```bash
   git clone https://github.com/fink827/Forge.git && cd Forge
   cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && cd ..
   cd frontend && npm install && npx playwright install chromium && cd ..
   ```
3. **Your key:** put `ANTHROPIC_API_KEY=sk-ant-…` in `backend/.env` yourself. The file is
   gitignored. In the Anthropic console, set a spend limit on the key (the run below is capped
   at **$15**, but the console limit is the real safety net).
4. **Optional but valuable:** drop 3–8 of your own photos into `docs/eval/vision/photos/`.
   Use hand sketches with dimensions written on them, or objects next to a credit card or
   ruler. Add a line per photo to `docs/eval/vision/photos/truth.json` (format in §4.5).
   Without photos, the run uses synthetic sketches only and leaves the photo eval for the
   morning.
5. **Keep the Mac awake:** run `caffeinate -dims` in a terminal tab, and keep it plugged in.
6. **Start Claude Code** in the repo folder with permissions that let it run shell commands,
   tests and git without asking (auto mode or an allowlist). Then paste:

   > Read `docs/briefs/preston-01-vision-to-cad.md` and execute it from "Part 1" to the end,
   > autonomously, without stopping to ask me anything. Follow its decision rules when unsure.

---

## Part 1 — operating rules for Claude (read all of this before doing anything)

You are working **alone, unattended, all night**. Nobody will answer questions until morning.

**Keep going.** When a phase is done, start the next one immediately. Don't stop to summarise
or to ask for confirmation. Only stop when every phase is done, a hard stop condition (below)
hits, or about 9 hours have passed.

**Decision rule when unsure:** pick the option that is (1) honest (no fake output), (2) smaller
in scope, (3) inside stream B's files, and (4) reversible. Write the decision and why into the
log (below), then continue. **Never block on a question.** If something truly needs Preston or
Matthew, add it to the log's "Needs a human" list and move on to the next phase that doesn't
depend on it.

**Progress log:** create `docs/streams/b-overnight-log.md` at the start. After every phase and
every commit, append:
- the time;
- what was done (commit hashes);
- test results (counts);
- API spend so far;
- decisions made;
- anything for "Needs a human".

This log is how Preston and Matthew review the night in the morning, so keep it factual.

**Git:**
- One branch per phase, cut from the previous phase's branch so the work stacks:
  `preston/p0-eval` → `preston/p1a-vision-read` → `preston/p1b-vision-confirm` →
  `preston/p1c-vision-ui` → `preston/p1d-vision-eval` → `preston/p2-agent-core`.
- Commit at every green milestone, with messages ending in
  `Co-Authored-By: Claude <noreply@anthropic.com>`.
- **Push your branches** (`git push -u origin <branch>`) so the work is safe even if the Mac
  dies.
- **Don't merge anything into `main` and don't push to `main`.** Preston and Matthew review in
  the morning.
- Don't open PRs if `gh` isn't installed; list the branches in the log instead.

**Files:**
- You own the stream-B files listed in `docs/TEAM.md`.
- Shared files may get only the minimal edits this brief names: `api.py` router registration,
  `_bucket()` in `api.py`, `frontend/src/lib/api.ts`, `requirements.txt` only if unavoidable.
- **Don't touch stream-A files:** `fea.py`, `templates/`, `threads.py`, `Simulate.tsx`,
  `Parameters.tsx`, `store/sim.ts`, `store/parts.ts`, `types/fea.ts`, `types/parts.ts`,
  `e2e/fea.spec.ts`, `e2e/parts.spec.ts`. You may *call* stream-A Python functions, but don't
  edit them.

**Keys and money:**
- Never print, log, echo, commit or write the API key anywhere. Read it from the environment
  only (`backend/.env` is loaded by `run.sh`; for scripts use
  `set -a; . backend/.env; set +a`).
- **Hard budget: $15 for the whole night.**
  - Real-key calls happen **only** in phases 1 (eval), 5 (vision eval) and 6 (one recorded
    agent run).
  - Track the cost from token usage after every real call, using the prices in
    `backend/scripts/eval_claude.py`.
  - Stop all real-key work at $15 spent.
- Every test uses the scripted stub client (`backend/tests/test_ai.py` → `StubMessages`,
  `make_llm`). CI has no key.

**Honesty (non-negotiable; this is a judged hackathon, and misrepresenting functionality can
disqualify us):**
- No fake readings, no canned agent runs presented as live, no fallback that pretends to be
  Claude.
- If an eval number is bad, record it as it is.
- Synthetic test images are labelled synthetic everywhere they appear.

**Hard stop conditions** (write the reason in the log, then stop):
- The baseline tests fail and you can't fix the cause within 45 minutes without touching
  stream-A logic.
- $15 spent.
- Disk, network or authentication failures that persist for 30 minutes.
- About 9 hours elapsed.

**Testing commands:**
```bash
cd backend && .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_vision.py   # your area, fast
cd backend && .venv/bin/python -m pytest -q -p no:cacheprovider                        # full, ~6–11 min (run in background)
cd frontend && npx tsc --noEmit && npx eslint src e2e
cd frontend && npx playwright test e2e/agent.spec.ts                                   # your e2e
cd frontend && npm run test:e2e                                                        # full, ~5–7 min
```
The backend has **no auto-reload**. Before e2e, restart it after Python changes:
`pkill -f "uvicorn forge.api"; cd backend && nohup bash run.sh > /tmp/forge.log 2>&1 &`. The
Playwright config starts both servers if they aren't running. Never run `next build` into
`.next` while the dev server runs.

**Code you'll build on** (read it first, ~20 minutes):
- `backend/forge/ai.py`:
  - `LLMInterpreter._call`: strict JSON-schema structured outputs via `output_config.format`,
    the server-side refusal fallback, error mapping, token usage.
  - `LLMInterpreter.interpret`: the validation → repair loop.
  - `catalog_text()`: every family's parameters and units.
- `backend/forge/routes/chat.py` → `chat()`: request → build → kernel repair → `db.add_version`
  → `db.add_message` with `meta`.
- `backend/forge/routes/common.py`: `_user_key` (the BYOK header), `_build`, `_validate_spec`,
  `ndjson` (streaming helper).
- `backend/forge/worker.py`: `POOL.run(kind, …)` / `POOL.stream(…)`. CAD and FEA run in worker
  processes; route handlers must not run them in-process.
- `backend/forge/fea.py`: `suggest(spec)`, `run_fea(spec, setup)`, `optimize(spec, load_n, sf,
  …)`, `convergence(spec, setup)`. Stream A owns these; call them, don't edit them.
- `engine.build_design(spec)` returns `analysis.totals` (`mass_g`, `volume_mm3`, `bbox_size`),
  `analysis.wall_thickness`, `analysis.checks`, `analysis.orientations`, `bom`,
  `feature_tree`.
- `frontend/src/components/Assistant.tsx` (`PromptBox`), `frontend/src/lib/store/` (slices;
  your slice is `agent.ts`), `frontend/src/lib/types/agent.ts`.

---

## Phase 0 — baseline (≈ 20 min)

1. `git switch main && git pull`, then `git switch -c preston/p0-eval`.
2. Run the full backend suite and `npx tsc --noEmit`. Everything must be green. If not: fix
   only setup problems (missing packages, wrong Python), never test expectations, and log it.
3. Create the progress log. Record the baseline numbers.

## Phase 1 — first real-key eval (P0) (≈ 30 min, ≤ $4)

1. Read `backend/scripts/eval_claude.py --help`. Run it with the key from `backend/.env`, with
   the default model, answering its confirmation prompt (pass `--yes` if it supports that).
   If the projected cost exceeds $4, add `--limit` to stay under it.
2. The report lands in `docs/eval/`. Copy the headline numbers into the log and into
   `docs/streams/b.md` under "Shipped": accuracy, failures, and cost per request.
3. For every failed case, write one line in the log: the request, what went wrong, and a likely
   cause. **Don't fix `ai.py` behaviour tonight** unless the fix is obvious, small and covered
   by a new stub test. Log any such fix as a decision.
4. Commit the report. Push the branch.

## Phase 2 — vision: read endpoint (P1a) (≈ 1.5 h, no real-key calls)

Branch `preston/p1a-vision-read` from the previous branch.

**`backend/forge/vision.py`** (new):
- `ReadDim(BaseModel)`:
  - `param: str` (a parameter name of the family, or a free label);
  - `label: str`;
  - `value_mm: float`;
  - `source: Literal["written", "measured", "assumed"]`;
  - `confidence: Literal["high", "medium", "low"]`;
  - `note: str = ""`.
- `ImageReading(BaseModel)`:
  - `family: str` (a `TEMPLATES` id, or `"unsupported"`);
  - `summary: str`;
  - `dimensions: list[ReadDim]`;
  - `scale_reference: str | None`;
  - `questions: list[str]`;
  - `warnings: list[str]`.
- `reading_schema()`: a strict JSON schema for `ImageReading`, built like `action_schema()` in
  `ai.py`: `additionalProperties: false`, every property required, enums for `source` and
  `confidence`.
- `VISION_PROMPT` plus `catalog_text()` as the cached system prompt. It must instruct:
  - `written` only when the number is legibly on the image;
  - `measured` only when a scale reference is visible, and name it in `scale_reference`;
  - everything else `assumed`, with low confidence;
  - a family FORGE doesn't have → `"unsupported"`, with the reason in `summary`;
  - convert all values to mm;
  - put anything ambiguous into `questions`.
- `read_image(image_b64: str, media_type: str, prompt: str, current: dict | None, api_key:
  str | None, client=None) -> tuple[ImageReading, dict]`:
  - one Messages API call whose user content is
    `[{"type": "image", "source": {"type": "base64", "media_type": …, "data": …}},
    {"type": "text", "text": <prompt + current spec JSON if any>}]`;
  - structured output via `output_config={"effort": …, "format": {"type": "json_schema",
    "schema": reading_schema()}}`;
  - the same error mapping as `_call`. The cleanest way is to factor `_call`'s
    request/response handling into a helper in `ai.py` that takes a schema and a model class,
    keeping `interpret` behaviour identical (`tests/test_ai.py` must stay green);
  - `client=` lets tests inject the stub;
  - returns the reading and the usage dict.
- `postprocess(reading) -> ImageReading`:
  - an unknown `family` → `"unsupported"`;
  - dimensions whose `param` isn't a parameter of the family stay, but get the note "not a
    parameter of <family>";
  - values outside the parameter's min/max get a warning, and are **not** clamped.

**`backend/forge/routes/vision.py`** (new):
- `POST /api/projects/{pid}/vision/read`, body `{image_b64, media_type, prompt}`:
  1. owner check via `_project_or_404`;
  2. `media_type` ∈ {image/jpeg, image/png, image/webp, image/gif}, else 400;
  3. base64 decodes, else 400; decoded size ≤ 5 MB, else 413;
  4. key: `_user_key(header)` or the server key (`ai.llm_config()["configured"]`), else 400
     with "Reading images needs an Anthropic key: add yours in Settings.";
  5. `asyncio.to_thread(read_image, …)`;
  6. return `{reading, usage}`.
- **No build, no version, and never store the image** (not in the DB, files or logs).
- Register the router in `api.py` (one line), and add `"/vision/"` paths to the `"ai"` bucket
  in `_bucket()`.

**`backend/tests/test_vision.py`** (new), all stub-based. It needs a tiny PNG; generate it in
the test with Pillow or embed a 1×1 PNG's base64. Cover:
- the request shape: an image block before the text block; the `output_config` format is the
  reading schema; `cache_control` is on the system prompt;
- a parsed reading round-trips;
- an unknown family → `unsupported`;
- an off-catalogue `param` keeps its value and gets the note;
- an out-of-range value → a warning, with the value unchanged;
- endpoint errors: no key → 400 with the message; bad media type → 400; bad base64 → 400;
  more than 5 MB → 413; someone else's project → 404;
- **after a read, no table in the SQLite DB contains the base64 data** (scan all text
  columns);
- the rate-limit bucket for the path is `"ai"`.

Done when the new tests and the full backend suite are green, pyflakes is clean on the new
files, and it's committed and pushed.

## Phase 3 — vision: confirm endpoint (P1b) (≈ 1 h, no real-key calls)

Branch `preston/p1b-vision-confirm`.

- `POST /api/projects/{pid}/vision/confirm`, body `{reading, prompt}`. The `reading` is the one
  the user may have edited.
  - `family == "unsupported"` → 422 with the reason.
  - Build a request message from the confirmed values: `"Create a <family name> with
    <param>=<value> mm, … . <prompt>"`, with only the dimensions whose `param` belongs to the
    family.
  - Run it through the **existing** chat machinery: refactor the body of `chat()` in
    `routes/chat.py` (yours) into a reusable function, then call it with that message. You get
    the same build, kernel-repair, version and message path, and nothing is duplicated.
  - The message `meta` adds `input: "image"` and `reading: <the confirmed reading>`.
  - The response has the same shape as `chat()`.
- Tests (stub):
  - confirmed values reach the built spec exactly;
  - a version is created; the message meta contains the reading;
  - an out-of-range confirmed value comes back as a validation error with no version, not a
    broken part;
  - `unsupported` → 422;
  - the plain `chat()` tests still pass unchanged.

## Phase 4 — vision: UI (P1c) (≈ 2 h, no real-key calls)

Branch `preston/p1c-vision-ui`.

- `types/agent.ts`: `ReadDim`, `ImageReading`.
- `lib/api.ts` (shared, minimal): `visionRead(pid, body)`, `visionConfirm(pid, body)`, sending
  the key header like `chat` (`post(…, true)`).
- `store/agent.ts`: the `vision` state
  `{ status: "idle" | "reading" | "confirm" | "building" | "error"; imageUrl: string | null;
  reading: ImageReading | null; error: string | null; usage: … | null }`, plus actions:
  - `readImage(file, prompt)`: downscale → read → status `confirm`;
  - `editDim(i, value)`;
  - `confirmVision()`: confirm → update the project and build exactly as `sendMessage` does
    after `api.chat`. Reuse that code path rather than duplicating it: if it needs a small
    shared helper in `store/core.ts`, that's a minimal shared edit; log it;
  - `cancelVision()`.

  Create the project first if none exists, as `sendMessage` does.
- Downscale in the browser: draw onto a canvas with a long edge ≤ 1568 px, then
  `toBlob("image/jpeg", 0.85)` → base64. This strips EXIF/GPS metadata. Revoke object URLs on
  cancel/confirm.
- `PromptBox` in `Assistant.tsx`:
  - an image button (lucide `ImagePlus`), with a hidden `<input type="file"
    accept="image/*" capture="environment">`; paste and drag-and-drop images too;
  - the prompt text typed so far is sent as `prompt`;
  - with no key (`!userKey && !health.llm.configured`), the button is disabled with the
    title "Reading images needs an Anthropic key (Settings)".
- `components/VisionConfirm.tsx` (new), rendered in the assistant panel while
  `status ∈ {reading, confirm, building, error}`:
  - the thumbnail, the family name (or "Not a part FORGE can make yet" plus the summary);
  - a table of dimensions: label, editable number (mm), and a source badge (written = green,
    measured = blue, assumed = amber), plus confidence;
  - the scale reference, questions and warnings;
  - buttons *Build it (N assumed)* and *Cancel*;
  - `data-testid`s: `vision-confirm`, `vision-dim-<i>`, `vision-build`.
- `e2e/agent.spec.ts` (new):
  1. With no key, the image button is disabled with the explanation.
  2. With `page.route("**/vision/read", …)` returning a fixed reading (**a test-only intercept;
     add a comment saying so**), and a fake key set in the store via the Settings UI so the
     button enables, the confirm card renders the right badges and an edit changes the value.
     Then *Build it* calls `/vision/confirm`; intercept that too, with a body asserting the
     edited value.

  Don't hit Claude from e2e.
- `tsc`, `eslint src e2e`, `agent.spec.ts` and the full `npm run test:e2e` are green.

## Phase 5 — vision: real-key evaluation (P1d) (≈ 1 h, ≤ $5)

Branch `preston/p1d-vision-eval`.

1. **Synthetic sketches** (clearly labelled synthetic). Write
   `backend/scripts/make_vision_sketches.py`, which uses Pillow to draw 12 simple engineering-
   style sketches with known dimensions written on them:
   - 4 wheels (diameter, width, bore);
   - 4 L-brackets (base length, upright height, width, thickness);
   - 4 mounting plates (length × width × thickness, hole count/diameter).

   Vary the fonts, rotate slightly, add pencil-like noise. Save them to
   `docs/eval/vision/synthetic/`, with `truth.json`:
   `[{file, family, dims: {param: value_mm}}]`. Keep the total under 3 MB.
2. **Photos:** if Preston left photos in `docs/eval/vision/photos/` with a `truth.json`,
   include them. Otherwise log "photo eval: needs a human".
3. `backend/scripts/eval_vision.py`, modelled on `eval_claude.py`:
   - it reads the key from the environment and asks before spending (with `--yes`);
   - per image it calls `read_image` and reports: the family right or wrong; for each truth
     dimension, the read value, its source and the absolute and percentage error;
   - it reports tokens and cost;
   - it writes `docs/eval/vision-<date>.md` and `.json`;
   - summary: family accuracy; median and max percentage error for `written` dims; the same
     for `measured`; how many truth dims were missed.
4. Run it (≤ $5). Record the numbers **as they are** in the log and in `docs/streams/b.md`.
5. **End-to-end check with the real key:** start the servers. Using `curl` against the
   endpoints (no browser needed), take 3 synthetic images through read → confirm, and record
   the resulting part's dimensions against the truth in the log.

## Phase 6 — design agent core (P2) (≈ 3 h; stub-tested; one real run ≤ $3)

Branch `preston/p2-agent-core`. The goal: "a wall bracket for a 2 kg shelf load, at least
safety factor 2, as light as possible, deflecting under 1 mm". Claude reaches it by calling
FORGE's real tools, iterating, and explaining.

**`backend/forge/agent/`** (new package):
- `tools.py`: tool definitions (Anthropic tool-use JSON schemas) plus Python implementations.
  Every CAD/FEA call goes through `POOL.run(...)`, the worker processes, and is never run
  in-process in the API. Each tool returns compact JSON (numbers, not meshes):
  - `create_part(family, params)` → validate with `resolve()`, build → `{ok, errors,
    mass_g, bbox_mm, min_wall_mm, checks: [...]}`;
  - `modify_part(changes: {param: value})` → the same, on the current spec;
  - `measure()` → mass, volume, bbox, minimum wall, best print orientation, DFM check
    results;
  - `check_strength(load_n, direction?)` → `fea.suggest` + `fea.run_fea` (normal mesh):
    `{safety_factor_p99, max_von_mises_mpa, max_displacement_mm, setup_description, notes}`;
  - `size_for_load(load_n, target_sf, max_deflection_mm?)` → `fea.optimize` →
    `{param, from, to, final: {...}, runs}`;
  - `finish(summary)`: ends the loop.
- `loop.py`: `run_agent(goal: str, current: dict | None, api_key, client=None,
  max_steps=8, max_tokens_total=150_000, on_event=None) -> dict`.
  - It uses Messages API tool use (`tools=[…]`; loop while `stop_reason == "tool_use"`;
    execute each tool; send `tool_result` blocks back).
  - It enforces `max_steps` and the token budget. When either is hit, it stops cleanly with
    `{stopped: "budget"}`.
  - `on_event` receives `{type: "step", n, tool, input, result_summary}` and
    `{type: "message", text}` (Claude's visible text between tool calls).
  - It returns `{final_spec, steps, summary, usage, stopped}`.
  - The system prompt states the rules: use tools for every number (never invent masses or
    stresses); prefer `size_for_load` for "as light as possible"; check strength before
    finishing; explain trade-offs in one or two sentences per step.
- `routes/agent.py`: `POST /api/projects/{pid}/agent`, body `{goal}`. It needs a key, like
  vision. It streams events as NDJSON via `ndjson(...)` (look at `routes/fea.py`'s
  `optimize_stream` for the pattern). Its final event `{type: "result", ...}` creates **one
  version** from `final_spec`, with message meta `{engine: "llm", action: "agent", steps:
  [...], usage}`. Register it in `api.py`; add `/agent` to the `"ai"` rate-limit bucket.
- Tests (`backend/tests/test_agent.py`, stub client with scripted `tool_use` responses):
  - a 3-step script (create → check_strength → finish) produces the right tool calls, real tool
    results (real CAD/FEA through the pool; use a small part and the coarse mesh to keep it
    fast), and one version;
  - `max_steps` stops a looping script with `stopped: "budget"`;
  - an invalid tool input (an unknown param) returns a tool error to the model, not an
    exception;
  - no key → 400;
  - the events stream in order.
- **One real run** (≤ $3) on the goal above, saved as a fixture,
  `docs/eval/agent/run-<date>.json`, with the events, final spec and usage. Strip anything
  key-like. Record the outcome honestly in the log: did it reach SF ≥ 2 and deflection < 1 mm,
  how many steps, cost.
- **No agent UI tonight.** P3 (timeline UI and labelled replays) is the next brief. If there
  is time left after phase 6 is green, add only a minimal "Run as agent" toggle in
  `PromptBox` that streams step lines into the chat. Skip it if in doubt.

## Phase 7 — wrap up (≈ 20 min)

1. Run the full backend suite and `npm run test:e2e` one final time on the last branch. Log the
   counts.
2. In `docs/streams/b.md`, under "Shipped" and "Known limits", write what now exists, with the
   real eval numbers and the costs.
3. Finish the log with:
   - the branch list, in merge order;
   - for each branch: what it contains, the test status, and the shared files touched;
   - total API spend;
   - the "Needs a human" list;
   - suggested next steps.
4. Push every branch. Stop.

---

## Definition of done for the night

- [ ] Phases 0–5 are complete; phase 6 is complete or cleanly cut with its state logged.
- [ ] Every branch is pushed, nothing is merged to `main`, and every branch is green for its own
      scope.
- [ ] Real eval numbers (text eval, vision eval, one agent run) are recorded as they are.
- [ ] Total spend ≤ $15, with an itemised log.
- [ ] No key, image metadata or personal data anywhere in git, logs or the DB; images are never
      stored server-side.
- [ ] Without a key, every AI feature says it needs one and does nothing else.

## Morning checklist (for Preston)

Read `docs/streams/b-overnight-log.md`, then:
- skim each branch's diff;
- run the app and try a sketch → part with your key;
- answer the "Needs a human" items;
- take a photo set for the real-photo eval if the night only ran synthetic images;
- merge the branches into `main` in order, once CI is green (each PR touching shared files gets
  a quick look from Matthew).

Then the next brief: P3, the agent timeline UI and recorded replays.
