# FORGE demo video: production folder

Everything for the SLAY HACKS submission video lives here, apart from the app's source code.
Media and renders are ignored by Git (see `.gitignore`); text that describes the edit is tracked.

| Folder | What goes in it | In Git? |
|---|---|---|
| `raw/screen/` | screen recordings, one clip per shot (`shot1.mp4`, `shot2-take2.mp4`, …); `raw/` is a link, see below | no |
| `raw/camera/` | face-camera clips (`intro.mp4`, `outro.mp4`) | no |
| `narration/` | voice recordings, if recorded apart from the screen (`shot1-voice.m4a`, …) | no |
| `music/` | `bed.wav` and `swish.wav`, synthesised by `scripts/make-audio.py` (original, no licence needed); `SOURCE.txt` says so | no (`SOURCE.txt`: yes) |
| `brand/` | `logo.svg`, `tokens.json` (the app's colours and fonts, from `docs/DESIGN.md`) | yes |
| `transcripts/` | Whisper output: word-level JSON and `.srt` per recording | yes |
| `references/` | notes, the script, shot timings, links to the evidence each caption quotes | yes |
| `compositions/` | the Remotion project (React): the editable video | yes (not `node_modules/`) |
| `exports/drafts/`, `exports/final/` | rendered videos; `exports/` is a link, see below | no |
| `proxy/` | edit-ready media: cropped H.264 screen clips, cleaned and loudness-normalised voice; a link like `raw/` | no |
| `scripts/` | helper scripts (`transcribe.sh`, `make-captions.py`, `link-media.sh`) | yes |

## Tools (checked 2026-12-04)

| Tool | Version / state |
|---|---|
| FFmpeg | 9.1 (Homebrew): libx264, libx265, ProRes, AAC, VideoToolbox; `zoompan`, `xfade`, `loudnorm`, `overlay`. **No `drawtext` or `subtitles`** (built without freetype/libass): all text is drawn by Remotion instead. The ffmpeg in `backend/.venv` (imageio-ffmpeg 9.0) has `drawtext` if ever needed. |
| whisper.cpp | `whisper-cli` with `~/whisper-models/ggml-medium.en.bin`, runs on the M1 GPU (Metal): 6.6 s of speech in 4.7 s, word-level timestamps. `scripts/transcribe.sh` passes a vocabulary prompt (without it "FORGE" came out as "Forged"). |
| Remotion | 4.0.548 (`compositions/`), Node 24.13, Chrome Headless Shell downloaded. A test render (1080p30, H.264 + AAC, Libre Franklin and Source Code Pro, a clip with sound from `raw/` through `public/media/`) worked: 3 s rendered in 18 s. Extra packages: `@remotion/media`, `@remotion/google-fonts`, `@remotion/captions`. |
| Remotion licence | Free: an individual may use it, commercially too; no attribution needed (remotion.dev/docs/license/faq). |

Notes:
- `compositions/public/media/{raw,narration,music,brand}` are links to the folders above, so a
  clip is `staticFile("media/raw/screen/shot1.mp4")` and media never gets copied.
- Remotion Studio runs on **port 3100** (`remotion.config.ts`), because FORGE's dev server uses 3000.
  Start it with `cd compositions && npx remotion studio --no-open`.
- `npm audit` reports `ws` (high, a denial-of-service in Remotion's preview server's websocket).
  It only matters if Studio is reachable from a network; it listens on this Mac only. Left as is.
- **`raw/` and `exports/` are links to `~/forge-video-media/`** (outside iCloud; the Desktop
  syncs). Gigabytes of footage would otherwise upload to iCloud, might be evicted to the cloud
  ("Optimize Mac Storage") mid-render, and fast rewrites leave "name 2.ext" conflict copies. The
  catch: footage and renders there are **not backed up by iCloud**. On a new checkout run
  `scripts/link-media.sh` (set `FORGE_VIDEO_MEDIA` for another location). `narration/` and
  `music/` stay here: small files, and backed up.

## Rules every frame keeps (hackathon rule on accurate representation; `docs/HACKATHON_RULES.md`)

1. Show the real app doing the real thing. No mocked screens, no results from one run shown as
   another's.
2. A shortened or sped-up wait says so on screen ("4× · real run, 2 min 10 s").
3. CAD, measurements, FEA, generative design and the design review's fixes are **engineering
   code, not AI**: never captioned as AI. The AI is Claude reading requests (with a key) and
   Claude driving FORGE's tools over MCP.
4. The 2026-12-03 MCP run is a **recording** and is labelled "Recorded run, 3 Dec 2026" if shown
   from its file. The offline parser is named as the offline parser when it reads the requests.
5. Every number in a caption, title or callout comes from the footage itself or from a file under
   `docs/evidence/`; `references/claims.md` lists each one with its source.
6. Under 4 minutes (the rules recommend about 2 to 4).

## Workflow

1. Matthew records (see the materials list below and `docs/demo/recording-guide.md`).
2. `scripts/transcribe.sh raw/screen/*.mp4 narration/*` → `transcripts/`.
3. Proxies: screen clips are cropped below Chrome's own bars (2880x1620; shot10 stays 2880x1800)
   with the Next.js dev badge patched out; voice gets `highpass=f=80,afftdn=nf=-25` and two-pass
   `loudnorm=I=-16:TP=-1.5:LRA=11`. `scripts/make-captions.py` turns the transcripts into
   `compositions/src/data/captions.json` (Whisper's word times are mapped onto the speech window
   that `silencedetect` finds, because medium.en starts them early).
4. Claude builds the edit in `compositions/` (scenes, cuts, zooms, titles, captions), previewed
   in Remotion Studio; drafts render to `exports/drafts/`.
   The cut list is `compositions/src/data/edl.ts`; `compositions/src/Forge.tsx` draws it. Its cards
   and labels follow the app's own design rules (`docs/DESIGN.md`, made with the impeccable skill):
   flat warm-graphite surfaces, hairlines, sentence-case words, orange only for the call to action.
   Sound: `scripts/make-audio.py <total s> <outro start s> <end card start s>` writes
   `music/bed-raw.wav` and `music/swish.wav`; bring the bed to -24 LUFS with
   `ffmpeg -i bed-raw.wav -af volume=<-24 minus its measured LUFS>dB bed.wav`. The edit dips it 10 dB
   under speech.
5. Matthew watches each draft and gives notes; Claude revises.
6. Final render → `exports/final/forge-demo.mp4` (1080p, H.264, AAC, loudness-normalised), then
   Matthew uploads it to YouTube as Unlisted.
