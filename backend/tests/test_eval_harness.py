"""The Claude eval harness runs end to end with a stubbed interpreter (no network, no key)."""
import importlib.util
import json
import pathlib

from forge.ai import RuleInterpreter

spec = importlib.util.spec_from_file_location("eval_claude", pathlib.Path(__file__).parents[1] / "scripts/eval_claude.py")
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)


class StubLLM:
    """Stands in for LLMInterpreter: same interpret() shape, records usage."""
    def __init__(self):
        self.usage = {"input_tokens": 1000, "output_tokens": 500, "cache_read_input_tokens": 9000,
                      "cache_creation_input_tokens": 0, "calls": 2}

    def interpret(self, message, current, history):
        return RuleInterpreter().interpret(message, current)


def test_harness_grades_and_prices(tmp_path, monkeypatch):
    r = ev.run(StubLLM(), "claude", ev.CASES[:4])
    assert r["total"] == 4 and r["passed"] == 4
    assert ev.cost(StubLLM().usage, "claude-opus-5-5") == (1000 * 4 + 500 * 20 + 9000 * 0.2) / 1e6
    bad = ev.CASES[0][:3] + ("bracket", {})  # wrong expected template must fail
    ok, why = ev.grade(bad, RuleInterpreter().interpret(bad[1], None))
    assert not ok and any("template" in w for w in why)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert ev.main(["--rules-only", "--limit", "3", "--out", str(tmp_path)]) == 0
    rep = json.loads(next(tmp_path.glob("*.json")).read_text())
    assert rep["results"][0]["engine"] == "rules" and rep["usage"] is None
