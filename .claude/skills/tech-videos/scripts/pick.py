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
from itertools import zip_longest
from pathlib import Path


def ints(s):
    return {int(x) for x in s.split(",")}


def options():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("project", type=Path)
    p.add_argument("id", nargs="?")
    p.add_argument("seed", nargs="?")
    p.add_argument("--merge", type=ints, default=set())
    p.add_argument("--split", type=ints, default=set())
    return p.parse_args()


def words(b):
    return re.sub(r"[*_/]", " ", b["caption"]).split()


def show_blocks(blocks):
    for b in blocks:
        source = b.get("take") or b.get("clip") or "no take"
        print(b["id"], source, len(words(b)), "caption words,", len(b.get("times", [])), "times")


def source(b, seed):
    """The take or clip whose transcript to read, from the project's folder."""
    if seed:
        return Path("voice") / f"{b['id']}-{seed}.wav"
    return Path(b.get("clip") or sys.exit("Name the seed of the take"))


def joined(heard, merge, split):
    """The heard words as [[start, word]], after --merge and --split."""
    out = []
    for i, w in enumerate(heard):
        if i in merge:
            if out:
                out[-1][1] += w["word"].strip()
            continue
        out.append([round(w["start"], 2), w["word"].strip()])
        if i in split:
            out.append([round((w["start"] + w["end"]) / 2, 2), "+"])
    return out


def main():
    a = options()
    file = a.project / "reel.json"
    reel = json.loads(file.read_text())
    if not a.id:
        return show_blocks(reel["blocks"])
    b = next((x for x in reel["blocks"] if x["id"] == a.id), None) or sys.exit(f"no block {a.id}")
    src = source(b, a.seed)
    transcript = json.loads((a.project / src.with_suffix(".json")).read_text())
    out = joined([w for s in transcript["segments"] for w in s["words"]], a.merge, a.split)
    said = words(b)
    for i, (w, h) in enumerate(zip_longest(said, out)):
        at, word = h or ("-", "-")
        print(f"{i:2} {w or '-':14} {at:>5} {word}")
    if len(said) != len(out):
        sys.exit(f"NOT saved: {len(said)} caption words, {len(out)} heard. Use --merge or --split, or fix the caption.")
    if a.seed:
        b["take"] = str(src)
    b["times"] = [x[0] for x in out]
    file.write_text(json.dumps(reel, ensure_ascii=False, indent=1))
    print("saved")


main()
