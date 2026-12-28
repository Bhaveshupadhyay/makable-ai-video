# The cloned voice, on free Colab

The voice is VoxCPM2 (Apache-2.0, so fine for a Reel that earns money), given a sample and **the exact words spoken in it**. Then it
carries on in the sample's own delivery. The owner chose this on 2026-12-28.

- The sample is `~/.config/makable-shorts/me/tech-voice-excited.wav`, the first 9.6 s of Reel 02's avatar clip, with its words in the `.txt`
  beside it. Neither is in this repo. Keep them together: with wrong words the clone goes wrong.
- **No written direction** such as "(very excited)". It raised the pitch, which the owner disliked, and about half of 20 takes of two short
  Hindi lines had made-up extra words.

## Steps

1. `python3 S/scripts/colab.py PROJECT`, or with block ids for only those lines.
2. In the owner's Chrome (load the `anthropic-skills:chrome-browser` skill first), open colab.research.google.com, upload
   `PROJECT/voice.ipynb`, and connect to a free T4 GPU. Never buy units. If a sign-in or payment appears, stop and ask.
3. Run cell 1 and wait for `INSTALLED`. Open the Files sidebar and put the sample in its "Upload to session storage" input with
   `file_upload`: cell 2's own upload button is in a frame the tools can't reach, and it isn't shown when the sample is already there.
   Then run cell 2 and wait for `SPOKEN`; it downloads `voice.zip`.
4. Unzip it into `PROJECT/voice/` and check that every line is there.
5. Run cell 3: it deletes the voice from Colab and stops the computer. Never make a public link to the notebook's voice.

The same seed gives the same take again later, except for the first line spoken after the model loads. Checked with Reel 02's seven lines
at seed 33: six were identical, and the first had the same words in a slightly different take.
