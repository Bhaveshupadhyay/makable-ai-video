"""Sound effects: a library of them, and where each of a script's cues puts one in the video.

A sound library is a folder of sound files (MP3s) and sounds.json, which says what each is. It's kept in
SHORTS_HOME/sounds/ for every video (`shorts.home`), or wherever run.json's `sounds` says:

    {"sounds": [
      {"name": "sub-boom", "kind": "hit", "loop": false, "volume": 0,
       "use": "anger, a shocking reveal, a line that lands hard",
       "takes": [{"file": "sub-boom.mp3", "length": 2.8, "hit_at": 0.4, "title": "Sub bass boom"},
                 {"file": "sub-boom-2.mp3", "length": 7.3, "hit_at": 0.2, "title": "Cinematic sub kick"}]},
      {"name": "fire", "kind": "ambience", "loop": true, "volume": 0, "use": "fire on screen: a yagna, a pyre",
       "takes": [{"file": "fire.mp3", "length": 60.0, "hit_at": 0.7}]}
    ]}

- `name`: what a cue asks for (`script.Cue`). A take's file name without its extension ("sub-boom-2") asks for
  that take; the name alone, for the first.
- `loop`: a background sound, played under a whole scene and looped to its length; or one that plays once.
- `volume`: how loud it plays against the narration, in dB, unless a cue says otherwise.
- `use`: when it fits, for whoever writes the cues (the make-animation skill's references/sounds.md).
- a take's `hit_at`: when it hits, in seconds: its first moment within 3 dB of its loudest (`peak_at`, which it
  falls back to). A cue lands that on its moment: a boom's hit on a word, a riser's top on a cut, a bell's first
  strike, a laugh's first big giggle. A take whose `status` is "replace" (found wrong, kept until it's replaced)
  isn't used.

The files are levelled alike, so `volume` sets each against the narration: one-off sounds to -12 LUFS at their
loudest moment, background sounds to -20 LUFS over their length, all under -1 dBTP.
"""

import json
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from .compose import Placed
from .tags import without

if TYPE_CHECKING:
    from .script import Cue

LIBRARY = "sounds.json"
MOMENTS = ("cut", "end")  # a cue's `at` that isn't a word: the scene's start, or its end
PUNCTUATION = "\"'“”‘’«»()[]{},.;:!?…।॥-–—"  # around a word, and not part of it


@dataclass(frozen=True)
class Take:
    """One recording of a sound."""

    file: Path
    length: float  # seconds
    hit_at: float  # seconds into it: when it hits, which a cue lands on its moment
    title: str = ""


@dataclass(frozen=True)
class Sound:
    """A sound in the library, by the name cues ask for, with its takes (the first is the one used by default)."""

    name: str
    kind: str
    loop: bool
    volume: float  # dB, against the narration
    use: str
    takes: tuple[Take, ...]


class Library:
    """A sound library's sounds, by name."""

    def __init__(self, folder: Path, sounds: dict[str, Sound]) -> None:
        self.folder = folder
        self.sounds = sounds

    @classmethod
    def load(cls, folder: Path) -> "Library":
        """The library in `folder`.

        Raises:
            FileNotFoundError: there's no sounds.json in it.
            ValueError: sounds.json isn't a library's (see above).
        """
        listing = folder / LIBRARY
        try:
            entries = json.loads(listing.read_text())["sounds"]
            sounds = {}
            for entry in entries:
                takes = tuple(
                    Take(folder / take["file"], float(take["length"]),
                         float(take.get("hit_at", take.get("peak_at", 0.0))), take.get("title", ""))
                    for take in entry["takes"]
                    if take.get("status", "ok") == "ok"
                )  # fmt: skip
                if takes:
                    sounds[entry["name"]] = Sound(
                        entry["name"], entry.get("kind", ""), bool(entry.get("loop", False)),
                        float(entry.get("volume", 0.0)), entry.get("use", ""), takes,
                    )  # fmt: skip
        except (AttributeError, KeyError, TypeError, ValueError) as problem:  # (a take that's null, say)
            raise ValueError(f"{listing} isn't a sound library's list ({problem!r}): see shorts/sounds.py") from None
        return cls(folder, sounds)

    def find(self, name: str) -> tuple[Sound, Take] | None:
        """The sound a cue asks for, and its take: a name ("sub-boom", its first take) or a take ("sub-boom-2")."""
        if name in self.sounds:
            return self.sounds[name], self.sounds[name].takes[0]
        for sound in self.sounds.values():
            for take in sound.takes:
                if take.file.stem == name:
                    return sound, take
        return None

    def names(self) -> list[str]:
        """Everything a cue can ask for: each sound's name, and each of its takes but the first."""
        found = []
        for sound in self.sounds.values():
            found += [sound.name, *(take.file.stem for take in sound.takes[1:] if take.file.stem != sound.name)]
        return found


