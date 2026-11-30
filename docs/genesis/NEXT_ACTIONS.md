# Next actions

Updated 2026-11-29. The plan is `docs/briefs/matthew-04-ship-it.md`; the running log is
`NEXT_CHAT_HANDOFF.md` at the repository root; what the submission still needs is
`docs/SUBMISSION_CHECKLIST.md`.

## For Matthew (only he can do these)

1. **The website:** create the Google Cloud free-trial VM (`docs/DEPLOY_VM.md` step 1) and send
   the external IP (planned Tue Dec 1). Never "Upgrade" the account.
2. **CI:** read GitHub Actions for the latest pushes (repository private, so no session can).
3. **Make the repository public** (Settings → Change visibility), then the "Desktop app" workflow
   can build Windows and Linux for free.
4. **Developer ID certificate** for a signed and notarised Mac app (optional; without it the app
   opens with right-click → Open).
5. **The video**, by Sat Dec 5, with `docs/demo/recording-guide.md`; send the cut for an honesty check.
6. **Optional parallel pass:** brief 05 (`docs/briefs/matthew-05-judge-pass.md`), a judge's-eye
   bug hunt in its own worktree, handed back as patches by Wed Dec 2.

## For the next Claude session (no decisions needed)

1. Verify state: `git status`, `git log origin/main -3`, `find . -name "* 2.*"` (iCloud conflict
   copies); backend suite in the background (`cd backend && .venv/bin/python -m pytest -q`,
   30–45 min); `cd frontend && npx tsc --noEmit && npx eslint src`.
2. When the IP arrives: `docs/DEPLOY_VM.md` steps 3–7 over SSH, then `backend/scripts/host_timing.py`
   from the Mac into `docs/evidence/host-timing.md`; adjust `FORGE_CAD_TIMEOUT`,
   `threads.MAX_TURNS` or the generative time hints only if the numbers say so, each with its test.
3. When brief 05's return brief arrives: `git am -3` its patches on a branch from `main`, run the
   full backend and browser suites, apply its doc text, push.
4. Before the freeze (Thu Dec 3): final desktop rebuild and smoke test (`desktop/build.py`, build
   folder `~/forge-desktop-build`, outside iCloud).
5. After the freeze: screenshots only where the UI changed; `DEVPOST.md` links once they exist;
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
