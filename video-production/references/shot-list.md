# Shot list for the 2026-12-04 recording (supersedes the order in docs/demo/recording-guide.md)

Recorded silently, one clip per shot, from a fresh Chrome incognito window (3D acceleration on).
Voice is recorded afterwards from a script timed to the clips. Every sentence below ran in the
app on main on 2026-12-04 (browser tests or the screenshot specs).

| Clip | What | Why it's in | Final length |
|---|---|---|---|
| shot1 | Wheel from a sentence | the basic promise | ~12 s |
| shot2 | "Make it 18 mm wide and add traction grooves" → Analysis → Design review "Fix it and re-check" | conversational edits, measured numbers, verified auto-fix | ~25 s |
| shot3 | L-Bracket template → "Will it hold 5 kg on the shelf?" | FEA answers a plain question | ~20 s |
| shot4 | "Make it as light as possible while still holding 5 kg with a safety factor of 2" | sizing optimiser (repeated FEA) | ~15 s |
| shot5 | FEA → Vibration → Find natural frequencies, animated mode shape | modal analysis | ~10 s |
| shot6 | FEA → Generative design → Suggest → Box → Fast → Generate → verified result | topology optimisation + second-solver check (speed-up labelled) | ~30 s |
| shot7 | NEMA 17 motor mount → mates, explode → 12 mm screws → red clash | assemblies, measured mates, interference | ~25 s |
| shot8 | "Design a 3:1 helical gear pair, module 1.5, 20° helix." → Play motion | gears that move | ~10 s |
| shot9 | STEP import of `docs/demo/nema17-motor.step` → Build the plate | bring your own part | ~15 s |
| shot10 | **Claude Code, live, driving FORGE over MCP** (the AI centrepiece) | meaningful AI, real run | ~40 s |
| intro / outro | face or title; close with website, Mac app, repo, limits | problem, audience, deployable | ~20 s |

Target 3:30, never over 4:00. Optional extras if time allows: sheet-metal flat pattern, share
link opened on a phone (AR untested on a real device: only if it works).

## Rules this list is built to meet (docs/HACKATHON_RULES.md)

- **Meaningful AI, shown for real** (§5, AI criterion): shot 10 is a live Claude run using
  FORGE's tools; shots 1–9 say the offline interpreter reads the request (no key).
- **Accurate representation** (§5, §11.3): the real app, no mock-ups; sped-up waits labelled;
  the CAD kernel, FEA, optimisers and review fixes are never called AI.
- **Limits and dependencies disclosed** (§7): the closing card names them (Claude via the user's
  own key or MCP; offline parser otherwise; linear-static FEA; not a certification).
- **Problem, solution, impact, deployability** (Devpost "Presentation & Impact"): the intro says
  who it is for and why; the close shows the website and the Mac app.
- **IP** (§6): music only from a licence that allows it, noted in `music/`; no third-party logos;
  the STEP file is FORGE's own export.
- **Privacy** (§13): no keys, emails, notifications or private paths on screen; Claude
  checks every frame before export.
- 2–4 minutes; team credit (Matthew, solo) on the closing card.
