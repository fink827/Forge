# FORGE — Devpost submission draft

> Compliance pass against the live Devpost pages on 2026-12-03 (`HACKATHON_RULES.md`, "What the
> Devpost pages add"). Checked against the app and `docs/evidence/` on 2026-11-27 and kept current since (the website
> link added 2026-12-01). Only the parts marked **[TODO Matthew: …]** are left: links that don't
> exist yet (download, repository, video) and what only you can write (team, your story). Edit freely to make it your own voice.
> The event's rules are in [`HACKATHON_RULES.md`](HACKATHON_RULES.md);
> [`SUBMISSION_CHECKLIST.md`](SUBMISSION_CHECKLIST.md) tracks what is still missing. The first
> eight sections below are the ones the SLAY HACKS rules require; the rest follow Devpost's usual
> story template.

**Tagline:** From an idea to an engineered object in seconds. Describe a part, get real,
verified CAD.

## 1. Project name and overview
**FORGE — an AI engineering design studio.** Describe a mechanical part in plain language
("a 65 mm wheel, 15 mm wide, with a 4 mm D-shaft") and FORGE builds a real, editable CAD solid
with the OpenCascade kernel. You then refine it in conversation, check it with measured analysis
and finite-element stress simulation, let a topology optimiser carve it lighter (re-checked by a
second solver), and export verified STEP/STL/3MF files and dimensioned drawings. It runs in the
browser from a link, or as a desktop app with nothing to install.

Where the AI is: a language model reads the request and chooses the part and its dimensions (in
the app, with your own key: Claude, or a free-tier Gemini, Groq or OpenRouter key), or works as
the design engineer itself with FORGE's 14 tools over MCP. That is measured: on 30 held-out
written design briefs, Gemini 3.5 Flash-Lite on a free key designed and saved a part that met
every requirement in 51 of 55 runs, graded by FORGE's deterministic checker rather than by the
model's own words (`docs/evidence/agent/`). The geometry, measurements, FEA and optimiser are deterministic
engineering code, and every result is checked before you see it. Without a key, an offline
rule-based parser reads requests instead, and the app says so. Open a share link on an iPhone or
iPad to place the part on your desk at real size in AR.

## 2. Problem and solution
**The problem.** Turning an idea for a physical part into a manufacturable file needs CAD skills
most people don't have, and hours even for people who do. "AI 3D" generators don't solve it:
they produce meshes that look right but can't be dimensioned, edited or manufactured, and
nobody can say whether the part is strong enough.

**Who it's for.** Makers, students, robotics teams and hardware founders who need brackets,
enclosures, wheels, gears, pulleys and fasteners for 3D printing or machining, and engineers who
want a fast first draft they can open in their own CAD tool (STEP).

**How FORGE helps.** The AI turns intent into a structured design decision; a deterministic CAD
kernel builds exact geometry from it; and FORGE checks the result the way an engineer would:
measured mass and wall thickness, DFM rules, verified exports, and a finite-element answer to
"will it hold 5 kg?". Everything stays editable: every change is a versioned, diffable edit.

## 3. AI implementation
- **Models and APIs:** in the app, the user's own key: Anthropic Claude (default
  `claude-opus-5-5`) through the official `anthropic` SDK, or a free-tier key from Google Gemini
  (default `gemini-3.5-flash-lite`), Groq or OpenRouter through their OpenAI-compatible APIs. All
  use **strict JSON-schema structured outputs** and the same validation and repair loop. Over MCP,
  any model the user connects.
- **What the AI does:** it interprets the request (create, modify, ask a clarifying question,
  run a load check or size the part) and chooses a part family and parameter values. It never
  writes or runs code, and it never produces geometry directly.
- **A model as the design engineer, through MCP:** FORGE is also a Model Context Protocol server
  (`/api/mcp`) with **14 tools**: list and describe part types, build and measure a part, check
  its strength with FEA, size it for a load, check it against written requirements, apply the
  design review's verified fixes, run generative design, check an assembly, get a flat pattern,
  compare two designs, find natural frequencies, and save the result as a link with a 3D view
  and STEP/STL downloads. The model plans and iterates; every number comes from a tool result.
  FORGE holds no key for this: the model runs on the user's side.
