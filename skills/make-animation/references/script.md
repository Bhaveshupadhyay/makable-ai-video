# script.json for an animated Short

The same file as a demo's (`${CLAUDE_PLUGIN_ROOT}/shorts/script.py` has the format), with a storyboard, and no intro
or outro: the video opens on its first shot and ends on its last.

```json
{
  "style": "Stylized 3D medical-explainer CGI, glossy Pixar-like render, soft studio light, clean cyan-to-white radial gradient background",
  "characters": [
    {"name": "man", "look": "a bald cartoon man, round friendly face, plain blue t-shirt, grey shorts, barefoot"}
  ],
  "scenes": [
    {
      "text": "[surprise-wa] अगर पच्चीस मीटर ऊँचे पेड़ से नारियल सीधा आपके सिर पर गिरे… तो क्या खोपड़ी बचेगी?",
      "footage": "shot-01",
      "shot": {
        "still": "The man sits at the foot of a tall coconut palm, eyes closed, smiling; low angle looking up the trunk",
        "motion": "The camera tilts up the trunk; a coconut snaps loose and falls toward him; it freezes just above his head",
        "characters": ["man"]
      }
    },
    {
      "text": "एक नारियल डेढ़-दो किलो का होता है, और गिरते-गिरते अस्सी किलोमीटर प्रति घंटे तक पहुँच जाता है।",
      "footage": "shot-02",
      "shot": {
        "still": "Side view of one green coconut falling past the palm trunk, glowing cyan speed streaks behind it",
        "motion": "The coconut falls in slow motion, the streaks stretching; the camera tracks down with it"
      }
    }
  ],
  "title": "क्या नारियल आपकी खोपड़ी तोड़ सकता है?",
  "description": "… Source: Barss, Journal of Trauma, 1984",
  "language": "hi",
  "hooks": {
    "H1": "अगर पच्चीस मीटर ऊँचे पेड़ से नारियल सीधा आपके सिर पर गिरे… तो क्या खोपड़ी बचेगी?",
    "H2": "एक नारियल आपकी खोपड़ी तोड़ सकता है, और ये मज़ाक नहीं है।",
    "H3": "अस्सी किलोमीटर प्रति घंटे की रफ़्तार से आता एक नारियल… सीधा आपके सिर की तरफ़।"
  },
  "hook": "H1",
  "hook_kinds": {"H1": "climax first", "H2": "contrarian", "H3": "did you know"}
}
```

- **`footage`:** `shot-01`, `shot-02`, … in order, one per scene. Each shot is its own clip.
- **`caption`:** what the captions show, when it isn't `text`. For a Hindi Short, write each line in Hinglish
  (Hindi in Latin letters: "agar pachchees meter oonche ped se ek nariyal…"), word for word with `text` and with
  no tags, unless the user wants Devanagari. **Numbers are always digits in a caption**, whatever words the narrator
  says them in: "25 meter" (not "pachchees meter"), "80 kilometer prati ghante", "1.5-2 kilo". `new --captions-at bottom` puts the captions low in the frame.
- **`text`:** what's said over the shot, 7 to 19 words with Omni (3 to 8 seconds), 7 to 15 with H3 (3 to 6.5), with tags as `/make-video`'s
  [script.md](../../make-video/references/script.md) describes them. The first scene's text is the hook: the same
  words as `hooks[hook]`.
- **`shot`:** `still`, `motion`, `characters` (by name), `follows` (true when it continues the shot before, in the
  same place), and `end_still` (only for a model that takes a last frame: H3, not Omni). See [shots.md](shots.md).
- **`animator`** in a shot: who animates that shot alone, if not the run's animator (`"omni-1.2"` in an H3 run).
  A devotional Short is all Omni ([shots.md](shots.md)). H3 fills open sky with specks, leaves or wisps, whatever the words.
- **`intro_line`** and **`outro_line`** stay empty: the hook is shot 1's text, and the sign-off is the last shot's.
- **`format`:** `"devotional"` for a story from the scriptures, and **`hook_scenes`**: how many scenes its hook is said
  over (2 or 3). `check-script` then holds it to its own opening (below).
- **`pause`:** seconds of silence after the line, before the next shot (0.35 unless you say otherwise). 0.1 where the
  sentence runs on into the next shot, so a quick cut doesn't break it up.
- **`sounds`:** the scene's sound effects from the user's sound library (`{"sound": "fire", "under": true}`,
  `{"sound": "sub-boom", "at": "क्रोध"}`), as [sounds.md](sounds.md) says. Leave it out when there's no library.

## What `check-script` holds it to

Errors (the video can't be made):
- no `style`; two characters with one name; a character without a look;
- a scene without a shot, or a shot without a still or a motion;
- a shot naming a character who isn't in `characters`;
- two scenes with the same footage;
- text, captions, logos, brands or watermarks asked for in the style, a look, a still or a motion;
- a sound the library doesn't have, a sound landing on a word its scene doesn't say, or at seconds outside it.

Warnings (it can be made, but may not look or sound right):
- a shot said in under 3 or over 8 seconds with Omni, or under 3 or over 6.5 with H3: it won't fit a clip;
- fewer than 4 or more than 6 shots with Omni, or than 6 or 8 with H3; or narration far from 30 seconds;
- in a devotional Short instead: fewer than 17 or more than 25 shots, fewer than 5 starting in the first 10 s, no `hook_scenes`, a shot under 1 s, narration far from 60 seconds, a
  hook of more than 13 words, or a shot over 2.5 s starting in the first 10 s, or over 3.3 s in the first 25, or H3 animating any of it;
- tags a narrator won't perform, or more than three of them;
- more than 3 sounds in a scene, more than one one-off sound every 2.5 s, more than 2 hushes, a background sound
  played once (or a one-off one under a scene), a hush with no music, or sounds with no library in run.json.
