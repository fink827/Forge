# Next actions

For the next session or Matthew. Updated as the overnight work proceeds; the full handoff is
`NEXT_CHAT_HANDOFF.md` at the repository root.

## For Matthew (only he can do these)

1. **Merge the overnight branches**, in this order (each is a fast-forward; push after the last):
   `matthew/gt2-volume` → `matthew/gear-timeouts` → `matthew/genesis`. The handoff has the
   commands and what each contains.
2. **REVIEW decision 14:** the one gear pair still over the timeout (recommendation: leave it
   until there is a host to time on).
3. **A key, hosting, a licence:** the three P1 items in `TECHNICAL_AUDIT.md`. Each blocks a
   required submission item.

## For the next Claude session (no decisions needed)

1. Verify state: `git log --oneline -5` on each branch; `cd backend && .venv/bin/python -m pytest -q`
   (15–20 min, background); `cd frontend && npx tsc --noEmit && npx eslint src e2e`.
2. Brief 03 stretch: sheet metal with two bends (`backend/forge/templates/sheet_metal.py`,
   `tests/test_sheet_metal.py` shows the one-bend checks to extend).
3. Lead the guided demo and the start screen into generative design (`PROJECT_VISION.md`).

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