- **Measured, not demonstrated (2026-12-05):** we wrote 40 design briefs ("a PETG shelf bracket
  that holds 12 kg with a safety factor of 2, under 30 g…"), each with machine-checkable
  requirements, and committed them **before any model ran**: 10 for development, 30 held out. A
  model gets a brief and the 14 tools, designs the part and saves it. Then FORGE's deterministic
  checker grades the **saved design** against the brief (mass, size, fine-mesh FEA safety factor
  and deflection, FORGE's own checks), independently of anything the model said. On the 30
  held-out briefs, **Gemini 3.5 Flash-Lite on a free-tier key passed 51 of 55 runs**: 29 of 30
  on the first attempt and 22 of 25 on a repeat, which Google's free daily quota ended early
  (temperature 0, median 7 turns, 54,905 tokens and 32.4 s per run; 9 of 10 on the development
  briefs; the prompt was not changed after seeing any of it). The model is not repeatable even at
  temperature 0: two briefs that passed the first time failed the second, when the model rewrote
  the design with a field name FORGE's tools refused (FORGE now accepts it; that fix came after
  these runs and is not yet re-measured). 462 of the 463 numbers with units in its final answers
  matched FORGE's measurements or the brief; the other was the model's own kg-to-newton conversion. A small local model
  (Qwen2.5-7B, 4-bit, on the developer's laptop) saved no design in any of the 4 held-out briefs
  it finished before we stopped it: it repeated failing tool calls until a cap ended each run. So
  the benchmark is not something any model passes. Every transcript is kept unedited:
  `docs/evidence/agent/`. What this does not show: the briefs stay inside FORGE's own part types,
  each was run at most twice, and one model family did the passing.
- **An earlier single run with Claude:** on 2026-12-03 Claude Sonnet 5.5, with the six tools the
  server had then, designed a PETG shelf bracket for 4 kg (fine-mesh safety factor 49.6) in 45 s
  and 5 turns, kept as a labelled recording (`docs/evidence/mcp/agent-run-shelf-bracket.md`).
- **Guardrails:** every AI answer is validated against typed, bounded parameters and
  cross-feature engineering constraints (e.g. gear undercut, bolt-circle fit). Violations, and
  any CAD-kernel error, are fed back to Claude for at most two repair attempts; if it still
  fails, the user gets the engineering reason instead of broken geometry.
- **Context:** the current design and recent conversation are sent so edits change only what was
  asked ("make it 20 % wider" leaves the shaft bore alone), and FORGE shows the exact diff.
- **Offline fallback:** a rule-based natural-language parser implements the same interface, so
  the app works without a key (this is what a keyless public deployment and the recorded video
  use). It is labelled in the UI as the offline parser, never presented as the AI. On three sets
  of everyday requests, each scored before any fix was made from it, it reads 48 of 59, 48 of
  61 and 53 of 62 completely right (81 %, 79 %, 85 %; the first two started at 41;
  `docs/evidence/parser/`), and when it can't place a number it says so ("Not used: 3 mm")
  instead of dropping it. "A box for an Arduino Uno" (or Nano, Mega 2560, Raspberry Pi 4/5, Zero,
  Pico) is sized around the board's published outline with 2 mm clearance, and the reply says
  what it leaves to the user (the height, openings for connectors that stick out). Questions
  ("what is the mass?", "how big is it?") are answered from the design's measured volume, mass and
  bounding box, labelled as measured; "undo that" steps back a version, as the toolbar's button does.
- **Not AI:** the CAD kernel, measurements, FEA, the sizing optimiser and the design review's fixes
  are deterministic engineering code (the review is a table of which dimension cures which check
  and a search for the smallest change that passes, confirmed by rebuilding). The AI decides *what*
  to build; physics-based code decides whether it works.
- **Evaluation:** three scripts, all graded by deterministic code. `backend/scripts/agent_bench.py`
  runs the design-brief benchmark above; `backend/scripts/eval_claude.py` grades the in-app
  interpreter on fixed sets of everyday requests and builds every result with the kernel;
  `backend/scripts/parser_evidence.py` does the same for the offline parser.
- **The in-app Assistant with a real model (measured 2026-12-05):** Gemini 3.5 Flash-Lite on a
  free key, through the same interpreter the Settings page uses, read **60 of 62** requests of a
  held-out set completely right (one run each, no prompt tuning; in at least one of the two misses
  the provider did not answer), and 23 of the 27 built-in cases (all 4 misses were
  provider "503" errors, counted as not passed). Reports: `docs/evidence/assistant/`.
- **Status, stated plainly:** the Gemini path has run for real as above. The **Claude (Anthropic
  key) path in the app has not been run with a real key**: it is covered by unit tests against a
  scripted stand-in for the API (strict schema, request shape, the repair loop, refusals, bounded
  retries), so we report no accuracy figure for it. Groq and OpenRouter are tested against a
  stand-in only. The video, the screenshots and the public site use the offline parser unless a
  shot says otherwise. Judges can paste their own key in Settings (a free Gemini key works).

## 4. Responsible use, limitations and dependencies
- **Keys and privacy:** the public deployment holds no API key. Visitors may paste their own
  key (Anthropic, Gemini, Groq or OpenRouter; only those fixed addresses are ever called); it is sent per request in a header, used for that call only, and never stored
  or logged. Projects are kept per anonymous browser workspace; no accounts or personal data.
  The desktop app keeps projects on the user's own computer and only listens on 127.0.0.1.
- **Security incident, disclosed:** on 2026-12-02 the website's first server was broken into,
  most likely through a published remote-code-execution hole in the web framework it ran (Next.js 15.5.4,
  GHSA-9qr9-h5gf-34mp) and used for crypto-mining; Google suspended the cloud project, then
  reinstated it. The server and its disk were deleted, Next.js was updated to 15.5.29, and the
  site was rebuilt on a new server on 2026-12-03. The server held no API key
  and stores no accounts or personal data.
- **Safety:** FORGE does not certify parts. The FEA is linear-static and isotropic, with fixed
  or sliding (frictionless) supports and face loads plus optional self-weight; several load cases
  are solved separately, not combined. It says so on every result, flags large deflections and
  singular peak stresses, and notes that FDM prints are weaker across layers.
- **Generative design limits:** it maximises stiffness for a mass target and, by default, does not
  constrain stress, so the verified safety factor is reported and can go down. The optional
  "Limit stress" setting limits a p-norm of the voxel model's stresses scaled to their 99th
  percentile: an approximation of the limit, not a guarantee, and not a limit on the peak stress
  at sharp corners. A target can be out of reach at a low mass, and the result says so. Supports are ideal; the
  output is a triangle mesh (STL/3MF); the STEP download is a faceted solid made from that mesh
  (planar faces, not smooth NURBS, bores as polygons; `docs/evidence/generative/step.md`); new
  surfaces follow the voxel grid; print orientation is only considered when a print direction is
  set. Every result's surface is tested for cutting through itself before it is shown; where
  smoothing or bore finishing would cause that, it is undone locally and the result says so.
  Where the optimiser leaves a single voxel layer of a thin wall, the mesh gives it the thickness
  of its voxels; it used to come out as a sheet a few hundredths of a millimetre thick. Every
  triangle's wall is measured, and the result states the area under 0.8 mm and the thinnest
  reading: on an enclosure with 2 mm walls at Draft, 561 mm² down to 0.002 mm before and 5.9 mm²
  down to 0.59 mm after (`docs/evidence/generative/thin-walls.md`). Walls between about 0.35 and
  0.8 mm can remain, and on a part whose walls are only one or two voxels thick the design is
  still crude: the run says so before it starts, and a higher resolution is the remedy. A STEP
  file can still be refused on such shapes, with the reason, while STL and 3MF are delivered.
  No physical test has been done yet.
- **Limits of the newer features:** one assembly template (the motor mount), with mates the
  template declares; threads in assemblies are plain cylinders at their major diameter; at most
  two bends per sheet-metal part (an L, a U-channel or a Z, the same angle and radius for both)
  and the K-factor is an input; the snap-fit formulas ignore the
  stress concentration at the root; natural frequencies are undamped and for a solid part
  (a printed part with infill is less stiff); load cases are analysed separately, not combined
  with factors; ISO 286 fits cover hole-basis H holes from 1 to 180 mm; real helical threads are
  capped at 52 turns per part (the CAD kernel's helical sweep fails past about 64, and meshing
  slows steeply before that).
- **Known limits:** belts are drawn without teeth; HTD pulley grooves are an approximation (no
  verifiable standard data was available); smooth-loft shells don't have uniform walls; very
  large helical gear pairs (around 400 teeth) can exceed the build limit (45 s on a computer, 90 s on
  the website: one 150:365 pair did both); FEA
  isn't offered on parts with real threads; FEA needs an x86-64 or macOS host (gmsh/pyamg have no
  Linux-arm64 wheels); real threads are the slowest parts to build (on an 8-core Mac that was
  busy with other work, 2026-11-30: an M8 × 30 bolt 5.5 s, an M10 × 30 13 s, an M8 × 50
  11–18 s; long threads are meshed in strips, which took the M8 × 50 down from 45–48 s;
  `docs/streams/d-judge-pass-log.md` #63).
- **Design review limits:** one dimension per fix; a warning that needs two dimensions changed
  together has no automatic fix and says so. "Fix all" never changes a dimension other parts depend
  on (a bore, a tooth count, an outside size): those are offered as decisions. In a sweep of 225
  random valid designs across 16 part types, 148 had warnings or failures (263 in all): "fix all"
  cured 75, left 80 as decisions (68 of them held when taken one at a time), 4 that it tried and did
  not keep, and 104 with no automatic fix (the most frequent: a belt drive's print overhang, 21 times,
  and thin measured walls on belt drives, pulleys and snap-fits, 34). No kept fix failed its check on
  the rebuilt part and no design ended with a check worse than before (`docs/evidence/review/`). The
  checks are printing and rule-of-thumb checks, not a strength guarantee.
- **AR limits:** AR placement has not been tested on a physical device by us; the USDZ files
  pass Apple's `usdchecker --arkit` and load at the right size in RealityKit, SceneKit and ModelIO
  on a Mac. The AR file is the display mesh (planar facets within the viewer's tolerance), not B-rep.
- **Hosting limits:** the public site runs on one small virtual machine (Google Cloud
  e2-standard-2, 2 vCPU), 3–5 times slower than the development Mac for the heavy steps
  (`docs/evidence/host-timing-defaults.md`). So the site sets its own limits and says so in the
  app: CAD builds may take up to 90 s, generative design offers Draft (about 2½ minutes there) and
  Fast (about 7) but not High (over 10 minutes there; the desktop app runs it), and the guided demo
  takes about 5 minutes (`docs/evidence/host-timing.md`). Heavy requests from several visitors at
  once queue; when one runs over its time limit the CAD workers restart, and other builds, exports
  and analyses in progress are run again (they take longer), while a sizing or convergence run
  must be started again. Generative-design downloads are kept for the last 64 runs. The
  desktop download is large (about 520–540 MB for macOS) because it carries its own Python, CAD kernel,
  mesher and solvers.
- **External dependencies:** a model provider's API (optional, bring your own key: Anthropic, or the
  free tiers of Google Gemini, Groq or OpenRouter, whose limits and data terms are their own: Google
  says free-tier prompts may be used to improve its products, and the Settings page says so); open-source CadQuery /
  OpenCascade, gmsh, scikit-fem, pyamg, FastAPI, Next.js and React Three Fiber (licences below).
- **Claude with a real key in the app:** not exercised before submission (see §3). The tests cover
  the code path against a stand-in, not the model's accuracy. The measured results in §3 are for
  Gemini 3.5 Flash-Lite on a free tier, which can change or be withdrawn by Google.
- **The benchmark's limits:** 40 briefs written by the project itself, all within FORGE's part
  types; at most two attempts per brief; the hosted model's free daily quota decided which model could be
  run in full. One held-out brief (a square bearing flange "with 4 bolts") was graded as failed
  because the model left a bolt-count setting at 3 that a square flange ignores (the part has 4
  holes); we kept the brief and the grade as committed.

## 5. Working demo
- **Website:** https://34-9-229-137.sslip.io. No sign-up: open it and type a request, or press "Run the 5-minute
  guided demo". It runs keyless with the offline parser;
  paste your own key under Settings in the sidebar to use an AI model (a free Google Gemini key works; so does an Anthropic key).
- **Desktop app:** [TODO Matthew: download link once released]. macOS on Apple Silicon (about 520–540 MB;
  install notes in `desktop/README.md`) [TODO Matthew: say "signed and notarized" only once it is;
  add Windows and Linux only if their CI builds pass]. Nothing to install first, no account, no
  key; projects stay on your computer.
- **Other ways:** `docker compose up --build` (one command, README → Docker), or run from source
  (README → Quick start). If the website is down, the demo video below shows the whole flow.

## 6. Screenshots
See the image gallery list at the end of this file (`docs/screenshots/`, 33 images). Judges
skim: the first five uploaded are the ones most will see, so the gallery starts with the
request → part → edit, the FEA answer, generative design and the design review.

## 7. Source code
https://github.com/fink827/Forge (public since 2026-12-04). MIT licence. Setup
instructions are in `README.md` ("Try it" at the top: website, download, Docker, from source),
architecture notes in `docs/HANDOFF.md`, the desktop build in `desktop/README.md`.

## 8. Demonstration video
[TODO Matthew: YouTube link] — about 3 minutes, recorded from the running app
(`docs/demo/recording-guide.md`). Requests in the app are read by FORGE's offline parser, and the
video says so; waits that are sped up are labelled. The AI part is shown from a recorded benchmark
run (a model designing with FORGE's tools, then FORGE's checker grading the saved part), labelled
as a recording. [TODO Matthew: make this match what you actually record.]

## Team
[TODO Matthew: your name; you are the only team member. Add yourself as the only member on the
Devpost project page too.] How it was built must be stated accurately (rules 5 and 11.3 forbid
misrepresenting "functionality or contributions"): 226 of the 227 commits on `main` (2026-12-03)
carry a `Co-Authored-By: Claude` line, so say plainly how much of the code and writing Claude
Code did, in your own words. A starting point, to rewrite in your voice: "Built by one
developer, [name], with Claude Code (Anthropic's AI coding agent), which wrote much of the code,
tests and documentation under [name]'s direction; [name] chose what to build, reviewed and
tested it, and made the decisions. Claude Code is
not part of the app: inside FORGE, Claude only reads requests when a user adds their own key, and
it can drive FORGE's tools over MCP from the user's own Claude." [TODO Matthew: adjust "much of"
to what is true.]

## Inspiration
[TODO Matthew: your story: why you wanted text-to-CAD, what was frustrating about existing tools.]

Most "AI 3D" tools generate meshes that look right but can't be edited, dimensioned or
manufactured. We wanted the opposite: AI that only makes *decisions*, while a real CAD kernel
does the geometry, so every millimetre on screen is a millimetre in the STEP file.

## What it does
- **See it at real size in AR.** Open a share link on an iPhone or iPad and tap *View in AR*: the
  part appears on your desk at its real size in AR Quick Look. Any design also exports as USDZ,
  checked before download like every other file: read back, in metres, with the volume and size
  of the solid.
- **An AI model can be the design engineer, and we measured it.** FORGE is an MCP server with 14
  tools: connect a model and give it a brief ("a PETG shelf bracket for 12 kg, safety factor 2,
  under 30 g"); it builds the part, checks its strength with FORGE's FEA, checks it against the
  brief and hands back a link, every number from FORGE's tools. On 30 held-out briefs a free-tier
  Gemini model passed 51 of 55 runs, graded by FORGE's deterministic checker on the saved design
  (`docs/evidence/agent/`, every transcript unedited).
- You type *"a 65 mm wheel, 15 mm wide, 4 mm D-shaft, groove for a rubber tire"* and FORGE
  builds a real B-rep solid with the OpenCascade kernel and shows it in a browser CAD viewport.
- You keep talking: *"make it 20% wider and add traction grooves"*. FORGE changes only those
  parameters, rebuilds, and shows the exact diff. The shaft interface is untouched.
- It measures the part: exact volume, surface area, mass from material density, minimum wall
  thickness by ray casting, and print-overhang area for six orientations. Every number is
  labelled as measured, estimated or rule-of-thumb.
- **It fixes what it flags, and proves the fix.** Every build runs engineering checks. For each
  warning FORGE shows the exact change that cures it ("Wall thickness 1 → 1.6 mm"), applies it on
  one click, rebuilds the part and runs every check again. A fix is kept only if its check passes
  on the rebuilt part and no other check got worse; otherwise the design is left as it was and
  FORGE says what it measured. Fixes that change how the part fits others (a bore, a tooth count)
  are offered but left to you. These are engineering rules and a deterministic search, not AI.
- It exports **verified** files. Each STEP is re-imported and volume-checked, and each STL is
  checked watertight before you get it. It also generates 3MF, a 2-page PDF with hidden-line
  drawings and a BOM, and the editable JSON spec.
- Seventeen part types in all. The first twelve (including a belt-drive assembly): wheel, L-bracket, electronics enclosure, spur or helical gear,
  gear-pair assembly (spur or opposite-hand helical, correct centre distance and tooth
  phasing), shaft coupler, mounting plate, timing-belt pulley (GT2/HTD, exact pitch and
  outside diameters), bearing housing (flange or pillow block for ISO 625–6204 bearings),
  ISO-threaded bolts, rods and nuts, and a generic feature-based part. The generic part
  supports tapped holes, revolves, lofts, sweeps, linear patterns and shells.
- **Real threads**, not textures: ISO metric threads are exact helical solids, and a printed
  bolt and nut are tested to mate with zero interference.
- **Real finite-element analysis.** Ask *"will this bracket hold 5 kg?"* and FORGE meshes the
  exact CAD geometry, solves a linear-static FEA with quadratic tetrahedra, colours the part by
  stress, and answers with a safety factor, deflection and the load at which it would reach the
  material's strength. It's validated against beam theory and hole stress-concentration
  factors, and it checks its own equilibrium. The chat's answer comes from the fine mesh and
  says how much the normal mesh differs, so the mesh's share of the uncertainty is visible. It can add the part's own weight (or a 3 g
  acceleration), and a one-click convergence check re-solves on three meshes to show the answer
  doesn't depend on the mesh.
- **Sizing by simulation.** *"Make it as light as possible while still holding 5 kg with a safety
  factor of 2"* runs a loop of real FEA solves to find the thinnest wall that passes (searched on a
  coarse mesh, confirmed on the fine mesh, which has the last word), saves it as a
  new version and shows every run, streamed live onto a mass-vs-safety-factor trade-off chart. It also warns when a part is strong enough but too floppy, and
  sizes for stiffness when asked ("…and deflect less than 1 mm").
- **Generative design, checked by a second solver.** Pick the faces that are bolted down and the
  faces that carry the load, set a mass target and press Generate. A 3D topology optimiser
  carves the part into the stiffest shape that fits the target, and you watch the material
  dissolve iteration by iteration. FORGE turns the result into a watertight, printable mesh and
  then re-meshes it and runs its separate, validated FEA on it, next to the original part
  under the same load. On the default L-bracket holding 5 kg: 11.08 g → 6.65 g (−40 %), 22× stiffer, safety factor 5.3 → 21.6.
  When only removing material from the existing shape, the same request saves 42 % of the mass
  but the safety factor drops from 5.3 to 3.8, and FORGE says so. With "Limit stress" on and a
  target of 5, that run's peak stress falls from 96 MPa to 58 MPa and the verified safety factor
  rises to 3.95, for 32 % more deflection: the target is not reached, FORGE reports that, and the
  evidence page shows why it can't be at that mass. This is a
  deterministic optimiser and solver; there is no AI in it.
- **Assemblies that are measured, not assumed.** Ask for a NEMA 17 motor mount and FORGE builds
  the bracket, the motor, a coupler, the output shaft and four screws it picked from the ISO
  4762 length table. It then intersects every pair of parts with the CAD kernel (36 pairs,
  zero overlap) and measures all 17 mates on the finished solids: axes in line, parts touching
  where they should, 0.150 mm of clearance where it was designed. Set a screw 4 mm too long
  and it finds the four overlaps of 24.41 mm³ each, draws them in red, and says the screw
  bottoms out. An exploded view and a bill of materials come with it.
- **Vibration and load cases.** The same finite-element model gives natural frequencies and
  animated mode shapes (within 0.9 % of beam theory on a test beam), and several load cases
  analysed on one mesh with the governing case and a stress envelope.
- **Parts for real workshops.** A bent sheet-metal bracket with its flat pattern from the
  bend-allowance formulas, exported as a DXF that is verified by reading it back; a snap-fit
  clip whose assembly strain and push-in force come from beam theory and agree with FORGE's
  own FEA of the clip; a hinge with measured clearances; fine-pitch and inch threads
  (M8×1, 1/4-20 UNC) that mate with zero interference; standoffs; and an ISO 286 fit lookup.
- **Design around a part you already have.** Import a STEP file and FORGE finds its round holes,
  tells through from blind, recognises the bolt pattern (4 × Ø3 on a 31 mm square for a NEMA 17
  motor) and designs a plate that bolts to it. The plate is then measured against the imported
  solid: no overlap, seated on the face, every hole in line. This is geometry code, not AI.
- **Share links.** One click makes a read-only page for a design: the 3D view, the measured
  analysis, and STEP/STL downloads, rebuilt from the specification for whoever opens it.
- **Mechanisms that move.** Gear pairs and belt drives turn in the viewport at the correct
  ratio; a belt drive picks a whole-tooth belt and solves the exact centre distance for it.
- A one-click **guided demo** drives the real app end to end in about two minutes on a computer
  (about five on the website's smaller server), ending with a generative-design run that the
  second solver verifies.
- **On the web or on your own computer.** The same app runs from a public link or as a desktop
  download that carries everything it needs (its own Python, CAD kernel, mesher and solvers):
  no install, no account, works offline.
- A real feature tree: click a feature and its faces light up in 3D. FORGE traces every face
  back through the build history with the kernel's own point classification, so nothing is
  guessed from names.
- Versioning with undo/redo, restore, and a ghost-overlay compare between versions.

## How we built it
- **CAD:** Python, CadQuery 2.8 on OpenCascade 7.9. Templates are deterministic parametric
  programs with typed, bounded parameters and cross-feature constraints (e.g. an
  undercut check for gears, bolt-circle fit, groove depth vs. rim thickness).
- **AI:** Claude (Anthropic API), or Gemini, Groq or OpenRouter through their OpenAI-compatible
  APIs, with strict JSON-schema structured outputs. The model picks a
  template and parameter values only — never code. FORGE validates the result and feeds any
  constraint violations back to the model for at most two repair attempts. An offline
  rule-based parser provides the same interface when no key is present.
- **Analysis:** mass properties from the B-rep; vectorised Möller–Trumbore ray casting for
  wall thickness; facet-normal overhang scoring for print orientation; OCC's HLR algorithm for
  drawings; the standard involute contact-ratio formula for gear pairs.
- **App:** FastAPI, a sandboxed CAD worker pool with hard timeouts, SQLite; Next.js 15,
  React Three Fiber, Zustand, Tailwind.
- **FEA:** gmsh tetrahedral mesh of the B-rep, 10-node quadratic elements assembled with
  vectorised NumPy, scikit-fem bases, and an algebraic-multigrid (pyamg) preconditioned
  conjugate-gradient solve.
- **Generative design:** density-based topology optimisation (SIMP) on a voxel grid, written
  for this project: 8-node hexahedra, density filter, Heaviside projection, optimality-criteria
  update (and, for the optional stress limit, a p-norm of relaxed voxel stresses with adjoint
  sensitivities checked against finite differences, and a two-constraint method-of-moving-asymptotes
  step), and conjugate gradients preconditioned by a geometric multigrid whose coarse
  operators are rebuilt exactly for every density field (96,000 voxels in 140 s on a laptop).
  Marching cubes (scikit-image) and Taubin smoothing give the mesh; surfaces shared with the
  original part and bolt holes are cut back exactly in the implicit field, with no mesh
  booleans. gmsh re-meshes the result for the verification FEA.
- **Desktop app:** the same backend serves a static export of the frontend on one localhost
  port; a relocatable CPython 3.12 (python-build-standalone, checksum-verified) carries every
  dependency, and a small launcher window opens the browser. A smoke test starts the built app
  with a bare environment and builds a part, runs an FEA, round-trips a STEP file and runs a
  generative design.
- **Deployment:** Docker Compose with Caddy for HTTPS on one x86-64 virtual machine; CI builds
  both images on Linux and streams a generative run through the proxy.
- **Tests:** 1217 backend tests and 47 real-browser Playwright tests (2026-12-05: 1217 passed; 46 passed and 1, which needs a stand-in AI provider, skipped); GitHub Actions runs the
  backend tests and frontend checks on Linux on every push to `main`. They include the full demo
  flow through the HTTP API, hand-calculated volumes (revolves, shells, patterns, bearing
  housings, lofts, sweeps, threads), gear-mesh and thread-mating interference checks with
  positive controls, feature → face attribution for every template, a 104-prompt (83 create, 21 edit) offline-parser
  corpus and the LLM repair loop.

## Challenges we ran into
- Getting gears to *actually* mesh: the second gear must be rotated by 180° + 180°/z₂. Our
  test proves the meshed pair has zero overlap, and that a half-pitch phase error causes
  83 mm³ of interference.
- Honest measurements: OpenCascade's default bounding box is padded by tolerance, so it
  reported 65.01 mm for a 65 mm wheel. We switched to the optimal bounding box.
- Speed: meshing face by face took 1.5 s; meshing the solid once took 0.03 s.
- Feature → face tracing first cost 3 s per build because it classified every face against
  every snapshot. Reusing OCC's shared face identity as a fast path brought it to 20–230 ms with
  identical results.
- Threads: sweeping a thread tooth along a helix and unioning it with a core failed in the
  kernel. A thread is invariant under a screw motion, though, so FORGE extrudes the exact
  transverse cross-section with a twist instead. That gives one clean solid whose volume
  matches the analytic value to 1e-4.
- Hidden-line drawings of a true helix took over 10 minutes. Engineering drawings show threads
  in a simplified form (ISO 6410) anyway, so drawings use that and finish in 0.1 s.
- FEA speed: a direct sparse solve took 72 s for a bracket. Smoothed-aggregation multigrid with
  the six rigid-body modes, 3×3 nodal blocks and energy smoothing brought it to 4 s. Corner-
  evaluated stresses fixed a 17 % under-read of surface bending stress.
- Honest validation: every FEA claim has a closed-form check (Timoshenko cantilever, σ = F/A,
  Peterson Kt = 3.03), and every interference claim has a positive control that must collide.
- Our drawing views were mirrored and rotated, inherited from the HLR exporter's projector.
  Rendering the PDF exposed it, and a test now pins each view's axes.
- Strength isn't enough: the first optimised bracket passed its safety factor but deflected
  9 mm. FORGE now flags large deflections and can size for stiffness, which makes the same
  bracket thicker rather than thinner — an honest result we kept in the demo.
- Topology optimisation in seconds: the textbook solver (algebraic multigrid) took 147 s for
  12,000 voxels because its set-up had to be redone every iteration. A geometric multigrid that
  builds each coarse matrix from its eight child voxels took the same problem to 22 s with an
  identical answer.
- An optimiser can't be trusted to grade itself. Every generated part is re-meshed and checked
  by the FEA that was validated before this feature existed; the two agree within
  12.1 % on deflection across the demos, and the result shows both numbers.
- The mesher (gmsh) never returned on a plate with nine holes and can't be interrupted, so it
  now runs in a child process with a time limit, with a second route to a verification mesh.
- Measuring the offline parser honestly: we wrote everyday requests, kept a test set apart
  from the ones we fixed against, and scored it only before and after. It went from 41 to 48 of
  59; two more held-out sets, written later, score 48 of 61 and 53 of 62. Each round of fixes
  closes the gaps a set exposes, while a fresh set finds new ones at a fairly steady 80–85 %.
  The first test set found a CAD bug no other test had: an M12 nut wouldn't build because the
  kernel returned the thread-cutting tool inside out (negative volume) at exactly 8.17 turns, for
  every thread size. Threads are now checked against the closed-form volume, area × length, at
  any number of turns.
- Keeping a generated shape inside the part it came from. The STEP export measures how far its
  faceted solid lies from the generated mesh, and on one result that check failed: a 0.05 mm
  sheet of material stood 0.8 mm out below the bracket's base. The cut-back to the original part
  had used the plane of the nearest surface sample, which just past a sharp edge belongs to the
  other face. It now uses an exact signed distance to the part's surface (the side taken from the
  angle-weighted normal of the nearest face, edge or corner), checked against OpenCascade's own
  classifier on 403 points, and every result reports how far it reaches outside the part.
- Shipping it as a download: the backend starts worker processes and runs the mesher as a
  separate Python program, so "freezing" it into one executable would break both. The app
  carries a real, relocatable Python instead, and never writes into itself, so it can be signed.
- [TODO Matthew: your own challenges, if you want to add any]

## Accomplishments that we're proud of
- Nothing in the demo is canned. Every model on screen is real B-rep geometry, and every
  export passes a verification check before download.
- Invalid edits are rejected with an engineering reason (e.g. "10 teeth will undercut at 20°")
  instead of producing broken geometry.
- Every engineering number in this text is regenerated by a script in the repository
  (`docs/evidence/`), and the FEA is checked against closed-form solutions in its tests.
- No key or account needed to try it: FORGE runs keyless on its offline parser, and the Mac app
  carries its own Python, CAD kernel, mesher and solvers and passes a smoke test in a bare
  environment.
- FORGE repairs its own output and shows its work: a fix is a rebuilt part with every check run
  again, before → after, and it is refused when the rebuilt part does not pass.
- When FORGE can't do something, it says so: the parser reports numbers it couldn't place, the
  stress limit says when its target wasn't reached, and the limits are listed above.

## What we learned
[TODO Matthew: your reflections.]

## What's next
Measure Claude with a real key (the evaluation script is ready); print and load-test generated
brackets (`docs/evidence/generative/print-test-plan.md`); smooth surfaces and true cylinders in the
STEP file of a generated shape (today a faceted solid); more assemblies; standard HTD groove data; uniform-wall shells on smooth lofts;
bolted and contact supports in FEA; kinematic joints beyond rotation; and user accounts.

## Built with
python · fastapi · cadquery · opencascade · gmsh · scikit-fem · pyamg · scikit-image · pydantic · anthropic-claude · numpy · reportlab ·
sqlite · next.js · react · three.js · react-three-fiber · zustand · tailwindcss · typescript · docker · caddy ·
python-build-standalone · model-context-protocol · usdz · google-cloud

## Credits and licences
FORGE's own code is MIT-licensed (`LICENSE`). Built during SLAY HACKS 2026 (from 2026-11-07). Open-source libraries: CadQuery (Apache-2.0),
OCP / OpenCascade (Apache-2.0 bindings; OCCT LGPL-2.1 with exception), gmsh (GPL-2.0+),
scikit-fem (BSD-3), pyamg (MIT), scikit-image (BSD-3), NumPy/SciPy (BSD), FastAPI (MIT), ReportLab (BSD), Next.js,
React, three.js, React Three Fiber, drei, Zustand, clsx, Tailwind CSS, Uvicorn (BSD-3), Pydantic and the
Anthropic Python SDK (all MIT unless marked), lucide icons (ISC), the Libre Franklin and Source Code Pro
fonts (SIL OFL 1.1), and Caddy (Apache-2.0) for the website's HTTPS. The interface was redesigned with
the impeccable design skill (Apache-2.0, github.com/pbakaus/impeccable; nothing of it ships in the
app); see `docs/DESIGN.md`. The GT2 groove profile uses
the community-measured dimensions published with droftarts' parametric pulley generator
(credited in `backend/forge/templates/pulley.py`). ISO thread and bearing dimensions come from
the published standards' tables. The desktop download bundles CPython (PSF licence, built by
python-build-standalone) and every library above; that includes gmsh
(GPL-2.0+) and casadi (LGPL-3.0+, loaded by CadQuery), which stay under their licences. The full
list, with versions and where each one's source code is (gmsh 4.15.2's exact source included), is
in `NOTICE.md`.

