#!/bin/zsh
# Bring a rendered draft's sound to -16 LUFS (peaks under -1.5 dBFS); the picture is copied untouched.
# Usage: scripts/master.sh <in.mp4> <out.mp4>
set -euo pipefail
in=$1; out=$2
I=$(ffmpeg -hide_banner -i "$in" -af ebur128 -f null - 2>&1 | grep -E "^\s+I:" | tail -1 | awk '{print $2}')
gain=$(python3 -c "print(round(-16 - ($I), 2))")
ffmpeg -hide_banner -loglevel error -y -i "$in" -c:v copy \
  -af "volume=${gain}dB,alimiter=limit=0.84:attack=5:release=60:level=false" -c:a aac -b:a 320k "$out"
echo "measured $I LUFS, applied ${gain} dB -> $out"
