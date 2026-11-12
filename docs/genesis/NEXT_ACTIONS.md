# Next actions

For the next session or Matthew. Updated as the overnight work proceeds; the full handoff is
`NEXT_CHAT_HANDOFF.md` at the repository root.

## For Matthew (only he can do these)

The overnight branches are merged and pushed; CI is green on `068675b` (2026-11-12).

1. **REVIEW decision 14:** the one gear pair still over the timeout (recommendation: leave it
   until there is a host to time on).
2. **A key, hosting, a licence:** the three P1 items in `TECHNICAL_AUDIT.md`. Each blocks a
   required submission item.

## For the next Claude session (no decisions needed)

1. Verify state: `git log --oneline -5` on each branch; `cd backend && .venv/bin/python -m pytest -q`
   (15–20 min, background); `cd frontend && npx tsc --noEmit && npx eslint src e2e`.
2. If Matthew picks option (b) for REVIEW decision 14: time helical gear pairs on the hosting
   machine and refuse past a measured teeth × face-width limit, with the "type the printed
   number and it's accepted" test the other refusals have.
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
