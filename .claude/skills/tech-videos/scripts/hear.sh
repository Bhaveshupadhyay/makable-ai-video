#!/bin/bash
# hear.sh FILE...: what Whisper hears in each clip, with word times, also kept beside it as FILE.json for pick.py.
# SPOKEN=en for clips all in English; otherwise Hindi, which also covers Hinglish.
# Stops at the first clip it can't transcribe. That clip's old transcript is gone by then, so pick.py can't use stale times.
set -euo pipefail; t="$(mktemp -d)"; trap 'rm -rf "$t"' EXIT
for f in "$@"; do j="${f%.*}.json"
case "$(basename "$j")" in reel.json|scenes.json) echo "$f: its transcript would replace the project's $(basename "$j"); rename the clip" >&2; exit 1;; esac
[ -f "$f" ] || { echo "no file $f" >&2; exit 1; }
rm -f "$j" "$t/a.json"; ffmpeg -v error -y -i "$f" -ac 1 -ar 16000 "$t/a.wav"
uvx --offline --from mlx-whisper mlx_whisper "$t/a.wav" --model mlx-community/whisper-large-v3-turbo --language "${SPOKEN:-hi}" --word-timestamps True -f json --output-dir "$t" --output-name a >"$t/log" 2>&1 && [ -f "$t/a.json" ] || { echo "Whisper failed on $f:" >&2; tail -5 "$t/log" >&2; exit 1; }
python3 - "$t/a.json" "$j" <<'P'
import json,sys
w=[x for s in json.load(open(sys.argv[1]))['segments'] for x in s['words']]
print(sys.argv[2], ' '.join(f"{x['word'].strip()}[{x['start']:.2f}-{x['end']:.2f}]" for x in w))
P
mv "$t/a.json" "$j"; done
