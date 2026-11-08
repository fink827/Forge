# Brief P1 — Photo or sketch → CAD (Claude vision)

**For:** Preston's Claude Code session · **Stream:** B (AI and hosting) · **Owner:** Preston
**Size:** about 4 working days, as 4 PRs · **Needs:** Preston's Anthropic API key, on his machine only
**Read first:** `CLAUDE.md`, `docs/HANDOFF.md`, `docs/TEAM.md` (file ownership + git workflow)

---

## 1. What we're building, in one paragraph

A user uploads a **photo of a hand sketch with dimensions written on it**, or a **photo of an
object next to a scale reference** (ruler, credit card, coin), and says what they want ("make
this bracket", "a mount for this"). Claude vision reads the image and returns a structured
*reading*: which FORGE part family it is, and every dimension, each tagged with **where it
came from** (written on the sketch / measured against the scale reference / assumed). The
user sees that reading in a **confirm card**, edits anything wrong, and presses *Build*. Only
then does FORGE build the part, through the existing validated pipeline, as a new version.
**Nothing is built from a guess the user hasn't seen.**

Why it matters for judging: AI integration (15 %) is FORGE's weakest criterion, and this is a
visible, genuinely useful, multimodal use of Claude with an honest human-in-the-loop step.

## 2. Where to start

1. Make sure Matthew has merged the **pre-split refactor** into `main` (the branch
   `claude/pre-split-refactor`). You need its `routes/`, `store/` and `types/` layout. If `main`
   has no `backend/forge/routes/` folder yet, stop and ask Matthew.
2. Set up and check the baseline:
   ```bash
   git clone https://github.com/fink827/Forge.git && cd Forge
   git switch -c preston/vision-to-cad
   cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
   .venv/bin/python -m pytest -q          # all green before you change anything (~6–11 min)
   cd ../frontend && npm install && npx tsc --noEmit
   ```
3. Put your key in `backend/.env` yourself (`ANTHROPIC_API_KEY=…`). The file is gitignored.
   Claude must never write, print or commit the key.
4. Read the code you'll build on (about 20 minutes):
   - `backend/forge/ai.py` → `LLMInterpreter._call` (structured outputs via
     `output_config.format` json_schema, server-side refusal fallback, error mapping, token
     usage) and `LLMInterpreter.interpret` (validation → repair loop). **Reuse `_call`'s pattern;
     don't write a second client wrapper.**
   - `backend/forge/routes/chat.py` → `chat()`: how a request becomes a version (build, kernel
     repair, `db.add_version`, `db.add_message` with `meta`). Your confirm step mirrors this.
   - `backend/forge/routes/common.py` → `_user_key` (bring-your-own-key header) and `ndjson`.
   - `backend/tests/test_ai.py` → `StubMessages` / `make_llm`: how to test without a key.
   - `frontend/src/components/Assistant.tsx` → `PromptBox`, and `frontend/src/lib/store/core.ts`
     → `sendMessage`.

## 3. Design (follow this; ask Matthew before changing the shape)

### Backend: `backend/forge/vision.py` (new; yours)

- `ImageReading` (pydantic): `family` (a template id from `TEMPLATES`, or `"unsupported"`),
  `summary` (one sentence), `dimensions: list[ReadDim]`, `scale_reference` (e.g. "credit card,
  85.6 mm" or null), `questions: list[str]`, `warnings: list[str]`.
- `ReadDim`: `param` (a parameter name of that family, or a free label), `label`, `value_mm`,
  `source` ∈ `"written" | "measured" | "assumed"`, `confidence` ∈ `"high" | "medium" | "low"`,
  `note`.
- `read_image(image_b64, media_type, prompt, current_spec, api_key) -> (ImageReading, usage)`:
  one Claude call with an image content block plus a text block, using strict json-schema
  structured output (same `output_config` pattern as `_call`). The system prompt includes
  `catalog_text()` (so Claude knows each family's parameters and units) and these rules:
  - Only `written` if the number is legibly on the image.
  - Only `measured` if a scale reference is visible, and name it.
  - Everything else is `assumed`, with low confidence.
  - Never invent a family FORGE doesn't have: use `"unsupported"` and say why.
- Validation after the call: drop dimensions whose `param` isn't a parameter of `family`
  (keep them as free-label notes); clamp nothing silently. Out-of-range values become a
  warning the user sees.

### Backend: `backend/forge/routes/vision.py` (new; yours)

- `POST /api/projects/{pid}/vision/read`, JSON body `{image_b64, media_type, prompt}` →
  `{reading, usage}`. **No build, no version.** Checks:
  - `media_type` ∈ jpeg/png/webp/gif;
  - decoded size ≤ 5 MB (else 413);
  - a key is available (the `X-Anthropic-Key` header via `_user_key`, or the server key);
  - otherwise 400 with "Reading images needs an Anthropic key: add yours in Settings."
  - **No offline fallback. Never fake a reading.**
- `POST /api/projects/{pid}/vision/confirm`, JSON body `{reading, prompt}`, where the reading is
  the one the user edited → turns the confirmed values into a normal request and runs the
  **existing** path: `LLMInterpreter.interpret` with a message such as "Create a <family> with
  <param> = <value> mm, …" (exact values, no image needed), then build, version and message,
  exactly like `chat()`. Message `meta` gets `engine: "llm"`, `action: "create"`,
  `input: "image"`, and the reading itself (so the history shows what was read vs. confirmed).
  If `reading.family == "unsupported"`, return 422 with the reason.
- Register the router in `backend/forge/api.py` (one `include_router` line). Add `/vision/` to
  the **AI** rate-limit bucket in `_bucket()`. Both are shared-file edits: keep them tiny and
  mention them in the PR.
- **Privacy:** don't store the image. Not on disk, not in SQLite, not in logs. Store only the
  reading.

### Frontend (yours unless noted)

- `frontend/src/lib/types/agent.ts`: `ImageReading`, `ReadDim`.
- `frontend/src/lib/store/agent.ts`: a `vision` slice:
  `{ status: "idle" | "reading" | "confirm" | "building" | "error", image (object URL, in memory
  only), reading, error, usage }`, plus actions `readImage(file, prompt)`, `editDim(i, value)`,
  `confirmVision()` and `cancelVision()`.
- `frontend/src/lib/api.ts` (shared): `visionRead` and `visionConfirm`, sending the key header
  (`post(..., true)`) like `chat`.
- **Image prep in the browser:** downscale to a long edge of at most 1568 px and re-encode as
  JPEG at quality 0.85 with a canvas before upload. This keeps cost and latency down and strips
  EXIF/GPS metadata, which is a privacy plus. Say so in the UI tooltip.
- `PromptBox` in `Assistant.tsx`: an image button (camera/paperclip icon; `accept="image/*"`;
  `capture="environment"` on phones), plus drag-and-drop and paste. With no key, the button is
  disabled with the tooltip "Reading images needs an Anthropic key (Settings)".
- New `frontend/src/components/VisionConfirm.tsx`, shown in the assistant panel:
  - the image thumbnail and the family;
  - a table of dimensions with editable values and a source badge each (**written** /
    **measured** / **assumed**, with assumed in amber);
  - the scale reference, questions and warnings;
  - *Build it* (calls confirm) and *Cancel*.

  The *Build it* button text says how many values are assumed ("Build it (2 values
  assumed)").

## 4. PR plan (each one green in CI on its own)

| PR | Contents | Tests in that PR |
|---|---|---|
| 1 | `vision.py` + `/vision/read` + router + rate-limit bucket | Stub-client tests in `backend/tests/test_vision.py`: request shape (image block + text block, json-schema format), parsing, unknown params demoted to notes, `unsupported` family, no-key → 400, bad media type → 400, oversize → 413, image never written to the DB (inspect the DB after the call) |
| 2 | `/vision/confirm` | Stub tests: the confirmed values reach the spec exactly; a version and message are created with the reading in `meta`; an invalid value comes back as a validation error, not a broken part; `unsupported` → 422 |
| 3 | UI: image button, downscale, confirm card, store slice | `frontend/e2e/agent.spec.ts`: no key → button disabled with explanation; with `page.route` intercepting `/vision/read` (**test-only**, labelled in the test), the confirm card renders badges, an edit changes the value, *Build it* calls confirm. `tsc` + `eslint` clean |
| 4 | Real-key evaluation + docs | See §5. Notes in `docs/streams/b.md`; a short "Photo → CAD" section for Matthew to fold into README/DEVPOST |

## 5. The real-key evaluation (the honesty part; don't skip it)

- Make **10–15 test images yourself**: your own photos and sketches only (copyright).
  - Hand sketches with written dimensions: a bracket, a plate with holes, a wheel, a spacer.
  - Photos of real objects next to a credit card or ruler.
  - Two deliberately hard ones (no scale reference; a messy sketch).

  Put them in `docs/eval/vision/` with a `truth.json` giving the true family and dimensions
  for each.
- Add `backend/scripts/eval_vision.py`, modelled on `eval_claude.py`. It reads the key from the
  environment only, asks before spending, and reports per image:
  - whether the family is right;
  - the error of each dimension, split by source (written vs. measured vs. assumed);
  - tokens and cost.

  It writes `docs/eval/vision-<date>.md`.
- Whatever the numbers are, report them as they are. Expected: written dimensions are
  near-exact; measured ones are a few percent off at best; assumed ones are guesses. That's
  exactly why the confirm step exists, and judges will respect real numbers.

## 6. Definition of done

- [ ] All 4 PRs merged to `main`, with CI green.
- [ ] The full backend suite and `npm run test:e2e` pass locally.
- [ ] With your key: photo → confirm → build works end to end in the app for at least 3 of the
      eval images. Screen-record one for Matthew's video.
- [ ] The eval report is in `docs/eval/`, and its numbers are copied into `docs/streams/b.md`.
- [ ] Without a key, the feature says it needs one and does nothing else. No fake readings, and
      no fallback that pretends.
- [ ] No key, image or personal metadata anywhere in the repo, logs or database.
- [ ] Cost per read is noted (expect about 1.5–2 k input tokens for the image plus the catalogue
      prompt, which is cached).

## 7. Don'ts

- Don't build anything the user hasn't confirmed.
- Don't touch stream A files (`fea.py`, `templates/`, `Simulate.tsx`, `store/sim.ts`, …).
- Don't add a second Anthropic client wrapper; reuse `_call`'s approach. If you need to
  generalise `_call` (e.g. a different schema), do it in `ai.py`, which you own, without
  changing its behaviour for `interpret`; `tests/test_ai.py` must stay green.
- Don't commit images other than your own eval set, and keep it small (< 5 MB in total).
- Don't widen the scope to "design around this object" or the agent here. Those are P2+.

## 8. When you finish

Post in the team chat: the PR links, the eval headline numbers (family accuracy; median error
for written and for measured dimensions; cost per read), one screen recording, and anything you
had to change in a shared file. Then pick up **P2 (design agent)** from `docs/TEAM.md`.
