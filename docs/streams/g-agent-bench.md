# Stream log: design-agent benchmark harness (brief 07, phase 2)

Branch `matthew/agent-bench`, worktree `~/forge-wt-bench`, base `2f40251`.

## 2026-12-04

- Built `backend/forge/bench/` (briefs, model client, MCP client, fixed prompt, agent loop, grader,
  evidence writer, runner) and the CLI `backend/scripts/agent_bench.py` (`run`, `status`, `grade`,
  `evidence`). Standard library plus `httpx` only; no new dependency.
- `backend/scripts/agent_briefs/example.json`: 4 small briefs for the tests only (never reported).
- Tests: `backend/tests/test_agent_bench.py` (a scripted stub model on a local in-process HTTP
  server, FORGE's real MCP endpoint through FastAPI's TestClient; no key, no network model).
  The grader is tested with a stand-in `check_requirements` (FakeCheckMCP) and once against the
  real tool, a test that is skipped until phase 1's tool is on the branch.
- Checked against a scratch copy of phase 1's work in progress (`~/forge-wt-mcp`, its uncommitted
  tree on 2026-12-04 ~20:30): all tests passed there, including the real-tool grading test.
- Smoke run over real HTTP: a FORGE on port 8200 (temporary database) and the stub model, through
  the CLI: run → status → grade → evidence.
- No `.gguf` model file on this Mac (`find ~ -name "*.gguf" -maxdepth 6`), so no local model run.
