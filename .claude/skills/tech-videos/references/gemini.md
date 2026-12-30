# The avatar clips, on gemini.google.com

Uses the owner's Chrome through the Claude extension (load the `anthropic-skills:chrome-browser` skill first) and their
Google AI Pro plan: 500 video seconds a month, 10 s a clip, about 3 minutes to make. A one-tool Reel has two clips (20 s), a list of repos one.

1. New chat → tools menu (+) → **Create video** (sometimes under **More tools**). Take a screenshot after each menu
   opens and before clicking in it: a click sent too early opens a sample prompt instead.
2. Type `@`, choose the avatar. Choose **Portrait 9:16**.
   First attach the look, `~/.config/makable-shorts/me/tech-look.png` (a frame with the right shirt, print and room; upload it to the
   hidden file input with `file_upload`, not through the menu). Without it Gemini invents a new background each time.
3. Paste the prompt, take a screenshot, then click send at its place in that screenshot. The page moves when the prompt grows.
4. Wait, then download the clip and move it into the project.

## Prompt that works

> Create a 10-second vertical video of my avatar talking straight to the camera like an excited Indian tech creator filming
> an Instagram Reel. One continuous shot, no cuts. BACKGROUND: exactly the same
> room as in the attached picture: a dark, blurred wall with a blue glowing lamp on the left and a warm orange lamp on the right, same
> positions, same lighting. It never changes. FRAMING: chest-up at eye level, face centered in the upper half,
> locked-off camera, no zoom. PERFORMANCE: starts speaking immediately in the first frame, high energy, fast and
> conversational, eyebrows raised, leaning in slightly, natural hand gestures at chest height that match the words, hands
> never covering the mouth. CLOTHES: a plain black crew-neck t-shirt, not camouflage, no pattern. Printed in white high on the
> chest, just below the collar: a small Instagram camera logo and beside it, on one line, the text "@shipwithbhavesh". The print stays
> sharp and unchanged for the whole video, and the hands stay below it. LANGUAGE: natural spoken Hinglish, Hindi mixed with English words, native Indian accent, numbers
> said in English. DIALOGUE, spoken exactly once, word for word: "…"

For the verdict, use "honest and energetic, fast and conversational" as the performance. The first Reel's clips said
"natural spoken Hindi" for LANGUAGE; the Hinglish wording is new, so check the first clip made with it.

## "Claude" that sounds like "cloud"

Written as "Claude", the name came out right in one clip and as "cloud" twice in another. Whisper writes "cloud" either way,
so it can't tell. Write **क्लॉड** in the dialogue and add before DIALOGUE: "PRONUNCIATION: the name क्लॉड is the AI called
Claude, one short syllable that rhymes with 'broad' and 'fraud'. It is never 'cloud'." Then run
`~/.venvs/media/bin/python S/scripts/vowel.py CLIP,start,end` around the word. Right: the second number stays around
900-1100 in the middle. Wrong: it starts near 1300-1500 and slides down.

## "Gemini" is "jeh-muh-nai"

The owner turned down "Gemi-nee" (2026-12-28). Write **जेमिनाई** in the dialogue and add: "PRONUNCIATION: the name जेमिनाई is said JEH-muh-nai;
its last syllable rhymes with 'eye' and 'sky'. It is never 'Gemi-nee'." Also ask for "my avatar's own natural voice, a warm, low, relaxed
male chest voice, not high-pitched": "shocked, like breaking news" raised it from about 145 Hz to 157, and the owner heard a different voice.

If Gemini says "I seem to be encountering an error", use its **Try again** once or twice. That isn't a refusal.

## What it refuses

The ending ("I'll send you the guide, copy the link, DM me, follow the page"): refused twice with "I can't make videos
of real people in situations like that". Don't try to get around a refusal. The clone says that line over cards.

## Its logo

The sparkle in the bottom right corner comes off with `clean.mjs`, which runs github.com/GargantuaX/gemini-watermark-remover
(MIT) on this Mac. Its code isn't in this repo: `clean.mjs` installs it from npm and takes the newest 1.x on every run, so when
Gemini changes its logo, their fix arrives by itself. It was read at v1.0.48; newer versions aren't. If a clip still shows the
logo, or `clean.mjs` can't place it, look at that repo's issues. That tool re-compresses the whole clip at a low quality, so `clean.mjs`
lays only its repaired patch over the original picture and copies the sound. The original stays as `CLIP.original.mp4`.
Google's invisible SynthID mark is still in the clip, so Instagram may label the Reel as AI.
