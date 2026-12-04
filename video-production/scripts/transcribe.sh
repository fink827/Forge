#!/bin/zsh
# Transcribe a clip or voice recording with whisper.cpp (medium.en, on the GPU).
# Usage: scripts/transcribe.sh <media file> [more files...]
# Writes transcripts/<name>.json (word-level timestamps) and transcripts/<name>.srt.
set -euo pipefail
here=${0:A:h}/..
model=${WHISPER_MODEL:-$HOME/whisper-models/ggml-medium.en.bin}
# Words Whisper otherwise mishears ("FORGE" came out as "Forged" in the first test).
prompt="FORGE, OpenCascade, B-rep, CAD, STEP, STL, 3MF, DXF, FEA, finite-element, von Mises, PETG, PLA, NEMA 17, D-shaft, GT2, topology optimiser, generative design, MCP, Claude, safety factor"
for f in "$@"; do
  name=${f:t:r}
  wav=$here/transcripts/$name.wav
  ffmpeg -hide_banner -loglevel error -y -i "$f" -vn -ar 16000 -ac 1 -c:a pcm_s16le "$wav"
  whisper-cli -m "$model" -f "$wav" -l en -ml 1 -sow --prompt "$prompt" -ojf -osrt -of "$here/transcripts/$name" -np
  rm -f "$wav"
  # the JSON records the model's full path, which names the Mac user: keep only the file name
  sed -i '' 's#"model": "[^"]*/#"model": "#' "$here/transcripts/$name.json"
  echo "transcribed: transcripts/$name.json"
done
