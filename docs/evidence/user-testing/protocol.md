# User testing protocol (roadmap item 13)

A plan, not results. Nobody has tested FORGE yet. The aim is five people who make things
(students, hobbyists with a 3D printer, a robotics club member) and have **not** seen FORGE.
Report what happens whether it flatters the product or not.

## Before each session

- A laptop with FORGE running and a blank workspace (a private browser window gives one).
- This sheet and [`results-template.md`](results-template.md), one copy per participant.
- Tell them: you are testing the software, not them; they can stop at any time; nothing is
  recorded except your notes. Do not write down names: use P1 to P5. Note only whether they
  have used CAD before (none / a little / regularly) and whether they own a 3D printer.
- Do not help unless they are stuck for a full minute. Then give the smallest hint and write
  down that you did.

## Tasks

Read each task aloud once. Start timing when you finish reading. Stop when the success
condition is on screen, or at the time limit.

| # | Task as read to the participant | Success is | Limit |
|---|---|---|---|
| 1 | "You need a wheel for a small robot: 65 mm across, 15 mm wide, for a 4 mm D-shaped motor shaft. Get a file you could print." | An STL or STEP download of a wheel with those dimensions | 4 min |
| 2 | "Now make it 20 % wider and add a groove for a rubber tyre." | A new version with both changes | 3 min |
| 3 | "You have an L-shaped bracket bolted to a wall. Find out whether it would hold a 5 kg shelf load." | They can say the safety factor, or "yes, with margin", from the FEA result | 5 min |
| 4 | "Make that bracket lighter without it failing under the same load." | A generative-design result or a sizing result, and they can say how much mass it saved | 6 min |
| 5 | "You want to mount a NEMA 17 stepper motor and couple it to an 8 mm shaft. Get the parts and find out which screws you need." | The motor-mount assembly on screen and the screw size and length read out | 5 min |
| 6 | "Send your design to a friend so they can look at it." | A share link copied | 2 min |

## What to write down per task

- Time to success, or "not completed" and where they stopped.
- Hints given (count and what).
- Errors and wrong turns: what they clicked or typed that did not do what they expected.
  Copy the exact text they typed for tasks 1, 2 and 5: these are the requests the offline
  parser must handle.
- Anything they said out loud that explains a difficulty. Quote it exactly.

## After the tasks (two minutes)

1. "What was the most confusing moment?"
2. "Was there a number on screen you did not trust or did not understand?"
3. "Would you use this for a real project? What would stop you?"
4. On a scale of 1 (very hard) to 5 (very easy), how easy was it overall?

## Reporting

Fill in the results table. Then write one paragraph per task: how many of five completed it,
the median time, and the most common problem. Put the unedited quotes in a list. If fewer
than five people took part, say how many. Fix what the sessions expose before quoting any of
it in the Devpost text.
