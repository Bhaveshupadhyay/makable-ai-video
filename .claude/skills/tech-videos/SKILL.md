---
name: tech-videos
description: Makes a tech/AI Reel in the owner's own style, a 35-50 s vertical video that shows how to use an AI tool or automate something, in Hinglish. The Gemini avatar says the hook and the honest verdict, a VoiceBox clone of the same voice narrates the middle over animated cards and screen recordings, and it ends with "comment a word and I'll DM you the guide, and follow". Use when the user asks for a tech video, a tech Reel, an AI-tool or automation video, a Reel about a GitHub repo, or shares a tech creator's Reel to remake. Not for product demos (make-video) or animated stories (make-animation).
argument-hint: "[tool or topic, GitHub link, or a Reel file to model it on]"
---

# Making a tech Reel

The request: $ARGUMENTS

`S` below is this skill's folder. Work in `RUN/tech-reel-NN/` of the makable-videos project, the next free number.
The finished model to copy is `RUN/tech-reel-01/` (OmniRoute); its words and scenes are also in `S/examples/`.

## The owner's rules

- **Hinglish, never pure Hindi.** Hindi grammar and small words, English for everything people say in English: free,
  limit, connect, save, short, add, send, companies, steps, automatic, guide.
- **Numbers are spoken in English**: "seventy-eight", "three steps". Never "अठहत्तर" or "तीन". This covers the Gemini clips too.
- **No background music.** Sound effects on the visible actions stay. `reel.json` has no `music` key unless they ask.
- **Voice: the VoiceBox clone** on this Mac. Not Google's cloning (turned down 2026-12-27), not ElevenLabs. No lip-sync.
- **The hook and the ending keep their shape** in every Reel (below). They are what gets the views.
- **Only true claims.** Read the tool's own page the same day. Say what "free" really means, and give one honest limit.
- Models run on this Mac or Colab. Never Modal without checking what's left of its free credit.
- **The Instagram account is @shipwithbhavesh**: use it on the comment, DM and follow cards.
- **The ask is a comment, not a link or a DM** (since 2026-12-27): one short word, "tool" unless they choose another.
- **No Gemini logo on screen** (since 2026-12-27): every Gemini clip goes through `clean.mjs`.
- **"Claude" must never sound like "cloud"**: write क्लॉड for both the clone and Gemini, and check the vowel (`references/gemini.md`).
- Don't post anything or send DMs. The owner posts.

## The shape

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
4. **Gemini clips.** Two 10 s clips on the website: `S/references/gemini.md`. Save as `intro.mp4` and `verdict.mp4`.
   Run `hear.sh` on each: every word must be right, or make it again. Then **take Gemini's logo off every clip**:
   `node S/scripts/clean.mjs PROJECT/intro.mp4`, about 2 minutes each, in the background. Do it before step 6, and look at the
   bottom right corner of a few frames afterwards.
5. **Cloned lines.** Run in the background, about 30 s a take:
   `~/.venvs/tech-voice/bin/python S/scripts/speak.py PROJECT`. It makes two takes a line. Then `hear.sh PROJECT/voice/*.wav`,
   and `pick.py PROJECT L1 7` for the take whose words are all right. If neither is, respell the word or use `--seeds 33,48`.
6. **Pictures.** `bake.sh PROJECT intro.mp4 verdict.mp4` for the cut-outs, `node shot.mjs URL OUT.png` for real pages, and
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
