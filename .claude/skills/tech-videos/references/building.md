# reel.json, reel.py and the look

## reel.json

`{"title": …, "blocks": […]}`, in speaking order. Add `"music": "path"` only if the owner asks for music.

- A Gemini clip: `{"id": "I", "clip": "intro.mp4", "end": 9.72, "caption": …, "times": […]}`. `end` is just after the last word.
- A cloned line: `{"id": "L1", "say": …, "caption": …}`; `pick.py` adds `take` and `times`.

`say` is what the voice engine reads. For the VoxCPM2 clone, write **English words in English letters, Hindi words in Devanagari, numbers as
English words, and spelled-out letters apart**: "Number two, Awesome Design M D: … Apple, Nike और Tesla के style में!", "A I", "D M", "G-Sap".
The fallback `speak.py` needs everything in Devanagari instead (सेवेंटी एट, ए आई, डी एम). If Whisper hears a name wrong in both takes,
respell it. Commas make short pauses.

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
- One heavy job at a time: this Mac has 8 GB of memory.

## Showing the t-shirt's print

The print sits at y 900-970 of the 1280 clip, below the normal split layout, so it would never be seen. Bake with `TALL=1280` and copy the
"smaller avatar" lines from `S/examples/five-repos.extra.css` (avatar at 0.875, captions at 836, window 376-821). Check it in a snapshot.

Don't name a card `c1`, `c2`…: captions use those ids, and the card's animation then hides the caption.
