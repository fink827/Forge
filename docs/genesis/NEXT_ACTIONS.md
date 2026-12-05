# Next actions

Updated 2026-11-30. Start from `docs/briefs/matthew-06-handoff.md` (the handoff); the plan it continues is
`docs/briefs/matthew-04-ship-it.md`; the running log is
`NEXT_CHAT_HANDOFF.md` at the repository root; what the submission still needs is
`docs/SUBMISSION_CHECKLIST.md`.

## For Matthew (only he can do these)

1. **The website:** done 2026-12-01 (https://34-9-229-137.sslip.io). Never "Upgrade" the Google
   Cloud account; delete the VM `forge` and the static address `forge-ip` only after the last
   judging that uses the site (at least Jan 19, 2027; `docs/TIMELINE.md`).
2. **CI:** read GitHub Actions for the latest pushes (repository private, so no session can).
3. **Make the repository public** (Settings → Change visibility), then the "Desktop app" workflow
   can build Windows and Linux for free.
4. **Developer ID certificate** for a signed and notarised Mac app (optional; without it the app
   opens with right-click → Open).
5. **The video**, by Sat Dec 5, with `docs/demo/recording-guide.md`; send the cut for an honesty check.

## For the next Claude session (no decisions needed)

1. Verify state: `git status`, `git log origin/main -3`, `find . -name "* 2.*"` (iCloud conflict
   copies); backend suite in the background (`cd backend && .venv/bin/python -m pytest -q`,
   30–45 min); `cd frontend && npx tsc --noEmit && npx eslint src`.
2. Done 2026-12-01: the website is live; after any later merge, redeploy with `docs/DEPLOY_VM.md` step 4 (and
   step 5's `up -d --build`). How it was done: `docs/DEPLOY_VM.md` steps 3–7 over SSH, then `backend/scripts/host_timing.py`
   from the Mac into `docs/evidence/host-timing.md`; it now also times the design review's "fix all" (two designs, limit 120 s) and an M8 × 50 bolt (45–48 s on this Mac until long threads were meshed in strips on 2026-11-30, now 11–18 s on a busy Mac; the
   slowest bolt measured); adjust `FORGE_CAD_TIMEOUT`,
   `threads.MAX_TURNS` or the generative time hints only if the numbers say so, each with its test.
3. The Mac app was rebuilt (clean) and smoke-tested on `3502a89` (2026-12-01, 521 MB; it has the design review and
   every fix of 2026-11-30). If code changes before the
   freeze (Thu Dec 3), rebuild and smoke-test again (`desktop/build.py`, build folder
   `~/forge-desktop-build`, outside iCloud).
4. After the freeze: screenshots only where the UI changed; `DEVPOST.md` links once they exist;
   every checklist row current.

## Commands

```bash
cd "/Users/mfinkelstein/Desktop/Slay Hacks/forge/backend" && .venv/bin/python -m pytest -q
```

```bash
cd "/Users/mfinkelstein/Desktop/Slay Hacks/forge/frontend" && npx tsc --noEmit && npx eslint src e2e && npx playwright test
```

```bash
cd "/Users/mfinkelstein/Desktop/Slay Hacks/forge/backend" && .venv/bin/python scripts/host_timing.py --help
```
