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
| Shot 3: L-Bracket, 5 kg (49.05 N), fine mesh: safety factor 5.10, max deflection 2.02 mm, normal mesh 5 % higher | `raw/screen/shot3.mov` (on screen), 2026-12-04 | 2026-12-04 |
| Shot 4: sizing optimiser, 9 FEA runs, 4 mm → 2.5 mm, 11.3 g → 7.3 g, safety factor 2.05 (fine mesh); warns of 8.1 mm deflection; label "10× · real run 70 s, 9 FEA solves": request sent ≈22.5 s, answer ≈92 s into the clip | `raw/screen/shot4.mov` | 2026-12-04 |
| Shot 5: lowest natural frequency 271 Hz (L-Bracket v2), 6 modes | `raw/screen/shot5.mov` | 2026-12-04 |
| Shot 6: generative design (Box, Fast): 6.8 g vs 11.3 g, 39.9 % saved, verified safety factor 21.4 (original 5.26), max deflection 0.0917 mm (original 2.04), ×22.3 stiffer, re-checked by a separate solver; label "10× · real run 1 min 28 s": Generate clicked ≈35.6 s, the app's own timer reads 88 s just before the result at ≈124 s | `raw/screen/shot6.mov` | 2026-12-04 |
| Shot 7: NEMA 17 motor mount, 9 parts, mates measured, "No two parts overlap"; 12 mm motor screws → 4 overlaps (24.41 mm³ each) | `raw/screen/shot7.mov` | 2026-12-04 |
| Shot 8: 3:1 helical gear pair, 18/54 teeth, module 1.5, 20° helix; pinion 30 rpm, gear 10 rpm | `raw/screen/shot8.mov` (take 1 had a typo, unused) | 2026-12-04 |
| Shot 9: STEP import finds 4 × Ø3 holes on a 31 mm square and a Ø22 boss; 44.6 × 44.6 × 5 mm plate, no overlap, seated, holes in line | `raw/screen/shot9.mov` | 2026-12-04 |
| Shot 10 (live run, 2026-12-04): Claude Code (Opus 5.5, Claude subscription) with only FORGE's MCP tools; same request as the 2026-12-03 recording; 39 s; PETG bracket 56.2 g, fine-mesh safety factor 24.3, max bend 0.81 mm, all 7 checks passed, saved with a link | `raw/screen/shot10.mov`; setup `~/forge-mcp-demo/start.sh` (`--strict-mcp-config --tools ""`) | 2026-12-04 |
| Shot 3 label "4× · real run 14 s": request sent ≈24 s, the app's timer reads 12 s at 37 s, result by 38 s | `raw/screen/shot3.mov` | 2026-12-04 |
| Shot 7 labels "12×" (typing the request) and "1.5×" (changing the screw length) | `compositions/src/data/edl.ts` (segment rates) | 2026-12-04 |
| Shot 10 label "6× · the run took 39 s": Claude Code's own "Churned for 39s" line | `raw/screen/shot10.mov` | 2026-12-04 |
| Shot 10 card: FORGE's six MCP tools (list_part_types, describe_part_type, build_part, check_strength, fix_warnings, save_design); the launch command `claude --strict-mcp-config --mcp-config forge-mcp.json --tools "" --allowedTools "mcp__forge"` ("no shell, no files, no other connectors") | `backend/forge/routes/mcp.py`; `~/forge-mcp-demo/start.sh` | 2026-12-04 |
| Title card image: the generative-design bracket as FORGE showed it, 1:50 into shot 6 (a still, cropped; no retouching) | `raw/screen/shot6.mov` → `brand/title-part.jpg` | 2026-12-04 |
