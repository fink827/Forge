# Brief 07: an AI model as the design engineer, measured (written 2026-12-04)

Matthew's pick for the one large addition before the Devpost deadline (Dec 25, 2026, 5:00 PM EST;
`docs/HACKATHON_RULES.md`). Read `CLAUDE.md` and `docs/briefs/matthew-06-handoff.md` sections 2
and 7 first: the working rules and the gotchas there apply to every session on this brief.

## 1. What we are building, and why

FORGE's weakest judging criterion is AI integration: one recorded MCP run, and the in-app Claude
path has never run with a real key. This brief turns that into a measured result:

> A language model, given a written design brief ("a shelf bracket that holds 8 kg with a safety
> factor of 2, under 15 g, printable without supports"), designs the part with FORGE's tools.
> FORGE's deterministic code then grades the saved design against the brief, independently of
> anything the model said. We report how many briefs each model gets right.

The model does the deciding (real AI). The CAD kernel, measurements, FEA, optimisers and the
grader are engineering code and are never called AI. Every transcript is kept unedited; pass
rates are reported as measured, whatever they are.

Decisions (Matthew, 2026-12-04):

- The benchmark does **not** use his Claude account. Models: a free hosted tier (he creates the
  account and puts the key in `backend/.env` himself: he lifted the "no API keys" rule for a free
  key on his own machine) and a small local model through the `llama-server` already installed
  at `/opt/homebrew/bin/llama-server`. Both speak the OpenAI-compatible chat-completions API
  with tools, so the harness has one model client.
- Keys never enter the repo, CI, the public site, a test fixture, a log or a transcript.
- No spending. Free tiers only.

## 2. Phases and branches

| Phase | Branch | Worktree | Ports | What |
|---|---|---|---|---|
| 1 | `matthew/mcp-full` | `~/forge-wt-mcp` | 8100 / 3100 | The MCP server grows from 6 tools to the whole app, plus the requirements checker. |
| 2 | `matthew/agent-bench` | `~/forge-wt-bench` | 8200 / 3200 | The benchmark harness: model client, MCP client, agent loop, transcripts, grader, evidence writer. |
| 3 | `matthew/llm-providers` | `~/forge-wt-provider` | 8300 / 3300 | A second kind of provider in the app's Assistant (OpenAI-compatible), so a free key works in Settings. |
| 4 | (main session) | main checkout | 8000 / 3000 | Brief sets (written and committed before any run), integration, the runs, evidence, docs, video guide, Mac app, deploy. |

Phases 1–3 run in parallel sessions; the main session integrates each with `git am -3`, runs both
full suites, merges fast-forward, pushes, and redeploys the site (`docs/DEPLOY_VM.md` step 4,
then recreate Caddy).

## 3. The shared interface (phases 1 and 2 both code against this)

### 3.1 Requirements

A brief's requirements are a JSON object. Every key is optional; an absent key is not checked.

```json
{
  "part_type": "bracket",
  "material": "petg",
  "max_mass_g": 15.0,
  "min_mass_g": null,
  "max_size_mm": [80, 40, 60],
  "min_size_mm": null,
  "load": {"load_kg": 8.0, "min_safety_factor": 2.0, "max_deflection_mm": null},
  "no_failed_checks": true,
  "no_warnings": false,
  "checks_pass": ["print_orientation"],
  "params": {"hole_diameter": {"min": 4.3, "max": 4.7}},
  "derived": {"ratio": {"min": 2.95, "max": 3.05}}
}
```

- `max_size_mm` / `min_size_mm`: compared with the bounding box sorted largest-first on both
  sides, so orientation does not matter.
- `load`: `load_kg` or `force_n`; evaluated with the same suggested supports and load faces as
  `check_strength`, **always on the fine mesh**.
- `checks_pass`: ids of FORGE's own checks that must have status `pass`.
- `params`: a spec parameter must lie in a range (or equal `"equals"`).
- `derived`: the same for a value in the analysis's `derived` block.

### 3.2 `forge.requirements.evaluate(spec, requirements) -> dict` (phase 1 writes it)

Deterministic. Builds the spec, measures it, runs the fine FEA if `load` is present, and returns

```json
{"ok": true, "passed": false, "met": 5, "total": 6,
 "results": [{"requirement": "max_mass_g", "wanted": "≤ 15 g", "measured": "16.42 g",
              "passed": false, "how": "volume × density, exact solid"}],
 "measured": {"...": "as build_part returns"}}
```

Exposed as the MCP tool **`check_requirements`** (`spec`, `requirements`), so an assistant can
check its own work, and used by the grader on the saved design. An unknown key, a wrong type or
an unknown check id is refused with the reason (never silently ignored: a typo must not pass).

### 3.3 MCP tool results

Unchanged shape: one text content block holding JSON, `isError` on refusals. `save_design`
returns `view_url` ending in `/s/<token>`; `GET /api/share/<token>` returns the saved spec.

## 4. Rules for every session on this brief

- Isolation exactly as brief 05 did it (`docs/briefs/matthew-05-judge-pass.md`, "Isolation
  rules"): your own worktree, the main checkout's venv
  (`"/Users/mfinkelstein/Desktop/Slay Hacks/forge/backend/.venv/bin/python"`), a `node_modules`
  symlink, your own ports, an untracked `playwright.wt.config.ts`. Never ports 8000/3000, never
  the main checkout, never `main` or `origin`. No push, no merge.
- The Mac has 8 cores and three sessions share it: run the tests for your area while you work
  and the full backend suite **once**, at the end, in the background. Check
  `ps -axo pid,ppid,etime,command | grep -E "pytest|playwright"` first and wait if another
  session's suite is running.
- Every new behaviour has a test that fails without it. Never loosen a tolerance or delete an
  assertion. Every engineering number has a closed-form or independent check.
- No new Python or npm dependency without saying so in the return brief (the Mac app trims
  packages; `httpx` and the standard library are already there).
- Do not edit `docs/` except a log of your own at `docs/streams/g-<name>.md`. Propose doc text in
  the return brief.
- Commit on your branch, messages ending with the Co-Authored-By line from your session's
  attribution instructions. Hand back: `git format-patch <base>..HEAD -o ~/forge-wt-<name>-patches`
  and `~/forge-wt-<name>-patches/RETURN_BRIEF.md` (base commit; what changed; tests run with
  counts and times; anything not done; proposed doc text; every number with where it came from).
