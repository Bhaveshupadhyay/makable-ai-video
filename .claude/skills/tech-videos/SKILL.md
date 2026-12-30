---
name: tech-videos
description: Makes a tech/AI Reel in the owner's own style, a 35-50 s vertical video that shows how to use an AI tool or automate something, in Hinglish. The Gemini avatar says the hook and the honest verdict, a Drama 3 clone of the same voice, with emotion tags, narrates the middle over animated cards and screen recordings, and it ends with "comment a word and I'll DM you the guide, and follow". Use when the user asks to create or plan a tech video or tech Reel, asks for its script, hook or ideas, shares a tech Reel's numbers or feedback, asks for an AI-tool or automation video, a Reel about a GitHub repo, or shares a tech creator's Reel to remake. Not for product demos (make-video) or animated stories (make-animation).
argument-hint: "[tool or topic, GitHub link, or a Reel file to model it on]"
---

# Making a tech Reel

The request: $ARGUMENTS

`S` below is this skill's folder. Work in `RUN/tech-reel-NN/` of the makable-videos project, the next free number.
The finished models to copy are `RUN/tech-reel-01/` (OmniRoute, one tool) and `RUN/tech-reel-02/` (five repos, a list); their words and
scenes are also in `S/examples/`.

## Lessons from earlier tech videos (first, every time)

`S/lessons.md` is loaded here each time this skill starts:

!`cat ~/.claude/skills/tech-videos/lessons.md`

If the lessons aren't shown above, read `S/lessons.md` before anything else. Follow them for every idea, hook and script, and name the ones
used when showing the script. Where a lesson marked as awaiting the owner's OK differs from a rule below, ask; don't switch silently.
When the owner gives feedback or a Reel's numbers, add them to that file, not to the animated videos' lessons.

## The owner's rules

- **Hinglish, never pure Hindi.** Hindi grammar and small words, English for everything people say in English: free,
  limit, connect, save, short, add, send, companies, steps, automatic, guide.
- **Numbers are spoken in English**: "seventy-eight", "three steps". Never "अठहत्तर" or "तीन". This covers the Gemini clips too.
- **No background music.** Sound effects on the visible actions stay. `reel.json` has no `music` key unless they ask.
- **Voice: the Fish Audio Drama 3 clone** on free Colab (chosen 2026-12-29), with emotion tags placed by the rules in
  `references/voice.md`, never at random. VoxCPM2 (`colab.py`) is the fallback, with no tags. Not Google's cloning (turned down 2026-12-27),
  not ElevenLabs. No lip-sync. `speak.py`, the older VoiceBox clone on this Mac, is only a fallback, and only if the owner agrees: they
  found it flat.
- **Two formats.** *One tool*: the shape below, with its hook and ending. *List of repos* (approved 2026-12-28, first used in `RUN/tech-reel-02/`):
  a ~4 s hook with the result and what to do, one line per repo, one honest limit, then "comment repo" and follow, ~30 s in all; no
  "भाई" opening and no verdict clip.
- **Only true claims.** Read the tool's own page the same day. Say what "free" really means, and give one honest limit.
- Models run on this Mac or Colab. Never Modal without checking what's left of its free credit.
- **The Instagram account is @shipwithbhavesh**: use it on the comment, DM and follow cards.
- **The ask is a comment, not a link or a DM** (since 2026-12-27): one short word, "tool" unless they choose another.
- **The avatar always wears a plain black t-shirt printed with the Instagram logo and @shipwithbhavesh** (since 2026-12-28), never the
  avatar's own camouflage one. Check the print's spelling frame by frame.
- **The background is always the same room** (since 2026-12-28): dark blurred wall, blue lamp on the left, warm orange lamp on the right.
  Attach `~/.config/makable-shorts/me/tech-look.png` to every Gemini clip; see `references/gemini.md`.
- **No Gemini logo on screen** (since 2026-12-27): every Gemini clip goes through `clean.mjs`.
- **"Claude" must never sound like "cloud"**: write क्लॉड for both the clone and Gemini, and check the vowel (`references/gemini.md`).
- Don't post anything or send DMs. The owner posts.

## The shape (one tool; a list of repos has its own, above)

