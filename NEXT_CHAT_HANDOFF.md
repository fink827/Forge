# Next-chat handoff: FORGE (written 2026-11-12, end of the overnight autonomous session)

Conversation title: **PROJECT GENESIS | Complete Audit, Architecture & Autonomous Development**
(continued 2026-11-27 as **FORGE | Ship Plan: Web, Download & Demo**; current plan in
`docs/briefs/matthew-04-ship-it.md`).

Read this first, then `CLAUDE.md`. Everything below was checked in the session that wrote it;
anything not checked says so.

## 0. Update 2026-12-05: brief 07 (an AI model as the design engineer, measured) is done

Read `docs/briefs/matthew-07-design-agent.md` for the design and `docs/evidence/agent/README.md`
for the results and everything odd that happened. In short:

- **On `main` and deployed:** the MCP server has 14 tools (was 6) incl. `check_requirements`;
  the Assistant takes a user's own Gemini, Groq or OpenRouter key besides Anthropic
  (`backend/forge/llm_compat.py`; default Gemini model `gemini-3.5-flash-lite`); the benchmark
  harness (`backend/scripts/agent_bench.py`, `backend/forge/bench/`); 40 briefs committed before
  any run.
- **Measured (2026-12-05, Gemini 3.5 Flash-Lite, Google's free tier):** held-out briefs 51 of 55
  runs (attempt 1: 29 of 30; attempt 2: 22 of 25, cut short by the daily quota); development
  briefs 9 of 10. In-app interpreter on the same model: 60 of 62 held-out requests
  (`docs/evidence/assistant/`). Local Qwen2.5-7B: no design saved in 6 finished runs; stopped.
- **There is now a key on this Mac:** Matthew's free Gemini key, in `backend/.env`
  (git-ignored) as `GEMINI_API_KEY=`. He allowed it for free-tier runs on his own machine only.
  Never print, log, commit or copy it; never put it in CI, the site, a test or a transcript;
  never type it into a browser field (he does that himself). No spending: free tiers only.
  There is still no Anthropic key, and the Claude-key path in the app is still unrun.
- **Free-tier limits met:** `gemini-4-hydrogen` 20 requests a day on this key;
  `gemini-3.5-flash-lite` has a daily limit too (not published per key; it ended the second
  held-out attempt after 25 briefs; it resets at midnight Pacific). `agent_bench.py run` exits 3 on quota and
  resumes with the same command.
- **Open, in order:**
  1. Re-measure after the tool fix. Attempt 2's two new failures were the model writing
     `part_type` where a spec has `template`; the MCP tools accept that since `9713596`. All
     transcripts in `docs/evidence/agent/` predate the fix. Run the held-out set again under a
     **new label** (`--label "gemini-3.5-flash-lite@generativelanguage.googleapis.com+spec-alias"`)
     so the before and after stay apart, say in the evidence README that the fix was made after
     seeing held-out runs, then quote the new number beside the old one, not instead of it.
  2. Matthew's video shots 7b and 7c (`docs/demo/recording-guide.md`). 7c (Gemini key in the
     Settings page) has never been clicked through with a real key; only the HTTP route has.
  3. Brief t17's `bolt_count` requirement is unfair to a square flange (it always has 4 holes).
     The brief is frozen; a second, harder brief set would be the place to do better.
  4. Groq and OpenRouter have never been called with a real key.
- **Gotchas found:** Gemini's thinking models need each tool call's `extra_content` sent back
  (fixed `204b0d2`). CI is faster than the Mac in places: `tests/conftest.py` now clears the
  rate-limit window before every test (`d7c67ec`). A local `llama-server` 7B model at about 13
  tokens/s needs the Mac to itself; stop the backend test suites while it runs. Python's output
  to a redirected log is buffered: read the transcripts for progress, not the log.

## 1. What FORGE is, and where it is going

FORGE turns plain-language part requests into real parametric OpenCascade B-rep CAD, measures
it, checks its strength with validated FEA, can carve it by topology optimisation (re-checked by
an independent FEA), and exports verified STEP/STL/3MF/PDF/DXF. Hackathon entry for SLAY HACKS
2026: **Devpost closes it Fri Dec 25, 5:00 PM EST** (the rules text still says Dec 7, so a
complete entry goes in before then); the calendar, with four more hackathons FORGE is entering,
is `docs/TIMELINE.md`. One developer,
Matthew, plus Claude Code sessions. **Since 2026-12-04 there is one key on this machine, Matthew's free Gemini key in `backend/.env` (section 0); no other may be added.**
Target end state and judging logic: `docs/genesis/PROJECT_VISION.md`, `docs/ROADMAP.md`.

## 2. How Matthew works (must follow)

