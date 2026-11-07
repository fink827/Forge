# FORGE — AI-Powered Engineering Design Studio

> From an idea to an engineered object in seconds.

FORGE turns a natural-language description of a mechanical part into **real, parametric,
B-rep CAD geometry** built by the OpenCascade kernel. You can edit the part conversationally
or through its parameters, check it against measured engineering data, and export **verified**
STEP, STL, 3MF, PDF and BOM files.

Nothing in the pipeline is mocked. The AI never writes geometry: it only picks an allow-listed
template and parameter values. Those are validated and then built deterministically by
CadQuery/OpenCascade.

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
                                                   ├─ HLR drawings (front/top/right/iso)
                                                   └─ STEP / STL / 3MF export → re-import & verify
```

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
3. **Neither:** the offline rule-based parser, which is free and handles all templates and the
   demo phrases.

Claude runs as `claude-opus-5-5` by default (`FORGE_LLM_MODEL`) with strict JSON-schema
structured output. If Claude fails (bad key, outage), FORGE falls back to the rule-based parser
and says so in the chat. Set `FORGE_ALLOW_BYOK=false` to disable visitor keys. Public hosting
instructions are in [docs/DEPLOY.md](docs/DEPLOY.md).

### Docker

```bash
cd forge
cp backend/.env.example backend/.env    # add the API key if you have one
docker compose up --build               # http://localhost:3000
```

## Hackathon demo script

1. **New Design** → type: *"Design a 65 mm diameter wheel, 15 mm wide, with a 4 mm D-shaped
   shaft hole and a recessed groove for a rubber tire."*
2. The real wheel appears. Dimension overlay: X 65.00 / Y 65.00 / Z 15.00 mm.
3. Type: *"Make the wheel 20% wider and add traction grooves."* The chat shows a verified diff
   (Width 15 → 18 mm, Traction grooves 0 → 24), and the D-shaft parameters are unchanged.
4. **Analysis** tab: exact volume, mass (density × volume), ray-cast minimum wall, and
   labelled checks.
5. **Make** tab: print-orientation ranking, filament estimate, BOM, hidden-line drawings.
6. **Export → STEP / STL.** Each download carries a verification report: the STEP is
   re-imported and volume-compared; the STL is checked watertight and volume-matched.
7. Open the STEP in FreeCAD/Fusion/Onshape and the STL in PrusaSlicer/Cura/Bambu Studio.

Also try: *"Make a 20-tooth GT2 pulley for a 6 mm belt with a 5 mm D-shaft bore and two M3 set
screws"*, *"Design a pillow block for a 608 bearing with M5 mounting slots"*, *"Make a 60 x 40 x
20 mm block, hollow with 2 mm walls"*, clicking features in the **Features** tab, *"Change the shaft hole to 6 mm"*, *"Add six evenly spaced mounting holes"*,
*"Round the outer edges"*, *"Print it without supports"*, the measure tool (M), section view,
undo/redo (⌘Z), and restoring an old version from **Design History**.

A Devpost write-up draft is in [docs/DEVPOST.md](docs/DEVPOST.md); screenshots are in
[docs/screenshots/](docs/screenshots/).

## Templates (all parametric, all exportable)

| Template | Highlights |
|---|---|
| Motor Wheel | D / double-D / hex / round bore with clearance, tire groove, traction grooves (circular pattern), lightening holes, mounting bolt circle, rim fillet/chamfer, centred or flush web, optional TPU tire (assembly) |
| L-Bracket | inner bend radius, hole rows per leg, slotted holes, gusset, corner fillets, chamfer |
| Electronics Enclosure | shell with corner radius, screw bosses with pilot holes, lid with locating lip and fit clearance, vent slots, cable port (2-part assembly) |
| Spur Gear | exact involute flanks (B-spline through analytic points), module / teeth / pressure angle / backlash, undercut check, hub, lightening holes |
| Shaft Coupler | two independent bores (any profile), set screws aimed at the D-flat, clamp slot, chamfers |
| Mounting Plate | corner holes, grid or circular patterns, NEMA 17/23 presets, centre hole, countersinks |
| Gear Pair (assembly) | pinion + gear at a = m(z₁+z₂)/2 with tooth phasing 180° + 180°/z₂ (tested for zero interference), base plate with shaft holes at the centre distance, ratio and contact-ratio analysis, hunting-tooth check |
| Timing Belt Pulley | GT2 2 mm / HTD 3M / HTD 5M; exact pitch and outside diameters (PD = z·p/π, OD = PD − 2·PLD), round-bottom grooves with tapered flanks (an approximation of the proprietary profile, and labelled as one), flanges, hub, radial set screws, any bore |
| Bearing Housing | ISO 625 … 6204 deep-groove bearings; round flange (bolt circle), square flange (4 corner bolts) or pillow block with tensioning slots; pocket = D + fit allowance; retaining lip sized to bear on the outer race only |
| Custom Part | box / cylinder / tube / **revolved** base plus an ordered, validated feature list: hole, circular/grid hole patterns, pocket, slot, boss, **revolve (add or cut, partial angles)**, **linear pattern** (1D or 2D) of an earlier hole/pocket/slot/boss, **shell** (open top/bottom or closed), fillet, chamfer |

## Engineering intelligence — what is measured vs. estimated

Every check in the UI and PDF is tagged with what kind of result it is:

* **Measured** (geometry): volume, surface area, centre of mass and bounding box come from the
  exact OpenCascade B-rep. Minimum wall thickness comes from ray casts along the inward surface
  normal (400 samples, vectorised Möller–Trumbore). The overhang/contact ranking is computed
  from mesh facets for six orientations, and the smallest cylindrical feature from B-rep faces.
  Tessellation fidelity compares mesh volume against B-rep volume.
* **Estimate**: mass is volume × datasheet density. FDM filament use assumes a 1.2 mm shell
  plus 20 % infill. CNC stock assumes the bounding box + 2 mm. Beam section modulus and
  torsional section use the stated formulas.
* **Rule**: DFM guidelines such as hole-to-edge ligament ≥ 1·d, lid fit clearance 0.15–0.3 mm,
  gear face-width ratio and D-flat fit advice.

FORGE does **not** run finite-element analysis and does **not** certify parts as safe.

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
cd forge/backend && .venv/bin/python -m pytest -q    # 107 backend tests
```

