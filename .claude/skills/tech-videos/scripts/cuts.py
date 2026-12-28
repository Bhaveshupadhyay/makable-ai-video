"""cuts.py PROJECT VIDEO: after a render, writes PROJECT/cuts.jpg (frames just before and after every scene change) and
prints the length, loudness and any black stretch. Previews can look right while the render has a blank scene."""

import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

P = Path(sys.argv[1])
v = sys.argv[2]
S = json.loads((P / "scenes.json").read_text())
d = Path(tempfile.mkdtemp())
at = [t for _, s, e in S for t in (s + 0.04, (s + e) / 2, e - 0.07)]


def grab(i):
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-ss",
            f"{at[i]:.3f}",
            "-i",
            v,
            "-frames:v",
            "1",
            "-vf",
            "scale=180:-2",
            str(d / f"{i:03}.png"),
        ],
        check=True,
    )


with ThreadPoolExecutor(4) as ex:
    list(ex.map(grab, range(len(at))))
subprocess.run(
    [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-i",
        str(d / "%03d.png"),
        "-vf",
        f"tile=9x{-(-len(at) // 9)}:padding=4",
        "-frames:v",
        "1",
        str(P / "cuts.jpg"),
    ],
    check=True,
)
r = subprocess.run(
    ["ffmpeg", "-hide_banner", "-i", v, "-vf", "blackdetect=d=0.05", "-af", "ebur128=peak=true", "-f", "null", "-"],
    capture_output=True,
    text=True,
).stderr
print(
    "length",
    re.search(r"Duration: (\S+),", r)[1],
    "| loudness",
    re.findall(r"I:\s+(\S+ LUFS)", r)[-1],
    "| peak",
    re.findall(r"Peak:\s+(\S+ dBFS)", r)[-1],
    "| black:",
    re.findall(r"black_start:\S+", r) or "none",
)
print("cuts.jpg: each scene's start, middle and end, in order:", " ".join(x[0] for x in S))