| Time | Beat | On screen |
|---|---|---|
| 0-10 s | **Hook**, Gemini clip: "भाई," + a daily pain flipped into a promise, then "क्योंकि GitHub पर एक free tool आया है, जो…" | Two-line title over the head popping out of a frame; the pain in red, then the flip in blue |
| 10-26 s | **Middle**, cloned: the name, one big number, what it does by itself, one extra benefit, three steps | A new card every 2-3.5 s |
| 26-35 s | **Verdict**, Gemini clip: "पर एक सच सुन लो:" + the honest limit + when to use what | Full-frame face for ~1.5 s, then the head beside a card |
| 35-45 s | **Ending**, cloned: "इसका पूरा setup guide मैं तुम्हें free में send कर दूँगा। बस comment में **tool** लिखो, और मैं तुम्हारे DM में share कर दूँगा। और हाँ, उससे पहले page को follow ज़रूर कर लेना!" | Guide page, "tool" typed as a comment and the guide arriving by DM, Follow turning into Following |

## Steps

1. **Topic and facts.** From a link, read the README, price and limits. From someone's Reel, transcribe it with
   `S/scripts/hear.sh`, look at its frames, and note hook, beats, claims and ending. Keep the structure and write new
   words, never their sentences, and check every claim yourself. Put the facts, with dates, in `script.md`.
2. **Script.** Write all blocks, about 24 words for each Gemini clip and 6-18 for each cloned line. **Show it to the owner
   and wait for a yes** before using Gemini video seconds, unless they said to go straight through.
3. **Setup.** `S/scripts/new.sh PROJECT`, then edit `reel.json` (blocks in speaking order; see `S/references/building.md`).
4. **Gemini clips.** On the website, 10 s each: `S/references/gemini.md`. Save the hook as `intro.mp4`, and for the one-tool format the
   verdict as `verdict.mp4`. A list of repos has only `intro.mp4`.
   Run `hear.sh` on each: every word must be right, or make it again. Then **take Gemini's logo off every clip**:
   `node S/scripts/clean.mjs PROJECT/intro.mp4`, about 2 minutes each, in the background. Do it before step 6, and look at the
   bottom right corner of a few frames afterwards.
5. **Cloned lines.** Tag the `say` lines (rules in `S/references/voice.md`), then `python3 S/scripts/drama3.py PROJECT` writes
   `PROJECT/voice.ipynb`, with two takes a line. Run it on a free Colab GPU with the voice sample: `S/references/voice.md`. About
   5 minutes of setup, then 20-50 s a take. Then `hear.sh PROJECT/voice/*.wav`
   (`SPOKEN=en hear.sh …` for a line all in English), and `pick.py PROJECT L1 7` for the take whose words are all right. If neither
   is, respell the word or use other `--seeds`.
6. **Pictures.** `bake.sh PROJECT intro.mp4` for the cut-outs, with `verdict.mp4` added only if step 4 made one, `node shot.mjs URL OUT.png` for real pages, and
   the tool's own logo. A real screen recording of the tool beats a drawn card: ask the owner for one when the tool has a screen.
7. **Scenes.** Adapt `reel.py`, then `~/.venvs/media/bin/python S/scripts/build.py PROJECT`.
8. **Look before rendering.** With `HF=~/.claude/skills/ghost-editor/scripts/hf.sh`, from `PROJECT/edit`: `$HF lint .` must
   have no ✗, then `$HF snapshot . --at 0,1.9,...` in the middle of every scene, and look at them.
9. **Render** in the background, 3-5 min: `$HF render PROJECT/edit -o PROJECT/<tool>-reel.mp4`.
10. **Check the finished file**, not only the previews: `cuts.py PROJECT VIDEO`, then look at `cuts.jpg` for blank scenes,
    wrong captions and overlaps. Loudness about -14 LUFS, peak below -1 dBFS. Run `hear.sh` on it too.
11. **Setup guide.** The Reel promises one, so write `setup-guide.md` in Hinglish from the tool's docs, and say whether its
    commands were run.
12. **Hand over** with SendUserFile: the Reel and the guide. Say what differs from the request, what wasn't tested, and
    that you checked the voice by transcription, not by ear.

Never read or print keys.
