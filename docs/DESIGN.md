# FORGE design system

How the interface looks and why, written from the built app (2026-12-03 redesign, done with the
[impeccable](https://github.com/pbakaus/impeccable) design skill, Apache-2.0). The tokens live in
`frontend/src/app/globals.css`; this file explains them. Change the two together.

## Overview

**Creative north star: a measuring bench, not a showroom.** The part and its measured numbers
lead; the interface stays out of the way. Someone who has used any CAD tool or code editor knows
where everything is before they notice a style.

FORGE is a working tool (the skill's "Operate" mode): a robotics student or maker at a desk, in the
evening, moving between this window, a slicer and a printer. That scene is why the theme is dark,
and why it is a warm graphite and not a blue-black with glowing edges.

- **The One Accent Rule.** Orange marks the next action (Send, Export, Run analysis, Fix all) and
  the current selection (the open tab, a switch that is on). Nothing is orange for decoration.
- **The Plain Words Rule.** Labels are sentence case. No tracked capitals, no slogans set in
  gradients, no pills around text that is not a control.
- **The Honest Label Rule.** "Measured", "Estimate", "Rules, verified", "Rule-based parser" and
  "not AI" are part of the content. They keep their wording and stay readable (never below 11 px,
  never below 4.5:1).

## Colors

Surfaces, darkest to lightest:

| Token | Value | Use |
|---|---|---|
| `ground` | `#161513` | the 3D view and the start screen behind it |
| `panel` | `#1c1b19` | sidebar, toolbar, right-hand panel |
| `raised` | `#262422` | things that sit on top: popovers, the prompt box, tool strips over the view |

Text and neutral fills use Tailwind's `slate-*` class names, remapped in `globals.css` to warm greys
(`slate-50` `#f6f4f0` for headings down to `slate-600` `#8e8a83` for footnotes). `slate-500` and
`slate-600` are both at least 4.5:1 on `panel` and on `raised`.

Accent: `accent` `#f0692d`, `accent-hover` `#f58049`, `accent-soft` `#f5a077` (orange text on a dark
surface), `on-accent` `#1d1009` (text on an orange fill; a dark brown, not black).

State colours keep their usual meaning and always come with an icon or a word: green pass, amber
warning, red failure, blue for a compared version and for "Estimate". In the 3D view, cyan is the
selected face or feature and orange is a generated (topology-optimised) mesh; the browser tests
read those two colours from the canvas, so they do not change with the theme.

## Typography

- **Libre Franklin** for the interface, **Source Code Pro** for figures, units, versions and code.
  Both descend from the American gothics of workshop manuals and tool catalogues; both are SIL Open
  Font License. `next/font` downloads them at build time and serves them from the app, so the
  desktop app shows them offline.
- **The Three Sizes Rule.** 13 px for body text and controls, 12 px for secondary text and section
  headings (semibold), 11 px for footnotes and tags. Larger sizes are rare: 15–18 px for a measured
  value, 24–30 px for the one headline on the start screen. Only two things are smaller than 11 px:
  the count on the Analysis tab and the dimension tags that follow the model in the 3D view (10 px).
- Mono is for things that are measured, counted or typed. It is not a "technical" costume for labels.
- Hierarchy comes from weight and tone before size.

## Layout

- Sidebar (256 px), toolbar (48 px), the 3D view, and a right-hand panel (340 px from 768 px wide,
  392 px from 1280 px). Below 768 px the panel moves under the view; below 1024 px the sidebar is a
  drawer.
- The six tabs are text only and must fit the 340 px panel and a 390 px phone (tests check this).
- The start screen is one column, at most 48 rem wide: the request box first, then the guided demo
  and STEP import, examples, templates. Prose stays under about 62 characters a line.
- Spacing uses Tailwind's 4 px scale. Related things sit close (4–8 px); sections are 16–32 px apart.

## Elevation & Depth

Flat by default: regions are separated by a 1 px hairline (`white` at 6–10 %), not by shadows. Only
things that float over the page cast a shadow (menus, popovers, the tour caption), and it falls
downwards (`shadow-xl`, `shadow-2xl` in `globals.css`). No glows, no glass, no blur.

## Shapes

6 px corners on controls (`rounded-md`), 8 px on containers (`rounded-lg`), 4 px on small tags
(`rounded`). Round is for dots, switches and sliders only.

## Components

- **Primary button:** orange fill, `on-accent` text, semibold. At most one per region. Disabled, it
  is a neutral fill with grey text, not a dimmed orange.
- **Secondary button:** a 1 px light outline or a faint fill, `slate-100/200` text. The per-check
  "Fix" buttons in the design review are secondary; "Fix all" is the primary.
- **Tabs:** text; the open tab is brighter and has a 2 px orange line under it.
- **Readout:** a measured value is a label (11 px), the figure in mono (15 px) and an optional note,
  under a hairline, two to a row. No boxes around single numbers.
- **Tag:** provenance and status words ("Measured", "Estimate", "Rules, verified") as small outlined
  labels in their state colour.
- **Chat:** the user's request is a quiet bubble on the right; FORGE's answer is plain text on the
  left with its source line ("Rule-based parser", "Claude · model") underneath.
- **Tool strip over the 3D view:** opaque `raised` surface; a tool or view option that is on gets a
  light fill, not the accent.

## Do's and Don'ts

- Do keep every `data-testid`, button name and visible sentence the browser tests and
  `docs/demo/recording-guide.md` use; check with grep before renaming.
- Do keep the class string `whitespace-nowrap rounded bg-[#0d1117]` on the 3D dimension tags
  (`e2e/core.spec.ts` finds them by it); their colour comes from `TAG_BG` in `Viewport.tsx`.
- Don't add a second accent, gradient text, glowing borders, a grid or noise background, or icons
  in coloured rounded squares.
- Don't put a sparkle or a wand on engineering code (Suggest, Generate); those icons say "AI".
- Don't use Unicode symbols as icons; use `lucide-react`. (The ✓ and ✗ in the mates table are text
  the tests count.)
- Don't put a card inside a card, or a box around a single number.