```bash
cd forge/frontend && npm run test:e2e                 # 7 Playwright browser tests (starts/reuses both servers)
cd forge/frontend && npm run screenshots              # regenerates docs/screenshots/*.png (Devpost)
```

The browser tests drive the real UI with a real backend and real WebGL rendering. They cover
the full judge demo (NL wheel → edit → dimension overlay → params → analysis → HLR drawings →
verified STEP/STL → undo), rejection and revert of an invalid parameter edit, per-browser
workspace privacy, and feature → face highlighting (verified by reading back WebGL pixels,
plus the face → feature link). They also cover a shelled custom part from plain language with
its measured wall, the pulley and bearing housing (including hardware in the in-app BOM), and
thumbnails that follow the head version.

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
* thumbnails (fitted SVG, spec-hash cache, workspace isolation) and spoof-resistant client IPs.

## Feature status

**Complete and tested**
- NL → validated spec → OpenCascade B-rep for 9 part families plus the feature-based custom
  part, including 2-part and 3-part assemblies.
- Feature tree → 3D face highlight (and face → feature), traced through the build history.
- Custom-part revolve, linear pattern and shell; timing-belt pulley and bearing housing.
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

**Implemented but not verified end-to-end in this environment**
- A full Claude design round-trip with a real key. Live calls to Anthropic are verified only up
  to authentication: a fake key reaches the API and is rejected cleanly. The request/response
  handling and repair loop are covered by stubbed-client tests. Paste your key in Settings and
  run the demo once.
- Docker images and a hosted deployment. The Dockerfiles, compose file and
  [deploy guide](docs/DEPLOY.md) were written but not built, because Docker isn't installed on
  the development machine and no hosting account was available.

**Not supported (FORGE says so instead of faking it)**
- Threads, lofts and sweeps, freeform/organic surfaces, sheet-metal unfolding, helical gears.
- Exact proprietary timing-belt tooth profiles (FORGE's pulley grooves are an approximation;
  pitch and OD are exact).
- Multi-part mechanisms beyond the built-in assemblies.
- FEA or any safety certification.
