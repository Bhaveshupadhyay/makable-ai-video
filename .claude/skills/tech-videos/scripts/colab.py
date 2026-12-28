"""Writes PROJECT/voice.ipynb, which speaks a Reel's lines in the owner's cloned voice with VoxCPM2 on a free Colab GPU.
  python3 colab.py PROJECT [block ids] [--seeds 7,33] [--sample voice.wav]
The words spoken in the sample are read from the .txt beside it: with them the clone carries on in the sample's own delivery.
The notebook makes voice.zip; unzip it into PROJECT/voice, which gets <id>-<seed>.wav for every block with a "say"."""

import argparse
import json
from pathlib import Path

INSTALL = r'''#@title 1. Install (about 5 minutes)
import subprocess
SETUP = """set -e
cd /content
pip -q install uv
uv venv -q --clear --python 3.11 vox
uv pip install -q -p vox/bin/python torch==2.11.0 torchaudio==2.11.0 --index-url https://download.pytorch.org/whl/cu128
uv pip install -q -p vox/bin/python voxcpm==2.0.3 kaldifst==1.9.0 --only-binary kaldifst
vox/bin/python -c "from huggingface_hub import snapshot_download as d; d('openbmb/VoxCPM2', revision='7936080b41163874f38610f46f438e2c0757f9fd')"
"""
p = subprocess.run(["bash", "-c", SETUP], text=True, capture_output=True)
print("INSTALLED" if p.returncode == 0 else p.stdout[-2000:] + p.stderr[-3000:])
'''

SPEAK = r'''#@title 2. Upload the voice sample, speak the lines, download voice.zip
import json, os, subprocess
from google.colab import files
JOB = json.loads(r"""@JOB@""")
json.dump(JOB, open("/content/job.json", "w"))
open("/content/speak.py", "w").write("""
import json, os, time
import numpy as np, soundfile as sf, torch
from huggingface_hub import snapshot_download
from voxcpm import VoxCPM
job = json.load(open("/content/job.json")); sample = "/content/" + job["sample"]
path = snapshot_download("openbmb/VoxCPM2", revision="7936080b41163874f38610f46f438e2c0757f9fd", local_files_only=True)
model = VoxCPM.from_pretrained(path, load_denoiser=False, optimize=False)
os.makedirs("/content/voice", exist_ok=True)
for seed in job["seeds"]:
    for name, text in job["say"].items():
        t = time.time(); torch.manual_seed(seed)
        x = np.asarray(model.generate(text=text, cfg_value=2.0, inference_timesteps=10, max_len=min(4096, max(256, len(text) * 6)),
                                      retry_badcase=False, retry_badcase_max_times=1,
                                      reference_wav_path=sample, prompt_wav_path=sample, prompt_text=job["words"])).squeeze()
        rate = model.tts_model.sample_rate
        sf.write(f"/content/voice/{name}-{seed}.wav", x, rate)
        print(name, seed, f"{len(x) / rate:.1f}s in {time.time() - t:.0f}s", flush=True)
""")
if not os.path.exists("/content/" + JOB["sample"]):
    print("Choose", JOB["sample"]); files.upload()
p = subprocess.run("cd /content && rm -rf voice voice.zip && vox/bin/python speak.py && cd voice && zip -q ../voice.zip *.wav",
                   shell=True, text=True, capture_output=True)
print(p.stdout)
if p.returncode == 0:
    files.download("/content/voice.zip"); print("SPOKEN")
else:
    print(p.stderr[-3000:])
'''

CLEAN = r"""#@title 3. After the download: delete the voice and stop the computer
import os, shutil
from google.colab import runtime
for f in (JOB["sample"], "voice.zip", "job.json"):
    if os.path.exists("/content/" + f): os.remove("/content/" + f)
shutil.rmtree("/content/voice", ignore_errors=True)
print("DELETED", os.listdir("/content")); runtime.unassign()
"""


def options():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("project", type=Path)
    p.add_argument("ids", nargs="*")
    p.add_argument("--seeds", default="7,33")
    p.add_argument("--sample", type=Path, default=Path.home() / ".config/makable-shorts/me/tech-voice-excited.wav")
    return p.parse_args()


def lines(project, ids):
    """The words to speak, by block: every block with a "say", or only the ids asked for."""
    say = {b["id"]: b["say"] for b in json.loads((project / "reel.json").read_text())["blocks"] if b.get("say")}
    if bad := set(ids) - set(say):
        raise SystemExit(f"no line to speak for {sorted(bad)}")
    return {n: say[n] for n in ids or say}


def job(a):
    words = a.sample.with_suffix(".txt")
    for f in (a.sample, words):
        if not f.exists():
            raise SystemExit(f"no {f}: the clone needs the voice sample and the exact words spoken in it")
    return {
        "say": lines(a.project, a.ids),
        "seeds": [int(s) for s in a.seeds.split(",")],
        "sample": a.sample.name,
        "words": words.read_text().strip(),
    }


def notebook(cells):
    code = [
        {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": c.splitlines(True)}
        for c in cells
    ]
    kernel = {"name": "python3", "display_name": "Python 3"}
    meta = {"accelerator": "GPU", "colab": {"gpuType": "T4", "provenance": []}, "kernelspec": kernel}
    return {"nbformat": 4, "nbformat_minor": 0, "metadata": meta, "cells": code}


def main():
    a = options()
    out = a.project / "voice.ipynb"
    out.write_text(json.dumps(notebook([INSTALL, SPEAK.replace("@JOB@", json.dumps(job(a))), CLEAN]), indent=1))
    print(f"{out}\nUpload to Colab with {a.sample}")


main()
