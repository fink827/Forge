# FORGE — AI-Powered Engineering Design Studio

> From an idea to an engineered object in seconds.

FORGE turns a natural-language description of a mechanical part into **real, parametric,
B-rep CAD geometry** built by the OpenCascade kernel. You can edit the part conversationally
or through its parameters, check it against measured engineering data, run a **real
finite-element stress analysis** ("will it hold 5 kg?"), watch gears and belt drives **move at
the correct ratio**, and export **verified** STEP, STL, 3MF, PDF and BOM files.

Nothing in the pipeline is mocked. The AI never writes geometry: it only picks an allow-listed
template and parameter values. Those are validated and then built deterministically by
CadQuery/OpenCascade.

## Try it

| Way | What you need | How |
|---|---|---|
| **Website** | A browser | **[34-9-229-137.sslip.io](https://34-9-229-137.sslip.io)**. No sign-up; press "Run the 5-minute guided demo" or type a request. It runs on a small 2-vCPU server, 3–5 times slower than a laptop for the heavy steps, so generative design offers Draft and Fast there; the desktop app also runs High. |
| **Desktop app** | macOS on Apple Silicon | [TODO Matthew: download link once released]. Nothing to install first; about 520–530 MB. How to open it: [desktop/README.md](desktop/README.md). Windows and Linux builds come from the "Desktop app" CI workflow once it passes. |
| **Docker** | Docker Compose ≥ 2.24 | `docker compose up --build`, then http://localhost:3000 ([below](#docker)). |
| **From source** | Python ≥ 3.10, Node ≥ 20 | [Quick start](#quick-start-local) below. |

Every way runs without an API key: requests are read by FORGE's offline parser. To have Claude
read them instead, paste your own Anthropic key in **Settings** ([who pays](#who-pays-for-claude)).

```
 Browser (Next.js · React Three Fiber · Zustand)
    │  /api/*  (Next rewrite proxy — API keys never reach the browser)
    ▼
 FastAPI ──► AI interpreter ──► DesignAction (JSON-schema structured output)
    │           ├─ Claude (Anthropic SDK)             │
    │           └─ deterministic rule-based parser     ▼
    │                                      merge + Pydantic + template constraints
    │                                                  │  (errors fed back to the LLM, ≤2 repairs)
    ▼                                                  ▼
 SQLite (projects, immutable versions, chat)   CAD worker pool (separate processes, hard timeout)
                                                 CadQuery → OpenCascade B-rep
                                                   ├─ tessellation (BRepMesh) → viewer
                                                   ├─ analysis (mass props, ray-cast walls, overhangs)
                                                   ├─ HLR drawings (front/top/right/iso, dimensioned)
                                                   ├─ FEA: gmsh tets → P2 elements → AMG-CG solve
                                                   ├─ generative design: voxel SIMP → marching cubes → gmsh tets → the same FEA
                                                   └─ STEP / STL / 3MF export → re-import & verify
```

## Use FORGE from Claude (MCP)

FORGE is also a [Model Context Protocol](https://modelcontextprotocol.io) server, so Claude can
design with FORGE's tools: list and describe part types, build and measure a part, check its
strength with FEA, apply the design review's verified fixes, and save it as a link with a 3D view
and STEP/STL downloads. The model runs in your own Claude; FORGE holds no key and calls no model.
The tools are deterministic engineering code, and every number Claude reports comes from one.

```bash
claude mcp add --transport http forge http://127.0.0.1:8000/api/mcp
```

That is the address of a local backend (`backend/run.sh`); the desktop app's is
`http://127.0.0.1:47800/api/mcp` and the website's `https://34-9-229-137.sslip.io/api/mcp`. In the
Claude apps, add the same address as a custom connector. Then ask, for example: *"Design a PETG
wall bracket for a shelf that holds 4 kg, check it with a safety factor of at least 2, and give
me the link."* A recorded real run of exactly that request, every tool call and result unedited:
[`docs/evidence/mcp/agent-run-shelf-bracket.md`](docs/evidence/mcp/agent-run-shelf-bracket.md).
Transport: Streamable HTTP, stateless JSON (`backend/forge/routes/mcp.py`, tests in
`backend/tests/test_mcp.py`).

## Quick start (local)

Requirements: Python ≥ 3.10 (tested on 3.14) and Node ≥ 20.

```bash
cd forge/backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env        # optional: add ANTHROPIC_API_KEY to enable Claude
./run.sh                    # http://127.0.0.1:8000  (GET /api/health)
```

```bash
cd forge/frontend
npm install
npm run dev                 # http://localhost:3000
```

### Who pays for Claude?

FORGE picks an interpreter for each request:

1. **The visitor's own key.** Anyone can paste an Anthropic key in **Settings** (or the
   assistant panel). It's held in that browser tab's memory, and in localStorage only if they
   tick "remember". It's sent only with their AI requests in the `X-Anthropic-Key` header, used
   for that single request, and never written to the server's disk, database or logs.
2. **A server key**, if `ANTHROPIC_API_KEY` is set in `backend/.env`. Use this for local
   development or a private demo only. **Don't set it on a public deployment**, or every
   visitor spends your credits.
3. **Neither:** the offline rule-based parser, which is free and handles all templates, the
   demo phrases and a 60+ prompt regression corpus of everyday phrasing (inch fractions,
   "80 mm across", "double the width", "3 more teeth", "remove the vents", tapped holes, ducts,
   bent tubes, bolts and nuts). On three held-out sets of everyday requests it reads 48 of 59,
   48 of 61 and 53 of 62 completely right (81 %, 79 %, 85 %); numbers it can't place are reported
   ("Not used: 3 mm"), not dropped. How that is
   measured, and what it still misses: [docs/evidence/parser/](docs/evidence/parser/README.md)
   (`backend/scripts/parser_evidence.py`).

Claude runs as `claude-opus-5-5` by default (`FORGE_LLM_MODEL`) with strict JSON-schema
structured output. If Claude fails (bad key, outage), FORGE falls back to the rule-based parser
and says so in the chat. Set `FORGE_ALLOW_BYOK=false` to disable visitor keys. Public hosting
instructions are in [docs/DEPLOY.md](docs/DEPLOY.md).

### Measuring Claude when you have a key

```bash
cd forge/backend
ANTHROPIC_API_KEY=sk-ant-... .venv/bin/python scripts/eval_claude.py   # shows an estimate, asks first
.venv/bin/python scripts/eval_claude.py --rules-only                   # free offline baseline
```

27 realistic requests (create, edit, load check, unsupported) graded deterministically: the
action, the template and every stated parameter (within 1 %), and the spec must build in the
kernel. It reports pass rate, latency, repair attempts, tokens and cost to `docs/eval/`. The
offline parser passes all 27, but many of these phrasings also live in its own test corpus, so
treat that as a ceiling, not an unbiased score.

### Docker

```bash
cd forge
docker compose up --build               # http://localhost:3000  (Compose ≥ 2.24)
```

`backend/.env` is optional (copy `backend/.env.example` only for a private server key). The
backend image runs a smoke test at build time (import the API, build and mesh a wheel; FEA and
generative design must be available on x86-64), so a missing system library fails
`docker build` instead of the first request. CI builds and starts both images on x86-64 Linux,
with and without the Caddy HTTPS proxy (`docker-compose.prod.yml`, runbook
[docs/DEPLOY_VM.md](docs/DEPLOY_VM.md)).

## Hackathon demo script

The fastest way: press **Run the 2-minute guided demo** on the start screen. It drives the
real app (no recordings) through a wheel from plain language, a conversational edit, measured
analysis, a design-review fix re-measured on the rebuilt wheel, a feature → face trace, a moving belt drive, an FEA load check on a bracket, and a
generative-design run on that bracket that a separate FEA then verifies.

By hand:

1. **New Design** → type: *"Design a 65 mm diameter wheel, 15 mm wide, with a 4 mm D-shaped
   shaft hole and a recessed groove for a rubber tire."*
2. The real wheel appears. Dimension overlay: X 65.00 / Y 65.00 / Z 15.00 mm.
3. Type: *"Make the wheel 20% wider and add traction grooves."* The chat shows a verified diff
   (Width 15 → 18 mm, Traction grooves 0 → 24), and the D-shaft parameters are unchanged.
4. **Analysis** tab: exact volume, mass (density × volume), ray-cast minimum wall, and
   labelled checks. The **Design review** card lists the wheel's print warning with its fix:
   **Fix it and re-check** moves the web flush with one face, rebuilds the wheel and shows
   "Print orientation warn → pass".
5. **Make** tab: print-orientation ranking, filament estimate, BOM, hidden-line drawings.
6. **Export → STEP / STL.** Each download carries a verification report: the STEP is
   re-imported and volume-compared; the STL is checked watertight and volume-matched.
7. Open the STEP in FreeCAD/Fusion/Onshape and the STL in PrusaSlicer/Cura/Bambu Studio.
8. **New Design → L-Bracket**, then ask *"Will it hold 5 kg on the shelf?"* FORGE fixes the
   wall face, loads the shelf, runs a finite-element analysis and answers in the chat with the
   safety factor, deflection and the load at which it would reach the material's strength.
   The **FEA** tab shows the stress map; pick other faces or forces there.
9. *"Make a GT2 belt drive with a 20-tooth driver and a 60-tooth driven pulley about 80 mm
   apart"* → **Play motion**: the pulleys turn at 30 and 10 rpm on a 121-tooth belt.

Also try: *"Make a 20-tooth GT2 pulley for a 6 mm belt with a 5 mm D-shaft bore and two M3 set
screws"*, *"Design a pillow block for a 608 bearing with M5 mounting slots"*, *"Make a 60 x 40 x
20 mm block, hollow with 2 mm walls"*, clicking features in the **Features** tab, *"Change the shaft hole to 6 mm"*, *"Add six evenly spaced mounting holes"*,
*"Round the outer edges"*, *"Print it without supports"*, the measure tool (M), section view,
undo/redo (⌘Z), and restoring an old version from **Design History**.

A Devpost write-up draft is in [docs/DEVPOST.md](docs/DEVPOST.md); screenshots are in
[docs/screenshots/](docs/screenshots/); a 3-minute captioned demo video recorded from the running
app is [docs/demo/forge-demo.mp4](docs/demo/forge-demo.mp4). FORGE is a SLAY HACKS 2026 entry: the
event's requirements and rules are in [docs/HACKATHON_RULES.md](docs/HACKATHON_RULES.md), and what is
still to do before submitting is in [docs/SUBMISSION_CHECKLIST.md](docs/SUBMISSION_CHECKLIST.md). The 30-day plan is
[docs/ROADMAP.md](docs/ROADMAP.md); how the work is organised is [docs/TEAM.md](docs/TEAM.md).

## Templates (all parametric, all exportable)

| Template | Highlights |
|---|---|
| Motor Wheel | D / double-D / hex / round bore with clearance, tire groove, traction grooves (circular pattern), lightening holes, mounting bolt circle, rim fillet/chamfer, centred or flush web, optional TPU tire (assembly) |
| L-Bracket | inner bend radius, hole rows per leg, slotted holes, gusset, corner fillets, chamfer |
| Electronics Enclosure | shell with corner radius, screw bosses with pilot holes, lid with locating lip and fit clearance, vent slots, cable port (2-part assembly) |
| Spur / Helical Gear | exact involute flanks (B-spline through analytic points), module / teeth / pressure angle / backlash, **helix angle and hand** (the transverse involute swept along a true helix; transverse module/pressure angle, lead, overlap ratio, axial thrust), undercut check (2·cos β / sin² α_t), hub, lightening holes |
| Shaft Coupler | two independent bores (any profile), set screws aimed at the D-flat, clamp slot, chamfers |
| Mounting Plate | corner holes, grid or circular patterns, NEMA 17/23 presets, centre hole, countersinks |
| Gear Pair (assembly) | spur or **helical** (pinion right-hand, gear left-hand) pinion + gear at a = m_t(z₁+z₂)/2 with tooth phasing 180° + 180°/z₂ (tested for zero interference; same-hand helical gears are tested to collide), base plate with shaft holes at the centre distance, transverse + overlap contact ratios, hunting-tooth check |
| Timing Belt Pulley | GT2 2 mm / HTD 3M / HTD 5M; exact pitch and outside diameters (PD = z·p/π, OD = PD − 2·PLD); GT2 grooves follow the community-measured profile used by droftarts' parametric pulley (0.764 mm deep, 1.494 mm wide at the OD); HTD grooves are round-bottom with tapered flanks (an approximation, labelled as one); flanges, hub, radial set screws, any bore |
| Bearing Housing | ISO 625 … 6204 deep-groove bearings; round flange (bolt circle), square flange (4 corner bolts) or pillow block with tensioning slots; pocket = D + fit allowance; retaining lip sized to bear on the outer race only |
| Belt Drive (assembly) | two real timing pulleys and a closed-loop belt with a whole number of teeth; exact centre distance from the open-belt length; wrap angle, teeth in mesh, ratio, tension note; belt in the BOM; optional base plate; motion preview |
| Threaded Fastener | **real helical threads** (ISO 68-1 basic profile; M2–M24 coarse, eight ISO 261 fine pitches such as M8×1, and eight Unified inch sizes such as 1/4-20 UNC and 3/8-24 UNF): hex bolt (ISO 4017 head, full or partial thread, 45° lead-in), threaded rod, hex nut (ISO 4032, countersunk). Radial print clearance capped at h/4 so a printed bolt and nut mate (tested: zero interference in phase, collision half a pitch out) |
| Motor Mount (assembly) | L-bracket, NEMA 17 motor envelope, rigid coupler and output shaft; FORGE picks the four ISO 4762 screws for the motor's tapped holes, measures all 17 mates on the built solids and intersects every pair of parts; exploded view; a hand-set screw length that runs into the motor shows as red overlaps |
| Sheet-Metal Bracket | one bend (an L), or two (a U-channel or a Z, same angle and radius for both); flat length from the bend-allowance formulas (K-factor as an input); DXF flat pattern (outline, holes, a line per bend) verified by reading it back; shop-rule checks for radius, flange and hole-to-bend distances |
| Snap-Fit Clip | cantilever hook on a base; assembly strain, deflection and mating force from beam theory, judged against the material's strength ÷ modulus, and cross-checked against FORGE's own FEA in the tests |
| Butt Hinge (assembly) | two leaves with interleaved knuckles and a steel pin; opening angle 0° to 270° (no overlap at the six angles tested, 0° to 270°); pin clearance and knuckle gap measured on the solids; pin-joint shear and bearing estimates |
| Standoff / Spacer | hex or round, M2 to M8; spacer, female-female or male-female; tap-drill pilot holes or real helical threads (a printed M5 rod screws in with zero overlap) |
| Custom Part | box / cylinder / tube / **revolved / lofted / swept** base plus an ordered, validated feature list: hole, **tapped hole** (real internal thread, through or blind, countersunk, patternable), circular/grid hole patterns, pocket, slot, boss, **revolve (add or cut, partial angles)**, **loft** (circle/rounded-rect sections, ruled or smooth, add or cut), **sweep** (circle/tube/rect profile along a polyline with radiused or mitred bends, or a spline; add or cut), **linear pattern** (1D or 2D), **shell** (open top/bottom/both or closed), fillet, chamfer |

## Engineering intelligence — what is measured vs. estimated

Every check in the UI and PDF is tagged with what kind of result it is:

* **Measured** (geometry): volume, surface area, centre of mass and bounding box come from the
  exact OpenCascade B-rep. GT2 pulleys, whose spline grooves OpenCascade's default volume rule
  reads up to 0.4 % high, are integrated adaptively instead; that agrees with an independent
  NURBS integration to 2e-6 and with a 0.01 mm mesh to 1e-3 (`tests/test_volume.py`). Minimum wall thickness comes from ray casts along the inward surface
  normal (400 samples, vectorised Möller–Trumbore). The overhang/contact ranking is computed
  from mesh facets for six orientations, and the smallest cylindrical feature from B-rep faces.
  Tessellation fidelity compares mesh volume against B-rep volume.
* **Estimate**: mass is volume × datasheet density. FDM filament use assumes a 1.2 mm shell
  plus 20 % infill. CNC stock assumes the bounding box + 2 mm. Beam section modulus and
  torsional section use the stated formulas.
* **Rule**: DFM guidelines such as hole-to-edge ligament ≥ 1·d, lid fit clearance 0.15–0.3 mm,
  gear face-width ratio and D-flat fit advice.

These checks are rule-of-thumb estimates; the stress analysis lives in the FEA tab (below). FORGE
does **not** certify parts as safe.

### Design review: fixes that are checked on the rebuilt part

Each warning or failure comes with the change that cures it. `backend/forge/review.py` holds a
table of which dimension cures which check (87 ways to cure 54 checks across 16 part types) and
searches for the smallest change, on a 0.1 mm grid, for which the part type's own check passes.
Applying a fix rebuilds the part and runs every check again; the fix is kept only if its check
passes on the rebuilt part and no other check is worse. Measured checks are handled by rebuilding:
a wheel's print overhang (a flush web), the web between a coupler's bores (lengthened step by step
until the ray-cast wall passes), a thinnest wall that is one thickness parameter. Fixes that
change how the part fits others are offered as decisions and never applied by "Fix all". Type
"fix the warnings" or "make it printable" in the chat, or use the Design review card in the
Analysis tab. Deterministic rules, not AI. Evidence: `docs/evidence/review/`.

### Feature tree → faces

Clicking a feature in the **Features** tab highlights the faces it created in the viewport, and
the face inspector (select tool) shows "Created by feature: …". This is traced, not guessed:
each template records the solid after every named feature step. Each face of the final solid is
assigned to the latest step whose *preceding* solid does not contain it. The check first uses
OCC face identity (booleans keep untouched faces as the same `TopoDS_Face`). If that fails, it
classifies exact points sampled inside the face (UV centroids of its largest mesh triangles,
evaluated on the surface) against the earlier solid with `BRepClass3d_SolidClassifier`. Tests
check that, for example, a 6-hole pattern maps to exactly six Ø3.2 cylinders and a custom
fillet maps to its four R3 faces.

### Threads and helical sweeps

A single-start thread is invariant under a screw motion, so FORGE builds it as the twisted
extrusion of its exact transverse section (`forge/threads.py`): one sweep, no fragile union
of a swept tooth with a core. The volume matches the analytic Pappus value to 1e-4. Helical
gears use the same construction on the transverse involute. Threaded parts mesh 3× coarser
(about 180k triangles instead of 340k+) and skip thread teeth in the wall ray-cast; a dedicated
check judges thread printability instead. Drawings and thumbnails show threads in the ISO 6410
simplified form, at their major diameter: hidden-line removal on true helices took over
10 minutes, and drawings never show helices anyway. STL verification passes if the error is
under 0.5 % or under the rigorous chordal bound tol·A/V, which thread flanks need.

### Finite-element analysis

`forge/fea.py` runs linear-static FEA on the exact B-rep: gmsh meshes the part into
tetrahedra (refined on curvature), FORGE assembles 10-node quadratic elements with a
vectorised isotropic stiffness, and an algebraic-multigrid-preconditioned conjugate-gradient
solve (3×3 nodal blocks, rigid-body modes, direct-solver fallback) gives displacements in
seconds. Stresses are evaluated at element corners (exact for bending) and reported as von
Mises peak and 99th percentile, with safety factor against the material's yield (metals) or
tensile strength (plastics), and an **equilibrium check**: the support reactions must balance
the applied load (they do, to ~1e-12). Supports and loads go on B-rep faces picked in the
viewer, or are suggested (a shelf bracket is fixed at its wall face and loaded on its shelf).
**Self-weight** can be added as a body force ρ·g on every element, scaled by a multiple of g to
model steady acceleration (3 g in a vehicle, say); on its own or with the face load.

**Mesh convergence.** One click re-runs the analysis on the coarse, normal and fine meshes,
streams each row into a table, and reports how much p99 stress and deflection change from normal
to fine (converged < 5 %, nearly < 15 %). A peak stress that keeps rising sits on a sharp corner,
where linear elasticity has no finite answer, and FORGE says so instead of hiding it.

Validated in `tests/test_fea.py` against closed-form solutions: cantilever tip deflection vs.
Timoshenko beam theory (< 1.5 %), bending stress M·c/I (< 1 %), uniform tension σ = F/A and
δ = FL/EA, and the Peterson stress-concentration factor of a hole in a wide plate
(Kt = 3.03, within 3 %), and a cantilever under its own weight (exact total weight, bending
stress qs²c/2I within 1 %, tip deflection qL⁴/8EI + shear within 2 %). The notes are explicit about what it is not: linear, isotropic,
small-deflection; printed parts are weaker across layers; peaks at sharp corners are
singular, and deflections beyond 5 % of the part's size are flagged as outside small-
displacement theory. Normal-quality runs take 2–8 s; FEA is not offered on parts with real
threads. Each run is stored with the version and printed as a "Structural check" in its PDF.

**Vibration, load cases and sliding supports.** The same finite-element model, on its own
coarser mesh, gives the six lowest natural frequencies with animated mode shapes (within 0.9 %
of Euler–Bernoulli theory on a test beam). Several load cases (four in the tab, eight through
the API) are solved with one stiffness matrix and preconditioner, with the governing case and
a worst-of-all stress envelope. Supports can slide: a flat face resting on a frictionless surface or a
bore on a pin. Supports that leave the part free to move are refused and the free motion is
named ("free to turn about an axis along Z"). Numbers and their regeneration:
`docs/evidence/features/`.

**Generative design.** FEA tab → Generative design: a 3D topology optimiser carves the part to
a mass target, the result becomes a watertight STL/3MF (plus a STEP file for CAD: a faceted solid,
planar faces, not smooth NURBS; on the four evidence brackets one valid closed solid each,
5.8–6.3 MB, within 0.13 mm of the generated mesh, `docs/evidence/generative/step.md`), and the
same FEA verifies it against the original (`docs/evidence/generative/`). An optional "Limit stress" setting also holds down
the 99th-percentile stress of the optimiser's voxel model (approximately, with a p-norm); the
result says whether the verified safety factor reached the target. A deterministic optimiser, not AI.

**Presets.** Suggest picks a physical setup per part type: a bracket bolted to the wall
through its upright holes with the shelf loaded, a plate bolted at its outermost holes, a
bearing housing bolted down with a radial load in its pocket (holes are told apart from
convex rounds by the direction of the surface normal relative to the cylinder axis).

**Sizing.** *"Make it as light as possible while still holding 5 kg with a safety factor of 2"*
sizes the part's main thickness (bracket/plate thickness, housing/enclosure wall, block
height): bracket the target, bisect to 0.1 mm with coarse FEA, confirm on the fine mesh
(stepping up 0.1 mm at a time if the fine mesh says it falls short), save as a new version, and
post the table of runs. The runs stream into the FEA tab as they
finish (`POST /api/optimize/stream`, NDJSON), drawn live on a mass-vs-safety-factor chart. The default bracket goes 4.0 → 2.5 mm
(−36 % mass, 9 runs, about a minute on a Mac) — and then deflects 8 mm, which FORGE points out.
Until 2026-11-28 it stopped at 2.4 mm, confirmed on the normal mesh; the fine mesh puts 2.4 mm
at safety factor 1.92, short of the 2 asked for, which is why the fine mesh now has the last word. Add *"…and
deflect less than 1 mm"* and stiffness governs instead: 4.0 → 5.1 mm.

### Assemblies, fits and imported parts

Assemblies are checked by measurement, not by construction: every pair of parts is intersected
with the kernel's boolean and each declared mate (coaxial, fit, contact, clearance) is measured
on the finished solids. The mates table groups mates that only differ in a number and hold
with the same measurement; one that fails always keeps its own row. **ISO 286 fits** (Analysis
tab): type "25 H7/g6" for both sets of limits, the clearance range and what the fit is for.
**STEP import** (start screen): FORGE reads someone else's part, finds its round holes and bolt
patterns, and designs a plate that bolts to the chosen pattern, measured against the imported
solid; the inferred screw size can be overruled on the card.

### Motion

Templates declare their kinematics (pivot, axis, speed ratio per component). Gear pairs turn
at −z₁/z₂, belt drives at z₁/z₂ (same direction), and single rotating parts spin; the HUD
shows each component's rpm. The **Belt Drive** template solves the exact centre distance for
the nearest whole-tooth closed-loop belt from L = 2C·cos β + π(D+d)/2 + β(D−d).

### Drawings

Front/top/right/isometric views come from OpenCascade's hidden-line removal and follow
drafting convention (Z up; front view +X right; right view +Y right). The exporter's
projector leaves the front view mirrored and the right view on its side; FORGE re-orients
them (measured empirically and pinned by `tests/test_drawings.py`). Orthographic views carry
overall dimensions in the app and the PDF.

### Requests, sharing and reports

Without an API key the rule-based parser handles requests; it refuses a request whose subject
names no part it knows ("a lifelike alligator statue") and lists any words it ignored. Voice
input dictates into the prompt box with the browser's own speech recognition and never sends
by itself. **Share** makes a read-only link to one version (`/s/<token>`), rebuilt from its
specification for whoever opens it. The PDF report covers measurements, checks, BOM, an
assembly's overlaps and mates, a sheet-metal flat pattern drawn to scale, and the stored FEA
run with its load cases.

### Thumbnails

Sidebar thumbnails for projects and saved components are the kernel's isometric hidden-line
view (OCC HLR), simplified with Ramer–Douglas–Peucker and served as SVG. They are cached in
SQLite by canonical spec hash and are private to the workspace.

## Reliability & security

* LLM output is constrained by a strict JSON schema, then validated by Pydantic, typed and
  bounded parameter definitions, and cross-feature constraint checks, all before any CAD runs.
* Geometry operations are allow-listed per template. No LLM-generated code is ever executed.
* CAD runs in a separate process pool with a hard timeout (`FORGE_CAD_TIMEOUT`, default 45 s).
  A hung or crashed worker is killed and the pool recreated.
* Every built solid must pass `isValid()` and remain a single connected body.
* An export is refused unless its verification passes.
* API keys live only in `backend/.env`. The browser talks to Next, which proxies `/api/*`.
* Invalid conversational edits create no new version, and the last valid geometry stays on screen.
* Public-hosting guards: an anonymous per-browser workspace ID (visitors can't see each
  other's projects), per-IP rate limits (`FORGE_RATE_AI`, `FORGE_RATE_CAD`), and a
  per-workspace project cap. Visitor API keys are validated for shape and never persisted.
  The client IP is the hop appended by your outermost trusted proxy, counted from the right
  of `X-Forwarded-For` (`FORGE_TRUSTED_PROXIES`, default 1). A client-supplied left-most
  entry can't dodge the limit.

## Tests

```bash
cd forge/backend && .venv/bin/python -m pytest -q    # 1119 backend tests (about 25–30 min on an 8-core Mac; the optimiser tests run real FEA and topology-optimisation loops)
cd forge/backend && .venv/bin/python scripts/feature_evidence.py   # regenerates docs/evidence/features/ (every quoted number, ~6 min)
cd forge/backend && .venv/bin/python scripts/sweep_templates.py    # random parameter sweep of the newer part types (~3 min)
cd forge/backend && .venv/bin/python scripts/review_evidence.py    # regenerates docs/evidence/review/ (design-review fixes on rebuilt parts, ~5–7 min)
```

```bash
cd forge/frontend && npm run test:e2e                 # 43 Playwright browser tests (starts/reuses both servers)
cd forge/frontend && npm run screenshots              # regenerates docs/screenshots/*.png (Devpost)
cd forge/frontend && npm run demo-video && ../backend/.venv/bin/python video/postprocess.py
                                                      # docs/demo/forge-demo.mp4: real app, captioned;
                                                      # only logged computation waits sped up 4× (labelled)
```

The browser tests drive the real UI with a real backend and real WebGL rendering. They cover
the full judge demo (NL wheel → edit → dimension overlay → params → analysis → HLR drawings →
verified STEP/STL → undo), rejection and revert of an invalid parameter edit, per-browser
workspace privacy, and feature → face highlighting (verified by reading back WebGL pixels,
plus the face → feature link). They also cover a shelled custom part from plain language with
its measured wall, the pulley and bearing housing (including hardware in the in-app BOM),
thumbnails that follow the head version, a threaded bolt from plain language (thread
feature highlight, ISO 6410 drawing note), FEA from the tab and from a chat question (results,
legend, equilibrium, invalidation on edit), sizing from a chat request (new version, run
table), a belt drive's motion at the right ratio, the whole guided demo, and two generative-design
runs (live iterations, a verified result, the generated shape read back from WebGL pixels, a real
STL download; mirror symmetry, a second load case and the refusal of an asymmetric request), and the
design review (a thin-walled enclosure fixed from the card with before → after, "fix the warnings"
on a wheel, a decision left to the user, a load sized from the card, a template's warning fixed in
the Params tab, a screw clash cured).

The suite covers:

* the full demo flow through the HTTP API: NL → CAD → edit → measurements → verified
  STL/STEP/3MF/PDF/BOM/JSON → reopen → restore;
* hand-calculated volumes and exact gear diameters;
* the ray-cast wall measurement on a part of known thickness;
* constraint rejection and malicious-spec rejection;
* every template exporting valid STEP and STL;
* the LLM orchestration (strict schema, request shape, validation-feedback repair loop, bounded
  retries, refusal handling), using a stubbed client;
* the rule-based parser on the demo phrases;
* public-hosting guards: workspace isolation, the visitor key reaching Claude while never
  touching the database, disabling BYOK, and per-IP rate limits;
* gear-pair meshing: zero interference when phased, and interference when mis-phased;
* feature → face attribution for every template;
* exact volumes for revolve (incl. partial), revolve-cut grooves, pocket and 2D hole patterns,
  and open/closed shells, plus validation of bad profiles, overlapping or out-of-bounds patterns
  and over-thick shells;
* pulley OD per belt standard (GT2/HTD3M/HTD5M), groove count, axial stack; exact flange-housing
  volumes for three bearings; pillow-block axis height from the B-rep; parser phrases;
* thumbnails (fitted SVG, spec-hash cache, workspace isolation) and spoof-resistant client IPs;
* a 104-case offline-parser corpus of realistic create and edit prompts (83 create, 21 edit; each must also validate);
* threads: analytic volume for M3/M8/M12, bolt + nut and tapped hole + rod mating with
  positive controls (half-pitch and turned parts must collide), clearance capping, fast
  simplified drawings, exports; helical gears: volume = section area × width, opposite-hand
  pair meshes and same-hand collides, lower undercut limit;
* loft/sweep: exact frustum, prismatoid, Pappus (radiused bend), mitred and cut-channel
  volumes; exact ruled-loft shells for each opening; folding/fit validation; parser phrases;
* the newer features against closed forms: natural frequencies vs beam theory, load-case
  superposition, sliding supports (uniaxial strain, fixed–guided beam), assembly overlaps and
  mates (a deliberate clash of π/4·2.98²·3.5 mm³ per screw), bend allowance and the DXF read
  back, snap-fit beam formulas vs FEA, ISO 286 limits, fine and inch thread mating, STEP-import
  recognition with wrong plates that must fail, share-link privacy, and the PDF report's
  assembly, flat-pattern and load-case sections;
* a fixed-seed random parameter sweep of the newer part types (every set builds cleanly or is
  refused with a message a user can act on) and the evidence script's cheap groups.

## Feature status

**Complete and tested**
- NL → validated spec → OpenCascade B-rep for 16 part families plus the feature-based custom
  part, including assemblies of up to nine parts.
- Feature tree → 3D face highlight (and face → feature), traced through the build history.
- Design review: verified fixes for check warnings, from the Analysis tab or the chat, with a
  decision left to the user wherever a fix changes how the part fits others.
- Custom-part revolve, linear pattern and shell; timing-belt pulley and bearing housing.
- Real ISO metric threads (bolts, rods, nuts, tapped holes), helical gears, loft and sweep.
- Linear-static FEA with validated accuracy, from the FEA tab or a plain-language load
  question answered in the chat; motion preview for gears, pulleys and belt drives; belt-drive
  assemblies; dimensioned drawings; a 2-minute guided demo.
- Load-driven sizing (strength and optional stiffness), physical FEA presets, FEA in the PDF.
- **Real-world parts:** a bent sheet-metal bracket with a verified DXF flat pattern
  (bend-allowance maths), a snap-fit clip sized by beam theory and cross-checked by FEA, a
  butt hinge with measured clearances, and an ISO 286 fit lookup.
- **Assemblies:** a NEMA 17 motor mount with coupler and output shaft. FORGE picks the ISO 4762
  screws, measures every mate on the built solids, intersects every pair of parts to find
  overlaps (and draws them in red), and shows an exploded view.
- **Vibration and load cases** (FEA tab): natural frequencies and animated mode shapes, within
  0.9 % of beam theory on a test beam; several load cases analysed on one mesh with the
  governing case and a stress envelope.
- **Sliding supports and pins** (FEA tab): a face can rest on a frictionless surface, a bore on a
  pin; supports that leave the part free to move are refused and the free motion is named.
- **More parts:** fine-pitch and inch threads (M8×1, 1/4-20 UNC), standoffs and spacers.
- **STEP import:** read someone else's part, recognise its bolt pattern, and get a plate that
  bolts to it, measured against the imported solid.
- **Share links:** a read-only page for one version of a design, with the 3D view, the measured
  analysis and STEP/STL downloads.
- **Offline parser that knows its limits:** it refuses requests about something it can't build
  and reports the words it ignored. **Voice input** dictates into the prompt box (the text
  waits for Enter).
- **Generative design** (FEA tab → Generative design): pick the fixed and loaded faces and a mass
  target; a 3D topology optimiser carves the part while you watch, the result becomes a
  watertight STL/3MF, and FORGE's separate FEA verifies it against the original. On the
  default bracket: 11.1 g → 6.6 g (−40 %), 22× stiffer, safety factor 5.3 → 21.6 (`docs/evidence/generative/`).
  **Limit stress** (optional): aim for a safety factor; the optimiser then also limits a p-norm of
  its voxel stresses, scaled to their 99th percentile. It is an approximation, the peak at sharp
  corners is not limited, and a target can be out of reach: on the part-only bracket at 60 % mass
  with a target of 5 the verified safety factor went from 3.79 to 3.95 (not reached) and the peak
  stress from 96 to 58 MPa, for 32 % more deflection. The evidence page shows why 5 can't be reached there. A deterministic
  optimiser, not AI; details and limits in `docs/streams/a.md`.
- Kernel-rendered project/component thumbnails in the sidebar; purchased hardware in the BOM.
- Conversational edits that preserve unrelated parameters, with a per-change diff shown in chat.
- Direct parameter editing (mm/in display), material selection, feature tree.
- Immutable version history with undo/redo/restore, plus **version compare** (a blue ghost
  overlay of the old geometry, with volume/mass/size deltas and a parameter diff). Projects
  persist in SQLite, and saved components can be reused.
- Bring-your-own-key Claude access; the deployment can run with no server key.
- Responsive layout: the sidebar becomes a drawer below 1024 px, and on phones the viewport and
  panel stack vertically.
- Measured analysis, labelled estimates and rules; print-orientation ranking; HLR drawings.
- Verified STEP (AP214, named and coloured assembly), STL, 3MF, PDF summary, BOM CSV and
  JSON spec exports.
- Viewport: orbit/pan/zoom, perspective/orthographic, iso/front/top/right presets, grid,
  axes gizmo, feature edges, x-ray, wireframe, section plane, face selection with
  type/area/diameter, two-point measurement, overall-dimension overlay, thin-wall markers,
  component visibility.
- A desktop app for macOS on Apple Silicon ([desktop/README.md](desktop/README.md)): its own
  Python 3.12 and every dependency in one app, the API and the pages on one localhost port;
  smoke-tested (health, pages, a part, FEA, STEP round trip, Draft generative design).

**Implemented but not verified end-to-end in this environment**
- A full Claude design round-trip with a real key. Live calls to Anthropic are verified only up
  to authentication: a fake key reaches the API and is rejected cleanly. The request/response
  handling and repair loop are covered by stubbed-client tests. Paste your key in Settings and
  run the demo once.
- A hosted deployment on a real virtual machine. The Docker images are built and started on
  x86-64 Linux in CI (with the Caddy HTTPS proxy and a generative run streamed through it), but
  the runbook ([docs/DEPLOY_VM.md](docs/DEPLOY_VM.md)) has not yet been run on a rented VM.
- The desktop app on Windows and Linux: the "Desktop app" CI workflow builds and smoke-tests
  them, but it has not been run yet. On macOS (Apple Silicon) it is built and smoke-tested
  (2026-11-27; see [desktop/README.md](desktop/README.md)); opening the downloaded .dmg on
  another account has not been checked.

**Not supported (FORGE says so instead of faking it)**
- Multi-start, tapered (NPT), left-hand and machine-screw (#4 to #10) threads; real threads
  longer than 52 turns in one part (the kernel's helical sweep fails past about 64 turns, and
  meshing slows steeply before that); freeform/organic surfaces; sheet metal with more than
  two bends, or two bends of different angles or radii.
- Standard timing-belt groove data: GT2 uses a community-measured profile, HTD an
  approximation (ISO 13050 / manufacturer groove data couldn't be obtained); pitch and OD are
  exact.
- Uniform walls on shelled *smooth* lofts: OCC's offset fails on B-spline lofts, so the cavity
  is lofted through shrunk sections. That is exact for ruled lofts, and the measured wall is
  reported otherwise.
- Multi-part mechanisms beyond the built-in assemblies.
- Very large helical gear pairs (around 400 teeth on the gear, wide faces) can take longer than
  the 45 s CAD timeout and are stopped there.
- FEA or any safety certification.

## Licence

FORGE's own code is under the [MIT licence](LICENSE). It is installed alongside, not bundled
with, third-party libraries under their own licences: notably **gmsh (GPL-2.0+)**, used for FEA
meshing, and OpenCascade (LGPL-2.1 with an exception). A distributed build that includes gmsh
(for example the backend Docker image or the desktop download) is subject to the GPL for that
part. The desktop download carries each bundled library's own licence file. Full list:
[`docs/DEVPOST.md`](docs/DEVPOST.md), "Credits and licences".
