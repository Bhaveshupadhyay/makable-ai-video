#!/bin/bash
# new.sh PROJECT: makes a Reel's folder with the fonts, logos, an empty reel.json and the previous Reel's scenes to adapt
set -e; S="$(cd "$(dirname "$0")/.." && pwd)"; [ -n "$1" ] || { sed -n 2p "$0"; exit 1; }
[ -e "$1/reel.json" ] && { echo "$1 already has a reel.json"; exit 1; }
mkdir -p "$1/edit/assets/providers"; cp -R "$S/assets/fonts" "$1/edit/assets/"; cp "$S"/assets/logos/* "$1/edit/assets/providers/"
cp "$S/examples/omniroute.reel.json" "$1/reel.json"; cp "$S/examples/omniroute.reel.py" "$1/reel.py"
echo "$1 is ready. reel.json and reel.py are the OmniRoute Reel's: replace the words, times, takes and scenes."
