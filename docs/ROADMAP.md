# FORGE roadmap: 30-day build (2026-11-07 → 2026-12-07)

The hackathon window grew from 7 to 30 days. This is the plan to make FORGE roughly **4× the
project it is today**. Bigger doesn't mean more templates. It means a different kind of product:
from *"type a part, get CAD"* to **an AI engineer that designs, tests and proves a part against
your goal**.

Team split and git workflow: [`TEAM.md`](TEAM.md). Submission rules: [`HACKATHON_RULES.md`](HACKATHON_RULES.md).

## Where we start (day 0)

12 parametric families plus a feature-based custom part; conversational edits with diffs and
versions; verified STEP/STL/3MF/PDF exports; validated linear FEA with self-weight and a
convergence check; a load-driven sizing optimiser that streams its runs live; motion preview;
298 backend + 14 browser tests.

Weak spots against the judging criteria:

| Criterion | Weight | Today |
|---|---|---|
| AI integration and responsible use | 15 % | **Weakest.** Claude only picks a template and its parameters, and has never run with a real key. The demo uses the offline parser. |
| Real-world impact | 20 % | Plausible, but no evidence: no users, no physical part tested. |
| User experience and presentation | 15 % | No live link yet. |
| Innovation, technical | 25 % + 25 % | Strong, but a judge can read FEA plus templates as "a nice CAD tool". |

## Every idea, scored

Scores are 1–5 per judging criterion, weighted by the official weights. Effort is in
person-days. ⚿ means it needs Claude API credits to build and test properly (there is no key yet).

| # | Idea | Innov. 25 % | Tech 25 % | Impact 20 % | AI 15 % | UX 15 % | **Score** | Effort | Risk |
|---|---|---|---|---|---|---|---|---|---|
| 1 | **Design agent** ⚿: give it a goal ("a wall mount for a 2 kg speaker, M4 bolts 60 mm apart, prints in under 2 h"); Claude calls FORGE's own tools (build, measure, FEA, optimise, DFM checks) in a loop, iterates, and shows its reasoning as a timeline | 5 | 5 | 4 | 5 | 4 | **4.65** | 6 | API cost/latency; must cap iterations |
| 2 | **Photo or sketch → CAD** ⚿: Claude vision reads a napkin sketch with dimensions, or a photo of an object with a scale reference; the user confirms the dimensions before anything is built | 4 | 3 | 5 | 5 | 5 | **4.25** | 4 | accuracy, so always confirm dimensions; never silently guess |
| 3 | **Generative design (topology optimisation)**: SIMP density optimisation on our FEA: design space + keep-out regions + loads → an organic, lighter shape; smoothed STL out | 5 | 5 | 4 | 2 | 5 | **4.35** | 6 | the output is a mesh, not B-rep (say so); runtime |
| 4 | **Assemblies**: multi-part designs with mates, automatic fastener selection, cross-part interference check, exploded view, assembly BOM (e.g. a hinged phone stand, a motor mount + coupler + shaft) | 4 | 5 | 4 | 3 | 4 | **4.10** | 7 | engine changes; scope creep |
| 5 | **STEP import → design around it**: import a part, recognise its holes/faces, design a mount/adapter that fits it | 4 | 4 | 5 | 3 | 3 | **3.90** | 6 | high: feature recognition. **Stretch.** |
| 6 | **AI design review** ⚿: Claude reads the measured report (DFM, walls, FEA, overhangs) and writes a reviewer's critique with prioritised, **one-click** fixes | 3 | 3 | 4 | 5 | 4 | **3.65** | 2 | low |
| 7 | **Physical validation**: print the sized bracket, hang weights until it fails, compare with the FEA prediction; photos and data in the video | 3 | 4 | 5 | 1 | 5 | **3.65** | 2 + a printer | needs a printer; the result may disagree, so report it honestly either way |
| 8 | **Requirements → verification report** ⚿: Claude turns a brief into numbered requirements; each is linked to the measured check that proves it (traceability matrix in the PDF) | 4 | 3 | 4 | 4 | 3 | **3.60** | 3 | low |
| 9 | **FEA depth**: natural frequencies (modal), several load cases with an envelope, pin/hinge supports | 3 | 5 | 4 | 1 | 3 | **3.40** | 4 | low (validate each vs. closed form) |
| 10 | **Part library + manufacturing**: hinges, snap-fit clips, standoffs, pipe clamps, knobs, cable clips; sheet-metal bracket with DXF flat pattern; fine/imperial threads; ISO 286 fit advisor | 2 | 4 | 5 | 2 | 3 | **3.25** | 8 | low; parallelises well |
| 11 | **Live hosted demo + recorded agent replays** (real runs, clearly labelled as recordings, so judges without a key still see the AI) | 2 | 3 | 4 | 3 | 5 | **3.25** | 3 | x86-64 host for FEA |
| 12 | **Share link + AR view** (GLB/USDZ; open the part on a phone in AR) | 3 | 3 | 4 | 1 | 5 | **3.20** | 2 | low |
| 13 | **User testing** with 5 makers/students: tasks, timings, quotes | 2 | 1 | 5 | 2 | 4 | **2.65** | 2 | finding people |
| 14 | Voice input (browser speech recognition) | 2 | 1 | 3 | 2 | 4 | **2.25** | 0.5 | low |

