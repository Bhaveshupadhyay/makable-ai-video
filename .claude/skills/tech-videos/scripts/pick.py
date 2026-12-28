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
    return re.sub(r"[*_]", "", b["caption"]).replace("/", " ").split()


def show_blocks(blocks):
    for b in blocks:
        source = b.get("take") or b.get("clip") or "no take"
        print(b["id"], source, len(words(b)), "caption words,", len(b.get("times", [])), "times")


def source(b, seed):
    """The take or clip whose transcript to read, from the project's folder."""
    if seed and b.get("clip"):
        sys.exit(f"{b['id']} plays its own clip, so it has no takes: leave out the seed")
    if seed:
        return Path("voice") / f"{b['id']}-{seed}.wav"
    return Path(b.get("clip") or sys.exit("Name the seed of the take"))


def joined(heard, merge, split):
    """The heard words as [[start, word]], after --merge and --split."""
    if 0 in merge:
        sys.exit("--merge 0: the first word has none before it to join")
    out = []
    for i, w in enumerate(heard):
        if i in merge:
            out[-1][1] += w["word"].strip()
            continue
        out.append([round(w["start"], 2), w["word"].strip()])
        if i in split:
            out.append([round((w["start"] + w["end"]) / 2, 2), "+"])
    return out


def heard_words(transcript):
    return [w for s in json.loads(transcript.read_text())["segments"] for w in s["words"]]


def compare(said, out):
    """Prints the caption's words beside the heard ones, and stops if they aren't as many."""
    for i, (w, h) in enumerate(zip_longest(said, out, fillvalue="-")):
        at, word = h if h != "-" else "--"
        print(f"{i:2} {w:14} {at:>5} {word}")
    if len(said) != len(out):
        sys.exit(f"NOT saved: {len(said)} caption words, {len(out)} heard. Use --merge or --split, or fix the caption.")


def main():
    a = options()
    file = a.project / "reel.json"
    reel = json.loads(file.read_text())
    if not a.id:
        return show_blocks(reel["blocks"])
    b = next((x for x in reel["blocks"] if x["id"] == a.id), None) or sys.exit(f"no block {a.id}")
    src = source(b, a.seed)
    out = joined(heard_words(a.project / src.with_suffix(".json")), a.merge, a.split)
    compare(words(b), out)
    if a.seed:
        b["take"] = str(src)
    b["times"] = [x[0] for x in out]
    file.write_text(json.dumps(reel, ensure_ascii=False, indent=1))
    print("saved")


main()
