# FORGE work notes (Matthew + Claude sessions)

What this stream shipped, how to use it, and its known limits. Write here instead of editing
README / HANDOFF / DEVPOST directly; these notes are folded into those files once a week (docs/TEAM.md).

## Branches waiting for review (as of 2026-11-10)

Nothing below is merged into `main`. The branches are stacked: each one starts from the tip of
the one above it, so merging the last one brings everything, and merging them in this order
is always a fast-forward. The first eleven were pushed to GitHub on 2026-11-10; 12 to 17 have not been pushed.

| Order | Branch | Task | What it adds |
|---|---|---|---|
| 1 | `matthew/generative-design` | A3 | Generative Design Studio (topology optimisation), plus one parser rule |
| 2 | `matthew/fea-depth` | A4 | Vibration modes; load cases with an envelope |
| 3 | `matthew/assemblies` | A6 | Motor-mount assembly: measured mates, screw selection, interference, exploded view |
| 4 | `matthew/real-parts` | A5 | Sheet metal + DXF flat pattern, snap-fit, hinge, ISO 286 fits |
| 5 | `matthew/threads` | A2 | Fine-pitch and inch threads; a guard against a kernel boolean artefact |
| 6 | `matthew/standoff` | A1 | Standoff / spacer template |
| 7 | `matthew/parser-refusals` | P1 | Offline parser refuses requests about something else and says what it ignored |
| 8 | `matthew/fea-supports` | idea 9 | FEA sliding supports and pins |
| 9 | `matthew/step-import` | idea 5 | STEP import: recognise holes, design a plate that fits, measured against the import |
| 10 | `matthew/share-links` | P6 (part) | Read-only share links |
| 11 | `matthew/voice-and-discovery` | item 14 | Voice input, more start-screen examples, review guide, user-testing protocol, video outline |
| 12 | `matthew/evidence` | brief B1 | `scripts/feature_evidence.py`: every number quoted below, regenerated; doc corrections |
| 13 | `matthew/pdf-report` | brief B1 | PDF report: assembly mates and overlaps, flat pattern at scale, load-case table |
| 14 | `matthew/robustness` | brief B1 | Random parameter sweep of the newer part types; real threads capped at 52 turns; parser phrasings |
| 15 | `matthew/ui-fixes` | brief B1 | Tab labels never clipped, screw size on the STEP import card, grouped mates |
| 16 | `matthew/docs-fold` | brief B1 | README, HANDOFF, DEPLOY and the submission checklist brought up to date |
| 17 | `matthew/mobile-check` | brief B1 (optional) | Phone layout: folding components list, share popover and shared-page header that fit |

To review one step: `git log --oneline <previous>..<branch>` and `git diff --stat <previous>..<branch>`.
Branches 12 to 17 come from an unattended evening run; what each did, and what it found, is in
[`b-afternoon-log.md`](b-afternoon-log.md). Try them: 12 `cd backend && .venv/bin/python
scripts/feature_evidence.py --only fits`; 13 export the motor mount's PDF; 14 ask for "an M3 bolt
30 mm long" (refused, with the length that fits); 15 widen and narrow the window and watch the
right-hand tabs, then import a STEP file and pick a screw size; 16 read the README's feature list; 17 narrow the window to a phone and open an assembly and a
share link.
The numbers quoted below for the 2026-11-10 features come from
`docs/evidence/features/results.json`; regenerate it with `cd backend && .venv/bin/python scripts/feature_evidence.py`
(about 6 minutes; `--only <group>` for one group).
Each section below says what was built, how it was checked, and its limits.

## Shipped

### Voice input, start-screen examples, and review and test documents (2026-11-10, branch `matthew/voice-and-discovery`)