**Cut** (not worth the days): a 2D constraint sketcher (we'd be rebuilding Onshape badly),
accounts/logins (privacy cost, no judging value), local LLMs (dilutes the AI story), slicer
integration (heavy native dependencies; our own print estimate exists), thermal analysis, CAM
toolpaths.

**The headline for judges:** #1 + #2 + #3 make the AI story ("describe a goal or show a
sketch; the agent designs, simulates, generatively optimises and proves it"). #4 and #10 make it
real-world. #7 and #13 are the evidence. #11 makes it judgeable.

## Why this is 4× the project

| | Day 0 | Day 30 target |
|---|---|---|
| What the AI does | Fills in a template's parameters | Plans and iterates a design with tools; reads sketches/photos; reviews designs; writes requirements and verifies them |
| Geometry | 12 single-part families | ~20 families, sheet metal with flat patterns, multi-part assemblies with mates and fasteners, generative (topology-optimised) shapes |
| Analysis | Linear static, one load case | + modal frequencies, load-case envelopes, pin supports, topology optimisation |
| Proof | Closed-form tests | + a physical load test vs. prediction, a Claude eval with real numbers, user-test results |
| Access | Local only | Hosted live demo, share links, AR on a phone, replayable agent runs |

## Honesty rules for all of this

- Nothing simulated, nothing canned. Recorded agent runs are shown **as recordings**, labelled.
- Every new engineering number gets a closed-form or physical check before we claim it.
- Generative-design output is a mesh; say so. Vision results always pass through a
  confirm-dimensions step.
- The offline parser never pretends to be the AI. Features that need Claude say so when no key
  is set, instead of degrading silently.

## Who does what

One person, Matthew, working with Claude Code sessions (how parallel sessions stay out of each
other's way: [`TEAM.md`](TEAM.md)). **There is no API key yet**, so the ⚿ ideas are a decision:

- **Without a key:** AI features can be built and tested against the scripted stub, but never
  checked against real Claude, and the demo can't show them working. That is not enough to claim
  them. So without a key, AI work stays small: fix the offline parser (P1) and state plainly that
  the Claude path is untested.
- **With a key** (even a small prepaid amount, used only on Matthew's machine): the first eval
  (P0), then the design agent (P2–P3) with one recorded real run. Budget target: under $0.50 per
  agent run.

Engineering and proof never need a key, so they come first.

## Calendar

The weeks below are the original 30-day plan, kept as written. The SLAY HACKS deadline moved to
**Fri Dec 25, 5:00 PM EST**; the calendar from Dec 4 on, including the other hackathons FORGE is
entering, is [`TIMELINE.md`](TIMELINE.md).

### Week 1 · Nov 8–15 · generative design
- ✅ **The pre-split refactor** (done Nov 8; see TEAM.md): `api.py` into routers, `store.ts` into
  slices, `types.ts` per area, the e2e spec per area, templates parse their own phrases, CI.
- ✅ Push `main` and get CI green on GitHub (green on Nov 11).
- **Generative design (A3)** as an overnight run
  ([brief](briefs/matthew-01-generative-design.md)), then review, fix and merge it.
  *Built Nov 10; merged into `main` Nov 11.*
- Offline-parser false positives (P1); standoff template (A1). *Built Nov 10; merged Nov 11.*

### Week 2 · Nov 16–22 · depth and hosting
- FEA depth: modal + load-case envelope (A4); fine/imperial threads (A2). *Built Nov 10; merged Nov 11.*
- Hosting (P6): build the Docker images for the first time; a public keyless URL.
- **Decide on a key.** With one: the eval (P0), then start the design agent (P2).

### Week 3 · Nov 23–29 · real-world parts (US Thanksgiving is Nov 26: a short week)
- Snap-fits, hinges, sheet metal + DXF, fits (A5); assemblies (A6), scoped to what fits.
  *Built Nov 10, merged Nov 11: one assembly template (motor mount), one bend per sheet-metal part.*
- Start the physical test (#7) early: print the original and the generated bracket and load
  them to failure. Printing and failing parts takes calendar time.
- With a key: agent timeline UI and recorded replays (P3).

### Week 4 · Nov 30–Dec 3 · proof and polish
- User testing (#13) and fixes; physical-test results into README/DEVPOST.
- Share links (P6); voice input (#14) if there's time.
- STEP import (#5), AR, vision (P4) and design review (P5) **only if everything above is done**.
- Thu Dec 3: feature freeze.

### Dec 4–6 · submission
- Record the video (2–4 min): generative design live, the verification FEA, the physical test,
  and the agent only if it really ran.
- New screenshots; DEVPOST sections 1–8 final; the repo made public with a licence; every
  link checked from a logged-out browser; submit.

## Definition of done for any feature

Tests (unit, plus e2e where there's UI) pass; a closed-form or physical check for any engineering
number; README/HANDOFF/DEVPOST notes updated in the stream's file under `docs/streams/`; demoable
in under 30 seconds; limits stated in the UI.
