# SLAY HACKS 2026 — submission checklist for FORGE

Every row re-checked against [`HACKATHON_RULES.md`](HACKATHON_RULES.md) and the repository on
**2026-11-27** (brief 04). Matthew submits a complete entry **by Sun Dec 6** (the written rules
say Dec 7); Devpost closes submissions **Fri Dec 25, 2026, 5:00 PM EST** (widget and schedule,
re-read 2026-12-04), and the entry can be edited until then. Text to paste
is in [`DEVPOST.md`](DEVPOST.md); every place that still needs Matthew is marked
**[TODO Matthew: …]** there.

Legend: ✅ done · ⚠️ needs attention · 🔲 only you can do it

## Urgent (found 2026-12-03 on the live Devpost pages; details in `HACKATHON_RULES.md`)

| | Item | What to do |
|---|---|---|
| 🔲 | **Eligibility says "Students only"** (and "above legal age of majority"; companies excluded). A violation of the published eligibility is a disqualification ground (rule 11.5). The overview also welcomes "independent builders", and the forum question about it has no answer. | Confirm you are an enrolled student. If not, email slayyhacks@gmail.com before submitting and ask whether independent builders are eligible. |
| 🔲 | **Deadline: the pages disagree.** Rules: Dec 7, 2026 "at the deadline displayed on the official Devpost submission page". Devpost's widget and schedule: **Dec 25, 2026, 5:00 PM EST**. A manager wrote "DEC 7" in the forum a month ago. | Keep the plan: submit on Dec 6, before any Dec 7 cut-off. You can still edit until Devpost closes submissions (Dec 25, 5:00 PM EST; re-read 2026-12-04: no organiser announcement, no later date). |
| 🔲 | **Devpost's own judging box uses other criteria** (30/30/20/20: Innovation & Creativity, Technical Execution & Complexity, Design & UX, Presentation & Impact, including "Is the project fully deployable and practical for end-users?"). | Nothing to change; the write-up covers both sets. A working website link matters for "deployable". |

## Other hackathons (added 2026-12-04)

FORGE also qualifies for four more Devpost hackathons; dates, requirements and the freeze
(Dec 25, 5:00 PM to Dec 30, 5:00 PM: no merges, no redeploys) are in [`TIMELINE.md`](TIMELINE.md).
None of them changes what SLAY HACKS needs.

| | Item | When (ET) |
|---|---|---|
| 🔲 | **AI OpenBuild:** enter FORGE; add representative AI inputs and outputs, one failure case and how it was tested, and a line that FORGE was built inside its window | Thu Dec 10, 11:45 PM |
| ⚠️ | **A 3:00 cut of the video** for Arbiter (2–3 min max) and GenHacks (≤3 min); the SLAY HACKS cut runs longer | Fri Dec 18 |
| 🔲 | **Arbiter Hacks V1**, General track: public repo, the 3:00 video, the description | Mon Dec 21, 12:00 AM |
| 🔲 | **GenHacks**, track "AI, Agentic Systems, Cybersecurity, and Dev Tools": final text, the 3:00 video, tools and AI listed | Sat Dec 26, 5:00 PM |
| ⚠️ | **Open Agentic Web Challenge:** an agentic page beside the app (built on a branch after brief 07, merged after the freeze), a video under 2 min with you explaining it | Mon Jan 11, 11:00 AM |
| ⚠️ | **Keep the website up** until at least Jan 19 (later if the optional Twilio or PICO entries use it) | |

## Required submission items

