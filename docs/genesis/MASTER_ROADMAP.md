# FORGE: master roadmap to Dec 7

Builds on `docs/ROADMAP.md` (the 30-day plan and its scoring of every idea). This file orders
what is left by dependency. ✅ done · 🔶 on a branch, not merged · 🔲 not started · ⛔ blocked
on Matthew (a decision, a key, hardware or people).

Critical path: **(merge branches) → hosting decision → host + re-time → eval with a key →
video → Devpost → submit (Sun Dec 6).**

## Phase 0 · Stabilise (now)

| Task | State | Acceptance |
|---|---|---|
| Merge `matthew/gt2-volume`, `matthew/gear-timeouts`, `matthew/genesis` (fast-forwards, in that order) | 🔶 ⛔ | CI green on the tip |
| Confirm CI on `1dd6c02` | ⛔ | Actions page green |

## Phase 1 · Decisions that shape the rest

| Task | State | Notes |
|---|---|---|
| Hosting: x86-64 VM, one API process + Next.js (`DEPLOY.md`) | ⛔ | Decides future risks R2, R3, R6 |
| Licence (GPL-compatible because of gmsh) and making the repo public | ⛔ | Submission requirement 6 |
| A key for the eval (even a small prepaid one) | ⛔ | Submission requirement 3; judging 15 % |
| REVIEW decision 14: the one gear pair over the timeout | ⛔ | Options and a recommendation in `REVIEW.md` |

## Phase 2 · Core completion

| Task | State | Acceptance |
|---|---|---|
| Brief 03 tasks 1–2 (stress limit, convergence evidence) | ✅ | merged, CI green |
| Task 3 exact GT2 volume | 🔶 | `tests/test_volume.py` |
| Task 4 big gear pairs | 🔶 partial | 1 sweep failure left (decision 14) |
| Separate worker pool for long streamed jobs (audit A4) | see work log | A test where a build timeout leaves a streamed job running |
| Multi-bend sheet metal (stretch) | 🔲 | Bend allowance per bend, DXF read back, K = 0.5 volume check |

## Phase 3 · Integration and reliability (needs the host)

| Task | State | Acceptance |
|---|---|---|
| Build the Docker images; deploy keyless | ⛔ | Health shows `fea: true`, `generative: true` |
| Re-time on the host: `sweep_templates.py --older --near`, generative draft run | 🔲 | 0 sweep failures; UI time hints match |
| Run `scripts/eval_claude.py` with a key; fix what it finds | ⛔ | Pass rate recorded in `DEVPOST.md` §3 |

## Phase 4 · Product experience

| Task | State | Acceptance |
|---|---|---|
| Guided demo and start screen lead to generative design | 🔲 | One-click path from the start screen to a verified generative result |
| User testing with 3–5 people (`docs/evidence/user-testing/`) | ⛔ | Protocol exists; needs people |

## Phase 5 · Proof

| Task | State | Acceptance |
|---|---|---|
| Physical test: print original + generated bracket, load to failure (`docs/evidence/generative/print-test-plan.md`) | ⛔ | Measured vs predicted, reported either way |

## Phase 6–7 · Submission (Dec 4–6)

| Task | State | Acceptance |
|---|---|---|
| New video (`docs/demo/video-outline.md`) | 🔲 | 2–4 min; no AI claim unless it really ran |
| Screenshots refreshed (`npm run screenshots`) | 🔲 | Captions match `docs/evidence/` |
| Devpost text final, placeholders removed | 🔲 | `SUBMISSION_CHECKLIST.md` all ✅ |
