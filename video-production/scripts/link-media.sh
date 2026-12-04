#!/bin/zsh
# Raw footage and renders are kept out of iCloud (the Desktop syncs): they live in
# ~/forge-video-media, and raw/ and exports/ here are links to it. Run once on a new checkout.
set -euo pipefail
here=${0:A:h}/..
media=${FORGE_VIDEO_MEDIA:-$HOME/forge-video-media}
mkdir -p "$media"/raw/{screen,camera} "$media"/exports/{drafts,final} "$media"/proxy
for d in raw exports proxy; do
  if [[ -e "$here/$d" && ! -L "$here/$d" ]]; then echo "$here/$d is a real folder: move its contents to $media/$d first"; exit 1; fi
  ln -sfn "$media/$d" "$here/$d"
done
echo "raw, exports, proxy -> $media/"
