"""vowel.py CLIP,start,end ...: the two main vowel tones (Hz) through a word, every 0.02 s, to tell Claude from cloud."""

import subprocess
import sys

import numpy as np


def load(f, s, e):
    return np.frombuffer(
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                str(s),
                "-t",
                str(e - s),
                "-i",
                f,
                "-ac",
                "1",
                "-ar",
                "10000",
                "-f",
                "f32le",
                "-",
            ],
            capture_output=True,
        ).stdout,
        np.float32,
    )


def form(x):
    x = np.append(x[0], x[1:] - 0.95 * x[:-1]) * np.hamming(len(x))
    r = np.correlate(x, x, "full")[len(x) - 1 :][:13]
    R = np.array([[r[abs(i - j)] for j in range(12)] for i in range(12)])
    a = np.linalg.solve(R + 1e-9 * np.eye(12) * r[0], r[1:13])
    z = [c for c in np.roots(np.r_[1, -a]) if c.imag > 0]
    f = sorted((np.angle(c) * 10000 / 2 / np.pi) for c in z if -np.log(abs(c)) * 10000 / np.pi < 450)
    return [round(q) for q in f if q > 200][:2]


for f, s, e in [a.split(",") for a in sys.argv[1:]]:
    s, e = float(s), float(e)
    x = load(f, s, e)
    L = [np.sqrt((x[i : i + 300] ** 2).mean()) for i in range(0, len(x) - 300, 200)]
    m = max(L)
    print(f, s, [(round(i * 0.02, 2), form(x[i * 200 : i * 200 + 300])) for i, v in enumerate(L) if v > 0.35 * m])