def spoken(word: str) -> str:
    """A word as it's compared: without the punctuation around it, in one Unicode form (a nukta joined or not), and
    in either case."""
    return unicodedata.normalize("NFC", word.strip(PUNCTUATION)).casefold()


def word_time(text: str, word: str, begin: float, end: float) -> float | None:
    """When `word` (or words: a whole word, or words one after another) is said in `text`, which is said from `begin`
    to `end` seconds: in proportion to the letters before it, as the captions are timed. None if the text doesn't say
    it. Words are told apart by the spaces between them, so a word in Devanagari, with its vowel signs, is one."""
    said = " ".join(without(text).split())
    words, at = [], 0  # each word as it's compared, and where it starts in `said`
    for token in said.split(" "):
        if spoken(token):  # (where the word itself starts: after a quote or a bracket before it)
            words.append((spoken(token), at + len(token) - len(token.lstrip(PUNCTUATION))))
        at += len(token) + 1
    wanted = [spoken(token) for token in without(word).split() if spoken(token)]
    for first in range(len(words) - len(wanted) + 1) if wanted else ():
        if [found for found, _ in words[first : first + len(wanted)]] == wanted:
            return begin + (end - begin) * words[first][1] / max(len(said), 1)
    return None


def moment(cue: "Cue", start: float, length: float, text: str, said: tuple[float, float]) -> float:
    """When a cue lands, in seconds into the video, for a scene that starts at `start` and lasts `length` seconds,
    and says `text` from `said`'s first to its second second (into the scene).

    Raises:
        ValueError: the cue lands on a word the scene doesn't say, or before the scene starts.
    """
    if cue.at == "cut":
        return start
    if cue.at == "end":
        return start + length
    if isinstance(cue.at, float | int):
        if cue.at < 0:  # (check-script says so too, but a script can be brought in with its errors)
            raise ValueError(f"the sound {cue.sound!r} lands {cue.at:g} s in: seconds into the scene are 0 or more")
        return start + float(cue.at)
    found = word_time(text, cue.at, start + said[0], start + said[1])
    if found is None:
        raise ValueError(f"the sound {cue.sound!r} lands on {cue.at!r}, which the scene doesn't say")
    return found


def place(
    cue: "Cue", sound: Sound, take: Take, start: float, length: float, text: str, said: tuple[float, float],
    louder: float = 0.0,
) -> tuple[Placed, tuple[float, float] | None]:  # fmt: skip
    """Where a cue's sound goes in the mix, for its scene (see `moment`), `louder` dB louder than its own level; and
    when the music drops out for it (from, to), if it does.

    A sound under the scene plays from its start to its end. Any other lands its hit (`Take.hit_at`) on the cue's
    moment: if that's before the video starts, it starts partway in. It plays to its end, or with `until` "end",
    fades out by the scene's.
    """
    volume = (sound.volume if cue.volume is None else cue.volume) + louder
    if cue.under:
        return Placed(take.file, start, volume, length=length), None
    landing = moment(cue, start, length, text, said)
    begins = landing - take.hit_at
    hush = (max(landing - cue.hush, 0.0), landing) if cue.hush > 0 else None
    stop = start + length - max(begins, 0.0) if cue.until == "end" else None
    if stop is not None and stop >= take.length - max(-begins, 0.0):
        stop = None  # it's over by then anyway
    if stop is not None and stop <= 0:
        raise ValueError(f"the sound {cue.sound!r} would stop before it starts: it lands at the scene's end")
    return Placed(take.file, max(begins, 0.0), volume, skip=max(-begins, 0.0), stop=stop), hush
