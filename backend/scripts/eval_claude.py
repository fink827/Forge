"""Evaluate FORGE's Claude interpreter (and the offline parser as a baseline) on a fixed set of
realistic requests, then build every resulting spec with the CAD kernel.

    cd forge/backend
    ANTHROPIC_API_KEY=sk-ant-... .venv/bin/python scripts/eval_claude.py            # asks first
    .venv/bin/python scripts/eval_claude.py --rules-only                            # free baseline
    ... --model claude-sonnet-5-5 --effort low --limit 10 --yes

Grading is deterministic: the action, the template and every parameter the request states
(numbers within 1 %); the spec must also validate and build. Writes docs/eval/<stamp>.md and
.json. The key is read from the environment only and never written anywhere.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from forge import ai  # noqa: E402
from forge.engine import DesignError, build_design  # noqa: E402
from forge.spec import default_spec  # noqa: E402

PRICES = {  # $ per million tokens: input, output, cache read, cache write (≈1.25 × input)
    "claude-opus-5-5": (4.0, 20.0, 0.20, 5.0),
    "claude-sonnet-5-5": (2.0, 10.0, 0.20, 2.5),
}

# (current template or None, request, expected action, expected template, expected params)
CASES: list[tuple[str | None, str, str, str | None, dict]] = [
    (None, "Design a 65 mm diameter wheel, 15 mm wide, with a 4 mm D-shaped shaft hole and a recessed groove for a rubber tire.",
     "create", "wheel", {"diameter": 65, "width": 15, "bore_diameter": 4, "bore_type": "d_shaft", "tire_groove": True}),
    (None, "I need a wheel for a robot, 80mm across and 20 mm thick, 5mm hex shaft", "create", "wheel",
     {"diameter": 80, "width": 20, "bore_type": "hex", "bore_diameter": 5}),
    (None, "Make a 3 inch wheel with a 1/4 inch bore", "create", "wheel", {"diameter": 76.2, "bore_diameter": 6.35}),
    (None, "Create a 20 tooth gear, mod 2, 10 mm face width, 6 mm D shaft", "create", "spur_gear",
     {"teeth": 20, "module": 2, "face_width": 10, "bore_diameter": 6, "bore_type": "d_shaft"}),
    (None, "Make a helical gear with 30 teeth, module 1, 25° helix, left-hand", "create", "spur_gear",
     {"teeth": 30, "module": 1, "helix_angle": 25, "helix_hand": "left"}),
    (None, "Make a 3:1 gear reduction with module 1.5, an 18-tooth pinion on a 5 mm D-shaft and an 8 mm gear bore, on a base plate.",
     "create", "gear_pair", {"module": 1.5, "pinion_teeth": 18, "gear_teeth": 54, "pinion_bore": 5, "gear_bore": 8, "base_plate": True}),
    (None, "Make an L bracket 50 x 40 x 20 mm, 4mm thick, with M4 holes and a gusset", "create", "bracket",
     {"base_length": 50, "upright_height": 40, "width": 20, "thickness": 4, "gusset": True}),
    (None, "Design an electronics enclosure 100 x 60 x 40 mm with a lid, 2 mm walls and vent slots", "create", "enclosure",
     {"length": 100, "width": 60, "height": 40, "lid": True, "wall": 2}),
    (None, "Design a flexible coupling for a 6 mm motor shaft and an 8 mm lead screw", "create", "shaft_coupler",
     {"bore_a_diameter": 6, "bore_b_diameter": 8}),
    (None, "Make a NEMA 17 motor mount plate, 5 mm thick", "create", "mounting_plate",
     {"grid_spacing_x": 31, "thickness": 5}),
    (None, "Make a 20-tooth GT2 pulley for a 6 mm belt with a 5 mm D-shaft bore and two M3 set screws.", "create",
     "timing_pulley", {"profile": "gt2", "teeth": 20, "belt_width": 6, "bore_diameter": 5, "set_screws": 2}),
    (None, "Make a GT2 belt drive with a 20-tooth driver and a 60-tooth driven pulley about 80 mm apart.", "create",
     "belt_drive", {"profile": "gt2", "driver_teeth": 20, "driven_teeth": 60, "centre_distance": 80}),
    (None, "Design a pillow block for a 608 bearing with M5 mounting slots.", "create", "bearing_housing",
     {"bearing": "608", "style": "pillow_block", "slotted": True}),
    (None, "Make an M8 x 30 hex bolt", "create", "threaded_fastener", {"size": "m8", "length": 30, "kind": "hex_bolt"}),
    (None, "Make a spacer tube 12 mm OD, 6 mm ID, 15 mm long", "create", "custom",
     {"base_shape": "tube", "diameter": 12, "inner_diameter": 6, "height": 15}),
    (None, "Make a duct transition from a 40 x 20 mm rectangle to a 25 mm circle over 50 mm", "create", "custom",
     {"base_shape": "loft"}),
    (None, "Make a bent tube 8 mm OD, 6 mm ID with a 90° bend, legs 40 and 50 mm, bend radius 15 mm", "create",
     "custom", {"base_shape": "sweep"}),
    (None, "Make me a phone stand shaped like a cat", "unsupported", None, {}),
    ("wheel", "Make the wheel 20% wider and add traction grooves", "modify", "wheel", {"width": 18}),
    ("wheel", "make the hub bigger", "modify", "wheel", {}),
    ("wheel", "double the width", "modify", "wheel", {"width": 30}),
    ("spur_gear", "add 10 more teeth", "modify", "spur_gear", {"teeth": 34}),
    ("enclosure", "remove the vents and add a 6 mm cable hole", "modify", "enclosure", {"cable_hole_diameter": 6}),
    ("timing_pulley", "use an HTD 3M belt", "modify", "timing_pulley", {"profile": "htd3m"}),
    ("bracket", "Will it hold 5 kg on the shelf?", "simulate", None, {}),
    ("gear_pair", "Use a 20° helix", "modify", "gear_pair", {"helix_angle": 20}),
    ("threaded_fastener", "make it a nut", "modify", "threaded_fastener", {"kind": "hex_nut"}),
]


def grade(case, res) -> tuple[bool, list[str]]:
    cur, _, act, tid, exp = case
    a = res.action
    why = []
    if a.action != act:
        why.append(f"action {a.action} ≠ {act}")
    if act in ("create", "modify"):
        if res.errors or res.spec is None:
            why.append("invalid spec: " + "; ".join(res.errors))
        else:
            if tid and res.spec["template"] != tid:
                why.append(f"template {res.spec['template']} ≠ {tid}")
            for k, v in exp.items():
                got = res.spec["params"].get(k)
                ok = (abs(float(got) - v) <= 0.01 * max(abs(v), 1e-9)) if isinstance(v, (int, float)) and not isinstance(v, bool) \
                    and isinstance(got, (int, float)) and not isinstance(got, bool) else got == v
                if not ok:
                    why.append(f"{k} = {got!r} ≠ {v!r}")
            if not why:
                try:
                    build_design(res.spec)
                except DesignError as e:
                    why.append("kernel: " + "; ".join(e.errors))
    if act == "simulate" and a.action == "simulate" and not a.load_n > 0:
        why.append("no load")
    return not why, why


def run(interp, name: str, cases) -> dict:
    rows = []
    for case in cases:
        cur = default_spec(case[0]) if case[0] else None
        t = time.perf_counter()
        try:
            res = interp.interpret(case[1], cur, []) if name != "rules" else interp.interpret(case[1], cur)
            ok, why = grade(case, res)
            attempts = res.attempts
        except Exception as e:  # noqa: BLE001 - an eval records failures, it doesn't stop on them
            ok, why, attempts = False, [f"{type(e).__name__}: {e}"], 0
        rows.append({"request": case[1], "pass": ok, "why": why, "seconds": round(time.perf_counter() - t, 2),
                     "attempts": attempts})
        print(f"[{name}] {'PASS' if ok else 'FAIL'} {rows[-1]['seconds']:>6.2f}s  {case[1][:70]}" + ("" if ok else f"  ← {why}"))
    return {"engine": name, "rows": rows, "passed": sum(r["pass"] for r in rows), "total": len(rows)}


def cost(usage: dict, model: str) -> float | None:
    p = PRICES.get(model)
    if not p:
        return None
    return (usage["input_tokens"] * p[0] + usage["output_tokens"] * p[1] + usage["cache_read_input_tokens"] * p[2]
            + usage["cache_creation_input_tokens"] * p[3]) / 1e6


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default=None, help="default: FORGE_LLM_MODEL or claude-opus-5-5")
    ap.add_argument("--effort", default=None, help="low | medium | high (default: FORGE_LLM_EFFORT or low)")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--rules-only", action="store_true", help="only the free offline parser")
    ap.add_argument("--yes", action="store_true", help="don't ask before spending tokens")
    ap.add_argument("--out", default=str(pathlib.Path(__file__).resolve().parents[2] / "docs" / "eval"))
    args = ap.parse_args(argv)
    if args.model:
        os.environ["FORGE_LLM_MODEL"] = args.model
    if args.effort:
        os.environ["FORGE_LLM_EFFORT"] = args.effort
    cases = CASES[: args.limit] if args.limit else CASES
    results = [run(ai.RuleInterpreter(), "rules", cases)]
    usage, model = None, ai.llm_config()["model"]
    if not args.rules_only:
        if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
            print("No ANTHROPIC_API_KEY in the environment — ran the offline baseline only.")
        else:
            p = PRICES.get(model, PRICES["claude-opus-5-5"])
            est = len(cases) * (12000 * p[2] + 1500 * p[0] + 1200 * p[1]) / 1e6 + 12000 * p[3] / 1e6
            print(f"\nAbout to send {len(cases)} requests to {model} (effort {ai.llm_config()['effort']}). "
                  f"Rough estimate: ${est:.2f} (repair attempts can add more).")
            if not args.yes and input("Proceed? [y/N] ").strip().lower() != "y":
                print("Cancelled.")
                return 1
            llm = ai.LLMInterpreter()
            results.append(run(llm, "claude", cases))
            usage = llm.usage
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    spent = cost(usage, model) if usage else None
    report = {"stamp": stamp, "model": model, "effort": ai.llm_config()["effort"], "results": results,
              "usage": usage, "cost_usd": spent}
    (out / f"{stamp}.json").write_text(json.dumps(report, indent=2))
    lines = [f"# FORGE interpreter eval — {stamp}", "",
             "| Engine | Passed | Mean latency | Repair attempts > 1 |", "|---|---|---|---|"]
    for r in results:
        rows = r["rows"]
        lines.append(f"| {r['engine']}{' (' + model + ')' if r['engine'] == 'claude' else ''} | {r['passed']}/{r['total']} | "
                     f"{sum(x['seconds'] for x in rows) / len(rows):.2f} s | {sum(x['attempts'] > 1 for x in rows)} |")
    if usage:
        lines += ["", f"Tokens: {usage['input_tokens']:,} in, {usage['output_tokens']:,} out, "
                  f"{usage['cache_read_input_tokens']:,} cache-read, {usage['cache_creation_input_tokens']:,} cache-write "
                  f"over {usage['calls']} calls" + (f" ≈ ${spent:.2f}" if spent is not None else "") + "."]
    lines += ["", "## Failures", ""]
    for r in results:
        for row in r["rows"]:
            if not row["pass"]:
                lines.append(f"- **{r['engine']}** — {row['request']} — {'; '.join(row['why'])}")
    (out / f"{stamp}.md").write_text("\n".join(lines) + "\n")
    print(f"\nReport: {out / (stamp + '.md')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
