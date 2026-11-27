# Outline for the submission video (2 to 4 minutes)

**Superseded on 2026-11-27 by [`recording-guide.md`](recording-guide.md):** Matthew records the final video himself, from that shot list.

An outline to record from, not a description of an existing video. The current
`forge-demo.mp4` predates generative design, assemblies, STEP import and sharing.

Rules that apply to every shot (see `HACKATHON_RULES.md` and `SUBMISSION_CHECKLIST.md`):

- Show the real app doing the real thing. No sped-up waits without saying so on screen.
- If the offline parser is interpreting the requests, keep the title card that says so. Only
  show Claude if it is really running with a key in that take.
- Generative design, FEA, assembly checks and STEP import are engineering code. Never caption
  them as AI.
- Leave the physical-test shot out unless the test has been done; then show its real result
  next to the prediction, whichever way it went.

| Time | Shot | What must be visible | Words on screen or spoken |
|---|---|---|---|
| 0:00–0:15 | Start screen, type the wheel request | The request, then the part appearing | "Describe a part. Get real CAD." |
| 0:15–0:35 | Edit by sentence, then the Analysis tab | The diff ("width 15 → 18"), measured mass and wall | "Every number is measured on the geometry." |
| 0:35–1:05 | "Will it hold 5 kg?" on the bracket | The stress map and the safety factor in the chat | "A real finite-element analysis, checked against beam theory." |
| 1:05–1:50 | Generative design on the bracket, Box, Fast | Material dissolving live; then the verified result card | "A topology optimiser reshapes it. A second solver checks the result." State the real run time if the wait is cut. |
| 1:50–2:20 | Motor-mount assembly | Mates table, Explode slider, then a 12 mm screw and the red clash | "It picks the screws, measures every mate, and finds the clash." |
| 2:20–2:45 | STEP import | The recognised bolt pattern, then the plate on the ghosted motor | "Bring your own part. It finds the holes and designs the plate." |
| 2:45–3:00 | Share link opened in a second window | The read-only page | "Send it to anyone." |
| 3:00–3:20 | Physical test, only if done | The printed parts, the load at failure, the prediction beside it | The two numbers, as they are. |
| 3:20–3:30 | Closing card | Repository link; what is and is not AI | "Open source. Limits listed in the README." |

Shots that can be dropped to reach two minutes, in this order: share link, STEP import, the
edit by sentence.
