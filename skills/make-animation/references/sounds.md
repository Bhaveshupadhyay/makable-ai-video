# Sound effects

A good Short is more than a voice and music. Under them run small sounds: fire crackles when a pyre is on screen, a
deep boom lands on the word "anger", and the music falls silent just before the biggest hit. They come from the user's
**sound library**, and you place them, scene by scene, in `script.json`.

## The library

`makable-shorts me` prints where it is (`sounds`). It's the folder `SHORTS_HOME/sounds/`, and a new run takes it
(run.json's `sounds`; `new RUN --sounds FOLDER` for another, `""` for none). With no library, write no sounds.

Read its `sounds.json` before writing any cues. Each sound has:
- a `name`, which is what a cue asks for (`sub-boom`, `conch`, `fire`);
- `use`, which says when it fits;
- `loop`: whether it's a background sound (`true`) or plays once;
- its takes: `sub-boom.mp3` is the main one, and `sub-boom-2.mp3` and later ones are alternatives. Ask for one by
  its file name without `.mp3` (`sub-boom-2`) so that two booms in one video don't sound the same.

Use only what's there. If a moment needs a sound the library lacks (a peacock, a waterfall), leave it out, and name
it in your report so the user can add it.

## How a good Short uses them

This comes from a devotional Short that does it well: 33 sounds in 2:18, about one every 4 seconds.

1. **The sound follows the picture.** Fire on screen means `fire`; the sea means `ocean`; a baby means `baby-cry`.
   The place gets a background sound under the whole shot.
2. **Big moments get a low hit.** Anger, a shocking reveal, or a line that lands hard gets `sub-boom`, `braam` or
   `impact` on its word. A fall is `fall` on the cut, then `thud` where the body lands.
3. **A shimmer is rare: once in a video at most, and often not at all** (the user's choice, 2026-12-01). It goes only
   where the picture shows it, at that moment: a god materialising out of light, or a boon's light visibly landing. Never
   on a word that only sounds holy, a child walking in, a face, a name, a question, light that was already there, or
   to fill a gap. Don't put a `chime` or a `harp` there instead: most such moments need no sound. A full
   appearance gets `choir`.
4. **Whooshes go only on big jumps:** into a flashback, into space, to another world. Most cuts get no sound at all.
   A whoosh on every cut sounds cheap.
5. **Background sounds sit under the voice, and hits land between the words.** Land a hit on a cut (often the
   cut after the line that earns it), or on the line's last word. A boom on a word in the middle of a sentence covers
   it: on the first Short made this way, an impact on "श्राप" mid-line fought the voice, and moved to the cut it
   didn't. The library's levels keep hits a little under the voice. Leave them there, except a gentler hit for a
   quiet opening (`"volume": -15`).
6. **The music drops out before the biggest hit.** Give the one or two biggest moments (a fall, the climax) a
   `hush`: the music goes silent for that many seconds before the sound lands, then comes back. Rare is what makes
   it work. Music that plays once (`--no-music-loop`) is over before the end of a longer video: a hush after that has
   nothing to silence.

**For the devotional channel:**

| Moment | Sound |
|---|---|
| a god arrives, a battle begins, the closing "जय …" | `conch` |
| worship, a puja, an aarti | `pooja-bell` |
| a temple | `temple-bell`, or `temple-crowd` under it |
| tapasya, meditation, Shiva | `om`, or `tanpura` under it |
| Shiva's dance or anger | `damru` |
| Shani, an omen | `crow`, with `rumble` under it |
| Ganesha | `elephant` |
| Garuda | `eagle` |
| Durga's lion, Narasimha | `lion` |
| Vasuki, Kaliya, Sheshnag | `snake` |
| Surya's or Arjuna's chariot | `chariot` under it, `horse` once |
| a divine weapon or a beam from the eyes | `beam`, and `blast` where it hits |
| flames erupt ("ज्वाला भड़क उठी") | `fire-burst` |
| something breaks to pieces ("चकनाचूर") | `shatter`, or `explosion` |
| a solemn judgement or vow | `gong` |
| dread, suspense, a demon | `heartbeat`, `horror` under it, `horror-hit` on its appearance |
| a storm, rain, the sea, the forest, night | `storm`, `rain`, `ocean`, `forest`, `night` under it |
| space, a universal form | `cosmic` under it, `riser` into the reveal |

## How many

- **About one every 4 seconds, never to make up the number.** A 60-second Short has about 12 to 15 one-off sounds,
  or fewer, plus background sounds under the shots whose place has a sound. check-script warns only
  when it's busy, at more than one one-off sound every 2.5 seconds.
- **At most 3 in a scene,** and usually 1 or 2: a background sound and one hit.
- **One or two hushes in a video,** for the biggest moments only.
- **The hook's shot gets one:** a `braam` or `impact` on its cut, never a `shimmer`.
  The first second decides whether they scroll on.

## Writing the cues

Each scene has a `sounds` list:

```json
"sounds": [
  {"sound": "fire", "under": true},
  {"sound": "sub-boom", "at": "क्रोध"},
  {"sound": "whoosh-long", "at": "cut"},
  {"sound": "thud", "at": "end", "hush": 1.5},
  {"sound": "gong", "at": 2.4, "volume": -11},
  {"sound": "pooja-bell", "at": "cut", "until": "end"}
]
```

- `sound`: a name or a take from the library.
- `at`: when it lands. It can be:
  - `"cut"`: the scene's start, which is the default;
  - `"end"`: its end, which is the next scene's cut;
  - a word or words the scene says (`"क्रोध"`), quoted exactly as `text` has it;
  - seconds into the scene.

  The sound is placed so that its hit (each take's `hit_at`) lands there: a boom's hit, a riser's top, a bell's
  first strike, a laugh's first big giggle.
- `until: "end"`: it fades out by the scene's end. Check each take's `length` in `sounds.json`. A long sound (the
  choir is 16 s, the conch 12 s, the pooja bells 13 s) rings on into the next scenes, which is right when they carry
  on the moment and wrong when the place changes. Hits and whooshes are short enough to leave alone.
- `under: true`: a background sound under the whole scene instead, looped, fading in and out at its cuts.
- `volume`: how loud, in dB, in place of the library's level. The library already sets each sound's level, by ear
  on a real Short: booms, impacts and whooshes at -12, divine sounds and creatures at -8, background sounds at -14.
  Leave `volume` out unless a sound must sit lower (`-11` for a gentle bell under a quiet line) or higher.
- `hush`: seconds the music drops out before the sound lands, 1 to 2. It's only for the one or two biggest hits.

`makable-shorts check-script` lists each scene's sounds. It errors on a sound the library doesn't have (and says the
closest names), on a word the scene doesn't say, and on seconds outside the scene. It warns on too many sounds,
on more than one shimmer or one in the hook, on a background sound played once, and on a hush with no music. When the video is
assembled, its log prints each sound's time. To make all of them louder or quieter together, use `new RUN --sounds-volume DB` (for
example -3), then `run` again; only `assemble` is redone.

H3's clips carry sound of their own (`--effects`). Leave it off: in the devotional style, every clip came back with the
same chant, whatever the shot showed. The library's sounds are chosen for the moment.
