# Decisions made autonomously (overnight, 2026-11-12)

Matthew's own and earlier decisions are in `docs/REVIEW.md` ("Decisions that are yours"). These
are the ones made without him during the autonomous window (Project Genesis prompt, until
10:00 ET). Each can be reversed by not merging the branch, or as noted.

| # | Decision | Alternatives | Why | Reverse by |
|---|---|---|---|---|
| D1 | **No merges into `main`, no pushes.** Work sits on stacked branches; merge steps are in the handoff. | Merge locally to keep `main` current | Matthew's standing rule (brief 03): he merges and pushes himself. The autonomy prompt doesn't override it. | — |
| D2 | **Branches stacked** (`gt2-volume` → `gear-timeouts` → `genesis`) rather than each from `main` | Independent branches from `main` | Every merge is a fast-forward in order; the tasks share `engine.py`, so independent branches would conflict. | Cherry-pick a branch's commits onto `main` |
| D3 | **GT2 exact volume only for components flagged by their template** (`Component.adaptive_volume`), not for every shape with extrusion faces | Adaptive integration for all extrusion faces | Gears also have extrusion faces but `Volume()` is within 3e-5 there, and the adaptive rule cost up to 2.4 s on a big gear pair. | Set the flag elsewhere |
| D4 | **The mesher's re-mesh guard uses the adaptive volume instead of the NURBS volume** | Keep `nurbs_volume` | Same decision (both agree to 1e-6), 1.6–3 s cheaper on big pulleys. `nurbs_volume` stays as the test reference. | One line in `engine._mesh` |
| D5 | **Overlap fast path only for pairs with ≥ 400 faces** | Always clip | Under that the direct boolean is already fast; fewer code paths for small parts. | `assembly.CLIP_MIN_FACES` |
| D6 | **Distance certificate threshold 1e-3 mm** | 0 | Well above OpenCascade's boolean fuzz; below that the exact boolean decides. | `assembly.APART_MM` |
| D7 | **Did not implement a refusal for the biggest helical gear pairs** | Refuse past a teeth × face-width limit | The brief says that option needs Matthew's OK, and the limit depends on the hosting machine. Recorded as REVIEW decision 14 with a recommendation. | — |
| D8 | **Kept the `X-Forwarded-For` default (one trusted hop)** | Default 0 | The shipped architecture has exactly one proxy (the Next.js rewrite); 0 would rate-limit every visitor as one IP. Documented in the audit. | `FORGE_TRUSTED_PROXIES` |
| D9 | **Commit attribution changed to "Claude Opus 5.5"** from the session's new attribution instruction | — | The harness instruction for commits changed mid-session. | — |
| D10 | **Genesis documents in `docs/genesis/`**, linking to `HANDOFF`, `REVIEW`, `ROADMAP` instead of duplicating them | Top-level files | The prompt asked not to duplicate maintained documents. | Move or delete the folder |