| # | Requirement | Status | Where / what's left |
|---|---|---|---|
| 1 | Project name and overview | ✅ | `DEVPOST.md` §1 (now mentions the desktop app and generative design). |
| 2 | Problem, who it's for, how it helps | ✅ | `DEVPOST.md` §2 |
| 3 | AI implementation (models, APIs, how they contribute) | ✅ | `DEVPOST.md` §3, rewritten 2026-12-05 around measured results: the design-brief benchmark (Gemini 3.5 Flash-Lite, free tier: 51 of 55 runs, 29 of 30 on the first attempt, held-out briefs, `docs/evidence/agent/`) and the in-app interpreter on the same model (60 of 62 held-out requests, `docs/evidence/assistant/`). Still says plainly that the **Claude-key path in the app has never run with a real key**. Judges can paste their own key (a free Gemini key works). What keyless judges get is measured too: the offline parser reads 48/59, 48/61 and 53/62 requests completely right on three held-out sets of everyday requests (`docs/evidence/parser/`, 2026-11-28). |
| 4 | Working demo link + access instructions | ✅ | **Website live** at https://34-9-229-137.sslip.io (new VM after the 2026-12-02 break-in; `DEVPOST.md` §4 "Security incident" says so). Deployed `f3adea9` on 2026-12-04 with the hardened containers (unprivileged users, next 15.5.29, Caddy body limit and security headers); checked: `/api/health`, `/api/mcp` (6 tools, a real `build_part`), the redesigned start page. Before submitting: open it logged out and run one request. After a later merge, redeploy with `DEPLOY_VM.md` step 4 **and recreate Caddy**. **Download:** the macOS (Apple Silicon) app is rebuilt on `e62b843` (the redesign) and smoke-tested: 523 MB .dmg in `~/forge-desktop-build/dist/`; publishing it (a GitHub Release) is Matthew's call. Windows/Linux: run Actions → "Desktop app" once (free after the repo is public). |
| 5 | Screenshots | ⚠️ | `docs/screenshots/` (33 images: 32 and 33 show the design review), upload order in `DEVPOST.md` (reordered 2026-12-03: the strongest five first). **All 33 (and `docs/evidence/generative/ui-*.png`) retaken on 2026-12-04 on the UI redesign** (warm graphite, Libre Franklin, plain-text tabs), 21/21 screenshot specs passed; each image looked at. `31-share-page.png` now shows the AR line ("Open this link on an iPhone or iPad … or download it as USDZ"). No image shows MCP yet: a screenshot of the recorded MCP run (or Claude Code during a live run) would show the AI. 18–20 retaken on 2026-12-01 (night) after the thin-wall fix: 20's checks line now reads "no wall under 0.8 mm (every triangle measured) · 24 thin spots given their voxels' thickness", and its result moved slightly (39.9 % lighter, safety factor 21.4). **All 33 retaken on 2026-11-30 (night), on the design-review integration**: images of a design with a warning now show the review strip or card and a count on the Analysis tab (02–05, 08, 11, 15, 16 at step 3/8, 25, 28); the dimension tags stay inside the view (a Z tag that was cut off now shows); 06, 21, 22 and 26 had been taken before newer UI (the toolbar's Share button, the assembly overlap line, the "Sliding faces" row); every other image differs by under 0.4 % of pixels. Each changed image was compared with its old version by eye. History of earlier retakes: 13 and 14 retaken on 2026-11-28 (the chat's load check now answers from the fine mesh); 18–20 retaken on 2026-11-29 (STL/3MF/STEP buttons, the design kept inside the part); 02–05, 07 and 18–20 retaken on 2026-11-30 (the wheel's reply reads "tire groove.", the generative checks line says "no self-intersections"); 02–05, 07 and 10 retaken again on 2026-11-30 (afternoon): Design History shows Compare/Restore, the compare panel reads "(−<0.1 %)" for the wheel's 0.02 mm size change, and the M8 × 30 bolt is meshed in strips (124,720 triangles; its sampled wall and overhang numbers changed with the mesh); every other screenshot's request parses exactly as before (checked against the old parser), so the rest stand. |
| 6 | Source code link + setup docs | ✅ | **Public since 2026-12-04:** https://github.com/fink827/Forge (MIT `LICENSE`), in `DEVPOST.md` §7 and "Try it". README has a "Try it" section at the top (website, download, Docker, from source). CI green on `a3eec4d` (backend tests, frontend typecheck and lint, Docker images build and start). |
| 7 | Demo video, ~2–4 min | 🔲 | Matthew records it with [`demo/recording-guide.md`](demo/recording-guide.md) (all 7 shots walked in the app on 2026-11-27 and working; shot 7b, the AI part, rewritten 2026-12-05 around the benchmark; it has not been walked on camera yet). The rules give no host or visibility; YouTube Unlisted works with Devpost's video field. The old `docs/demo/forge-demo.mp4` (2026-11-07) shows none of the newer features; don't submit it. Send Claude the cut to check against the guide's honesty rules, then upload to YouTube (Unlisted). |
| — | Accurate team information | 🔲 | `DEVPOST.md` → Team: your name, and on Devpost the project's team list (you only). 226 of 227 commits on `main` carry `Co-Authored-By: Claude`: the Team text must say plainly how much Claude Code wrote (rule 11.3: "misrepresentation of project functionality or contributions"). A starting point is there; put it in your own words. |
| — | Third-party licences | ✅ | `NOTICE.md` lists every library, its licence and its source; gmsh 4.15.2's exact source is linked. The Mac app build copies `NOTICE.md` into `FORGE.app/Contents/Resources/` (checked in the 2026-12-04 build); the fonts line names Libre Franklin and Source Code Pro. |

## Optional, before posting

| Item | Status | Notes |
|---|---|---|
| Signed and notarized Mac app | 🔲 | `desktop/build.py --sign … --notary-profile forge-notary` is ready and tested with an ad-hoc signature. Needs your "Developer ID Application" certificate: Xcode refused ("only the Account Holder", although you are), so create it on developer.apple.com with a certificate request from Keychain Access. Without it the app is unsigned: right-click → Open on first launch. |
| Host timing report | ✅ | `docs/evidence/host-timing-defaults.md` (the first run, with the Mac's limits: 3–5× slower) and `docs/evidence/host-timing.md` (with the site's own limits, `docker-compose.prod.yml`). |
| CI on the latest `main` | ⚠️ | Private repo: Matthew reads Actions. Once public, Claude reads it through the GitHub API. |

