import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ["FORGE_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")
# Tests must be deterministic and offline: no server-side key is ever used.
for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "FORGE_LLM", "FORGE_LLM_BASE_URL", "FORGE_LLM_API_KEY",
          "FORGE_LLM_PROVIDERS", "FORGE_LLM_STRUCTURED"):
    os.environ.pop(k, None)

import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _fresh_rate_limit_window():
    """The API's per-minute rate limit counts requests per client address, and every TestClient is
    the same address. Each test starts with an empty window, so a test can't be refused (429)
    because the tests before it were quick: on a fast Linux runner test_agent_bench.py made more
    than 120 CAD requests in the minute before test_assembly.py's endpoint test. Tests of the
    limit itself fill the window inside one test, so they are unaffected."""
    api = sys.modules.get("forge.api")
    if api is not None:
        api._hits.clear()
    yield
