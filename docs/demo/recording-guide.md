# Recording the demo video (Matthew)

You drive the app and talk; this is the shot list. Target **about 3 minutes** (the rules ask for
2–4). Every sentence below was checked against the offline interpreter on 2026-11-27, and again
after each parser change on 2026-11-30 and 2026-12-01 (same designs, same replies): it reads each one as intended. The clicks were walked in the app on 2026-11-27 and again on 2026-12-01 on `dd5ce4d` (shots 1–6 and 2b work as written; shot 7's file picker is covered by the browser tests).

## Before you record

1. Start the app (two terminals):

   ```bash
   cd "/Users/mfinkelstein/Desktop/Slay Hacks/forge/backend" && bash run.sh
   ```

   ```bash
   cd "/Users/mfinkelstein/Desktop/Slay Hacks/forge/frontend" && npm run dev
   ```

2. Open **http://localhost:3000** in a **new Chrome guest or incognito window** (a clean start
   screen, no old projects). Zoom 100 %, bookmarks bar hidden, window about 1600 × 900.
3. Turn on Do Not Disturb (notifications in a recording look sloppy).
4. **Do one full practice run first.** The first build of each part type is slower; the second
   run is the one to film. Then open a fresh incognito window (a plain reload reopens the practice
   project, with its generative result).
5. Record with **⌘⇧5 → Record Selected Portion** around the browser window. Either talk while
   you record (Options → Microphone), or record silently and add your voice afterwards; Claude
   can put an audio file under the video.

## Your face in the video (free, built into macOS)

A small camera picture of you in a corner, over the live app:

1. Open **QuickTime Player** → **File → New Movie Recording**. A window with your camera appears.
   Don't press its record button: it is only the picture.
2. In QuickTime: **View → Float on Top**, then drag the window's corner to make it small (about
   320 × 180) and put it in a corner of the screen that doesn't cover the app's panels (bottom
   left, over the sidebar, works well).
3. Record with **⌘⇧5 → Record Selected Portion**, drawing the box around the browser window *and*
   the camera window (or **Record Entire Screen**). **Options → Microphone → MacBook microphone**
   so your voice goes in at the same time.
4. To start on your face: begin the recording with the camera window large, say who you are and
   what FORGE is, then shrink it into the corner and start shot 1.

The demo runs on your own Mac, so it doesn't depend on the website: use the dev servers above, or
the desktop app (`~/forge-desktop-build/FORGE.app`, opens at http://127.0.0.1:47800). If the
website is back, you can film there too, but generative design is 3–5 times slower on it (Draft
about 2½ minutes, no High), so film shot 4 on the Mac.

## Rules that keep it honest (hackathon rule on accurate representation)

- Say once, near the start, that the requests are read by **FORGE's offline interpreter** (no AI
  key), unless you record with your Gemini key active in Settings (shot 7c), in which case the
  chat itself shows which model read each request. Only say a model did something where a model
  really did it: shots 7b and 7c below.
- Shot 7b shows the AI. A live run is a new real run: keep it unedited apart from labelled
  speed-ups, **and keep it whatever the result is**. The model passed 51 of 55 runs, not all of
  them. If a take fails, you may record another take, but then don't say or imply it works every
  time: say the measured number ("51 of 55 runs"). If you show the results page instead, say it
  is a recorded result from December 5th.
- Say the model's real name and tier: "Gemini 3.5 Flash-Lite, on a free key". Don't say "Claude"
  for these shots.
- Never show the key: it is read from `backend/.env`, which must not be open on screen, and in
  Settings paste it **before** you start recording.
- The CAD, measurements, FEA, generative design and the design review's fixes are **engineering
  code, not AI**. Don't call them AI: say "FORGE fixes it", not "the AI fixes it".
- If you cut or speed up a wait, **say so** ("this part is sped up") or put a label on screen.
- The STEP file below was exported from FORGE's own motor model. Don't call it a manufacturer's
  file; if you want a manufacturer's file, any NEMA 17 STEP works the same way.

## Shot list

Times are on this Mac on 2026-11-12/27 and will vary. "Type" means click the box, type it, press
Enter.

Since the 2026-12-04 redesign: the right-hand tabs are words with an orange line under the open
one (no icons), section labels are in sentence case ("Measured", not "MEASURED"), and the
templates on the start screen are a list, not cards. Every button and tab name is unchanged.

