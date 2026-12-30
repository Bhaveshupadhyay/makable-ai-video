"""Writes PROJECT/voice.ipynb, which speaks a Reel's lines in the owner's cloned voice with Fish Audio Drama 3 on a free Colab T4.
  python3 drama3.py PROJECT [block ids] [--seeds 7,33] [--sample voice.wav]
Each block's "say" can carry emotion tags such as [excited] or [laughs] (rules: references/voice.md). Tags stay out of captions.
It runs a 4-bit build trimmed to English, Hindi and Hinglish (ps-naman/drama-3-en-hi-gguf, 14.4 GB) on audio.cpp's T4 prebuilt.
The words spoken in the sample are read from the .txt beside it. The notebook makes voice.zip; unzip it into PROJECT/voice,
which gets <id>-<seed>.wav for every block with a "say". Tested on 2026-12-29: about 11.8 GB of the T4, 20-50 s a take."""

import argparse
import json
from pathlib import Path

GGUF = ("ps-naman/drama-3-en-hi-gguf", "drama3-en-hi-rtx4080_q4k_primary.gguf")
RELEASE = ("v0.9.9", "audio-v0.9.9-bin-ubuntu-x64-cuda12.8-colab.tar.gz")

INSTALL = r'''#@title 1. Install audio.cpp and download Drama 3 (about 5 minutes)
import os, subprocess, tarfile, glob
def sh(c): p = subprocess.run(c, shell=True, text=True, capture_output=True); return (p.stdout + p.stderr).strip()
print(sh("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader"))
find_server = lambda: sh("find /content/acpp -name audiocpp_server -type f 2>/dev/null | head -1")
if not find_server():  # also retries a download or unpacking that failed last time
    sh("rm -rf /content/acpp /content/acpp.tmp /content/acpp.tgz")
    print(sh("curl -sL --fail -o /content/acpp.tgz https://github.com/0xShug0/audio.cpp/releases/download/@REL@/@ASSET@"))
    os.makedirs("/content/acpp.tmp"); tarfile.open("/content/acpp.tgz").extractall("/content/acpp.tmp", filter="data")
    os.rename("/content/acpp.tmp", "/content/acpp")
SERVER = find_server(); assert SERVER, "audio.cpp didn't install: run this cell again"; os.chmod(SERVER, 0o755)
# The prebuilt wants CUDA 12 libraries that Colab's image may lack: put them in their own folder.
print(sh("pip -q install --upgrade --no-deps --target /content/cuda-libs nvidia-cublas-cu12 nvidia-cuda-runtime-cu12 nvidia-cufft-cu12"))
libs = sorted({os.path.dirname(p) for p in glob.glob("/content/cuda-libs/**/lib*.so*", recursive=True)})
missing = sh(f"LD_LIBRARY_PATH={':'.join(libs)}:{os.environ.get('LD_LIBRARY_PATH', '')} ldd {SERVER} | grep 'not found'")
os.environ["HF_XET_HIGH_PERFORMANCE"] = "1"
print(sh("python -c \"from huggingface_hub import hf_hub_download as d; d('@REPO@', '@FILE@', local_dir='/content/models')\""))
ok = os.path.getsize("/content/models/@FILE@") > 14e9 and not missing
print("INSTALLED" if ok else "NOT INSTALLED, missing: " + missing)
'''

