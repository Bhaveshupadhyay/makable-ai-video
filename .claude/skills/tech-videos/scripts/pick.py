"""Chooses a take and stores its word times in reel.json.
  pick.py PROJECT                                   lists every block: caption words against word times
  pick.py PROJECT L1 7 [--merge 4,9] [--split 2]    uses voice/L1-7.wav (run hear.sh on it first)
  pick.py PROJECT I [--merge ...]                   the times of a block's own clip (intro.mp4 -> intro.json)
The caption and the times need the same number of words. --merge drops the start of those heard words (Whisper split
one word in two); --split adds a start halfway through them (it joined two). Numbers are the heard words', from 0."""

import argparse
import json
import re
import sys
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("project", type=Path)
p.add_argument("id", nargs="?")
p.add_argument("seed", nargs="?")


def ints(s):
    return {int(x) for x in s.split(",")}


p.add_argument("--merge", type=ints, default=set())
p.add_argument("--split", type=ints, default=set())
a = p.parse_args()
f = a.project / "reel.json"
R = json.loads(f.read_text())


def words(b):
    return [w for w in re.sub(r"[*_/]", " ", b["caption"]).split()]


if not a.id:
    for b in R["blocks"]:
        print(
            b["id"],
            b.get("take") or b.get("clip") or "no take",
            len(words(b)),
            "caption words,",
            len(b.get("times", [])),
            "times",
        )
    sys.exit()
b = next((x for x in R["blocks"] if x["id"] == a.id), None) or sys.exit(f"no block {a.id}")
src = Path("voice") / f"{a.id}-{a.seed}.wav" if a.seed else Path(b.get("clip") or sys.exit("Name the seed of the take"))
heard = [w for s in json.loads((a.project / src.with_suffix(".json")).read_text())["segments"] for w in s["words"]]
out = []
for i, w in enumerate(heard):
    if i in a.merge:
        if out:
            out[-1][1] += w["word"].strip()
        continue
    out.append([round(w["start"], 2), w["word"].strip()])
    if i in a.split:
        out.append([round((w["start"] + w["end"]) / 2, 2), "+"])
W = words(b)
for i in range(max(len(W), len(out))):
    print(
        f"{i:2} {W[i] if i < len(W) else '-':14} {out[i][0] if i < len(out) else '-':>5} {out[i][1] if i < len(out) else '-'}"
    )
if len(W) != len(out):
    sys.exit(f"NOT saved: {len(W)} caption words, {len(out)} heard. Use --merge or --split, or fix the caption.")
if a.seed:
    b["take"] = str(src)
b["times"] = [x[0] for x in out]
f.write_text(json.dumps(R, ensure_ascii=False, indent=1))
print("saved")
