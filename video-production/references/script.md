# Voice and face script (draft 1, 2026-12-04)

Timed to the clips in `raw/screen/`. About 150 words a minute: each line fits its clip's final length.
Change any wording you like, especially in the face parts: they should sound like you. Keep the
numbers as they are (each one is on screen and listed in `claims.md`), and keep the honesty lines
(offline parser, "sped up", what's AI and what isn't).

Total: about 3 min 45 s.

## How to record (same microphone for everything)

- Everything on the **iPhone Camera app**, video mode, landscape, phone in the same spot for every take:
  on a stack of books at eye level, about an arm's length away (~50 cm), you facing a window.
- Face clips: look into the lens. Voice-only lines: same position, you can read off the Mac; only the
  sound is used.
- Before each take say the label ("Shot three"), wait 2 seconds, then read the line. Retake as often as
  you like: the last good take of each label wins, the rest get cut.
- Quiet room, fan/heater/AC off, phone on Do Not Disturb.
- AirDrop all the videos to the Mac when done (they land in Downloads).

## Intro (face, ~12 s)

> Hi, I'm Matthew. Making a real part, one that fits, holds its load and can actually be printed,
> takes CAD skills most people don't have. So I built FORGE: you describe the part, and it builds real,
> checked engineering geometry.

## Shot 1: wheel from a sentence (~12 s)

> I type what I want in plain English. With no key, FORGE's offline parser reads it, no AI involved,
> and the OpenCascade kernel builds real CAD geometry.

## Shot 2: edits, measurements, design review (~25 s)

> Then I just talk to it: eighteen millimetres wide, add traction grooves. Every number here is
> measured from the solid itself. The design review flags what won't work, and "Fix it and re-check"
> changes one dimension at a time, rebuilds, and keeps a fix only if every check passes.

## Shot 3: will it hold 5 kg? (~20 s)

> A shelf bracket. Will it hold five kilos? It runs a real finite-element analysis on this exact part,
> on a fine mesh, and answers with the safety factor, how far it bends, and how much a coarser mesh
> would change the answer.

## Shot 4: as light as possible (~15 s)

> Now: as light as possible, still safe at twice the load. This part's sped up. It re-runs the analysis
> nine times, thins it from four millimetres to two and a half, and cuts a third of the weight.

## Shot 5: vibration (~10 s)

> Will it buzz near a motor? From the same model: the natural frequencies, lowest 271 hertz, and how
> the part shakes in each one.

## Shot 6: generative design (~30 s)

> Or let a topology optimiser decide where the material goes, with the same supports and load. This is
> sped up too. Before the result is shown, a separate solver re-checks the new shape on a fresh mesh:
> forty percent lighter, and twenty-two times stiffer than the bracket it started from.

## Shot 7: assembly and clash (~25 s)

> Assemblies too. It picks the screws and measures every mate. If I change the motor screws to twelve
> millimetres, they run into the motor, and it finds all four clashes and shows them in red.

## Shot 8: gears (~10 s)

> Mechanisms move: a three-to-one helical gear pair, turning at the real ratio.

## Shot 9: STEP import (~15 s)

> And I can bring my own part in. It finds the motor's bolt pattern, designs a plate that bolts
> straight on, and checks the fit against the real part.

## Shot 10: Claude drives FORGE over MCP (~40 s)

> Here's the AI part. FORGE is also a toolbox for an AI agent. This is Claude, live, connected over
> MCP and allowed to use only FORGE's tools. I ask for a shelf bracket for four kilos. Claude picks the
> part, builds it, runs the fine-mesh analysis and saves it. Every number it reports comes from FORGE,
> not from the model, and it even tells me what it didn't check. In the app, Claude can also read
> your requests, with your own key.

## Outro (face, ~12 s)

> FORGE is open source, and it runs in the browser and as a Mac app. It's linear analysis, not a
> certification, so check anything safety-critical. Thanks for watching.

## Closing card (text on screen, no voice)

- FORGE · github.com/fink827/Forge · MIT
- Try it: https://34-9-229-137.sslip.io · Mac app
- Claude reads requests with your own Anthropic key, or drives FORGE over MCP; without a key an offline
  parser reads them. CAD by OpenCascade; FEA linear-static; not a certification.
- Made by Matthew for SLAY HACKS 2026
