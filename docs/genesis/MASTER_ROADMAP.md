# FORGE: master roadmap to Dec 7

Builds on `docs/ROADMAP.md` (the 30-day plan and its scoring of every idea). This file orders
what is left by dependency. ✅ done · 🔶 on a branch, not merged · 🔲 not started · ⛔ blocked
on Matthew (a decision, a key, hardware or people).

Critical path: **rent the VM + deploy → re-time → eval with a key →
video → Devpost → submit (Sun Dec 6).**

## Phase 0 · Stabilise (now)

| Task | State | Acceptance |
|---|---|---|
| Merge `matthew/gt2-volume`, `matthew/gear-timeouts`, `matthew/genesis` (fast-forwards, in that order) | ✅ | Merged and pushed by Matthew 2026-11-12; CI green on `068675b` |

## Phase 1 · Decisions that shape the rest

| Task | State | Notes |
|---|---|---|
| Hosting: x86-64 VM, one API process + Next.js (`DEPLOY.md`) | ✅ | Decided 2026-11-12: one VM, Docker Compose + Caddy (`DEPLOY_VM.md`) |
| Licence (GPL-compatible because of gmsh) and making the repo public | ✅ licence / ⛔ public | MIT chosen 2026-11-27; Matthew flips the repo to public |
| A key for the eval (even a small prepaid one) | ⛔ | Submission requirement 3; judging 15 % |
| REVIEW decision 14: the one gear pair over the timeout | ✅ | Decided 2026-11-12: leave it; re-time on the host |

## Phase 2 · Core completion

| Task | State | Acceptance |
|---|---|---|
| Brief 03 tasks 1–2 (stress limit, convergence evidence) | ✅ | merged, CI green |
| Task 3 exact GT2 volume | 🔶 | `tests/test_volume.py` |
| Task 4 big gear pairs | ✅ partial, accepted | 1 sweep failure left; decision 14 = leave it |
| Separate worker pool for generative runs (audit A4) | 🔶 | `tests/test_worker_isolation.py` |
| Multi-bend sheet metal (stretch) | 🔲 | Bend allowance per bend, DXF read back, K = 0.5 volume check |

## Phase 3 · Integration and reliability (needs the host)

| Task | State | Acceptance |
|---|---|---|
| Build the Docker images (CI job "Docker images build and start") | ✅ | Green on `2b80a60` (2026-11-12) |
| Rent the VM, deploy keyless (`DEPLOY_VM.md`) | ⛔ | Health shows `fea: true`, `generative: true`, `configured: false` |
| Re-time on the host: `scripts/host_timing.py` | 🔲 | No accepted request over its limit; UI time hints match |
| Run `scripts/eval_claude.py` with a key; fix what it finds | ⛔ | Pass rate recorded in `DEVPOST.md` §3 |

## Phase 4 · Product experience

| Task | State | Acceptance |
|---|---|---|
| Guided demo ends in a verified generative result | 🔶 | `e2e/core.spec.ts` "guided demo" (2.0 min) |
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
