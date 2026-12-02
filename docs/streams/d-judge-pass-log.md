# Judge's-eye pass — log (stream D)

Branch `matthew/judge-pass`, base `6c39f978d092244f9cf3e8cedae4a82e0d7d52a6` (main on 2026-11-29).
Servers from this worktree: backend 8100, frontend 3100. No API key (offline interpreter).

Grades: **P0** crash, 500, hang, wrong or misleading number, broken download ·
**P1** confusing, dead end, unhelpful error · **P2** cosmetic · **ok** worked as a judge would expect.

## My own requests, written before reading `backend/forge/parsing.py`

1. a hook for a coat
2. a stand for my phone
3. an M5 bolt 20 mm long
4. a box for an Arduino Uno
5. a 30-tooth gear
6. a 2 inch wheel, half an inch wide, with a 1/4 inch bore
7. 1/4-20 bolt, 1 inch long
8. make me something cool
9. a bracket
10. I need an L-shaped bracket to hold a shelf in my garage, it should be about 80 mm tall and 60 mm deep, 40 mm wide, 5 mm thick, with two 5 mm screw holes in each leg, made of aluminium, and please round the inside corner with a 6 mm fillet and by the way my garage is cold in winter so make it strong, also I may want to paint it blue
11. asdf qwer zxcv 12345
12. Ein Zahnrad mit 24 Zähnen und Modul 2
13. une roue de 50 mm de diamètre
14. a spacer 10 mm tall for an M3 screw
15. two gears with a 3:1 ratio, module 1.5
16. a GT2 pulley with 20 teeth for a 5 mm shaft
17. a 100 x 60 x 3 mm plate with four M4 holes in the corners
18. a hinge for a small box lid
19. a shaft coupler from 5 mm to 8 mm
20. a bearing holder for a 608 bearing
21. a cup that holds 300 ml
22. a 10 mm cube
23. a gear with -5 teeth
24. a wheel 0 mm in diameter
25. a drone frame
26. a 65 mm wheel <script>alert(1)</script>
27. a snap fit clip 30 mm long
28. a bracket 3 feet tall
29. a 65 mm wheel and a 30 tooth gear
30. M8 x 40 screw

## What this covers, and what it does not

Done on 2026-11-29/30 on the Mac, mostly while it was busy with other work (load average 5–14), so
times are on the slow side.

- **Start screen:** the 16 example buttons, the 30 requests above, and about 40 more phrasings
  while checking fixes.
- **Chat edits:** 51 suggestion chips (every chip of every part type), 34 edits on the wheel,
  9 on enclosure/gear/sheet metal in the browser, 35 on the five part types without chips.
- **Parameters, history, exports in the browser:** valid and four kinds of invalid input on the
  wheel; compare, restore, undo/redo and every Export menu item on enclosure, gear and sheet
  metal; all 7 export formats on all 17 part types through the API.
- **FEA:** Suggest → Run and vibration on all 17 part types; the chat load check (fine and normal
  mesh) on all 17; two load cases with self-weight on 5; sizing on 6.
- **Generative design:** 34 Draft runs (17 part types × Part and Box), 23 runs with options or
  at Fast, 4 confirmation runs on the final code; every delivered result re-checked outside
  FORGE's own code path (see #39); 18 old-code/new-code mesh comparisons; cancel and reload in
  the browser and through the API; the 12 committed evidence meshes tested (read only).
- **Guided demo, share link, phone:** through the existing browser tests on this branch's code.
- **STEP import:** the demo file, FORGE's own export of each of the 17 part types, 5 broken files.
- **Settings without a key; widths 390, 768 and nine widths from 640 to 1600 px.**

Not covered: the desktop app (only the web app was opened); Claude with a key (no key, by the
rules); voice input beyond the existing simulated test; generative design at the High
resolution; parameter edits in the browser on more than the wheel (other part types were edited
through chat and the API); the hosted VM (everything here ran on the Mac).

Fixed on this branch: #6, #7, #9, #14, #18, #19, #20, #21, #23–#28, #35, #40, #41, #47, #49,
#61, #62, #66, #71, #75; #60/#63 worked around (the chips), not fixed. Everything else graded
P1 or P2 is open and listed in the return brief.

