# A language model as the design engineer, measured

A model gets a written design brief and FORGE's 14 MCP tools. It designs the part and saves it.
Then FORGE's deterministic checker (`check_requirements`: mass, size, fine-mesh FEA safety
factor and deflection, FORGE's own checks, parameters) grades the **saved design** against the
brief's requirements, independently of anything the model said. The model is the only AI here;
the CAD kernel, the measurements, the FEA and the grader are engineering code.

- Briefs: `backend/scripts/agent_briefs/dev.json` (10, for development) and `test.json` (30,
  held out). Both were committed (`6cd131e`, 2026-12-04) before any model ran, each with a
  witness design showing it can be met (`agent_briefs/witness/`, `agent_brief_witness.py`).
- Harness: `backend/scripts/agent_bench.py` (`backend/forge/bench/`). One attempt per brief,
  temperature 0, caps per run: 30 turns, 40 tool calls, 300,000 tokens, 20 minutes.
- The prompt was written before the first run and has not been changed since; nothing was tuned
  on either set.
- The tables below are copied from the generated pages; those pages, `results.json` and the
  transcripts are the source.

## Results (2026-12-05)

| Model | Where it ran | Development set | Held-out set | Generated page |
|---|---|---|---|---|
| `gemini-3.5-flash-lite` | Google's free tier | 9 of 10 | **29 of 30** | [dev](dev/README.md), [test](test/README.md) |
| `gemini-4-hydrogen` | Google's free tier | 1 of 1 run | not run | [dev](dev/README.md) |
| `qwen2.5-7b-instruct` (Q4_K_M) | `llama-server` on the developer's M1 laptop | 0 of 2 finished | 0 of 4 finished | [dev](dev/README.md), [test](test/README.md) |

On the held-out set `gemini-3.5-flash-lite` took a median of 7 turns, 55,241 tokens and 23.6 s
per brief, and all 243 numbers with units in its final answers matched what FORGE measured.

## What happened that the tables don't show

- **Why `gemini-4-hydrogen` has one run.** That free key allows it 20 requests a day. It passed
  the first development brief (12 turns), and the daily limit ended the second brief mid-run
  (kept as an incomplete transcript, not graded). The full runs therefore used
  `gemini-3.5-flash-lite`, whose free limit was enough.
- **A harness bug found by the first real run, and a deleted transcript.** The first run against
  Gemini failed with HTTP 400 on its second request: Gemini's thinking models need each tool
  call's `extra_content` (a "thought signature") sent back, and the harness dropped it. Fixed in
  `204b0d2` with a test. That one broken transcript (no design decision of the model in it) was
  deleted and the brief re-run. It is the only transcript ever removed from this folder.
- **The one held-out failure (t17).** The brief asks for a square-flange bearing housing "with
  four M4 bolt holes" and requires the parameter `bolt_count` to equal 4. The model set the style
  to square and left `bolt_count` at 3. FORGE's square flange always has 4 holes and ignores that
  parameter, so the part has 4 holes while the graded parameter says 3. The requirement is
  arguably unfair; the brief was committed before the run, so it stays, and the run counts as
  failed.
- **The development-set failure (d05).** Asked for a sheet-metal U-channel, the model built it as
  a free-form "custom" part instead of FORGE's sheet-metal part type, so none of the sheet-metal
  requirements could be met: a real miss by the model.
- **The local model.** Qwen2.5-7B could call the tools but could not use their results: it
  passed an empty `spec` back, or repeated one failing call (for example `build_part`, then
  `size_for_load` with an empty spec, again and again) until the 20-minute or token cap ended the
  run. One run ended with an answer but no saved design. It never saved a design, so every
  finished run is graded "no design". Two more runs (d03, t05) were ended by the harness after
  the local server timed out on 7 requests in a row; they are kept as interrupted transcripts
  and not graded. We stopped there, after about 3 hours: 6 finished runs of 40. An earlier
  probe of the same model, made while the laptop was busy with a test suite and therefore
  unfairly slow, was set aside and is not in this folder.
- **Speed on the local model** was about 13 tokens a second on a quiet laptop, so the 20-minute
  cap allowed it 10 to 29 turns.

## What this does and does not show

It shows that a current small hosted model, with only FORGE's tools and a fixed prompt, can
carry a written engineering brief through to a part that verifiably meets it, and that a 7B
local model cannot. It does not show more than that: the 40 briefs were written by this
project and stay inside FORGE's part types; each was run once, so there is no run-to-run
spread; one model family did all the passing; and a free tier can change or go away.

## Run it yourself

```bash
cd forge/backend
.venv/bin/python scripts/agent_bench.py run --set test --forge http://127.0.0.1:8000 \
  --base-url https://generativelanguage.googleapis.com/v1beta/openai --model gemini-3.5-flash-lite --key-env GEMINI_API_KEY
.venv/bin/python scripts/agent_bench.py grade --set test --forge http://127.0.0.1:8000
.venv/bin/python scripts/agent_bench.py evidence --set test
```

The key is read from `backend/.env` (git-ignored) or the environment and is never written to a
transcript, a log or this folder.
