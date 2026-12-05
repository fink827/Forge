import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ["FORGE_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")
# Tests must be deterministic and offline: no server-side key is ever used.
for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "FORGE_LLM", "FORGE_LLM_BASE_URL", "FORGE_LLM_API_KEY",
          "FORGE_LLM_PROVIDERS", "FORGE_LLM_STRUCTURED"):
    os.environ.pop(k, None)
