# FORGE: master roadmap to Dec 7

Updated 2026-11-30. Builds on `docs/ROADMAP.md` (the 30-day plan and its scoring of every idea)
and `docs/briefs/matthew-04-ship-it.md` (the plan from 2026-11-27). ✅ done · 🔶 in progress ·
🔲 not started · ⛔ waiting on Matthew (an account, a decision, hardware or people).

Critical path: **VM IP → deploy → re-time on the host → video → Devpost → submit (Sun Dec 6).**
Feature freeze **Thu Dec 3**.

## Decisions

| Task | State | Notes |
|---|---|---|
| Hosting: one x86-64 VM, Docker Compose + Caddy | ✅ | Google Cloud free trial (no charge unless upgraded), `docs/DEPLOY_VM.md` |
| Licence | ✅ | MIT (2026-11-27); gmsh stays GPL-2.0+ as a separate dependency |
| Make the repository public | ⛔ | Matthew, in GitHub's settings |
| A key for the Claude eval | ✅ decided: none | Stated plainly in `DEVPOST.md` §3; judges can paste their own |
| REVIEW decision 14 (one gear pair over the timeout) | ✅ | Leave it; re-time on the host |

## Engineering (before the freeze)

| Task | State | Acceptance |
|---|---|---|
| Brief 03: stress limit, convergence evidence, exact GT2 volume, big gear pairs | ✅ | merged; decision 14 for the one pair left |
| Separate worker pool for generative runs (audit A4) | ✅ | `tests/test_worker_isolation.py` |
| Desktop app, macOS arm64 | ✅ | smoke test PASS (now also: SIGTERM stops it with nothing left running), 521 MB, rebuilt 2026-12-01 on `3502a89` (`desktop/README.md`) |
| Offline parser accuracy (three held-out sets) | ✅ | `docs/evidence/parser/`; stopped at diminishing returns |
| Load checks and sizing confirmed on the fine mesh | ✅ | `tests/test_fea.py`, e2e "sizing from plain language" |
| Generative results saved beside the database (audit A8) | ✅ | `tests/test_generative_api.py` |
| Generative STEP (faceted solid), design kept inside the part (exact distance) | ✅ | `tests/test_generative_step.py`, `tests/test_topopt_reconstruct.py` |
| Generative evidence regenerated on that code (incl. convergence), screenshots 18–20 retaken | ✅ | 2026-11-29 |
| Design review with verified fixes (parallel session) | ✅ | 10 patches merged 2026-11-30; `docs/streams/e-design-review.md`, `docs/evidence/review/` |
| Judge's-eye bug hunt (brief 05, parallel) | ✅ | 14 patches merged 2026-11-30; log `docs/streams/d-judge-pass-log.md`; open P1s there |
| Final desktop rebuild and smoke test | ✅ | 2026-12-01 on `3502a89` (clean build, with the design review, the thin-wall fix and every fix to date): smoke PASS (start 16 s, Draft generative 40 s, clean stop by SIGTERM); on `84b230e` the whole backend suite passed on its own trimmed Python 3.12 (1072/1072, 24 min; none of `build.py`'s UNUSED packages was loaded); rebuild again only if code changes before Dec 3 |
| Signed and notarised Mac app | ⛔ | Matthew's Developer ID certificate |
| Windows/Linux desktop builds | ⛔ | "Desktop app" workflow, once the repository is public |

## The website

| Task | State | Acceptance |
|---|---|---|
| Docker images build and start in CI | ✅ | green on `2b80a60` |
| Create the VM and send the IP | ✅ | 2026-12-01, Google Cloud e2-standard-2, 34.9.229.137 (static) |
| Deploy keyless (`DEPLOY_VM.md` steps 3–6) | ✅ | https://34-9-229-137.sslip.io; `/api/health`: `cad` ok, `fea` and `generative` true, `configured` false; guided demo run there |
| Re-time on the host (`host_timing.py`) | ✅ | `docs/evidence/host-timing-defaults.md` (3–5× slower than the Mac) → the site's own limits; `docs/evidence/host-timing.md` |

## Proof and submission (Dec 4–6)

| Task | State | Acceptance |
|---|---|---|
| Video (`docs/demo/recording-guide.md`) | ⛔ | Matthew records by Sat Dec 5; Claude checks it against the honesty rules |
| Physical print and load test | ⛔ | not planned before the deadline; stated as not done |
| User testing | ⛔ | needs people; not claimed |
| Devpost text final, links in, placeholders removed | 🔲 | `SUBMISSION_CHECKLIST.md` all ✅ |