**Fixed afterwards on `main` (2026-11-30, brief 06 session, branch `matthew/thread-mesh-split`):**

- **#63 (slow bolts):** long threads are cut into strips before meshing (`Component.mesh_splits`,
  `engine.split_for_mesh`, `threads.mesh_splits`: one strip per two turns from 12 turns up). The
  M8 × 50 bolt built in 35–43 s in one process before and 8.0 s after (mesher 23.1 → 2.7 s,
  checks 9.8 → 2.8 s); from a fresh process 11–18 s with the Mac at load average 9–17; its cold
  STL export 73.6 s → 8.0 s. Faces, feature tags, face areas, volume and bounding box are the same
  (bounding box within 2.4e-6 mm); the mesh is better: its volume error 0.58 → 0.49 % (the
  "Tessellation fidelity" check now passes), and the uncut mesh's area read 13–67 % high on M8 × 30,
  1/4-20 × 1" and M10 × 30 bolts (cut: 4–8 %, a 4× finer mesh: 2–3 %), which had inflated the print
  overhang (M8 × 50 standing: 1389 mm² uncut, 772 cut, 760 fine). Mesh-sampled numbers on these
  parts therefore change (wall ray-cast samples, overhang; the 1/4-20 × 1" bolt now recommends lying
  flat, as the fine mesh does). Tests: `tests/test_thread_mesh_split.py`.
- **#13 and the P2 "a wheel with no groove":** feet are read ("3 feet" → 36 inches, so a bracket 3
  feet tall is refused with the 500 mm limit); "no groove" removes the tire groove, "no grooves"
  both kinds. `tests/test_parser_feet_grooves.py`.
- **#51:** FEA Suggest on a part with real threads says FEA isn't available, instead of proposing
  faces that Run then refused.
- **#5:** "a box for an Arduino Uno" is sized around the board (68.6 × 53.4 mm, Arduino's spec):
  89.0 × 61.4 mm outside, 2 mm clearance, the lid-screw bosses beyond its ends; also Nano, Mega
  2560, Raspberry Pi 4/5, Zero, Pico (sizes from the makers' pages, listed in `forge.ai.BOARDS`).
  The reply says the height is unchanged and connector openings are the user's. A test builds the
  box and checks a board-sized slab on its floor touches nothing, and one 2.1 mm larger a side does.
- **#22 (questions):** "what is the mass?", "how big is it?", "what's the volume / surface area /
  material?", "how much filament will it use?" are answered from the current design's own build
  (exact volume, mass = volume × density, exact bounding box; the filament figure is the Make tab's
  estimate and says so), shown as "Measured · OpenCascade B-rep", with no new version. Requests that
  ask for a change are never taken as questions. `tests/test_measured_answers.py`.
- **#68:** a named part changes the size the word is about: "make the hub longer" no longer grows
  the hub's diameter (it changes the hub extension, and says so when that is 0 mm and a percentage
  can't grow it), "make the gusset thicker" changes the gusset's thickness, not the plate's; "make
  the hub wider", "make the shaft thicker" and "make the pin thicker" now grow those diameters. The
  parser eval sets score exactly as before (`docs/evidence/parser`).
- **#38 and the P2 UI list:** Compare / Restore are always shown in Design History (dimmed until
  hover); the Export menu says "assembly" only for multi-part designs ("solid" otherwise); the
  compare panel says "(no change)" for an unchanged size instead of "+0.0 %"; the fit lookup
  prints "−15 to 19 µm" (was "-15 to 19.0 µm"); motor mount, sheet metal, snap-fit, hinge and
  standoff got suggestion chips (each one parses and builds with no failed check).

**Fixed afterwards (2026-11-30 night, branch `matthew/judge-leftovers`):**

- **#11:** a project whose only request was refused has no design, so the Projects list leaves it
  out unless it is the one open (its conversation is kept). Browser test in `e2e/judge.spec.ts`.
- **#58:** a generative result survives a page reload: the server keeps the result's report with
  its mesh (memory, and the copy on disk that already served downloads after a restart) and
  `GET /api/generative/{id}` returns it exactly as streamed, for its own workspace only; the browser
  remembers each project's last result with its supports, load and targets and shows it again when
  the same design is opened. The browser test reloads after a run: the same mass saved, nothing
  marked out of date, the same STL bytes.
