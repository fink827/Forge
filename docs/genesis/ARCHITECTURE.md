# FORGE architecture (overview)

The module-by-module reference is `docs/HANDOFF.md`; this page is the map and the contracts
between the pieces.

```
browser (Next.js 15, React Three Fiber, Zustand)
   │  /api/* (Next.js rewrite: one proxy hop)        X-Forge-Client: anonymous workspace id
   ▼                                                  X-Anthropic-Key: visitor's own key (BYOK, optional)
FastAPI (backend/forge/api.py, routes/*)  ── rate limits, error handlers, SQLite (db.py)
   │  POOL.run / POOL.stream (worker.py: spawn processes, hard timeout, NDJSON progress)
   ▼
CAD worker process
   ├─ spec.py      DesignSpec → resolve/validate (bounded Params; refusals are sentences)
   ├─ templates/   17 part types → Components (B-rep solids + build History)
   ├─ engine.py    build → tessellate (per-face tags) → analyse (exact measurements, checks)
   │               → assembly.py (exact overlap, measured mates) → exports (read back, verified)
   ├─ fea.py       gmsh → P2 tetrahedra → CG/AMG; load cases, supports, modal, sizing
   ├─ topopt/      SIMP + multigrid → marching cubes → gmsh P2 verification (independent)
   └─ importer.py  STEP import → hole/bolt-pattern recognition → adapter plate
ai.py: Claude structured outputs → DesignSpec (never geometry); offline RuleInterpreter without a key
```

## Contracts that matter

- **The LLM's only output is a `DesignSpec`** (template id + parameters + custom features),
  validated by `resolve`; a validation failure goes back to the model (bounded repair loop).
- **Every template** declares typed, bounded `Param`s, `validate`, `build` (recording a
  `History` whose step names equal its `FeatureNode`s), `checks`, `derived`. Tests enforce the
  history/feature-tree match.
- **`Component`** carries the solid plus display and measurement hints: `mesh_scale`,
  `wall_exclude`, `display_shape` (threads), `adaptive_volume` (GT2 pulleys), `reference`,
  `purchased`.
- **Streamed jobs** emit `{"type": …}` events and end with `result` or `error`; the generative
  stream adds phases, iterations, live shapes, `reconstruct`, `verify`.
- **Workspaces** are anonymous ids, not authentication; every project route checks ownership.

## Decisions that shape it (why it is this way)

- Geometry only from deterministic code: the product's honesty rule.
- Worker processes, not threads: OpenCascade can hang or crash; the API must survive.
- gmsh in a child process: it can hang and ignores signals in-process.
- One-pass tessellation with face tags: feature → face highlighting without re-meshing.
- Independent verification for generative results: an optimiser grades its own homework.
- Evidence scripts write every quoted number: docs can't drift from measurements.
