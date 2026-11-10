# SLAY HACKS 2026 — submission checklist for FORGE

Checked against [`HACKATHON_RULES.md`](HACKATHON_RULES.md) on 2026-11-07; test counts, screenshot count and the
repository row updated on 2026-11-10 (the rest of this file has not been re-checked since the 7th). Deadline:
**December 7, 2026** (the exact time is on the Devpost submission page). Text to paste is in
[`DEVPOST.md`](DEVPOST.md).

Legend: ✅ done · ⚠️ needs attention · 🔲 only you can do it

## Required submission items

| # | Requirement | Status | Where / what's left |
|---|---|---|---|
| 1 | Project name and overview | ✅ | `DEVPOST.md` §1 |
| 2 | Problem, who it's for, how it helps | ✅ | `DEVPOST.md` §2 |
| 3 | AI implementation (models, APIs, how they contribute) | ⚠️ | `DEVPOST.md` §3. The Claude path is implemented and unit-tested against a mocked API, but **has never run with a real key**. Run `scripts/eval_claude.py` and paste the result. |
| 4 | Working demo link + access instructions | 🔲 | No hosted instance yet (`DEPLOY.md`; use an x86-64 host so FEA works). The video is the accepted fallback. |
| 5 | Screenshots | ⚠️ | `docs/screenshots/` (28 images), upload order in `DEVPOST.md`. Images 18 to 28 are from branches that are not merged yet; their captions are marked as drafts. |
| 6 | Source code link + setup docs | 🔲 | Setup docs are in `README.md`. The repo is on GitHub (`fink827/Forge`, private as of 2026-11-08): make it public or give judges access, and add a LICENSE. Eight feature branches are waiting for review and are not merged into `main` (`docs/streams/a.md`); only `matthew/generative-design` is pushed. |
| 7 | Demo video, ~2–4 min | ⚠️ | `docs/demo/forge-demo.mp4`, 3:20. Watch it once: the take was recorded while the backend was restarted, so the opening minute may be rough. It shows the **offline parser, not Claude**. Consider re-recording the first scene with Claude once you have a key. Upload to YouTube/Vimeo. |
| — | Accurate team information | 🔲 | Fill in the Team section of `DEVPOST.md`; credit every member. |

## Rules that affect what we write

- **Accurate representation (rules 5 and 11.3).** Don't let any text or video imply that Claude
  produced something it didn't. The video's title card says "Offline interpreter (no AI key)".
  Keep that. The FEA, measurements and optimiser are deterministic code, and `DEVPOST.md` says
  so. Remove the bracketed placeholders before submitting.
- **Meaningful AI (rule 5; judged at 15 %).** This is FORGE's weakest point until the Claude path
  has been shown working. Highest-value fix: run the eval with a real key, add its numbers, and
  show one real Claude request in the video or screenshots.
- **Disclose limits and dependencies (rule 7).** Done in `DEVPOST.md` §4. Keep it current.
- **Third-party licences (rules 5 and 6).** Listed in `DEVPOST.md` → Credits and licences. gmsh is
  GPL-2.0+, so a public repo should carry a GPL-compatible licence, or you should state that
  the gmsh-based FEA module is GPL. **The repo has no LICENSE file yet. Choosing one is your
  decision.**
- **No credentials or personal data (rule 13).** Checked: no keys are tracked in git
  (`backend/.env` is ignored, and the only `sk-ant-` string is a fake in a test). The public
  deployment must stay keyless.
- **Development period (rule 2).** The first commit is 2026-11-07 02:16 −05:00, inside the
  window, which starts November 7.
- **One submission per project (rule 4).**

## Judging criteria → our strongest evidence

| Criterion (weight) | Evidence to point judges at |
|---|---|
| Innovation and originality (25 %) | AI makes decisions, a real B-rep kernel does the geometry; feature→face tracing; "will it hold 5 kg?" answered by real FEA; sizing by simulation. |
| Technical implementation (25 %) | 583 backend + 25 browser tests on the unmerged feature branches (298 + 14 on `main`); FEA validated against closed-form solutions; verified exports; exact threads and meshing gears; generative design verified by a second solver; assemblies with measured mates and interference checks. |
| Real-world impact (20 %) | Printable/machinable parts with verified STEP/STL, drawings and BOM, and a strength check, for people without CAD skills. |
| AI integration and responsible use (15 %) | Structured outputs, validation + bounded repair loop, keyless BYOK design, honest limits. **Needs the real-key eval.** |
| UX and presentation (15 %) | 60-second guided demo, captioned video, diffs/versions/compare, plain-language answers. |
