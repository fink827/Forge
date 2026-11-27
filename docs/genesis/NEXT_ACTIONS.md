# Next actions

For the next session or Matthew. Updated as the overnight work proceeds; the full handoff is
`NEXT_CHAT_HANDOFF.md` at the repository root.

## For Matthew (only he can do these)

The overnight branches are merged and pushed; CI is green on `068675b` (2026-11-12).

REVIEW decision 14 is decided (2026-11-12, option a: leave the one gear pair over the timeout).

Hosting is decided (2026-11-12): one x86-64 VM, runbook `docs/DEPLOY_VM.md`.

1. **Rent the VM and follow `docs/DEPLOY_VM.md`** (account, payment, deploy key: only Matthew),
   then run `backend/scripts/host_timing.py` against it (step 7) and hand over the report.
2. **A key** (the licence is decided: MIT, 2026-11-27; Matthew makes the repo public): the other P1 items in `TECHNICAL_AUDIT.md`. Each blocks a required
   submission item.

## For the next Claude session (no decisions needed)

1. Verify state: `git log --oneline -5` on each branch; `cd backend && .venv/bin/python -m pytest -q`
   (15–20 min, background); `cd frontend && npx tsc --noEmit && npx eslint src e2e`.
2. Once a host exists and Matthew hands over `docs/evidence/host-timing.md`: decide from it
   whether `FORGE_CAD_TIMEOUT`, `threads.MAX_TURNS` or the generative time hints in
   `Generative.tsx` change (any change needs its own test); the last build row is REVIEW
   decision 14's gear pair (it was "leave it" on the strength of the loaded-Mac 48 s).
   (The CI "Docker images build and start" job was green on `2b80a60`; check it still is.)
3. Brief 03 is otherwise complete. Next by value: whatever unblocks the P1s (hosting, the eval);
   without Matthew's input, the next useful engineering is persisting generative results on disk
   (audit A8) or per-bend angles for sheet metal.

## Commands

```bash
cd "/Users/mfinkelstein/Desktop/Slay Hacks/forge/backend" && .venv/bin/python -m pytest -q
```

```bash
cd "/Users/mfinkelstein/Desktop/Slay Hacks/forge/frontend" && npx tsc --noEmit && npx eslint src e2e && npx playwright test
```

```bash
cd "/Users/mfinkelstein/Desktop/Slay Hacks/forge/backend" && .venv/bin/python scripts/sweep_templates.py --older --only gear_pair --n 30 --seed 20261111 --workers 3
```