## Rules that affect what we write

- **Accurate representation (rules 5 and 11.3).** Don't let any text or video imply that Claude
  produced something it didn't. The video says the requests are read by FORGE's offline parser.
  The FEA, measurements and optimiser are deterministic code, and `DEVPOST.md` says so.
  Remove every **[TODO Matthew: …]** before submitting.
- **Meaningful AI (rule 5; judged at 15 %).** Since 2026-12-05 this rests on measurements: a
  model designs parts from written briefs with FORGE's 14 MCP tools and FORGE's deterministic
  checker grades the saved design (51 of 55 runs on 30 held-out briefs, Gemini 3.5 Flash-Lite, free tier),
  and the in-app interpreter read 60 of 62 held-out requests right on the same model. Still
  true and still disclosed in `DEVPOST.md` §3 and §4: the Claude-key path in the app has not
  been run with a real key, each brief was run at most twice, and the briefs are the project's own.
- **Disclose limits and dependencies (rule 7).** `DEVPOST.md` §4: FEA scope, generative-design
  limits (its STEP download is a faceted solid, not smooth NURBS), the newer features' limits, hosting limits (one small VM; download size), external
  dependencies. Keep it current. The website incident is disclosed there in three sentences.
- **Third-party licences (rules 5 and 6).** Listed in `DEVPOST.md` → Credits and licences. MIT for
  FORGE's own code (GPL-compatible). gmsh is GPL-2.0+ and casadi LGPL-3.0+; the Docker image and
  the desktop download include them. `NOTICE.md` names each library, its licence and its source;
  the download does not yet carry gmsh's and casadi's licence texts (see the row above).
- **No credentials or personal data (rule 13).** Checked on 2026-11-27 with `git grep sk-ant-`:
  no keys are tracked (`backend/.env` is ignored). The matches are a fake key in
  `tests/test_public.py`, `sk-ant-...` placeholders in the README and the eval script, the
  Settings field, and the key-format check. The public deployment must stay keyless.
- **Development period (rule 2).** The first commit is 2026-11-07 02:16 −05:00, inside the
  window, which starts November 7.
- **One submission per project (rule 4).**

## Judging criteria → our strongest evidence

These are the rules' criteria. Devpost's own judging box (30/30/20/20) maps onto them:
Innovation & Creativity → the first row; Technical Execution & Complexity → the second ("is the
code functional, well-structured, and robust?": the tests, CI, the evidence scripts); Design &
UX → the last row; Presentation & Impact → the video, the write-up and the impact row ("is the
project fully deployable?": the website, Docker, the desktop app).


| Criterion (weight) | Evidence to point judges at |
|---|---|
| Innovation and originality (25 %) | AI makes decisions, a real B-rep kernel does the geometry; the app repairs its own output and proves each repair; feature→face tracing; "will it hold 5 kg?" answered by real FEA; sizing by simulation; generative design re-checked by a second, independently validated solver. |
| Technical implementation (25 %) | 1217 backend + 47 browser tests on `main` (2026-12-05, with the 14 MCP tools, the benchmark harness and the provider settings: backend 1217/1217 on the Mac and green in CI on Linux; browser 46 passed and 1 skipped, the one that needs a stand-in AI provider); design review: every kept fix confirmed on the rebuilt part (0 failed in a 225-design sweep, `docs/evidence/review/`); every quoted number regenerated by the evidence scripts; random parameter sweeps of every part type; FEA validated against closed-form solutions; verified exports; exact threads and meshing gears; assemblies with measured mates; Docker images built and started in CI; a self-contained desktop app with a smoke test. |
| Real-world impact (20 %) | Printable/machinable parts with verified STEP/STL, drawings and BOM, and a strength check, for people without CAD skills; usable from a link or offline on their own computer. |
| AI integration and responsible use (15 %) | A model as the design engineer through FORGE's 14 MCP tools, measured on held-out briefs and graded by deterministic code (`docs/evidence/agent/`: 51 of 55 runs, Gemini 3.5 Flash-Lite free tier, transcripts unedited); the in-app interpreter measured on the same model (`docs/evidence/assistant/`: 60 of 62); one earlier recorded Claude run (`docs/evidence/mcp/`); structured outputs, validation + bounded repair loop, keyless BYOK design, honest limits, a measured offline parser (held-out test set, numbers it can't place are reported); automation that knows its limits (fixes that change a fit are left to the user; nothing deterministic is called AI). **No real-key run of the Claude path in the app** — disclosed. |
| UX and presentation (15 %) | 2-minute guided demo (ending in a verified generative-design run), video, diffs/versions/compare, one-click fixes with before → after, plain-language answers, one-click desktop app. |