- **#43:** the mass-target slider goes to 95 %, the API's limit. When even that is too low (the
  hinge in the Box domain: the kept shells need above 104 % of the part at draft, 103 % at fast
  and normal) the refusal says no target can work and to pick fewer or smaller supports and load
  faces, instead of "raise the target above 104 %". Checked: with the hinge's holes fixed and its
  end face loaded, both domains accept a 60 % target.
- **#44:** a loaded face that comes out *larger* on the generated shape is no longer blamed on
  material left unconnected. Measured: the default bracket re-meshed whole (nothing removed)
  finds 116 and 121 mm² on its 104 mm² leg end at 4,000 and 8,000 voxels on the development Mac
  (within 10 % on Linux CI: the mapped area depends on the mesher) and passes the check from 16,000 up; the snap-fit in the Box domain is refused at Draft (6.2 vs 4.8 mm²) and delivers at
  Fast. The refusal now says the face came out larger and to use a finer resolution or a larger
  load face.
- **#22 (the rest):** "undo that" (also "undo", "go back", "revert that", "redo") moves the current
  version back or forward exactly as the toolbar's buttons do, and says which version is now shown;
  "thanks!" and "hi" get a short reply. The whole message must be the command ("undo the fillet"
  still goes to the interpreter); no app prompt or eval-set request is taken for one, and none
  overlaps the design review's fix phrases. `tests/test_chat_commands.py`. "make it red" and "add a
  keyway" keep the "couldn't identify a supported change" reply: FORGE has no colour and no keyway.
- **#67:** a request a part type can't carry out is answered with what the part type says about it,
  then "No change made.": "use a NEMA 23 motor" (only NEMA 17 is supported), "remove the coupler"
  (the motor mount always has its coupler and output shaft), "add a gusset" on sheet metal (no
  gussets). "bend it 45 degrees" sets the bend angle. In passing: "undo the fillet" added a 1 mm
  fillet and "undo the chamfer" swapped the fillet for a chamfer; "undo the X" now removes X. The
  parser eval sets score as before. `tests/test_unsupported_requests.py`.
- **#52:** the generative 3MF is written with the STL's own 32-bit coordinates, to 9 significant digits, so it
  reads back as exactly the STL's mesh (with 5 decimals, 45,232 of 60,000 random coordinates came back
  as a different 32-bit value; the rounding alone had made 6 self-crossings on a generated enclosure).
  `tests/test_topopt_reconstruct.py` checks the coordinates bit for bit.
- **#32:** STEP import no longer lists a wheel's dished recesses as two Ø55 "holes": an inward-facing cylinder
  with material inside it (points across its cross-section, half-way along, at 20-70 % of the radius) is a
  ring-shaped recess around a hub, and the import says so. Checked on FORGE's own export of all 17 part types
  and the demo motor: only the wheel's two recesses change. `tests/test_step_import.py`.
- **#36:** a dimension tag near the viewport's edge is moved in until its text fits. At 390 px the
  Z tag was cut by 27–44 px on the default enclosure, gear, plate and wheel; now every tag is whole
  (the phone browser test checks it, and fails with the old code).

**Fixed afterwards (2026-12-01, the parallel session's branch `matthew/gen-thin-walls`):**

- **#42 (paper-thin walls):** the cause was the meshing step, not the design: one solid voxel
  layer of a wall blurs to about 0.70, the level that preserves the volume was 0.686 on the
  enclosure, and marching cubes made the layer 0.06 mm thick. Before meshing, a sheet under 0.8 mm
  whose voxel is solid is now set to solid (`reconstruct._repair_sheets`), so it keeps its voxels'
  thickness, and the delivered mesh's walls are measured on every triangle (`thin_sheets`; the old
  reading was 400 sampled rays that also hit sharp edges). Enclosure at Draft: 561 mm² of wall
  under 0.8 mm, thinnest 0.002 mm, before; 5.9 mm², thinnest 0.59 mm, after. Gear at Draft:
  thinnest 0.23 → 0.45 mm, nothing under 0.4 mm left (6.6 mm² before). Not all walls reach
  0.8 mm: where the voxel is not solid, or a voxel layer cut by the part's face is thinner itself,
  they stay and are stated (area and thinnest reading). The Draft enclosure's verified deflection
  went up, 0.053 → 1.22 mm at the worst vertex (median unchanged): the former flake is now a real
  1 mm wall that carries load. Along the way: the tetrahedral verification tries sizes between one
  that meshed and one that failed, and the STEP converter's retry at the same size no longer uses
  up a size and spares self-crossings too; with both, every one of 19 runs (the judge's cases and
  all part types at Draft) is verified by the same solver as before and converts to STEP. The
  meshing step takes 1.2 to 2.2 times as long. Evidence: `docs/evidence/generative/thin-walls.md`;
  log: `docs/streams/f-generative-thin-walls.md`; tests: `tests/test_topopt_thin_walls.py`.

