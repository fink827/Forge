# Claims and numbers that may appear on screen

Every caption, title or callout with a fact or a number is listed here with its source before it
goes into a render. Numbers read off the footage (a safety factor in the app, a mass) need no
entry: the footage is the source. Add a row for anything else.

| Claim (as it would read on screen) | Source | Checked |
|---|---|---|
| Claude drove FORGE over MCP: 6 tools, 5 turns, 45 s; PETG shelf bracket for 4 kg, safety factor 49.6 (fine mesh) | `docs/evidence/mcp/agent-run-shelf-bracket.md` (model `claude-sonnet-5-5`, 2026-12-03) | 2026-12-04 |
| "Recorded run, 3 Dec 2026" label on that sequence | same file; `recording-guide.md` rule | 2026-12-04 |
| 17 parametric part families | `/api/health` → `"templates": 17` | 2026-12-04 |
| Geometry from the OpenCascade kernel (OCP 7.9.3.1.1) | `/api/health` → `kernel` | 2026-12-04 |
| Tested: 1136 backend tests, 44 browser tests, all passing | full runs on 2026-12-04 (`NEXT_CHAT_HANDOFF.md`) | 2026-12-04 |
| Open source, MIT | `LICENSE`; https://github.com/fink827/Forge | 2026-12-04 |
| Runs in the browser (https://34-9-229-137.sslip.io) and as a Mac app | `docs/SUBMISSION_CHECKLIST.md` item 4 | 2026-12-04 |
