# FORGE: product vision

Confirmed requirements come from `docs/HANDOFF.md` ("the FORGE master prompt" rules),
`docs/ROADMAP.md` and `docs/HACKATHON_RULES.md`. Proposals added in this session are marked
**(proposed)**.

## Identity

- **Purpose (confirmed):** "type a part, get real CAD", growing into "an engineer that designs,
  tests and proves a part against your goal" (`ROADMAP.md`).
- **Users (confirmed):** makers, students and engineers who need a functional printable or
  machinable part and don't have CAD skills or time.
- **Problem:** a bracket, a pulley, a mount takes an hour in CAD and a guess about strength.
- **Value:** a real B-rep part in seconds, with measured mass, strength and printability, and
  exports that were checked before you got them.
- **What makes it different:** the language model decides *what* to build; deterministic,
  validated engineering code builds and checks it. Nothing is faked, every number has a
  closed-form or independent check, and limits are stated where the result is shown.

## Rules that define the product (confirmed, non-negotiable)

No fake functionality or canned demos; the LLM never generates geometry or code; measured vs
estimated vs rule-of-thumb kept separate; no certification claims; unsupported requests are
explained, not faked; deterministic code is never called AI.

## The finished product (for Dec 7)

1. **Describe a part or a goal** in words (and, with a key, in a sketch photo) → a parametric
   B-rep part with its feature tree, measured properties and checks. *(exists; the Claude path
   needs its first real run)*
2. **Ask "will it hold 5 kg?"** → FEA with the load, a safety factor and a stress map;
   "make it lighter" → a sizing optimiser or generative design, each verified by a second
   solver. *(exists)*
3. **Export** STEP/STL/3MF/DXF/PDF with a verification report. *(exists)*
4. **Share** a read-only link. *(exists)*
5. **Proof:** a printed bracket loaded to failure next to the prediction, and a few users'
   results. *(not started; needs a printer and people)*
6. **Hosted, keyless demo** where visitors bring their own key. *(not built)*

### User journey (target)

First visit → the start screen shows four example requests and a "2-minute guided demo" (since 2026-11-12 it ends with generative design) → one click
builds a bracket → the tour runs FEA on it ("holds 5 kg, safety factor 5.3") → generative design
carves it (watch it form; verified by a second solver) → export STL and share a link. Errors are
sentences that say what to change (the sweeps check this). Long jobs show phases and can be
cancelled.

## Proposed enhancements, judged

| Idea | Value | Cost | Verdict |
|---|---|---|---|
| **(proposed)** Lead the guided demo into generative design | High: it's the strongest proof, three clicks deep | Small (UI) | **Done** 2026-11-12: the tour's last step is a real draft run, verified (2 min in all) |
| Design agent loop with Claude (ROADMAP #1) | Very high for judging | Large + a key | Only with a key, and only after the eval |
| Photo/sketch → CAD (ROADMAP #2) | High | Medium + a key | After the agent |
| Multi-bend sheet metal (brief 03 stretch) | Medium | Medium | Nice; after tasks with demo value |
| Separate pool for long jobs (audit A4) | Medium for a public demo | Small | **Done** 2026-11-12 |
| AR view, more templates | Low for judging | Medium | Not before Dec 7 |

## Quality bar (measurable)

- Every engineering number: a closed-form, independent-solver or physical check in tests.
- Random parameter sweeps: 0 failures (accepted sets build; refusals are actionable sentences).
- Backend and browser suites green on Linux CI before every merge.
- Interactive builds under 10 s for default parts; nothing a user can request ends in a timeout
  without a reason.
- Accessibility: keyboard-reachable controls, labelled inputs (e2e uses labels; keep it so).