## Log

| # | Area | Tried | What happened | Grade |
|---|---|---|---|---|
| 1 | Start screen | All 16 example buttons (interpreter + build, API) | All create the named part with the stated sizes and build; bolts take 11–20 s cold | ok |
| 2 | Start screen | "a hook for a coat", "a stand for my phone", "a cup that holds 300 ml", "a drone frame", "make me something cool", "asdf qwer zxcv 12345" | Refused; reply lists the 17 part types FORGE can build | ok |
| 3 | Start screen | "Ein Zahnrad mit 24 Zähnen und Modul 2", "une roue de 50 mm de diamètre" | Refused with the same list (offline parser is English only) | ok |
| 4 | Start screen | "an M5 bolt 20 mm long", "1/4-20 bolt, 1 inch long", "M8 x 40 screw" | Right thread, length and head sizes (M5: 8 mm AF, 3.5 head; 1/4-20: 11.11 AF); "screw" says it gets a hex head | ok |
| 5 | Start screen | "a box for an Arduino Uno" | Default enclosure 90 × 60 × 38; says "Not understood, so ignored: arduino, uno" | P2 |
| 6 | Start screen | "a 30-tooth gear" | Default 18-tooth gear; the 30 is listed as "Not used". The hyphen hides the tooth count ("30 tooth gear", "30T" work) | P1 |
| 7 | Start screen | "a 2 inch wheel, half an inch wide, with a 1/4 inch bore" | Ø50.8 and bore 6.35 right; "half an inch wide" silently ignored (15 mm default), nothing said | P1 |
| 8 | Start screen | "a bracket", "a hinge for a small box lid", "a snap fit clip 30 mm long" | Defaults, or the one size given | ok |
| 9 | Start screen | The long garage-bracket request (#10) | Dead end: "80 mm tall and 60 mm deep" not read (legs stay 40 mm), then two 5 mm holes + 6 mm fillet don't fit, "That change would make the design invalid"; no part | P1 |
| 10 | Start screen | "a spacer 10 mm tall for an M3 screw", "a GT2 pulley with 20 teeth for a 5 mm shaft", "a 100 x 60 x 3 mm plate with four M4 holes in the corners", "a shaft coupler from 5 mm to 8 mm", "a bearing holder for a 608 bearing", "two gears with a 3:1 ratio, module 1.5", "a 10 mm cube" | All right; sizes as asked | ok |
| 11 | Start screen | "a gear with -5 teeth", "a wheel 0 mm in diameter" | Refused with the limit ("Teeth must be ≥ 8"); leaves an empty "Untitled design" project in the sidebar | P2 |
| 12 | Start screen | "a 65 mm wheel <script>alert(1)</script>" | Wheel built; "script, alert" listed as ignored; nothing executed | ok |
| 13 | Start screen | "a bracket 3 feet tall" | Default bracket; "feet" and "3" listed as not understood (feet aren't a unit FORGE reads) | P2 |
| 14 | Start screen | "a 65 mm wheel and a 30 tooth gear" | Wheel only; the gear is dropped without a word | P1 |
| 15 | All 17 part types (defaults, API) | Build, STEP, STL, 3MF, PDF, BOM, JSON, DXF | All files valid and verified (STEP re-import volume error < 0.002 %, STL watertight, 3MF a valid zip, PDF header ok); DXF only for sheet metal, others refuse with a clear sentence | ok |
| 16 | All 17 part types (defaults, API) | FEA Suggest → Run (49 N), vibration | 16 run and give plausible numbers; the bolt refuses with the documented "real threads" sentence | ok |
| 17 | Wheel | Shots 1–2 in a headless browser, then 16 chat edits, valid and invalid parameter edits (-5, abc, 1e9, empty), 4 undos, redo, Design History | Works; invalid values refused and the field reverts; 11 versions listed with volume and mass | ok |
| 18 | Wheel chat | "Round the outer edges" (a suggestion chip, also in README) | **Rounds the hub, not the rim**: "Rim edge fillet 0 → 1 mm" puts the four fillets at r = 7–8 mm (hub top/bottom and hub–web corners); the rim's outer edges stay sharp; volume +1 mm³ instead of −87 mm³. Same for "Rim edge chamfer" | **P0** |
| 19 | Wheel chat | "Make it 3 inches across", "set the width to 0.75 in" | Right value, but the reply reads "65.0 → 76.19999999999999 mm" | P2 |
| 20 | Wheel chat | "make it 2x bigger", "make it 2x wider" | +25 % with "No amount given for 'bigger'" and "Not used: 2" ("twice as big" works) | P1 |
| 21 | Wheel chat | "chamfer the edges 2mm" | "Read 2 mm as the outer diameter" → refused as invalid | P1 |
| 22 | Wheel chat | "what is the mass?", "undo that", "thanks!", "make it red", "add a keyway", "make it hollow" | "I couldn't identify a supported change" with examples | P2 |
| 23 | Bracket chat | "two 5 mm screw holes in each leg" | Read as FIVE holes per leg (the size taken as the count); with the default 40 mm legs the result is refused as invalid | P1 |
| 24 | Bracket chat | "round the inside corner with a 6 mm fillet" | Sets the legs' outer corner fillet, not the bend radius | P1 |
| 25 | Start screen | "an enclosure without a lid", "a wheel without a tire groove", "a bearing housing without slots" | **Built WITH the lid / groove / slots** and presented as done ("without a …" not read as "no …") | **P0** |
| 26 | Enclosure chat | "remove the lid" on the start-screen enclosure example | Refused: "Vent slots are placed in the lid — enable the lid" (a dead end for the change asked for) | P1 |
| 27 | Start screen | Shot 1's wheel sentence | Reply ends "… tire groove True." (same for every on/off feature) | P2 |
| 28 | Start screen | "a bracket" | "Created a L-Bracket" | P2 |
| 29 | STEP import (API) | `docs/demo/nema17-motor.step` | 4 × Ø3 on a 31 mm square, Ø22 boss, plate 44.6 × 44.6 × 5 with Ø3.4 holes; overlap 0, seated, 4 holes in line | ok |
| 30 | STEP import (API) | FORGE's own STEP export of each of the 17 part types | All read; bolt patterns found on bracket, enclosure, coupler, plate, bearing housing, motor mount, sheet metal, hinge; the others say "No bolt pattern was found: the part needs at least two round holes of one size…"; assemblies say which body is used | ok |
| 31 | STEP import (API) | Empty file, "hello", a STEP cut in half, header only, binary junk, pattern number that doesn't exist | Each refused in one sentence, HTTP 422, no crash | ok |
| 32 | STEP import (API) | Wheel STEP | The web recesses are listed as two Ø55 "holes"; no plate offered (correct), the wording is odd | P2 |
| 33 | Settings | Opened with no key; Enter on an empty key; "not-a-key" | Says the key is optional, billed to the user, never stored server-side, and that the offline parser is used without one; "Use" stays disabled when empty; a wrong format is refused in the browser ("expected sk-ant-…") | ok |
| 34 | Width 390 px and 768 px | Start screen, a wheel, all six tabs, Export menu (screenshots read) | No sideways scroll, nothing off-screen, tabs and Export reachable | ok |
| 35 | Width 768 px and 1024 px | Toolbar | "Autosaved" label drawn on top of the undo button | P2 |
| 36 | Width 390 px | Viewport | A dimension tag is cut at the left edge ("0 mm"); known, the phone test ignores these | P2 |
| 37 | Enclosure, gear, sheet metal (browser) | 3 chat edits each, Compare with current, Restore, undo ×2 + redo, every item of the Export menu | All work: the compare panel lists the changed parameters and the volume/mass/size differences; Restore adds "v5 Restored v1"; STEP/STL/3MF/PDF/BOM/JSON download with valid headers, DXF only on sheet metal | ok |
| 38 | Design History (desktop) | Looking for Compare / Restore | The two links only appear while the mouse is over a version row | P2 |
| 39 | Generative, Draft, every part type × Part and Box (34 runs, API, each result re-checked independently: watertight, 1 shell, every vertex classified against the original solid by OpenCascade, STL/3MF/STEP re-read) | 17 results; 13 refusals with a reason (mass target below the kept shells on plate, pulley, belt drive, gear/Box, enclosure/Box, hinge/Box; nothing left to optimise on the hinge; real threads on the bolt; a lost load face on snap-fit/Box) | Every delivered mesh watertight, one shell, inside the part (worst 0.012 mm, on the wheel's curved faces = the tessellation's own chord error) or inside the box (worst 0.002 mm); 3MF and STEP agree with the STL in volume | ok |
| 40 | Generative: enclosure, Suggest, Part | Draft, then Fast (the default) | **At Draft the delivered mesh cuts through itself**: 46 edge-through-triangle crossings in the STL and 3MF (FORGE's own `self_intersections` test, which only the STEP export ran), while the result says "watertight · 1 shell" and verification passes. Cause: the smoothing step moves free vertices through the pinned ones in walls a few cells thick; marching cubes' own surface has none. At Fast the mesh and its STL have none; the 3MF, written to 5 decimals, has 6 where a wall is pinched to nothing (see #52) | **P0** (Draft) |
| 41 | Generative: enclosure, Draft | STEP download | Refused after 50 s with "Export failed verification — refusing to deliver an invalid file." (the simplified surface crosses itself at 6k, 12k and 24k facets); nothing says why or that STL/3MF still work | P0 (broken download) |
| 42 | Generative: enclosure and gear | Result notes | "Thinnest measured wall: 0.03 mm" (0.05 at Fast): paper-thin flakes on the part's faces, already present in the marching-cubes surface on walls under ~3 voxels; the run does warn "voxels are coarse for this part's walls" | P1 |
| 43 | Generative: hinge, Box | Run | "Raise the target above 104 % of the original" (the slider stops at 90 %) | P2 |
| 44 | Generative: snap-fit, Box | Run | "A loaded face didn't survive … (mapped area 6.2 mm² vs 4.8 mm² on the original part)": the mapped area is larger, yet the text says material was left unconnected | P2 |
| 45 | Generative: block (custom), Draft | Result | Target 60 % of the mass, result 81 %: "2 sealed internal void(s) were filled (+12.88 g)". Said in the notes; the mass-saved figure is the true one | P2 |
| 46 | Generative: bracket, Draft | Result | The upper wall-bolt hole is no longer in the design (noted: "1 of the part's 4 holes is no longer in the design … Raise the mass target if that hole is needed") | ok |
| 47 | Units | Toolbar "in" on a wheel: Analysis, Params, Make, FEA tabs; typed 3 into the diameter field | Sizes, volume, area, HUD and the parameter fields convert (typing 3 gives 76.2 mm); but under "Min wall 0.118 in" the line "p5 3.00 · median 4.00" stays in mm without a unit, and the print table's Height column shows 15.0 beside "0.59 in tall" | P1 (unlabelled number in the wrong unit) |
| 48 | Toolbar | Save component; Saved Components list | Listed with material and mass | ok |
| 49 | Toolbar | Rename to a 150-character name with HTML and an emoji; rename to nothing | The long name is refused by the server (422) with no message, the old name stays; an empty name is accepted | P2 |
| 50 | Analysis tab | ISO 286 fit lookup "25 H7/g6" | Hole 25.000–25.021, shaft 24.980–24.993, clearance 7–41 µm: matches ISO 286 | ok |
| 51 | Bolt | FEA tab: Suggest → Run; Generative: Suggest → Generate | Suggest proposes faces, then Run says "FEA isn't available for parts with real threads … Analyse an unthreaded variant"; generative says the same in its own words | P2 (Suggest could say so first) |
| 52 | Generative: enclosure, Fast | 3MF download | The mesh and the STL (32-bit coordinates) do not cross; the 3MF writes 5 decimals (0.00001 mm), and that rounding alone makes 6 crossings where a wall is pinched to zero thickness. Present before any smoothing, so not something the fix for #40 changes | P2 |
| 53 | Generative, old code vs fixed code, same optimiser output (18 runs: bracket Draft/Fast × Part/Box, wheel Part/Box, gear, coupler, gear pair, bearing housing, motor mount Part/Box, sheet metal, snap-fit, standoff, block, enclosure Draft/Fast) | Vertex-by-vertex comparison of the reconstructed meshes | 17 bit-identical; the enclosure at Draft differs in 96 of 45,098 vertices (largest move 0.23 mm) and goes from 46 crossings to 0 | ok |
| 54 | Evidence meshes in `docs/evidence/generative` (read only) | Crossing test on the 4 STL and 8 3MF files | 0 crossings in all 12, so the fix would not have changed them | ok |
| 55 | Guided demo (browser, fixed code) | "Run the 2-minute guided demo" end to end | All 7 steps run and the tour ends on "Your turn" (3.0 min); the existing browser test for it passes | ok |
| 56 | Existing browser suite on the fixed code (32 tests: core, parts, fea, generative) | Run on this worktree's servers | 25 passed in the full run; the other 7 timed out waiting for the page while the Mac's load average was 11–12, and all 7 passed when re-run on their own. No server error in the log | ok |
| 57 | Generative: cancel and reload (browser) | Bracket, Fast: Cancel at iteration 9, Generate again at once; reload the page mid-run, Generate again; STL, 3MF and STEP through the buttons | Cancel returns to the set-up with Generate enabled and no error; the next run starts immediately; after a reload the project reopens and a new run finishes (50 s at Draft); all three files download with their verification notes | ok |
| 58 | Generative | Reload the page after a result is shown | The result is gone from the panel (the files are still on the server, but nothing links to them) | P2 |
| 59 | Share link (browser, existing test on the fixed code) | Link opened in a second browser context, STEP download there, "copy to my workspace", then Stop sharing | Read-only page with measured mass, the copy is editable in the visitor's own workspace, the link dies when sharing stops; also fits a 390 px phone | ok |
| 60 | Every suggestion chip (51 chips on 12 part types, interpreter + build) | Each chip on its part type's default design | 50 give the change they name and build; the bolt's "Make it 50 mm long" ended in "CAD operation exceeded 45 s and was terminated" (see #63) | P1 |
| 61 | Chat replies | "Add a gusset", "Make it a pillow block" | "Updated Gusset False → True.", "Style flange_round → pillow_block" | P2 |
| 62 | Two requests at once | The 50 mm bolt build hit its 45 s limit while the enclosure's fine-mesh FEA ("Will it hold 5 kg?") was running | **The FEA failed with "CAD worker crashed: A process in the process pool was terminated abruptly while the future was running or pending."** One request's timeout kills every other CAD job in progress; the victim's clean-up could then kill the newly started pool as well. Alone, the same FEA finishes in 41 s | **P0** (on a site with several visitors) |
| 63 | Bolt | M8 threaded over 30, 40, 45, 50, 55, 60 mm; M10 × 30 (fresh worker each) | 7, 11, 17, **45–48**, 28, 22 s; M10: 22 s. At 50 mm the kernel's mesher makes 711,000 triangles (335,000 at 45 mm, 461,000 at 55 mm), whatever the tolerance; with "22 mm of thread" the same bolt builds in 9 s | P1 (not fixed; the chips now avoid it) |
| 64 | Chat load check, every part type (API: interpreter → Suggest → FEA on the fine and the normal mesh) | "Will it hold 5 kg?" | 15 answers; safety factors from the two meshes agree within 9 % (bracket 5.10 fine / 5.36 normal); reactions balance to 1e-11 or better; the bolt refuses (real threads); a block under 49 N reads 0.023 MPa against F/A = 0.020 MPa | ok |
| 65 | Load cases (API) | Two cases (5 kg down; 25 N sideways with self-weight) on bracket, plate, bearing housing, motor mount, sheet metal | Each case solved, the governing one named, envelope reported | ok |
| 66 | Edits on the part types without chips (motor mount, sheet metal, snap-fit, hinge, standoff) | 35 everyday edits through the interpreter | Sizes, counts, materials, forms and refusals right; "make it thicker / longer / wider" answered "I couldn't identify a supported change" on these six newer part types, and "make the leaves thicker" on a hinge changed the leaf width | P1 |
| 67 | Motor mount, sheet metal | "use a NEMA 23 motor", "remove the coupler", "add a gusset", "bend it 45 degrees" | "I couldn't identify a supported change" (these part types have no suggestion chips either) | P2 |
| 68 | Wheel, bracket | "make the hub longer" (changes the hub diameter), "make the gusset thicker" (changes the plate thickness and adds the gusset) | Wrong parameter, stated in the reply's change list | P2 |
| 69 | Generative: cancel (API) | Drop the connection at iteration 12; a second run in the same workspace while the first is going | The second run is refused: "A generative run is already in progress in this workspace — cancel it or wait for it to finish."; 0.8 s after the drop a new run is accepted; a full run right after two cancelled ones finishes with all checks ok | ok |
| 70 | Generative options, Draft (API, each result re-checked independently, now with a crossing test on the downloaded STL) | Bracket: Limit stress 3; mirror Y; print +Z; Box with print +X + mirror Y + Limit stress 2.5; mirror X (not a symmetry plane). Motor mount: Limit stress 3; mirror Y; print +Z. Bearing housing: Limit stress 4 + print +Z; mirror X. Sheet metal: Limit stress 3 + mirror Y. Block: Box + print −Z | 10 results, all watertight, one shell, inside the part or box, 0 crossings, STEP a valid solid; 2 refusals with the reason ("the part is not symmetric about it", "the load is not symmetric about it") | ok |
| 71 | Generative: shaft coupler, Draft, print +Z, mirror X | Run on the code with the first crossing fix | Refused: "The generated shape failed its mesh checks (self_intersections)". The 9 crossings are not from smoothing: putting the wall vertices of the Ø2.5 set-screw holes on their exact cylinder folds the surface at the bore mouths. The old code delivered this mesh crossing itself | **P0** (same family as #40) |
| 72 | Generative, Fast (API, same independent checks) | Bracket Part; bracket Box (shot 4); bracket Box + Limit stress 3 + print +Z; motor mount; bearing housing | All ok: 65–122 s, 0 crossings, inside the part or box, STEP valid (bracket Box: 74 s on a busy Mac) | ok |
| 73 | Generative, final code through the server | The coupler run of #71; enclosure Draft and Fast; bracket Box + Fast (shot 4) | Coupler: delivered, 0 crossings, note "41 bore-wall vertices stay within half a cell (0.25 mm) of their cylinder"; enclosure Draft: 0 crossings and the STEP download now works (1 valid solid); enclosure Fast: unchanged, STL 0 crossings; bracket Box + Fast: unchanged, 70 s | ok |
| 74 | Sizing (API: interpreter → `/api/optimize`) | "make it as light as possible holding 5 kg at a safety factor of 2" on bracket, plate, bearing housing, enclosure, wheel, snap-fit | Bracket 4 → 2.5 mm, SF 2.05, 67 s; plate 4 → 1.0 mm, SF 2.13, 132 s; bearing housing wall 4 → 1.0 mm (its lower limit), 39 s; enclosure wall 2 → 0.8 mm (its lower limit), 224 s; each confirmed on the fine mesh. Wheel and snap-fit refuse | ok |
| 75 | Sizing | The refusal on a wheel | "No sizing parameter for a Motor Wheel; supported: bearing_housing, bracket, custom, enclosure, mounting_plate." (internal ids) | P2 |
| 76 | Demo, start screen, templates, README (54 sentences) | Old interpreter vs fixed interpreter | Identical action, design and errors for all 54; the wording of 12 replies changed (on/off features), among them shot 1's and the tour's first reply, which now end "…, tire groove." | ok |