- **Claude merges and pushes (Matthew's decision, 2026-11-27).** Commit on `matthew/<topic>`
  branches. When a change is ready and the tests for what it touches pass, merge and push it
  yourself, **fast-forward only**:
  `cd "/Users/mfinkelstein/Desktop/Slay Hacks/forge" && git merge-base --is-ancestor main <branch>`
  (must succeed), then `git fetch . <branch>:main`, then `git push origin main`. Stack branches so
  each merge is a fast-forward. **Never** force-push, rewrite history, delete branches, or push
  anything but `main` this way. These exact commands are allowed in
  `.claude/settings.local.json` (git-ignored) so they run without a prompt.
  **After every push, tell Matthew** in a few lines: what went to GitHub (commits, files, what
  changed), the test results, and then the CI result (read it yourself through the GitHub API
  once the repo is public; until then ask him). If CI goes red, fix it on a new branch at once.
- Plain, short language; results not process. When something is his decision, ask one question
  with a recommendation.
- Never fake results; every engineering number gets a closed-form or independent check; docs
  quote only numbers a script regenerates (`docs/evidence/`); never call deterministic code AI;
  never loosen a tolerance or delete an assertion to pass a test.
- Commits end with the Co-Authored-By line from the session's attribution instructions.

## 3. History in brief

- 2026-11-07 → 11-10: templates, FEA, sizing optimiser, generative design, assemblies, sheet
  metal, STEP import, share links, evidence scripts, sweeps (see `docs/streams/a.md`,
  `docs/streams/b-*.md`).
- 2026-11-11: everything merged to `main`; CI made green on Linux.
- 2026-11-11/12 (brief 03, `docs/briefs/matthew-03-hard-problems.md`, log
  `docs/streams/c-hard-problems-log.md`): Task 1 "Limit stress" and Task 2 convergence evidence
  merged and pushed (`main` = `1dd6c02`). Then, autonomously overnight: Task 3, Task 4 (partial),
  the audit, fixes, the tour, and the stretch, on the three branches below, which Matthew merged
  and pushed the same morning.

## 4. Git state

**Update 2026-11-27 (brief 04 session).** `main` = `origin/main` carries: the recording guide
walked in the app (all 7 shots work); the desktop app (`desktop/`: build script, launcher, smoke
test, Mac signing/notarizing, manual "Desktop app" Actions workflow; `backend/forge/static_site.py`;
`FORGE_DESKTOP=1` static export); the submission docs refreshed (`docs/DEVPOST.md` with
**[TODO Matthew: …]** markers only for links and his own words, README "Try it",
`docs/SUBMISSION_CHECKLIST.md`). Backend 746 passed on 945fcc9 (19 min); 749 tests now (3 desktop
tests added, passing). Mac app: 645 MB .dmg, smoke test passes unsigned and ad-hoc signed
(526 MB since 2026-11-28: unused packages trimmed; full backend suite passes on the trimmed Python).
Decisions: Matthew said **yes** to the Google Cloud trial (he creates the VM and sends the IP) and
**yes** to signing (his Developer ID certificate isn't created yet: Xcode said "only the Account
Holder" although he is the holder of his Individual team; website route suggested). Platforms:
Mac first, then Windows/Linux via CI. Publishing (repo public, Release, Devpost) waits until
about Dec 5–6, his call. CI on the latest `main` not yet confirmed (repo private). The plan is
still `docs/briefs/matthew-04-ship-it.md`.

**Update 2026-11-28 (parser accuracy).** Offline parser measured on fresh everyday requests
(`backend/scripts/eval_sets/`: dev, dev2 fixed against; test held out): test set 41/59 → 48/59
held out (`1264e64`) → 49/59 after a CAD fix; `docs/evidence/parser/` (regenerate with
`backend/scripts/parser_evidence.py --before 204af6c --before 1264e64 --show-test --note …`).
The test set's failures are now known, so a new held-out number needs a new set. The parser
reports numbers it can't place ("Not used: …"). Found by the test set: every thread at 8.17 turns
came out of the kernel inside out, so the M12 nut didn't build; fixed in `d513afa` with
closed-form volume tests. Backend 765 passed.
Round 3 (`ff9ed46`): the test set's 8 parsing misses fixed (test now 57/59: the 2 left are
wrong expectations, 16-tooth pinions undercut). A second held-out set, test2 (61 requests,
committed in `a038f67` before the fixes): 46 → 48/61. Round 4 (`e04b865`) fixed test2's misses
(60/61; the 1 left is a correct refusal); held-out test3 (62, committed `73ca414` first) stayed at
53/62. Each round closes the gaps its set exposes; fresh sets land at a steady 80–85 %, so further
parser rounds have diminishing returns.

**Update 2026-11-28 (night).** Round 5 of the parser (test3's misses; test3 62/62, its held-out
score 53/62 stays in the evidence table) and saved generative results (audit A8: kept beside the
database, so download links survive a restart) are on `main` (`671e636`; backend 765, browser 32
passed). A parallel session built the **STEP download for generative results** (a faceted solid:
planar faces, not smooth NURBS; `backend/forge/topopt/to_step.py`, `docs/evidence/generative/step.md`);
its six commits were applied with `git am -3` on `matthew/step-on-main`. On top of them: the STEP
file is built once per result and kept beside it; the **fin fix** that session found (a 0.05 mm
sheet of a generated design stood up to 0.8 mm out below the bracket's base on the default draft
grid: the limit to the original part used the nearest surface sample's plane, which past a sharp
edge belongs to the other face; now an exact signed distance, `PartSurface` in `reconstruct.py`,
with `checks.outside_part_mm` shown in the panel); and a **sampler fix** (`sample_faces` left half
of a long thin triangle without points for one corner order; it spreads supports and loads onto
the grid). All of it is on `main` (`3cf1ecf`; backend 789 passed; browser 32 passed: 29 in the
full run, and the 3 generative ones on a re-run after they timed out while macOS file sync loaded
the machine). CI on `3cf1ecf` not yet confirmed (repo private).
`host_timing.py` now also times the sizing run and the STEP download (first and kept); checked
against the local server on 2026-11-29: all rows ok, sizing 59 s, STEP 3.6 s then 0.0 s.

**Update 2026-11-29 (evening).** `docs/evidence/generative/` regenerated on the fin and sampler
fixes (commit `6c39f97`; all 8 runs, about 45 min), then `step.md` (4 brackets: one valid closed
solid each, 5.8–6.3 MB, within 0.13 mm of the mesh). Quoted numbers updated: default bracket
safety factor 5.3 → 21.6 (was 21.7); part-only with "Limit stress": 3.79 → 3.95 and peak stress
96 → 58 MPa (was 137 → 56: the part-only design itself changed, thinnest wall 0.52 → 0.80 mm);
optimiser vs independent FEA deflection within 12.1 % (was 12 %); MBB 140 s (was 155 s).
`test_generative_step.py` now reads the evidence mesh's triangle count from `results.json`.
Screenshots 18–20 retaken. `docs/genesis/` state docs rewritten for today. The merged STEP
worktree is removed (its branch stays). **A parallel chat is running brief 05**
(`docs/briefs/matthew-05-judge-pass.md`: a judge's-eye bug hunt in `~/forge-wt-judge`, branch
`matthew/judge-pass` from `6c39f97`, patches back by Wed Dec 2): when its RETURN BRIEF arrives,
`git am -3` the patches on a branch from `main`, run both suites, apply its doc text, push.
`convergence.md` was regenerated on `148a1b4` (finished 23:19, 5 demos, 88 min): running on
past the cap still lowers the deflection of every design (hero safety factor 21.60 → 23.65,
deflection −8.2 %; two safety factors move by under −1 %), so the quoted stiffness stays on
the low side; note added to
`docs/streams/c-hard-problems-log.md` Task 2.

**Update 2026-11-30.** Brief 05's 14 patches (judge's-eye pass; log
`docs/streams/d-judge-pass-log.md`, 76 rows) applied with `git am -3` on `83054ba`, cleanly:
the wheel's "Round the outer edges" now rounds the rim (it rounded the hub); "without a lid /
groove / slots" is read as "no"; eight everyday requests fixed (30-tooth gear, inch phrases,
"2x bigger", …); "thicker / wider / longer" on seven more part types; removing the lid takes
its vents along; generative surfaces are tested for self-intersection in their 32-bit
coordinates and repaired locally (the enclosure at Draft had 46 crossings while reporting
"watertight"), a refused STEP says why; a job killed by another job's timeout is run again
instead of failing with "CAD worker crashed"; inch display; bolt chips 40 mm and M6. Reviewed
here: a surface without crossings comes out bit-identical, and the crossing test costs under
2 s on the evidence meshes (82,000–148,000 triangles, 0 crossings), so the evidence needs no
regeneration. Backend **844 passed** (25.8 min), browser **37 passed** (17.6 min, one run).
Brief's doc text applied (Devpost §4 generative, threads and hosting limits; HANDOFF; test
counts everywhere). Screenshots 02–05, 07 and 18–20 retaken (reply "…, tire groove."; checks
line "no self-intersections"). **Not fixed, measured here:** an M8 × 50 bolt takes 45–48 s
because OpenCascade's mesher makes 711,000 triangles of 40 M8 turns (335,000 at 45 mm,
461,000 at 55 mm). Forcing the sweep's B-spline degree changes nothing; the Delabella
algorithm is 15 % faster; a 0.2 rad mesher angle cuts it to 8 s but puts every bolt's mesh
volume error at 0.8–1.5 %, over the 0.5 % "Tessellation fidelity" line, so not taken.
`host_timing.py` now times this bolt on the host; raise `FORGE_CAD_TIMEOUT` there if needed.
The brief's other open P1s (paper-thin generative walls on thin-walled parts; streamed sizing
and convergence runs not re-run after another job's timeout) are stated in `DEVPOST.md` §4.
Then the Mac app was rebuilt on `a442b90` (`~/forge-desktop-build/dist/FORGE-1.0.0-macos-arm64.dmg`,
518 MB; 1,489 MB installed): smoke test PASS (start 17 s on the first launch after the build,
Draft generative 38 s), and the whole backend suite passed on the app's own Python 3.12, 844 of
844 (22 min), with none of the 27 trimmed packages loaded by any of the 43 test processes.
Rebuild again only if code changes before the freeze. Orphaned worker processes from earlier
bundled-Python runs (parent PID 1, up to 2.6 days old) were stopped.