- **Voice input** (roadmap item 14). A microphone button in the prompt box dictates a request
  with the browser's own speech recognition. The text lands in the box and waits: nothing is
  sent until Enter, so a mis-heard request can be corrected first. The button is not shown in
  browsers without speech recognition. The tooltip says that the browser turns the speech into
  text (in Chrome the audio goes to Google's speech service) and that FORGE receives only the
  text.
  **Tested with a stand-in, not a microphone:** the two browser tests replace the recognition
  API with one that "hears" a fixed sentence, because a headless browser has no microphone.
  They cover FORGE's side (button, text, explicit send, no button when unsupported). Nobody
  has spoken to it yet.
- **Start screen.** Sixteen example prompts instead of ten, now including the motor-mount
  assembly, sheet-metal bracket, snap-fit clip, hinge, standoff and an inch bolt; a backend
  test reads the list from `Workspace.tsx` and checks that every one builds with nothing
  reported as ignored. The capability chips and the introduction mention generative design,
  assemblies, vibration and DXF.
- **Documents for the steps only a person can do:**
  [`REVIEW.md`](../REVIEW.md) (what to try in each branch, how to merge, the decisions to
  confirm), [`evidence/user-testing/protocol.md`](../evidence/user-testing/protocol.md) with
  an empty results sheet, and [`demo/video-outline.md`](../demo/video-outline.md). The
  protocol and the outline are plans; no testing has been done and no new video recorded.

### Share links (2026-11-10, branch `matthew/share-links`, part of P6)

A **Share** button in the toolbar makes a read-only link to the design's current version,
`/s/<token>`. Whoever opens it sees the part in the same 3D viewer with the Analysis, Features
and Make tabs, can measure it, play its motion, explode an assembly, download STEP or STL, and
press *Open a copy in FORGE* to start an independent design in their own workspace.

- The page is not a picture: it rebuilds the geometry from the shared specification with the
  same CAD kernel, so every number on it is measured.
- What the link gives away, and what it doesn't (`backend/tests/test_share.py`, 4 tests): the
  project's name and that one version's specification, nothing else. Not other versions, not
  the chat, not the owner's workspace id, and not the version's message, which can be the
  sentence the owner typed. The token is 128 random bits and is the only secret.
- A link shows the version it was made for; later edits don't show through it, and sharing
  again gives a new link for the newer version. *Stop sharing* revokes every link of the
  project; deleting the project does too. Only the owner's browser can share or revoke.
- One browser test: the owner shares, a second browser with an empty workspace opens the
  link, downloads STEP, opens a copy (which lands in the visitor's workspace only), and after
  the owner stops sharing the link shows "not shared any more". The production build includes
  the new route. Screenshot: `docs/screenshots/31-share-page.png`.

Limits: this is the share-link half of P6; there is still no hosted instance, so today a link
only works for someone who can reach the machine FORGE runs on. No expiry date on links, no
view counter. FEA results and generative-design results are not part of a shared page (the
visitor can run them after opening a copy). There are no accounts: "owner" means the browser
that made the project.

### STEP import: design around someone else's part (2026-11-10, branch `matthew/step-import`, roadmap idea 5)

On the start screen: *Import a STEP part and design a plate that bolts to it*. FORGE reads the
file, lists the round holes and bosses it finds and the bolt patterns they form, and designs a
plate for the pattern you pick. Deterministic geometry code (the OpenCascade kernel reads the
file and answers every question); not AI, and the card says so.

- **Recognition** (`backend/forge/importer.py`): cylindrical faces are merged per axis into
  holes and bosses; a point just past each end of a hole, on its axis, tells whether it is
  open there (through or blind, and how deep). Holes of one diameter along one axis that open
  onto the same flat face form a pattern: a pair with its spacing, a square or rectangle with
  its sides, or a bolt circle with its diameter. Any orientation of the part works.
- **The plate** sits on that face with a clearance hole over each hole. The screw size is
  inferred from the hole diameter (a tap-drill size, a thread modelled at its nominal diameter,
  or an ISO 273 clearance size) and the inference is stated, so it can be overruled. A boss
  that stands out of the mounting face (a motor's pilot) gets an opening.
- **The result is an ordinary FORGE design** (a custom plate with hole features): it can be
  edited, analysed and exported like any other, and does not depend on the imported file.
  The imported part is drawn as a ghost behind it for the session and is not stored.
- **Checked by measurement, not by construction.** The plate is built, placed on the imported
  solid and measured with the assembly tools: zero overlap, touching the face, every hole
  coaxial with its hole in the part.
- Validation (`backend/tests/test_step_import.py`, 8 tests) on STEP files FORGE exported itself,
  so the right answer is known exactly:
  - the NEMA 17 motor of the motor-mount assembly is recognised as 4 × Ø3 holes on a 31 mm
    square, blind 4.5 mm, with a Ø22 boss; the plate is 44.6 × 44.6 × 5 mm with Ø3.4 holes and a
    Ø22.3 opening, and all three measurements pass;
  - a deliberately wrong plate fails the same measurements: one hole moved 0.5 mm reads a
    0.5 mm axis offset, and a plate without the opening overlaps the pilot by π·11²·2 mm³;
  - a mounting plate gives a 48 × 88 mm rectangle, a bearing housing a 3-hole bolt circle, a
    bracket two pairs (either can be chosen); the same plate turned 30° and 40° in space and
    moved off the origin gives the same pattern;
  - a wheel (no two holes alike) is listed but gets no plate, with the reason; a file that
    isn't STEP is refused.
- One browser test imports the motor, builds the plate and checks the note. Screenshots:
  `docs/screenshots/29-step-import.png`, `30-adapter-plate-on-import.png`.

Limits: round holes only (no slots, no countersinks treated specially), and a pattern is holes
of one size on one axis opening onto one flat face. The plate is a flat rectangle on that face;
it does not wrap around the part or avoid other features on the face, apart from bosses on the
pattern's axis direction (the overlap check would report a collision). A file with several
bodies uses the largest. Units are taken as millimetres, as STEP readers deliver them. Ø5 is
read as M6's tap drill, though it is also M5's nominal size: say which screw if that is wrong
(the API takes `screw`; the card does not offer it yet).

### FEA: sliding supports and pins (2026-11-10, branch `matthew/fea-supports`, the rest of roadmap idea 9)

Until now a support was a fully fixed face. The FEA tab has a third kind of face next to
*Fixed* and *Loaded*: **Sliding faces (rollers, pins)**. A sliding support stops its face moving
in or out and lets it slide without friction. A flat face then rests on a surface; a bore sits
on a pin and can turn about it and slide along it. They work in the stress analysis, in load
cases and in the vibration analysis. Deterministic engineering code, not AI.

- Method: a stiff spring along the surface normal over the face, K += α ∫ (u·n)(v·n) dS, with
  α = 10⁴ × E / element size. For a bore the normal is the exact radial direction from the CAD
  cylinder, not the flat mesh facets': with facet normals a meshed bore resists turning by
  about 10⁻⁴ of its radial stiffness, which at this α would hold the part almost as firmly as
  a fixed face.
- **Supports that don't hold the part are refused, and the free motion is named.** With no
  fixed face, FORGE projects the supports' springs onto the six rigid-body motions; a zero
  eigenvalue means the part can still move, and the message says how ("free to slide along
  X", "free to turn about an axis along Z").
- Validation (`backend/tests/test_fea_supports.py`):
  - a bar pushed on one end with every other face sliding is in uniaxial strain: its
    shortening matches F·L / (A·M), M = E(1−ν)/((1+ν)(1−2ν)), within 0.2 %, and the von Mises
    stress is σ(1−2ν)/(1−ν) everywhere within 0.5 %;
  - a beam fixed at one end and guided at the other, under its own weight, deflects
    w·L⁴/(24·E·I) plus the shear term (a third of the same beam as a cantilever), within 3 %;
  - the same beam's first natural frequency matches the clamped–guided value, (βL)² = 5.5933,
    within 2 %;
  - a block on a table alone, and with a fence along one side, is refused with the right free
    motion; with an end stop as well it solves and reactions balance;
  - a link on a pin through its bore is refused as free to turn about the pin's axis, even
    resting on a table, and held once a fence stops the turning.
- Sliding supports also hold a face that would lift off (the constraint works both ways); the
  result says so. Flat faces and round bores only: other surfaces are refused.
- Generative design still uses fixed faces only, and its panel says when sliding supports are
  being left out.

Limits: no friction, no lift-off (a sliding face is held both ways), no contact between parts,
no bolt preload. A sliding support acts over the whole face; there is no line or point
support, so a classic "simply supported" beam is approximated by faces, not reproduced.

### Offline parser: refuses requests about something else, and says what it ignored (2026-11-10, branch `matthew/parser-refusals`, task P1)

The offline (rule-based) parser used to pick a part type from any matching word. A request for
an alligator statue "with segmented plates" built a mounting plate. This is deterministic
parsing code, not AI, and it still says so in every refusal.

- **The subject decides.** The parser now works out what a create request is about: the words
  after the verb and article, up to the first "with", "for", "that" or comma. If that subject
  names no part type and contains words the parser has no rule for, it refuses, says which
  words it didn't know, and says which later word had matched which part type:
  *I can't build "lifelike alligator statue": lifelike, alligator, statue are not something
  FORGE knows … The word "plate" later in the request matches Mounting Plate, but only as a
  detail of something else, so nothing was built.*
- **It says what it ignored.** Any word in a request that no rule and no part's vocabulary
  covers is reported on the result: "make a gator bracket" builds the bracket and adds
  *Not understood, so ignored: gator.* The same note appears on edits.
- The vocabulary is derived, not hand-kept: every word in the parser's own rules (the string
  literals of `ai.py` and `parsing.py`, without docstrings) plus the part library's names,
  keywords, parameters, options and descriptions, plus a short list of everyday words.
- Regression tests (`backend/tests/test_parser_corpus.py`): the alligator prompt and three
  others of the same shape are refused; "make a gator bracket" builds and reports; every
  template's example prompt reports nothing ignored; across the 31 prompts of the create
  corpus exactly two report a word ("shelf", and "arduino, uno"), both true. One browser test.
- The exact wording of the original alligator prompt wasn't recorded; the test uses
  "Create a lifelike alligator statue with segmented plates along its back and a long tail".
- Also here: the standoff parser now reads "8 mm diameter" and "a 3 mm hole", so the corpus
  prompt "Make a standoff 8mm diameter 20mm tall with a 3mm hole" builds a round M3 spacer
  (it used to be a custom cylinder, before there was a standoff template).

Limits: this is word-level. A request whose subject is made only of known words but means
something else ("a gear box" for a storage box) is still matched to a part. The note lists
unknown words, not misunderstood ones. With an Anthropic key the request goes to Claude
instead; that path is still untested with a real key.

### Standoff / spacer template (2026-11-10, branch `matthew/standoff`, task A1)

"M3 standoff 10 mm", "hex spacer 6 mm long for M4", "male-female M5 standoff 20 mm tall with
real threads". Hex or round body; a spacer (clearance hole right through), female-female
(a blind hole in each end) or male-female (a stud on one end); holes as tap-drill pilots
(the default: for a tap, self-tapping screws or heat-set inserts) or real helical threads.

- It is the reference example of a template that parses its own phrases
  (`StandoffTemplate.parse_text` in `backend/forge/templates/standoff.py`); nothing for it was
  added to `ai.py`.
- Done-criteria (`backend/tests/test_standoff.py`, 58 tests): all 48 combinations of kind, body,
  size (M2, M3, M5, M8) and thread model build as one valid solid; volumes match hand
  calculations to 1e-9 (an M3 hex spacer 10 mm long is 171.2 mm³); every face maps to its
  feature node for all three kinds; five phrasings parse.
- With real threads, a printed M5 rod screws into the standoff with zero overlap, and collides
  half a pitch out of phase.
- Checks: wall around the hole, slenderness, thread engagement against 1.5 × d, and whether the
  pitch is printable (M3's 0.5 mm pitch fails that check and says to use pilot holes).

Limits: metric sizes M2 to M8; the stud of a pilot-model standoff is a plain cylinder to be
threaded with a die; no knurled or swaged styles.

### Fine-pitch and inch threads (2026-11-10, branch `matthew/threads`, task A2)

The threaded-fastener template (bolt, threaded rod, nut) and the tapped-hole feature now take
28 sizes instead of 12: the ISO coarse series as before, eight ISO fine pitches (M8×1,
M10×1.25, M10×1, M12×1.5, M12×1.25, M16×1.5, M20×1.5, M24×2) and eight Unified inch sizes
(1/4-20, 5/16-18, 3/8-16, 1/2-13 UNC; 1/4-28, 5/16-24, 3/8-24, 1/2-20 UNF). Ask for
"an M8x1 bolt 30 mm long", "M12x1.5x40 bolt" or "a 1/4-20 bolt 1 inch long".

- Tables (`forge/threads.py`), cited where they are defined: ISO 261 for the fine pitches, with
  head and nut sizes of the same diameter's coarse fastener (ISO 8765 / 8673); ASME B1.1 for
  the Unified threads, with hex cap screw heads from ASME B18.2.1 and hex nuts from ASME
  B18.2.2 (1/4 in: 7/16 in across flats, 5/32 in head, 7/32 in nut). The Unified basic profile
  is the same 60° form as ISO 68-1, so the same helical geometry is used.
- Done-criterion "bolt and nut mate with zero interference, positive control collides"
  (`backend/tests/test_threads_fine_inch.py`), for M8×1 and 1/4-20 UNC: the nut moved along
  the thread by a screw motion overlaps the bolt by 0 mm³ at three positions; half a pitch
  out of phase it overlaps by about 10 mm³; a nut of the same diameter but the other pitch
  (M8 coarse on M8×1, 1/4-28 on 1/4-20) overlaps too.
- Thread volumes match the closed form (core cylinder plus the tooth swept along the helix)
  to 1e-4 for M8×1, M12×1.25, 1/4-20 and 3/8-24. The tensile stress area of M8×1 comes out at
  39.2 mm² (coarse M8: 36.6 mm²).
- **A kernel artefact, found and guarded.** With a nut placed on a bolt by a pure translation
  of whole pitches, the two helical seams line up exactly and OpenCascade's boolean returns the
  whole nut as the "overlap" (668.56 mm³ for M8×1, the nut's own volume), which is impossible.
  The assembly interference check now tests every reported overlap (each vertex of the common
  solid must lie in or on both parts) and lists a pair that fails as "could not be checked"
  instead of reporting a false clash. The coarse M8 case that the earlier test used does not
  trigger it.

Limits: the inch sizes use hex cap screw and hex nut proportions only; machine-screw sizes
(#4 to #10), UNEF, pipe threads and left-hand threads are not included. The offline parser
reads fine and inch sizes for fasteners; tapped holes in custom parts accept the new sizes in
the spec, but the parser only reads coarse metric names for them.

### Real-world parts: sheet metal with a DXF flat pattern, snap-fits, a hinge, ISO 286 fits (2026-11-10, branch `matthew/real-parts`, task A5)

Three new templates and a fit lookup, each with its closed-form check. Deterministic
engineering code, not AI.

**Sheet-Metal Bracket** ("a sheet metal bracket from 2 mm aluminium, 40 mm and 30 mm flanges,
50 mm wide, with two M4 holes in each flange").

- Flanges are dimensioned to the outside corner, as on a drawing. The flat blank comes from the
  bend-allowance formulas: BA = θ(R + K·T), OSSB = (R + T)·tan(θ/2), BD = 2·OSSB − BA,
  L = A + B − BD. Worked example in the tests: T = R = 2, K = 0.44, 90°, 40 + 30 mm gives
  BA 4.524, BD 3.476, L 66.524 mm.
- The 3D solid and the formulas check each other: with K = 0.5 bending conserves volume, and
  the bent solid's volume equals flat length × width × thickness to 1e-9 for twelve
  combinations of angle (30° to 120°), thickness and radius. A right-angle bracket's bounding
  box is exactly the two flange lengths.
- **Export → DXF flat pattern**: an R12 DXF with the outline and holes on layer CUT and the
  bend line on layer BEND (`forge/dxf.py`, own writer, no new dependency). The export is
  verified by reading the file back with an independent parser: blank size, hole count, bend
  line position and total cut length must match. The Make tab draws the same pattern.
- Checks: inside radius against thickness, flat flange length against 4 × thickness, hole edge
  to the bend against 2.5 × thickness (common shop guidelines, labelled as rules). No print
  orientation or machining-stock estimate for sheet metal; the BOM says "Laser cut and bend".

**Snap-Fit Clip** ("a snap-fit clip 20 mm long, 2 mm thick and 8 mm wide with a 1.5 mm hook in PETG").

- Beam formulas for a constant rectangular section: strain ε = 3hy/(2L²), deflection force
  P = Ebh³y/(4L³), mating force W = P(μ + tan α)/(1 − μ tan α); the pull-out force with the
  return angle, and "locked" when μ·tan β ≥ 1. Example: ε = 1.125 %, P = 6.30 N, W = 6.69 N.
- The strain is compared with the material's strength ÷ modulus (PETG 2.38 %, PLA 1.43 %),
  which is the cautious end; the check says that guides allow more for a joint assembled once.
  The same clip passes in PETG and warns or fails in PLA as the undercut grows.
- Cross-check against FORGE's own FEA of the built clip (`test_snap_fit.py`): pushing the hook
  with the formula's force deflects the finite-element model by the formula's deflection within
  10 %, and the bending stress on the beam's back face matches M·c/I within 5 %.
- A root-fillet check (R ≥ 0.5 × thickness) and an FEA preset that pushes the hook sideways.

**Butt Hinge (assembly)** ("a hinge 40 mm long with 25 mm leaves, 3 mm thick, 5 knuckles and a 3 mm pin").

- Two leaves with interleaved knuckles and a purchased steel pin; the knuckle radius equals the
  leaf thickness, so the leaves lie flat when open and fold exactly onto each other when shut.
  The opening angle is a parameter (0° to 270°).
- Uses the assembly checks: zero overlap at 0°, 45°, 90°, 135°, 180° and 270°; the pin's
  0.300 mm clearance in both leaves and the 0.3000 mm knuckle gap are measured on the solids.
- Pin-joint estimates: shear capacity (knuckles − 1) × π/4·d² × 0.577·σ_y, and the bearing
  stress that puts on the weaker leaf, with a warning when the plastic knuckles give way before
  the steel pin does (they do, in PETG).

**ISO 286 fits** (Analysis tab → *Shaft and hole fits*, `POST /api/fits`, `forge/fits.py`).

- Type "25 H7/g6": both sets of limits, the clearance or interference range, the kind of fit
  and what it is used for. Tables: IT5 to IT11 and shaft deviations d, e, f, g, h, js, k, m, n,
  p for 1 to 180 mm (hole basis, H holes).
- Checked against the standard's values: 12 tolerance values and 10 complete fits (25 H7/g6:
  +7 to +41 µm clearance; 10 H7/k6: −10 to +14; 40 H7/p6: 1 to 42 µm interference; …).
- It says plainly that every tabulated band is tighter than a desktop printer's ±0.15 mm, so
  the hole must be drilled or reamed, and gives the usual printed clearances instead.

Tests: `test_sheet_metal.py` (21), `test_snap_fit.py` (6), `test_hinge.py` (10), `test_fits.py`
(31), and two browser tests. Screenshots: `docs/screenshots/26-sheet-metal-flat-pattern.png`,
`27-snap-fit.png`, `28-hinge.png`.

Limits: one bend per sheet-metal part, no corner reliefs, hems or multi-bend unfolding, and the
K-factor is an input (it depends on the shop's tooling). The snap-fit is a straight beam of
constant section (no taper, no annular or torsional snaps) and the formula ignores the stress
concentration at the root. The hinge's strength figures are static estimates for a load
across the pin; the motion preview doesn't swing the leaf (set the opening angle instead).
Fits cover hole-basis H holes only; shaft-basis fits and the a, b, c, r, s and looser or
tighter letters are not tabulated.

### Assemblies: measured mates, fastener selection, interference, exploded view (2026-11-10, branch `matthew/assemblies`, task A6)

A new template, **Motor Mount (assembly)**: an L-bracket carrying a NEMA 17 stepper motor, a
rigid coupler and an output shaft, held by four screws that FORGE picks itself. Ask for
"a NEMA 17 motor mount assembly with a 4 mm plate and an 8 mm output shaft 60 mm long".
Deterministic engineering code, not AI.

- **Nothing about the assembly is assumed from the parameters.** After the build,
  `forge/assembly.py` measures the finished B-rep solids with the CAD kernel:
  - *Interference:* every pair of parts is intersected (OpenCascade boolean common) and the
    overlapping volume reported. The default assembly has 9 parts, 36 pairs, zero overlap.
  - *Mates:* each constraint the template declares is measured: the distance and angle between
    two cylinder axes, the exact smallest gap between two parts, the diametral clearance of a
    shaft in its bore. The default assembly has 17 mates and all hold (motor pilot Ø22.000 in
    Ø22.300, shafts 0.150 mm clear in the coupler, 1.000 mm between the shaft ends, every
    screw in line with its tapped hole and seated on the plate).
- **Fastener selection** (`forge/fasteners.py`): ISO 4762 socket head cap screw dimensions,
  ISO 888 lengths, ISO 273 clearance holes, and the ISO 965-1 6g major diameter for the solid.
  For a blind tapped hole it picks the longest standard length that stays inside the thread
  (the NEMA 17 flange is tapped M3 × 4.5 mm deep): a 4 mm plate gets M3×8 (4.0 mm engaged),
  6 mm gets M3×10. The standard lengths are 2 mm apart, so some thicknesses can't reach
  1 × d of engagement (3.2 mm → M3×6, 2.8 mm); the check then warns instead of pretending.
- **A deliberate clash is found, with the right volume.** Setting the screw length to 12 mm by
  hand runs each screw 3.5 mm past the bottom of its tapped hole. The interference check
  reports four overlaps of 24.41 mm³ each, equal to π/4 · 2.98² · 3.5 to six digits, draws them
  in red in the viewport, and the screw-length check fails with "bottoms out".
- **Exploded view:** a slider in the viewport moves each part along its assembly direction.
  **Motion:** the motor shaft, coupler and output shaft turn together in the motion preview.
- **BOM:** purchased parts are listed as such, identical ones are counted together
  (4 × ISO 4762 M3×8), and the motor is one line. The motor is a mounting envelope (NEMA ICS
  16 frame 17: 42.3 mm flange, 31 mm bolt square, Ø22 × 2 pilot, Ø5 shaft), so it has no mass
  in the analysis and is left out of the totals; its body and shaft lengths are parameters
  because they differ by model.
- **FEA preset:** the mount is bolted down through its foot holes and the motor's weight hangs
  on the four screw holes.
- The interference check also runs on the existing multi-part templates: the gear pair
  (teeth mesh with zero overlap; a test measures the flank gap at 0.094 mm = backlash × cos 20°),
  the enclosure (lid on base) and the belt drive (the two belt-on-pulley pairs are skipped:
  they touch surface to surface, an exact test there takes seconds and reports only noise).

Validation: `backend/tests/test_assembly.py` (20 tests) and one browser test. The overlap check adds
0.06 s to a motor-mount build (0.55 s in all), 0.25 s to a spur gear pair (2.1 s) and 0.5 s to a
helical one with a 20° helix (6.0 s) on an Apple M1 (one run, wall-clock). Screenshots: `docs/screenshots/23-assembly-mates.png`,
`24-assembly-exploded.png`, `25-assembly-clash.png`.

Limits: one assembly template; mates are declared by the template, not created by the user;
threads are cylinders at their major diameter (ISO 6410 convention), so thread engagement is
checked as a length, not as modelled contact; no bolt preload or joint stiffness; only
NEMA 17 (the parser says so if another frame is asked for); the exploded view is a display,
not an animation of the assembly order.

### FEA depth: vibration modes and load cases (2026-11-10, branch `matthew/fea-depth`, task A4)

Two additions to the FEA tab's Analyse mode. Both are deterministic engineering code, not AI.

**Vibration** (FEA → Analyse → Vibration). Pick the fixed faces (or none: the part is then free
in space), press *Find natural frequencies*. FORGE returns the six lowest natural frequencies,
which directions each mode moves in, and the effective modal mass per direction; the picked
mode is animated on the part. `fea.modal(spec, setup)`, `POST /api/fea/modal`.

- Method: the static analysis's quadratic-tetrahedron stiffness matrix plus the consistent mass
  matrix, K φ = ω² M φ, solved by shift-invert Lanczos (`scipy.sparse.linalg.eigsh`) on a
  sparse factorisation. With nothing held, a small negative shift keeps the matrix positive
  definite and the six rigid-body modes are dropped.
- Validation (`backend/tests/test_fea_depth.py`), 120 × 6 × 4 mm PLA beam against
  Euler–Bernoulli theory:

  | Case | FORGE | Theory | Error |
  |---|---|---|---|
  | Clamped–free, 1st bending (thin direction) | 75.66 Hz | 75.39 Hz | +0.36 % |
  | Clamped–free, 1st bending (wide direction) | 113.26 Hz | 113.08 Hz | +0.15 % |
  | Clamped–free, 2nd bending (thin direction) | 471.90 Hz | 472.45 Hz | −0.12 % |
  | Free–free, 1st bending (thin direction) | 477.9 Hz | 479.71 Hz | −0.38 % |
  | Free–free, 1st bending (wide direction) | 713.2 Hz | 719.57 Hz | −0.89 % |

  Effective modal mass of the cantilever's first and second bending modes: 61.2 % and 18.8 % of
  the beam's mass (closed form: 61.3 % and 18.8 %). The free–free modes carry no net momentum
  (effective mass below 1e-8). The frequency ratio between aluminium and PLA follows
  √(E/ρ) within 0.5 %. The done-criterion was 2 % of beam theory.
- Mesh: the frequency analysis uses its own, coarser mesh levels, because the eigen-solve needs
  a sparse factorisation whose cost grows roughly with the square of the mesh size. An
  AMG-preconditioned iterative eigen-solve was measured at 40–120 s where this takes 1–13 s
  (not regenerated: the iterative solver is not in the code any more).
  The price, measured on the default bracket: the normal level reads 2 % above the fine level
  and 3 % above the static analysis's fine mesh (447 Hz against 438 Hz and 433 Hz). On the
  slender beam all three levels are within 0.5 % of theory (+0.34 % to +0.42 %).
- Run times at the normal level on an Apple M1 (mesh + solve, one run, wall-clock): bracket 3 s,
  mounting plate 1 s, bearing housing 1 s, enclosure 6 s, wheel 2 s, timing pulley 13 s, shaft
  coupler 7.5 s, spur gear 25 s (60,780 unknowns; the limit is 75,000).

**Load cases with an envelope** (FEA → Analyse → Stress and deflection → *Add a load case*).
Up to three more loads on the same faces, each analysed on its own on the same mesh and
supports. The result lists every case, marks the governing one (lowest safety factor), and adds
an envelope: the highest stress of any case at each point. Click a row to show that case, or
the envelope, on the part. `run_fea` takes `setup["cases"]` (up to 8, any faces per case in the
API); without `cases` its result is unchanged.

- The stiffness matrix and its multigrid preconditioner are built once: two cases on the bracket
  take 6.5 s of solving against 3.9 s for one (one run, wall-clock).
- Validation (`test_fea_depth.py`): each case equals its own single-case run to 1e-6; halving a
  load halves its stress exactly; both loads applied at once displace every surface point by
  the sum of the two cases (to 1e-4); the envelope field is the per-point maximum; the envelope
  safety factor is never above any case's.
- Self-weight, when ticked, acts in every case. The PDF report and the stored run use the
  governing case and say which it was.

Limits: undamped, linear, ideal (fully fixed) supports, solid isotropic material — a printed
part with infill is less stiff, so real frequencies are lower. No pin, hinge or sliding
supports yet (roadmap idea 9 mentions them; they were not in A4's done-criterion). Cases are
not combined with factors (no "1.2 × A + 1.6 × B"); they are analysed separately. The vibration
result is not in the PDF report. Screenshots: `docs/screenshots/21-fea-load-cases.png`,
`22-vibration-modes.png`.

### Generative Design Studio (2026-11-10, branch `matthew/generative-design`)

Pick the faces that are bolted down and the faces that carry the load, set a mass target, press
**Generate**. A 3D topology optimiser carves the part into the lightest shape that still carries
the load, and you watch the material dissolve. FORGE turns the result into a watertight,
printable mesh and then **checks it with a different solver**: its existing, separately
validated finite-element analysis. Mass saved, stress, safety factor, deflection and stiffness are reported next
to the original part's under the same load.

It is deterministic engineering code: an optimiser, a mesher and a solver. **None of it is AI**
and it needs no API key.

#### How to use it

1. Open or create a part (the L-bracket is a good first one).
2. **FEA** tab → **Generative design**.
3. **Suggest** fills in sensible fixed and loaded faces (or pick them in the viewport, exactly
   as in the FEA mode: the two modes share one set-up). Set the force.
4. Set the **mass target** (grams and % of the original), the **minimum member** size, the
   **design space** and the **resolution**:
   - *Part*: material is only removed from the part as it is.
   - *Box*: material may also grow anywhere in the part's bounding box. Bolt holes stay
     clear, with room for a bolt head. This is where the organic shapes come from.
   - *Draft* 8k voxels (the default), *Fast* 30k, *High* 120k: about ½ min, 1½ min and 3–5 min on an M1.
   - *Add a load case* (optional, up to three more): another force on the same faces that the
     part must also carry on its own, for example a sideways knock. The optimiser designs for
     all cases together; each is verified and the result lists them, marking the one that governs.
   - *Mirror symmetry* (optional): if the part, its supports and its load are mirror images
     across a mid-plane, only half is optimised (about twice as fast, exactly symmetric result).
     An asymmetric request is refused with the reason.
   - *Print without supports* (optional): choose the direction the layers stack in and the
     optimiser obeys the 45° overhang rule, so every voxel rests on material below it.
5. **Generate**. The panel shows the phase, the iteration and a live chart; the viewport shows
   the shape forming inside a ghost of the original. **Cancel** stops the run on the server.
6. The result card shows the verified numbers. Switch between *original*, *before + after* and
   *generated*, tick *stress* for the verification stress map, and download **STL** or **3MF**.

From code: `forge.topopt.pipeline.run(spec, setup, options, on_event)`;
over HTTP: `POST /api/generative/stream` (NDJSON), `GET /api/generative/{job}/export.stl|3mf`.

#### What is in it

| Piece | File | What it does |
|---|---|---|
| Optimiser | `topopt/solver.py` | 3D SIMP on a voxel grid: H8 elements, density filter, Heaviside projection with β-continuation, optimality-criteria update, keep and keep-out regions, several load cases, live events, cancellation |
| Linear solver | `topopt/multigrid.py` | CG preconditioned by a geometric multigrid with exact, element-wise Galerkin coarse operators |
| Part → problem | `topopt/problem.py` | Voxelises the B-rep, maps the FEA set-up's faces to grid nodes, keeps material around supports, loads and holes |
| Print rule | `topopt/amfilter.py` | Langelaar's overhang filter inside the optimisation (optional): designs that print along a chosen axis without supports |
| Field → mesh | `topopt/reconstruct.py` | Removes and reports unconnected islands, marching cubes, Taubin smoothing, exact original faces and bores, mesh checks, STL/3MF |
| Verification | `topopt/verify.py` | gmsh tet mesh of the result, supports and loads mapped by geometry, the P2 FEA from `fea.py`, comparison with the original part |
| Pipeline + API | `topopt/pipeline.py`, `routes/generative.py`, `worker.py` | The streamed run, downloads, one run per workspace, cancellation |
| UI | `components/Generative.tsx`, `store/generative.ts` | The Generative design mode of the FEA tab |

#### Validation (all in the test suite unless a file is named)

| Check | Result |
|---|---|
| Element: symmetric, positive semi-definite, exactly 6 rigid-body modes; patch test | passes for ν = 0, 0.3, 0.45; uniform-strain energy exact to 1e-10 |
| Solid voxel cantilever vs Timoshenko beam theory (100×10×10 mm, PLA) | −5.3 %, −3.1 %, −2.2 % with 4, 6, 8 voxels through the depth (−1.6 % with 12): converges from the stiff side |
| Voxel solver vs FORGE's quadratic-tetrahedron FEA, same box | 11.267 mm vs 11.424 mm: −1.4 % |
| Analytic sensitivities vs central finite differences, through filter and projection | relative error < 1e-4 |
| Multigrid coarse operators vs the Galerkin product PᵀKP | equal to 1e-12 or better on every level, on random domains with rollers |
| Direct, multigrid and pyamg solvers on the same problem | agree to 1e-6 |
| Volume constraint | within 1e-7 of the target |
| MBB beam mirror symmetry | 2.2e-5 with the iterative solver, 3.5e-10 with the direct one |
| Optimised vs the same material spread uniformly | compliance × 0.13 (MBB), × 0.07 (cantilever) |
| Voxelised volume of the default bracket vs its exact B-rep | +0.05 % |
| Voxel inside/outside vs OpenCascade's solid classifier | 300 random points, at most 1 differs |
| Reconstructing an untouched solid part | volume within 1 % of the B-rep; Ø8 bore within 0.02 mm of the true cylinder |
| Reconstructed meshes | watertight, consistently oriented, one shell, volume within 3 % of the voxels; STL and 3MF read back identical |
| Verified deflection vs the optimiser's own prediction (cantilever, 50 % mass) | −5.3 % (limit 15 %); the 0/1 voxel model agrees too |
| Verified mass | mesh volume × density, exactly |
| Overhang filter: gradient vs finite differences (four of the six print directions), and through the optimiser (two) | relative error < 1e-5 (filter), < 2e-4 (compliance) |
| Symmetry: half model vs full model, solid beam | compliance and deflection equal to 0.2 % |
| Symmetry: optimised half run vs full run (beam, 9k voxels) | mass 10.72 vs 10.72 g, verified deflection 0.0823 vs 0.0817 mm; optimiser 9.9 s vs 21.1 s |
| MMA update vs OC, MBB beam 72×12×24 (`docs/evidence/generative/mma-vs-oc.md`) | compliance 2.762 vs 2.805, both at volume 0.30000; 86 vs 99 iterations; 40.9 s vs 43.0 s. OC stays the default |
| Overhang rule on an optimised cantilever | 102 of 824 solid voxels unsupported without the rule, **0** with it; compliance 19.26 vs 19.11 N·mm |
| Run time on an Apple M1 (`docs/evidence/generative/benchmarks.json`) | optimiser alone: 12k voxels 22 s, 64k voxels 129 s |

#### Hero demos (high resolution, fine verification mesh; `docs/evidence/generative/`)

All numbers are from `docs/evidence/generative/results.json` (written by
`backend/scripts/generative_evidence.py`; first run at commit `1311bce`, reproduced digit for digit
at `8bc4cb6` after all later changes). "Verified" means the
independent P2-tet FEA of the generated mesh, next to the same FEA of the original part.

| Demo | Mass | Verified safety factor (p99) | Verified max deflection | Stiffness | Run |
|---|---|---|---|---|---|
| L-bracket, 5 kg on the shelf, bounding box | 11.08 → 6.65 g (−40.0 %) | 5.34 → 21.73 | 1.215 → 0.05453 mm | × 22.3 | 98,838 voxels, 260 s |
| Same, material removed from the part only | 11.08 → 6.42 g (−42.0 %) | 5.34 → 3.77 | 1.215 → 1.405 mm | × 0.864 | 71,680 voxels, 176 s |
| L-bracket, 5 kg on the tip, bounding box | 11.08 → 6.65 g (−39.9 %) | 2.93 → 15.20 | 2.551 → 0.0808 mm | × 31.6 | 98,838 voxels, 256 s |
| NEMA 17 motor-mount plate | 26.73 → 13.36 g (−50.0 %) | 144.40 → 114.59 | 0.003317 → 0.004503 mm | × 0.737 | 127,764 voxels, 316 s |

- MBB beam (solver validation, 96,000 voxels): 100 iterations in 154 s; compliance
  0.061 × the same material spread uniformly.
- The optimiser's own prediction of the deflection against the independent FEA: -11.9 % (bracket, box),
  -2.2 % (bracket, part), -9.6 % (tip load), -0.3 % (plate).
- The honest cases are in the table too: removing material from the bracket *as it is* saves 42 % of the
  mass but costs strength (safety factor 5.34 → 3.77) and stiffness (× 0.86); the big
  gains come from letting the shape grow into the bounding box. The plate trades 50 % of its mass for
  26 % of its stiffness.
- A physical test is planned, not done: `docs/evidence/generative/print-test-plan.md`.

## Known limits

Generative design:

- **Linear elastic, isotropic, small deflections**, the same assumptions as the FEA tab.
  FDM prints are weaker across layers; nothing here models that.
- **Stiffness-driven; stress is only limited on request, and approximately.** The optimiser
  minimises compliance for a given mass. It can leave a stress concentration; the verified
  safety factor is the check. If it is too low, turn on "Limit stress", raise the mass target or
  raise the minimum member size. "Limit stress" (2026-11-11, `streams/c-hard-problems-log.md`)
  limits a p-norm of the voxel model's stresses scaled to their 99th percentile, in the last two
  β stages: not the peak, not a guarantee, and a target can be out of reach at a low mass.
- **Load cases** share the first load's faces in the UI (the API accepts other faces per case)
  and are weighted equally. If the tet mesher fails and the voxel fallback is used, only the
  first case is checked, and the result says so.
- **Ideal supports.** A fixed face is fully fixed. One fully fixed bolt hole can carry a moment
  on its own, so the optimiser may leave a second bolt hole unconnected. It is then removed as
  an island and the result says which hole was lost.
- **Self-weight is not supported** in generative runs (the request is refused with the reason).
- **Sealed internal voids are filled** (and reported): the result is always one closed shell.
  The filled material counts, so such a result is heavier than the target.
- **Holes are round bores open at both ends.** Material is kept around them and they are re-cut
  exactly. Blind recesses and pockets are ordinary surfaces, not holes.
- **Mesh output, not B-rep.** STL and 3MF only. No STEP and no parameters: a generated part
  can't be edited afterwards, only regenerated.
- **Voxel resolution.** New free-form surfaces follow the voxels to about half a voxel. Faces
  shared with the original part and round bores are exact. The straight middle of a *slotted*
  hole is not kept clear when growing into the bounding box.
- **Minimum member size is approximate.** It sets the filter radius; the thinnest wall actually
  produced is measured by ray casting and shown with the result.
- **Print orientation is only considered when you set a print direction.** Then the 45° overhang
  rule holds on the optimised voxels (tested: zero unsupported voxels). It is a voxel rule:
  the smoothed mesh can still show small areas just past the limit, the material kept around
  supports, loads and holes is exempt and may need supports, and the build plate is taken to be
  the first voxel layer of the part's bounding box in that direction. Layer strength is never
  modelled.
- **The stress check only reports.** After verification the result says whether the safety
  factor meets 2, how much of the surface is above the material's strength and where the peak
  is, and suggests a larger minimum member or mass target. Nothing is re-optimised.
- **Verification mesh.** gmsh re-meshes the exported surface when it can. When it can't (it
  times out on plates with many holes) the same design is meshed on coarser cells for the
  check, and the result says so. If that fails too, the check falls back to the voxel model
  and is labelled as weaker evidence.
- **One run per workspace**, and one at a time per server with the default two workers.
  Finished meshes are held in the API process's memory (last 16): a download link dies with a
  server restart.
- Not available on Linux arm64 (no gmsh/pyamg wheels), like the FEA.