| # | Do this | Wait | Say (roughly) |
|---|---|---|---|
| 1 | Type in the start box: **Design a 65 mm wheel, 15 mm wide, with a 4 mm D-shaped shaft hole and a groove for a rubber tire.** Then drag in the 3D view to turn it. | 2–5 s | "This is FORGE. I describe a part in plain English, here read by FORGE's offline interpreter, and get a real solid from the OpenCascade CAD kernel, with exact dimensions." |
| 2 | Type in the chat: **Make it 18 mm wide and add traction grooves**. Point at the change list (width 15 → 18 mm, traction grooves 0 → 24). Click the **Analysis** tab. | 2–5 s | "I just say what to change. Only that changes, and it's saved as version 2. Everything here is measured on the geometry: mass from the material, the thinnest wall by ray casting." |
| 2b | *(Optional, about 20 s; walked in the app on 2026-11-30.)* Still on **Analysis**: point at the **Design review** card ("1 check needs attention"). Click **Fix it and re-check**. Point at "Print orientation warn → pass" and at the wheel (the web is now flush with one face). | 5–10 s | "Every build is checked. This wheel would need support material to print. One click: FORGE changes one dimension, rebuilds the part and measures it again. Warn to pass. These are engineering rules, not AI, and a fix is only kept if the rebuilt part really passes." |
| 3 | **New Design** → click **L-Bracket** in the template list (under "Or start from a parametric template"). Open **Assistant** and type: **Will it hold 5 kg on the shelf?** | 10–25 s | "A shelf bracket. Will it hold five kilos? It runs a real finite-element analysis on this exact part, on a fine mesh, and answers with the safety factor, how far it bends, and how much a coarser mesh would change the answer." Click **Assistant** again to show the written answer. |
| 4 | Open the **FEA** tab → **Generative design** → **Suggest** → **Box** → **Fast** → **Generate**. When it finishes, tick **stress** and scroll to the verified box. | **about 1½–3 min** (cut or speed it up, and say so) | "Same supports and load, but now a topology optimiser decides where the material goes. This bit's sped up. Then a second, independent solver re-checks the new shape before it's shown." |
| 5 | **New Design**, type: **Make a NEMA 17 motor mount assembly with a 4 mm plate and an 8 mm output shaft 60 mm long.** Open **Analysis** (the mates table), drag the **Exploded view** slider out and back. Then **Params** → set **Motor screw length** to **12**, Enter → **Analysis** (the Design review card is now at the top: scroll down a little to the red "4 overlaps between parts") → **X-ray**. Click **X-ray** again before the next shot (it stays on). | 5–15 s each | "Assemblies too: it picks the screws and measures every mate. If I make the screws 12 mm they hit the motor, and it finds the clash and shows it in red." |
| 6 | **New Design**, type: **Sheet metal u-channel from 2 mm aluminium, 30, 50 and 30 mm flanges, 60 mm wide.** Turn it, then **Make** tab → scroll to the flat pattern. | 2–5 s | "Sheet metal: it works out the flat pattern with the bend allowances, ready as a DXF for a laser cutter." |
| 7 | **New Design** → **Import a STEP part and design a plate that bolts to it** → choose `forge/docs/demo/nema17-motor.step`. Show the found holes, then **Build the plate**, and turn the view. | 5–20 s | "And I can bring a part in. It finds the motor's bolt pattern and shaft, and designs a plate that bolts straight onto it." |
| 7b | **The AI part: a model as the design engineer (recommended; about 30 s).** In a terminal (big font), with the backend running and your Gemini key in `backend/.env`, run the one-brief command under "Shot 7b commands" below. The model's tool calls scroll by, one line per turn. Then run the grade command: it prints **passed** (or not) and the design's link. Open the link to show the part. Then show the results table: `docs/evidence/agent/README.md` on GitHub. | run 20–60 s (speed it up and say so), grade 5–20 s | "FORGE is also a set of tools for an AI model. Here a Gemini model on a free key gets a written brief: an L-bracket with slotted M6 holes. It picks the part, builds it, checks it and saves it, using only FORGE's tools. Then FORGE's own checker grades the saved part against the brief. It doesn't take the model's word for it. On thirty briefs it had never seen, the model passed 51 of 55 runs. Every transcript is in the repository." |
| 7c | *(Optional, about 15 s; **not yet walked with a real key in the browser**, so try it before recording.)* Before recording: **Settings** → **AI interpreter** → Provider **Google Gemini** → paste your key → **Use** (it should say "Key works"). Then record: **New Design**, type **A PETG shelf bracket, 60 mm base and 50 mm upright, 25 mm wide and 4 mm thick, with a gusset**, and point at the line under the reply that names the model ("Google Gemini · gemini-3.5-flash-lite · your key"). | 3–10 s | "In the app, the same kind of model can read my requests, with my own free key. It only chooses the part and its numbers. The CAD kernel builds it and checks it." |
| 8 | End on the app, or a title card. | | "Real CAD, real analysis, nothing faked. The engineering is done by the CAD kernel and the solvers. That's FORGE." |

**To get under 3 minutes**, drop in this order: shot 7c, shot 6, shot 7, shot 2b, the X-ray part
of shot 5. Keep shot 7b: without it the video shows no AI at all, and AI integration is a judged
criterion. The rules recommend about 2 to 4 minutes; stay under 4. (Other hackathons FORGE
enters want a 3:00 cut: `docs/TIMELINE.md`.)

### Shot 7b commands

Gemini's free tier allows a limited number of requests a day (the benchmark used it up on
2026-12-05; it resets at midnight Pacific time), so do a practice run and the real take on the
same day and don't run the whole benchmark before recording. Use a folder of your own for the
take so it doesn't mix with the evidence:

```bash
cd "/Users/mfinkelstein/Desktop/Slay Hacks/forge/backend" && rm -rf ~/forge-video-run && .venv/bin/python scripts/agent_bench.py run --set test --briefs t05-bracket-slots --forge http://127.0.0.1:8000 --base-url https://generativelanguage.googleapis.com/v1beta/openai --model gemini-3.5-flash-lite --key-env GEMINI_API_KEY --runs-dir ~/forge-video-run
```

```bash
cd "/Users/mfinkelstein/Desktop/Slay Hacks/forge/backend" && .venv/bin/python scripts/agent_bench.py grade --set test --forge http://127.0.0.1:8000 --runs-dir ~/forge-video-run
```

The brief it runs (t05): "An L-bracket with slotted holes for M6 screws…" (the full text and
its requirements are in `backend/scripts/agent_briefs/test.json`). This brief passed on the
first benchmark attempt (7 turns, about 20 s) and failed on the second and on a practice run,
both times because the model wrote `part_type` where FORGE wanted `template`; FORGE's tools
accept that since 2026-12-05, but this brief has **not been re-run since** (the quota was used
up). Any other brief id from `test.json` works the same way.

## After recording

- Trim the start and end (QuickTime → Edit → Trim). If you sped up shot 4 in an editor, keep a
  visible "sped up" label or say it.
- Upload to YouTube as **Unlisted** (the Devpost page needs the link), and send the link or the
  file to Claude to check against this list and the rules before you submit.