**Update 2026-11-30 (afternoon, the brief 06 session).** State checked as brief 06 section 3
said. Pushed: `84e692b` (VM runbook: while the repo is private the code goes to the VM from the
Mac with `git archive` over SSH, no deploy key; the Mac's SSH key `forge-vm` already exists) and
`08e04dc` (an unused `numpy` import in `tests/test_judge_pass.py`, from brief 05's patches, made
`pyflakes forge scripts tests` exit 1, so CI's backend lint step has failed on every push since the
brief 05 integration; fixed). Then, on `matthew/thread-mesh-split`:
**long threads are meshed in strips** (`Component.mesh_splits` set by the bolt, rod, standoff and
tapped-hole templates through `threads.mesh_splits`: one strip per two turns from 12 turns;
`engine.split_for_mesh` cuts a copy with `ShapeUpgrade_ShapeDivideArea` and traces each piece back
to its face through the reshape history; the viewer mesh and the STL/3MF are made from the copy,
the STEP and every measurement from the solid). Measured: M8 × 50 bolt 35–43 s → 8.0 s in one
process (mesher 23.1 → 2.7 s, checks 9.8 → 2.8 s), 11–18 s from a fresh process at load average
9–17 (an iOS simulator was running); cold STL 73.6 → 8.0 s; M10 × 30 13 s, M8 × 30 5.5 s,
1/4-20 × 1" 6.2 s, M3 rod at 52 turns 11.7 s (fresh processes, same load). Same faces, features,
areas, volume, bounding box (≤ 2.4e-6 mm); mesh volume error 0.58 → 0.49 % on the M8 × 50; the
uncut thread mesh's area had read 13–67 % high (cut 4–8 %, 4× finer 2–3 %), inflating overhang
areas (M8 × 50 standing 1389 mm² uncut, 772 cut, 760 fine), so sampled numbers on threaded parts
change (screenshot 10 retaken). Also: feet in the offline parser, "a wheel with no groove",
FEA Suggest refuses on threads, Compare/Restore always shown, Export "solid"/"assembly", compare
"(no change)", fit "−15 to 19 µm", chips for motor mount, sheet metal, snap-fit, hinge, standoff
(`docs/streams/d-judge-pass-log.md`, "Fixed afterwards"). The six video sentences parse exactly as
before (compared old vs new interpreter output). Tests: backend **885 passed** (23 min); browser 33
of 37 in one full run (44 min, iCloud sync held the load average at 33), the 4 that timed out (FEA
load cases, three generative runs) passed when re-run on their own (4.4 min). Screenshots 02–05,
07 and 10 retaken. Pushed as `7a8d0f7`, `96eda19`, `68994b0`. Then the Mac app was rebuilt clean
on `68994b0`: 522 MB (the `a442b90` build was 518 MB; a rebuild reusing that build's Python also gave
522, so the 4 MB is not leftover caches; not pinned down), smoke PASS (start 15 s, Draft generative
35 s), and the 140 thread, standoff and follow-up tests pass on its own Python 3.12.
Then `1ec544e`: a named part changes the size the word is about ("make the hub longer" grew the
hub's diameter, "make the gusset thicker" the plate; judge-pass log #68); parser eval sets
unchanged (27/27, 54/54, 46/46, 57/59, 60/61, 62/62); backend 897 passed; browser 36 of 37 in the
full run (iCloud load 24–28), the generative test that timed out passed alone. CI: green on
`08e04dc` and `be172e1` (Matthew read Actions); the red runs before `08e04dc` were the lint error.
Then `80dd7ce`: **quitting the desktop app left its worker processes running** (Cmd-Q, Dock Quit,
logout or SIGTERM; only the Quit button stopped them): measured with a quit Apple Event on the built
app, old launcher 3 processes left, new launcher none. Ten such leftovers from today's smoke tests
were found and stopped. The launcher now routes `::tk::mac::Quit` and SIGTERM/SIGHUP through the
clean stop, and the smoke test stops the app with SIGTERM and fails on leftovers (control: the old
launcher fails it). Clean build of `80dd7ce`: 524 MB (clean builds of near-identical code measured
518–524 MB, so the docs say about 520), smoke PASS (start 16 s, Draft generative 48 s). Docs: `d0d0aea`.
Then **board-sized boxes** (judge-pass log #5): "a box for an Arduino Uno" (Nano, Mega 2560, Raspberry Pi
4/5, Zero, Pico; sizes from the makers' pages, `forge.ai.BOARDS`) is sized around the board with 2 mm
clearance and the lid-screw bosses beyond its ends; given sizes win, and then the reply says whether the
board fits. A test builds the box and checks a board-sized slab on its floor touches nothing. Backend
909 tests (full run 907/908 before the last fix; the 592 parser tests after it); parser eval sets
unchanged; browser 36/37 + the streamed convergence test alone. **A parallel Fable session**
(`forge-next-level`, worktree `~/forge-wt-next`, branch `matthew/next-level`, ports 8100/3100) is building
one big feature (suggested: design review with one-click verified fixes); patches + RETURN_BRIEF.md due in
`~/forge-wt-next-patches/` by Wed Dec 2 18:00 ET: integrate with `git am -3`, both suites, app rebuild,
push before the freeze. Restart only your own server by port (`pkill -f "forge.api:app --host 127.0.0.1
--port 8000"`), never the bare `pkill -f "uvicorn forge.api"`, while it runs.

**Update 2026-11-30 (night).** **Measured answers** (judge-pass log #22): a question about the current design ("what is the mass?", "how big is it?", volume, surface area, material, filament) is answered from that design's own build (`forge.ai.measurement_question`, `routes/chat.py` `_measured_answer`), shown as "Measured · OpenCascade B-rep"; no version is added. Edits and other questions ("make it lighter", "Will it hold 5 kg?", "what size bolt do I need?") go where they did before; a question before any design goes to the interpreter. Backend 935/935, browser 37/37 (load average 291 when the browser run ended, with the parallel session running). The Mac app is still the `80dd7ce` build: it lacks the parser changes since and this; rebuild after integrating the parallel session's patches.

**Update 2026-11-30 (late night, branch `matthew/judge-leftovers`).** The judge-pass log's remaining P2s that a judge meets in the first minutes, each with a test that fails on the old code: a refused first request no longer leaves an empty project in the Projects list (#11); a generative result survives a page reload (`GET /api/generative/{id}`, the browser keeps each project's last result with its set-up; #58); the hinge's impossible mass target and the snap-fit's "loaded face didn't survive" now say what is true (#43, #44; the slider goes to 95 %, the API's limit); dimension tags stay whole on a phone (#36). Backend 938/938 (27 min), browser 38/38 (19 min), full runs on `a5f5bf0`. The parallel session finished: 10 patches + `RETURN_BRIEF.md` in `~/forge-wt-next-patches/`; a trial `git am -3` on `a5f5bf0` applied all 10 with no conflict.

**Update 2026-11-30 (integration, branch `matthew/design-review`).** The parallel session's **design review** (`backend/forge/review.py`; every warning gets the exact fix, applied on one click, kept only if the rebuilt part passes it and no other check is worse; fixes that change a fit are left to the user) is in: its 10 patches applied with `git am -3` on `6ed0bc0` with no conflict. Its log: `docs/streams/e-design-review.md`; its numbers: `docs/evidence/review/` (regenerate with `scripts/review_evidence.py`); `docs/HANDOFF.md` → "Design review". It also changed the ray-cast wall check to compare to the micrometre (a wall of exactly 1.2 mm measured 1.1999 and warned). On top: chat "undo that" / "redo" / "thanks!" / "hi" (`forge.ai.chat_command`, `tests/test_chat_commands.py`). Docs from its RETURN_BRIEF §9, with one sentence corrected to what the evidence says; the recording guide has an optional shot 2b (the wheel's print warning fixed), walked in the app. All 33 screenshots retaken (each changed one compared by eye; the checklist's row 5 says what changed); the Make tab is now found by its exact name in every test (shot 26 had failed on suggestion chips containing "Make"). Backend 1072/1072 (24 min), browser 43/43 (22 min), full runs on `1c48075`. Then the Mac app was rebuilt clean on `84b230e`: 518 MB, smoke PASS (start 16 s, Draft generative 39 s, a clean stop by SIGTERM; the app's frontend has the review card, its backend `chat_command`); the whole backend suite passed on its own trimmed Python 3.12 (1072/1072, 24 min; none of `build.py`'s UNUSED packages was loaded).

**Update 2026-11-30 (late, `0e93ed2`).** Judge-pass #67: a request a part type can't carry out gets what the part type says about it ("Only NEMA 17 motors are supported", "the motor mount always includes its coupler", "no gussets" on sheet metal) and "No change made." instead of the general reply (`forge/ai.py`: the clarify branch uses the template's notes); "bend it 45 degrees" works; "undo the fillet" removes it (it used to add one). Parser eval sets unchanged (re-scored; the regenerated README was not kept, as it drops the history columns without `--before`). Backend 1085/1085 (25 min); browser 43/43 (18.5 min, 2026-12-01 morning; an overnight run had timed out 23 tests while the Mac slept on battery, so it was re-run with the Mac awake).

**Update 2026-12-01 (morning).** Pushed `19535ee` (#67 docs, after the browser suite passed 43/43 with the Mac awake) and `dd5ce4d` (judge-pass #52: the generative 3MF carries the STL's own 32-bit coordinates to 9 significant digits, so it reads back as exactly the STL's mesh; `test_topopt_reconstruct`, `test_generative_api`, `test_generative_step` 60 passed). Mac app rebuilt clean on `dd5ce4d`: 522 MB, smoke PASS (start 17 s, Draft generative 40 s). The recording guide was walked again in the app on `dd5ce4d`: shots 1–6 and 2b work as written (shot 4: 40 % lighter, checked by the second solver, about 70 s of optimising); shot 5 now has the Design review card above the overlaps list, noted in the guide. #32 (a wheel's dished recess listed as a Ø55 hole on STEP import): the axis midpoint alone fails when a bore runs along the same axis, so points across the cross-section are used; fixed in the next commit.

**Update 2026-12-01 (late morning).** Pushed `ce083c8` (`host_timing.py` times the design review's "fix all"; a local trial of the whole script: every row ok, the 150:365 gear pair 39.8 s) and `3a66e01` (judge-pass #32: a wheel's dished recess is a ring-shaped recess, not a Ø55 hole). On `3a66e01`: backend 1085/1085 (23 min), browser 43/43 (20 min), Mac app rebuilt clean: smoke PASS (start 15 s, Draft generative 36 s). Its disk image is 533 MB (installed size the same 1,489 MB as the 518 and 522 MB builds: only the compression varies), so the docs now say about 520–530 MB.

**Update 2026-12-01 (evening).** CI was red from `a5f5bf0` on: one test (#44's) relied on a Mac-only mesher measurement; fixed in `d483994` (CI green, Matthew), and the backend CI job may take 60 min (the suite took 36.6 there). Matthew asked for more parallel work, so the parallel session took judge-pass #42 (paper-thin generative walls): 7 patches, applied with `git am -3` on `2e8db79` with no conflict; its log `docs/streams/f-generative-thin-walls.md`, evidence `docs/evidence/generative/thin-walls.md`. Enclosure at Draft: wall under 0.8 mm 561 mm² (thinnest 0.002 mm) → 5.9 mm² (0.59 mm); the Draft enclosure's verified worst-point deflection 0.053 → 1.22 mm (the old flake is now a load-carrying wall); meshing 1.2-2.2× slower; the committed generative evidence predates it (its README says so). Backend 1112/1112 (24 min), browser 43/43 (21 min); screenshots 18-20 retaken. **The website is live** at https://34-9-229-137.sslip.io (Google Cloud e2-standard-2, trial credit; VM user `forge-vm`, static IP `forge-ip` 34.9.229.137). Its first timing run (`docs/evidence/host-timing-defaults.md`) was 3-5× slower than the Mac, so on Matthew's choice the site states its own limits (`docker-compose.prod.yml`: FORGE_CAD_TIMEOUT 90, FORGE_GENERATIVE_RESOLUTIONS draft,fast, measured hints, a 5-minute demo label; `2e8db79`, `/api/health` → `host`).

**Update 2026-12-03 (freeze day).** **MCP server** (`backend/forge/routes/mcp.py`, `/api/mcp`, Streamable HTTP, stateless): six tools (list/describe part types, build_part, check_strength, fix_warnings, save_design → share link); FORGE holds no key, the model runs in the user's Claude. One real run (Claude Sonnet 5.5 via `claude -p --mcp-config … --tools ""`) recorded unedited in `docs/evidence/mcp/agent-run-shelf-bracket.md`. **AR view** (parallel session): verified USDZ export (metres, Y up; `backend/forge/usdz.py`), public share-link USDZ, "View in AR" on the share page for iPhone/iPad; `usdchecker --arkit` passes; placement on a real device untested. Backend 1128/1128; browser 43/44 + the sizing test alone. **The website VM was unreachable from 20:38** (ping, SSH, 443 time out): Matthew to check the Google Cloud console; once up, redeploy `main` (DEPLOY_VM step 4) so MCP and AR are live.

**Update 2026-12-03 (late night): the website was hacked.** Google suspended project `forge-516419` for crypto-mining (Dec 2, 19:10–19:36 PT, a day after our last use). Cause, almost certainly: the frontend's Next.js 15.5.4, vulnerable to unauthenticated remote code execution (GHSA-9qr9-h5gf-34mp / CVE-2025-66478). Matthew deleted the VM and its disk; IAM (only him) and service accounts (no keys) checked clean; appeal submitted 23:00; **project reinstated 23:01**. Fix: next 15.5.29 (`b3756ac`, browser 44/44). Lesson: run `npm audit` and `pip-audit` before every public deploy (a CI check is being added by the security audit session). A fresh VM is needed to bring the site back (same steps; reuse static IP `forge-ip`). Recording guide: a face-cam section (QuickTime camera window floating over the app, ⌘⇧5 with the microphone).

**Update 2026-12-04 (morning): UI redesign in, site redeployed hardened.** Matthew approved the UI redesign hand-back (`~/forge-wt-ui-patches/`): patches 0001 + 0003 plus the font-credit diff for this branch, on `9ce972b`, no conflict (`941bd03`, `53891e9`, `9219d1a`). Warm graphite, one orange accent, Libre Franklin + Source Code Pro, sentence-case labels, text tabs; every test id, button and tab name unchanged; `docs/DESIGN.md` describes the system. Backend 1136/1136 (44 min, on the same backend code), browser 44/44 (23 min) on the integrated branch; screenshot specs 21/21; all 33 Devpost images and `docs/evidence/generative/ui-*.png` retaken and looked at (`e62b843`); recording guide shot 3 now "click **L-Bracket** in the template list". Mac app rebuilt on `e62b843`: 1490 MB installed, 523 MB .dmg, smoke PASS (71 s, Draft generative 47 s). **Website redeployed `e62b843`** (`build --pull`): backend runs as `forge` (uid 10001), frontend as `node`, next 15.5.29; `/api/health` ok, `/api/mcp` initialize + tools/list (6 tools) + a `bracket` build_part ok, a 30 MB body → 413, security headers present. Gotcha found: Caddy keeps the old Caddyfile after a redeploy (single-file bind mount, file replaced) until `up -d --force-recreate caddy`; now in `docs/DEPLOY_VM.md`. The new `Permissions-Policy: microphone=()` blocked the Assistant's voice-input button on the website (the Mac app was unaffected); on Matthew's yes it is now `microphone=(self)` (the site itself may ask for the microphone, embedded frames may not), Caddy recreated on the VM. Dependabot PRs stay unmerged until after judging.

**Update 2026-12-04 (afternoon).** Repo **public** (https://github.com/fink827/Forge); CI green on `a3eec4d`; DEVPOST repo links filled (`e99017a`). First "Desktop app" workflow run (47422800880, on `e99017a`): **Windows and Linux smoke tests failed** (exit 1; logs need a logged-in GitHub user, not yet read), **macOS job never started** ("configuration 'macos-14-arm64-us-default' is not supported": the `macos-14` runner label in `.github/workflows/desktop.yml` needs updating). The local Mac build on `e62b843` passed its smoke test. Video: Matthew records per-shot clips into `~/Desktop/Slay Hacks/video-raw/` and Claude edits them with the ffmpeg in `backend/.venv` (`imageio_ffmpeg`, has libx264, drawtext, zoompan, xfade).

The state on 2026-11-12, for history:

**`main` = `origin/main` = `068675b`, CI (backend + frontend) green, confirmed by Matthew
2026-11-12.** The three overnight branches are merged (fast-forwards, in this order):

| Order | Branch | Contents | Tests on its tip |
|---|---|---|---|
| 1 | `matthew/gt2-volume` (`7f30c20`) | Task 3: exact GT2 pulley volume (adaptive Gauss–Kronrod, flagged components only). REVIEW decision 13 resolved. | backend 715 passed |
| 2 | `matthew/gear-timeouts` (`dd056b5`) | Task 4 (partial): same-answer speedups for big gear pairs (face integration once, bounding box refined only where it can grow, overlap clipped + exact distance certificate). 130:392 now 27.5 s (was 50); 150:365 helical 48 s (was 64), still over 45 s. | backend 721 passed |
| 3 | `matthew/genesis` (tip) | `docs/genesis/*`, this file; audit fixes (generative runs in their own worker pool; whole-backend pyflakes clean and in CI; timeouts say what to change; one unlabelled field labelled); the guided demo ends with a verified generative run (2 min); two-bend sheet metal (`form` = `u_channel` / `z_bracket`); screenshots 01 and 16 regenerated. | backend 746, browser 32 passed |

## 5. Decisions waiting for Matthew

REVIEW decision 14 (the 150:365 × 180 mm helical gear pair over the 45 s timeout) was decided
2026-11-12: **leave it** (option a); re-time it on the host once one exists.

Hosting was decided 2026-11-12: **one x86-64 VM** (≥ 2 vCPU, 4 GB) with Docker Compose and
Caddy; runbook `docs/DEPLOY_VM.md`. Matthew rents it; nobody has run the runbook on a real VM yet.

1. **The remaining P1s** (`docs/genesis/TECHNICAL_AUDIT.md`): renting the VM and following
   `docs/DEPLOY_VM.md`; a key for the eval; making the repo public (licence decided 2026-11-27: MIT).

## 6. Bugs and findings

Fixed this session: GT2 volume up to 0.4 % high (Task 3); a timeout in the shared worker pool
killed other users' generative runs (audit A4, reproduced by a test, then fixed); stale
`docs/NEXT_SESSION.md`; dead code and lint gaps. Accepted: the one gear pair (A5, decision 14 option a). Still open: timings
depend on the machine (A7, re-time on the host); generative download links were in-memory (A8, fixed 2026-11-28: saved beside the database).
Full list with evidence: `docs/genesis/TECHNICAL_AUDIT.md`; predicted failures:
`docs/genesis/FUTURE_RISKS.md`.

## 7. Tests actually run

| What | Result | Where |
|---|---|---|
| Backend `pytest -q` | 746 passed (20.7 min) | `matthew/genesis` tip |
| Browser `playwright test` | **32 passed** (15.6 min) | `matthew/genesis` tip |
| `tsc --noEmit`, `eslint src e2e shots`, `pyflakes forge scripts tests` | clean | tip |
| `next build` (production) | succeeds, 162 kB first load | tip |
| Sweeps | older near-default 330 sets 0 failed; newer 88 sets 0 failed; sheet metal 60 sets 0 failed; gear pair 30 sets 1 failed (the timeout case) | tip / `gear-timeouts` |
| Same-answer check of the engine speedups | bounding box, face areas/centres, total area bit-for-bit on 37 components | `gear-timeouts` |

Linux CI (backend + frontend jobs) green on `068675b`, confirmed by Matthew.
CI "Docker images build and start" (both images, health through the proxy, Caddy HTTPS, a
generative run streamed through Caddy) green on `2b80a60`, confirmed by Matthew.
Not run: the e2e job on CI (manual); the runbook on a real VM; any real-key Claude call.

## 8. Warnings for the next session

- **The machine is shared** (an iOS simulator app ran all night; load 5–23). Time things alone,
  repeat, and say how loaded the machine was.
- Backend has **no auto-reload**: `pkill -f "uvicorn forge.api"` then `cd backend && nohup bash run.sh &`.
- Full backend suite 16–22 min; run in the background; don't edit source while it runs (worker
  processes import from disk).
- `gh` isn't installed. Don't open `.pdf` URLs in the browser pane.
- A script fed on stdin can't start the CAD worker pool; use a file.

## 9. Remaining roadmap (priority order)

See `docs/genesis/MASTER_ROADMAP.md`. Short version: rent the VM and deploy
(`docs/DEPLOY_VM.md`) → re-time (`backend/scripts/host_timing.py`) → eval with a key → physical test and user testing (need Matthew) → new video →
screenshots → Devpost → submit.

---

## NEXT SESSION STARTER PROMPT

The current brief is **`docs/briefs/matthew-06-handoff.md`** (2026-11-30): everything the
brief 04 session did and knew, the state to verify, and what is left to the submission. Brief 04
(`docs/briefs/matthew-04-ship-it.md`) is still the plan it continues.

```
Continue work on FORGE (SLAY HACKS 2026). I'm Matthew. Devpost closes SLAY HACKS Fri Dec 25, 5:00 PM EST; the calendar, with the other hackathons I'm entering, is docs/TIMELINE.md.
Working directory: /Users/mfinkelstein/Desktop/Slay Hacks/forge

Read docs/briefs/matthew-06-handoff.md in full first: it was written by the chat before you so you can carry on exactly where it stopped, and it lists how I work, the state to verify, what's left and the gotchas. Then CLAUDE.md, docs/briefs/matthew-04-ship-it.md, NEXT_CHAT_HANDOFF.md, docs/SUBMISSION_CHECKLIST.md and docs/DEPLOY_VM.md.

Start by checking the state (section 3 of the brief) and tell me in two lines what you found. Then keep working through section 5 without waiting for me on anything that doesn't need me. You merge and push yourself (fast-forward only, never force) and tell me after each push what went up and the test and CI results. No API keys, no spending without my yes, never fake anything.
```
