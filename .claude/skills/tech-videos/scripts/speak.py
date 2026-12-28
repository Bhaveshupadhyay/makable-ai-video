"""Speaks a Reel's lines in the owner's cloned voice, with VoiceBox's Hindi engine (Chatterbox Multilingual on MLX), on this Mac.
  ~/.venvs/tech-voice/bin/python speak.py PROJECT [block ids] [--seeds 7,21] [--sample voice.wav]
Reads PROJECT/reel.json; writes PROJECT/voice/<id>-<seed>.wav for every block with a "say". About 1 minute a take, one at a time."""

import argparse
import json
import time
from pathlib import Path

import mlx.core as mx
import numpy as np
import soundfile as sf
from huggingface_hub import snapshot_download
from mlx_audio.tts.models.chatterbox.chatterbox import Model

p = argparse.ArgumentParser()
p.add_argument("project", type=Path)
p.add_argument("ids", nargs="*")
p.add_argument("--seeds", default="7,21")
p.add_argument("--sample", default=str(Path.home() / ".config/makable-shorts/me/tech-voice.wav"))
a = p.parse_args()
say = {b["id"]: b["say"] for b in json.loads((a.project / "reel.json").read_text())["blocks"] if b.get("say")}
if bad := set(a.ids) - set(say):
    raise SystemExit(f"no line to speak for {sorted(bad)}")
out = a.project / "voice"
out.mkdir(exist_ok=True)
model = Model.from_pretrained(
    snapshot_download("mlx-community/chatterbox-multilingual-v3"), s3_tokenizer_repo="mlx-community/S3TokenizerV2"
)
for seed in map(int, a.seeds.split(",")):
    for n in a.ids or say:
        t = time.time()
        mx.random.seed(seed)
        x = np.concatenate(
            [
                np.asarray(r.audio).squeeze()
                for r in model.generate(
                    say[n],
                    ref_audio=a.sample,
                    lang_code="hi",
                    verbose=False,
                    exaggeration=0.5,
                    cfg_weight=0.5,
                    temperature=0.8,
                    repetition_penalty=1.2,
                )
            ]
        )
        sr = int(getattr(model, "sr", None) or 24000)
        sf.write(out / f"{n}-{seed}.wav", x, sr)
        print(n, seed, f"{len(x) / sr:.1f}s in {time.time() - t:.0f}s", flush=True)
