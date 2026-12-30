# The cloned voice, on free Colab

**Since 2026-12-29 the voice is Fish Audio Drama 3** (`scripts/drama3.py`), because it takes emotion tags inside the line, like ElevenLabs.
The owner heard the test takes (`RUN/drama3-test/drama3-all-takes.m4a`) and said the emotions sound awesome. It clones the same sample,
with its words. VoxCPM2 (`scripts/colab.py`, below) stays as the fallback: it would speak a tag aloud, so take the tags out first.

## Emotion tags: where they go

A tag colours the words right after it, until the next tag. Put one only where the words themselves carry that feeling: a viewer
must be able to tell why the voice laughed or got annoyed. Never add one at random to "add energy".

- **Match the meaning.** `[surprised]` on a visible change or a fact that is hard to believe. `[excited]` on a payoff or a win.
  `[laughs]` for disbelief at a before/after, or something absurd, after the setup and never before it. `[sighs]` on a pain point
  (hours wasted, a tool that failed). `[whispering]` for a secret or a little-known trick. `[angry]` only at a shared annoyance,
  such as paying for something free, never at the viewer or a person.
- **Keep names and numbers clear.** No tag on "Number one, detailed geometry" or a tool's name. Put it on the payoff after the colon:
  `Number one, detailed geometry: [surprised] डिब्बे गए, असली auto आया।`
- **Leave about half the lines plain**, so the tagged ones stand out. Never the same tag on two lines in a row. One tag a line, and
  a short line never takes two. Only a longer line that turns can take a second one
  (`[sighs] Three hours waste किए thumbnail बनाने में, [surprised] और ये ten seconds में हो गया!`).
- **The biggest feeling goes on the biggest moment**: the final reveal before the ending, not the first step.
- **The ending ask stays warm and plain**: no `[angry]`, `[sighs]` or `[whispering]` on "comment करो" or "follow कर लेना".
- **Tags are English words in brackets** in `say` only. Never in `caption`: pick.py counts caption words against what Whisper heard,
  and the tags aren't spoken. Tested and never read aloud: `[laughs] [excited] [angry] [sighs] [surprised] [whispering]`, and Hindi
  ones (`[हँसते हुए]`, `[गुस्से में]`). Any other tag needs a test take first.
- Write the tags into `script.md` too, so the owner sees them when approving the script.

## Drama 3 steps

1. `python3 S/scripts/drama3.py PROJECT`, or with block ids for only those lines. It writes `PROJECT/voice.ipynb`, two takes a line.
2. Upload it to Colab in the Colab account's Chrome, connect a free T4 (never buy units), run cell 1 and wait for `INSTALLED`
   (about 5 minutes: a 14.4 GB download).
3. Put the sample in the Files panel's "Upload to session storage" input with `file_upload`, then run cell 2 and wait for `SPOKEN`.
   About 70 s for the first take, then 20-50 s each. It downloads `voice.zip`: unzip it into `PROJECT/voice/`.
   If it ends with `INCOMPLETE` instead, it still downloads the takes that worked and names the ones that failed (`<id>-<seed>`).
   Unzip that `voice.zip` into `PROJECT/voice/` first (cell 2 clears the session's takes when it runs again), then run
   `drama3.py PROJECT <failed ids> --seeds <their seeds>` for a new notebook, open it in the same Colab session, run cell 1
   (quick now: audio.cpp and the model are already there) and cell 2, and unzip its `voice.zip` into `PROJECT/voice/` too. Retry
   once; a take that fails twice is reported to the owner with the server log the cell printed. Either way, go on to step 4.
4. Run cell 3 (deletes the voice, stops the computer). Then `hear.sh` and `pick.py` as for any take. Whisper checks the words, not the
   feeling: say so when handing over, and let the owner judge the emotions by ear.

If no T4 is free ("No backend with GPU available"), cancel and try again a few minutes later.

# VoxCPM2 (fallback)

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
