# FORGE — Devpost submission draft

> Fill in the bracketed parts, and edit freely to make it your own voice.

**Tagline:** From an idea to an engineered object in seconds. Describe a part, get real,
verified CAD.

## Inspiration
[Your story: why you wanted text-to-CAD, what was frustrating about existing tools.]

Most "AI 3D" tools generate meshes that look right but can't be edited, dimensioned or
manufactured. We wanted the opposite: AI that only makes *decisions*, while a real CAD kernel
does the geometry, so every millimetre on screen is a millimetre in the STEP file.

## What it does
- You type *"a 65 mm wheel, 15 mm wide, 4 mm D-shaft, groove for a rubber tire"* and FORGE
  builds a real B-rep solid with the OpenCascade kernel and shows it in a browser CAD viewport.
- You keep talking: *"make it 20% wider and add traction grooves"*. FORGE changes only those
  parameters, rebuilds, and shows the exact diff. The shaft interface is untouched.
- It measures the part: exact volume, surface area, mass from material density, minimum wall
  thickness by ray casting, and print-overhang area for six orientations. Every number is
  labelled as measured, estimated or rule-of-thumb.
- It exports **verified** files. Each STEP is re-imported and volume-checked, and each STL is
  checked watertight before you get it. It also generates 3MF, a 2-page PDF with hidden-line
  drawings and a BOM, and the editable JSON spec.
- Twelve parametric families (including a belt-drive assembly): wheel, L-bracket, electronics enclosure, spur or helical gear,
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
  factors, and it checks its own equilibrium.
- **Sizing by simulation.** *"Make it as light as possible while still holding 5 kg with a safety
  factor of 2"* runs a loop of real FEA solves to find the thinnest wall that passes, saves it as a
  new version and shows every run, streamed live onto a mass-vs-safety-factor trade-off chart. It also warns when a part is strong enough but too floppy, and
  sizes for stiffness when asked ("…and deflect less than 1 mm").
- **Mechanisms that move.** Gear pairs and belt drives turn in the viewport at the correct
  ratio; a belt drive picks a whole-tooth belt and solves the exact centre distance for it.
- A one-click **guided demo** drives the real app end to end in under a minute.
- A real feature tree: click a feature and its faces light up in 3D. FORGE traces every face
  back through the build history with the kernel's own point classification, so nothing is
  guessed from names.
- Versioning with undo/redo, restore, and a ghost-overlay compare between versions.

## How we built it
- **CAD:** Python, CadQuery 2.8 on OpenCascade 7.9. Templates are deterministic parametric
  programs with typed, bounded parameters and cross-feature constraints (e.g. an
  undercut check for gears, bolt-circle fit, groove depth vs. rim thickness).
- **AI:** Claude (Anthropic API) with strict JSON-schema structured outputs. The model picks a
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
- **Tests:** 295 backend tests and 13 real-browser Playwright tests. They include the full demo
  flow through the HTTP API, hand-calculated volumes (revolves, shells, patterns, bearing
  housings, lofts, sweeps, threads), gear-mesh and thread-mating interference checks with
  positive controls, feature → face attribution for every template, a 54-prompt offline-parser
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
- [Your own challenges]

## Accomplishments that we're proud of
- Nothing in the demo is canned. Every model on screen is real B-rep geometry, and every
  export passes a verification check before download.
- Invalid edits are rejected with an engineering reason (e.g. "10 teeth will undercut at 20°")
  instead of producing broken geometry.

## What we learned
[Your reflections.]

## What's next
Fine-pitch and imperial threads, standard HTD groove data, uniform-wall shells on smooth
lofts, multiple FEA load cases and bolted/contact supports, kinematic joints beyond rotation,
and real user accounts.

## Built with
python · fastapi · cadquery · opencascade · gmsh · scikit-fem · pyamg · pydantic · anthropic-claude · numpy · reportlab ·
sqlite · next.js · react · three.js · react-three-fiber · zustand · tailwindcss · typescript

## Image gallery
Upload these from `docs/screenshots/` in this order. Regenerate them with `npm run screenshots` in
`frontend/`.
1. `01-landing.png`: the landing page and the prompt.
2. `02-wheel-conversational-edit.png`: NL wheel → "20% wider + traction grooves", with a verified diff.
3. `03-analysis-measured-vs-estimated.png`: measured/estimate/rule labels and ray-cast thin-wall markers.
4. `04-make-drawings-print-orientation.png`: print-orientation ranking, filament estimate, HLR drawings.
5. `05-version-compare.png`: a ghost overlay of v1 over v2 with volume/mass/size deltas.
6. `06-gear-pair-assembly.png`: a meshing gear pair on a base plate, with contact ratio.
7. `07-feature-tree-face-highlight.png`: the traction-groove feature's faces lit up.
8. `08-timing-pulley.png`: a GT2 pulley from one sentence, with exact PD/OD and the measured-profile note.
9. `09-bearing-housing-thumbnails.png`: a pillow block for a 608, with kernel-drawn sidebar thumbnails.
10. `10-iso-thread-bolt.png`: an M8 × 30 bolt with real ISO threads, and its thread checks.
11. `11-helical-gear-pair.png`: an opposite-hand helical pair with transverse and overlap contact ratios.
12. `12-loft-duct.png`: a hollow rectangle-to-circle duct, with the loft's faces highlighted.
13. `13-fea-stress-bracket.png`: FEA stress map on a bracket under a 5 kg shelf load.
14. `14-fea-verdict-in-chat.png`: the plain-language answer, with safety factor and capacity.
15. `15-belt-drive-motion.png`: a GT2 belt drive turning at 30 → 10 rpm on a 121-tooth belt.
16. `16-guided-demo-tour.png`: the guided demo, mid-way through, on real requests.
17. `17-sizing-optimiser.png`: the bracket sized for 5 kg at SF 2 (4.0 → 2.4 mm, −38 % mass), with every FEA run listed.

## Try it
- Code: [GitHub link]
- Live demo: [URL]. It runs keyless; paste your own Anthropic key in Settings to use Claude.
- Video: [YouTube link]