## Image gallery
Upload these from `docs/screenshots/` in this order (the first is the project's cover image; the
first five are what most judges will see). Regenerate them with `npm run screenshots` in
`frontend/`.
1. `02-wheel-conversational-edit.png`: NL wheel → "20% wider + traction grooves", with a verified diff.
2. `14-fea-verdict-in-chat.png`: the plain-language answer, with safety factor, capacity and how much the normal mesh differs from the fine one.
3. `19-generative-design-result.png`: the generated bracket with its verified mass, safety factor and stiffness.
4. `33-design-review-fixed.png`: after "Fix all": rebuilt, every check run again, before → after.
5. `25-assembly-clash.png`: a screw that is too long, found as four red overlaps of 24.41 mm³.
6. `31-share-page.png`: a shared design as someone with the link sees it.
7. `13-fea-stress-bracket.png`: FEA stress map on a bracket under a 5 kg shelf load (fine mesh).
8. `20-generative-design-verified.png`: the verification FEA's stress map on the generated mesh, over the original's ghost.
9. `32-design-review-warnings.png`: three warnings on a wheel, each with the exact fix.
10. `01-landing.png`: the landing page and the prompt.
11. `03-analysis-measured-vs-estimated.png`: measured/estimate/rule labels and ray-cast thin-wall markers.
12. `04-make-drawings-print-orientation.png`: print-orientation ranking, filament estimate, HLR drawings.
13. `05-version-compare.png`: a ghost overlay of v1 over v2 with volume/mass/size deltas.
14. `06-gear-pair-assembly.png`: a meshing gear pair on a base plate, with contact ratio.
15. `07-feature-tree-face-highlight.png`: the traction-groove feature's faces lit up.
16. `08-timing-pulley.png`: a GT2 pulley from one sentence, with exact PD/OD and the measured-profile note.
17. `09-bearing-housing-thumbnails.png`: a pillow block for a 608, with kernel-drawn sidebar thumbnails.
18. `10-iso-thread-bolt.png`: an M8 × 30 bolt with real ISO threads, and its thread checks.
19. `11-helical-gear-pair.png`: an opposite-hand helical pair with transverse and overlap contact ratios.
20. `12-loft-duct.png`: a hollow rectangle-to-circle duct, with the loft's faces highlighted.
21. `15-belt-drive-motion.png`: a GT2 belt drive turning at 30 → 10 rpm on a 121-tooth belt.
22. `16-guided-demo-tour.png`: the guided demo, mid-way through, on real requests.
23. `17-sizing-optimiser.png`: the bracket sized for 5 kg at SF 2 (4.0 → 2.5 mm, −36 % mass, confirmed on the fine mesh), with every FEA run listed.
24. `18-generative-design-live.png`: the bracket mid-optimisation, material dissolving inside a ghost of the original.
25. `21-fea-load-cases.png`: two load cases on a bracket, with the governing case and the stress envelope.
26. `22-vibration-modes.png`: the bracket's first natural frequency (447 Hz) and its mode shape.
27. `23-assembly-mates.png`: the motor-mount assembly with its 17 measured mates.
28. `24-assembly-exploded.png`: the same assembly, exploded.
29. `26-sheet-metal-flat-pattern.png`: a bent bracket with its flat pattern and bend line.
30. `27-snap-fit.png`: a snap-fit clip with its strain check and an ISO 286 fit lookup.
31. `28-hinge.png`: a hinge with measured pin clearance and knuckle gap.
32. `29-step-import.png`: a STEP file imported, its bolt pattern recognised and a plate proposed.
33. `30-adapter-plate-on-import.png`: the plate on the imported motor, shown as a ghost.

## Try it
- Code: https://github.com/fink827/Forge
- Website: https://34-9-229-137.sslip.io. It runs keyless; paste your own key in Settings to use an AI model (a free Gemini key works).
- Desktop app: [TODO Matthew: download link]
- Video: [TODO Matthew: YouTube link]
