#!/bin/bash
# hear.sh FILE...: what Whisper hears in each clip, with word times
for f in "$@"; do b=${TMPDIR:-/tmp}/hear-$$-$(basename "${f%.*}"); ffmpeg -v error -y -i "$f" -ac 1 -ar 16000 $b.wav
uvx --offline --from mlx-whisper mlx_whisper $b.wav --model mlx-community/whisper-large-v3-turbo --language hi --word-timestamps True -f json --output-dir "$(dirname "$f")" --output-name "$(basename "${f%.*}")" >/dev/null 2>&1
python3 - "${f%.*}.json" <<'P'
import json,sys
w=[x for s in json.load(open(sys.argv[1]))['segments'] for x in s['words']]
print(sys.argv[1], ' '.join(f"{x['word'].strip()}[{x['start']:.2f}-{x['end']:.2f}]" for x in w))
P
rm $b.wav; done
