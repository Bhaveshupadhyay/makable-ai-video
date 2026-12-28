# reel.json, reel.py and the look

## reel.json

`{"title": …, "blocks": […]}`, in speaking order. Add `"music": "path"` only if the owner asks for music.

- A Gemini clip: `{"id": "I", "clip": "intro.mp4", "end": 9.72, "caption": …, "times": […]}`. `end` is just after the last word.
- A cloned line: `{"id": "L1", "say": …, "caption": …}`; `pick.py` adds `take` and `times`.

`say` is what the voice engine reads: **everything in Devanagari, English words and numbers spelled as they sound**
(सेवेंटी एट, थ्री स्टेप्स, ए आई, ओमनी रूट, डी एम). Digits and Latin letters come out wrong.
If Whisper hears a name wrong in both takes, respell it: Groq only worked as ग्रॉक, with a comma before it. Commas make short pauses.

`caption` is romanised Hinglish: groups of 1-4 words split by `/`, `*blue*`, `_blue italic serif_`, digits for numbers
(`*78*`). It needs one word per spoken word, so "seventy-eight" is one. `pick.py` prints both side by side;
`--merge 7` joins a word Whisper split, `--split 3` cuts one it joined.

## reel.py

`W("L1", 6)` is the second when word 6 (from 0) of block L1 is spoken: put every change and sound on a word. `V["L1"][0]` is
when a block starts, `after("L1")` when the next does. Scenes must cover the Reel with no gap; build.py stops if not.

- `card(id, start, Look(y, height, title, icon, pill), body)` gives `(html, js)`; add the card's own animation to the js: the dark window with blue handles and a cursor.
  `icon` is claude, omni, gh, "" or a picture such as `providers/gemini.svg`.
- `scene(id, kind, (start, end), (html, js))`: kinds are `split` (card above, head below), `light`, `dark` (blurred), `full` (face).
  Alternate light and dark. It adds a whoosh at the cut.
- `face(clip, start, end, offset)` for the head in a `split` scene; `offset` is the time inside the clip.
- `pop(selector, time)`, `typed(id, lines, from, to)`, `snd(name, time, dB)` with ghost-editor's sounds (pop-1, click-1,
  tick-1, ding-1, impact-1, tech-ui-error, tech-ui-confirm, typing-1, send-swoosh).
- `guide(block, (page word, FREE word), (title, commands, steps), icon)`, `comment(block, (comment word, DM word, share word), "tool", "shipwithbhavesh")`,
  `follow(block, tap word, "@shipwithbhavesh", "Helping you build smarter with AI<br>AI tools • Programming • Workflows")`: the ending every Reel shares.

The look is in `assets/style.css`; put a Reel's own rules in its `extra.css`.

## Things that went wrong once

- **A video inside a timed scene, or a scene shown with `tl.set`, starts blank in the render** though the preview looks right.
  `face()` and the `@@` markers in the full-frame scene keep the video at the top level. Keep them.
- A loud sound on a spoken word hides it. Keep sounds that land on speech at -18 dB or lower.
- `hyperframes remove-background` is far too slow here; `cutout.swift` uses macOS's own person detection.
- Free lists change. Only show a company's logo as free if the tool lists it as free today.
- One voice job at a time: this Mac has 8 GB of memory.