SPEAK = r'''#@title 2. Upload the voice sample in the Files panel, then speak the lines and download voice.zip
import json, os, glob, subprocess, time, urllib.request
from google.colab import files
JOB = json.loads(r"""@JOB@""")
sample = "/content/" + JOB["sample"]
assert os.path.exists(sample), "Upload " + JOB["sample"] + " through the Files panel first"
env = os.environ.copy()
libs = sorted({os.path.dirname(p) for p in glob.glob("/content/cuda-libs/**/lib*.so*", recursive=True)})
env["LD_LIBRARY_PATH"] = ":".join(libs + [env.get("LD_LIBRARY_PATH", "")])
SERVER = subprocess.run("find /content/acpp -name audiocpp_server -type f | head -1", shell=True, text=True, capture_output=True).stdout.strip()
URL = "http://127.0.0.1:8090"

def start(cpu_layers):
    args = [SERVER, "--no-ui", "--backend", "cuda", "--host", "127.0.0.1", "--port", "8090", "--threads", "2",
            "--task", "clon", "--family", "fish_drama3", "--mode", "offline", "--model", "/content/models/@FILE@",
            "--voice-ref", sample, "--reference-text", JOB["words"],
            "--session-option", f"moe_cpu_expert_layers={cpu_layers}", "--session-option", "fish_drama3.perf_mode=cuda_perf",
            "--session-option", "fish_drama3.codec_backend=cpu", "--session-option", "fish_drama3.context_length=2048",
            "--request-option", "temperature=0.75", "--request-option", "top_p=0.85", "--request-option", "text_chunk_size=1024",
            "--max-tokens", "768", "--log"]
    return subprocess.Popen(args, cwd=os.path.dirname(SERVER), env=env, stdout=open("/content/server.log", "w"), stderr=subprocess.STDOUT)

def say(text, seed):
    body = json.dumps({"model": "fish_drama3", "input": "<|speaker:0|> " + text, "seed": seed}).encode()
    with urllib.request.urlopen(urllib.request.Request(URL + "/v1/audio/speech", body, {"Content-Type": "application/json"}), timeout=900) as r:
        return r.read()

# Takes already spoken are kept, so running this cell again after INCOMPLETE speaks only the ones that failed.
subprocess.run("rm -f /content/voice.zip", shell=True); os.makedirs("/content/voice", exist_ok=True)
todo = [(n, t, s) for s in JOB["seeds"] for n, t in JOB["say"].items() if not os.path.exists(f"/content/voice/{n}-{s}.wav")]
print(len(todo), "takes to speak")
subprocess.run("pkill -f audiocpp_server", shell=True)  # one left by an earlier run of this cell
proc, ready, failed = None, False, []
try:
    for cpu_layers in (2, 4, 8) if todo else ():  # experts kept on the CPU: more if the T4 runs out of memory
        if proc: proc.kill(); proc.wait()
        proc = start(cpu_layers)
        for _ in range(120):
            if proc.poll() is not None: break
            try: urllib.request.urlopen(URL + "/health", timeout=2); ready = True; break
            except Exception: time.sleep(2)
        if ready: print("server up with", cpu_layers, "CPU expert layers"); break
        print(open("/content/server.log").read()[-2000:])
    assert ready or not todo, "the server didn't start: see /content/server.log"
    for name, text, seed in todo:
        t = time.time()
        try:
            audio = say(text, seed)  # the file is written only once the take is whole
            assert audio, "empty reply"
            open(f"/content/voice/{name}-{seed}.wav", "wb").write(audio); print(name, seed, f"{time.time() - t:.0f}s", flush=True)
        except Exception as e:
            failed.append(f"{name}-{seed}")
            print(name, seed, "FAILED", e, open("/content/server.log").read()[-1500:], flush=True)
finally:
    if proc: proc.kill(); proc.wait()
takes = glob.glob("/content/voice/*.wav")
assert takes, "no take was spoken: see the errors above and /content/server.log"
subprocess.run("cd /content/voice && zip -q ../voice.zip *.wav", shell=True, check=True)
files.download("/content/voice.zip")
print("SPOKEN" if not failed else f"INCOMPLETE: {len(takes)} takes spoken, these failed: {', '.join(failed)}")
'''

CLEAN = r"""#@title 3. After the download: delete the voice and stop the computer
import os, shutil
from google.colab import runtime
for f in (JOB["sample"], "voice.zip"):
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
    say = {b["id"]: b["say"] for b in json.loads((project / "reel.json").read_text())["blocks"] if b.get("say")}
    if bad := set(ids) - set(say):
        raise SystemExit(f"no line to speak for {sorted(bad)}")
    return {n: say[n] for n in ids or say}


def job(a):
    words = a.sample.with_suffix(".txt")
    for f in (a.sample, words):
        if not f.exists():
            raise SystemExit(f"no {f}: the clone needs the voice sample and the exact words spoken in it")
    return {"say": lines(a.project, a.ids), "seeds": [int(s) for s in a.seeds.split(",")],
            "sample": a.sample.name, "words": words.read_text().strip()}


def fill(cell, a):
    for k, v in {"@REL@": RELEASE[0], "@ASSET@": RELEASE[1], "@REPO@": GGUF[0], "@FILE@": GGUF[1]}.items():
        cell = cell.replace(k, v)
    return cell.replace("@JOB@", json.dumps(job(a), ensure_ascii=False))


def notebook(cells):
    code = [{"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": c.splitlines(True)} for c in cells]
    meta = {"accelerator": "GPU", "colab": {"gpuType": "T4", "provenance": []}, "kernelspec": {"name": "python3", "display_name": "Python 3"}}
    return {"nbformat": 4, "nbformat_minor": 0, "metadata": meta, "cells": code}


def main():
    a = options()
    out = a.project / "voice.ipynb"
    out.write_text(json.dumps(notebook([fill(c, a) for c in (INSTALL, SPEAK, CLEAN)]), ensure_ascii=False, indent=1))
    print(f"{out}\nUpload to Colab, then put {a.sample} in the Files panel before cell 2")


main()
