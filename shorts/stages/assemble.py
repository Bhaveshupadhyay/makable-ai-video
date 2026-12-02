"""assemble: final.mp4 and metadata.json. The intro as filmed, then each scene's stretch of its recording while its
narration plays (sped up or slowed down to fit it), then the outro as filmed, if run.json wants one, with captions
and music, at -14 LUFS.

A video without an avatar opens on a title card instead (intro "card"): a blurred still of the recording
(`shorts.cards`), while the narrator says the intro line, which the captions show as it's said. It ends on an end
card with the outro line. With captions off, the card shows the line itself, in big letters. A video without a voice
(narrator "none") shows the line on the card, plays each scene's stretch at its own speed, or slower if its words take
longer to read, while the captions say them, and holds each card for as long as it takes to read.

A scene without a stretch plays its recording on from where the scene before on it stopped. A scene's sound effects
(its `sounds`) come from run.json's sound library (`shorts.sounds`): each lands its loudest moment on its cue's, or
plays under the whole scene, and the music drops out before one that hushes it. Needs only ffmpeg, and Pillow for the
captions and the cards.
metadata.json keeps where each part is in the video (`timeline`), to see where viewers left it once it's posted.
"""

import contextlib
import io
import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from ..cards import LOOK
from ..compose import CAPTION_PLACES, COLOURS, FONT_CACHE, GAP, TAIL, Part, Placed, compose, even, whole_frames
from ..media import duration, speech_span, still
from ..run import (
    CARD_NARRATION,
    FILMED_INTRO,
    FILMED_OUTRO,
    FINAL,
    INSTAGRAM_FINAL,
    METADATA,
    NARRATOR_MODELS,
    PICKS,
    Run,
    Settings,
    file_hash,
    fingerprint,
    footage_file,
    narrated,
    narration_file,
    writing,
)
from ..script import WORDS_PER_SECOND, Script, on_screen, words
from ..sounds import LIBRARY, Library, place
from ..tags import found, without
from .base import NotReady, Stage, read_script

FILMED = ("omni", "heygen", "import")  # an intro or outro that's a clip of you
FASTER = 1.4  # how much faster than real time a devotional Short's clips play, at most
CARD_SHORTEST = 2.0  # seconds a card is on screen, at least, in a video without a voice


def made_from(script: Script) -> dict[str, Any]:
    """The script, as the video's fingerprint has it: a scene without sound effects, or with the usual pause, as it was
    before scenes could have them, so a video made then isn't made again."""
    dumped = script.model_dump()
    for scene in dumped["scenes"]:
        if not scene["sounds"]:
            del scene["sounds"]
        if scene["pause"] == GAP:
            del scene["pause"]
    del dumped["hook_scenes"]  # what it's checked by: nothing in the video
    if not script.format:
        del dumped["format"]
    return dumped


def sound_library(run: Run, settings: Settings, script: Script) -> Library | None:
    """The sound library the scenes' sound effects come from (run.json's `sounds`): None if it has none, or they
    have none.

    Raises:
        NotReady: run.json names a library that isn't there, or isn't one.
    """
    if not settings.sounds or not any(scene.sounds for scene in script.scenes):
        return None
    folder = run.resolve(settings.sounds)
    try:
        return Library.load(folder)
    except FileNotFoundError:
        raise NotReady(f"there's no sound library in {folder} (its {LIBRARY}): see shorts/sounds.py") from None
    except ValueError as problem:
        raise NotReady(str(problem)) from None


def heard(path: str) -> str:
    """What a narration file is, by its path."""
    cards = {CARD_NARRATION["intro"]: "the title card's narration", CARD_NARRATION["outro"]: "the end card's narration"}
    return cards.get(path) or f"scene {int(Path(path).stem)}'s narration"


class Assemble(Stage):
    name = "assemble"
    product = "video"
    needs = ("footage", "script", "intro", "narration")
    extra = "assemble"
    where = "pip install 'makable-shorts[assemble]' (Pillow), with ffmpeg"

    def requires(self, settings: Settings) -> tuple[str, ...]:
        drawn = {"intro"} if settings.intro in ("card", "none") else set()  # what assemble makes, or the video hasn't
        silent = {"narration"} if settings.narrator == "none" else set()
        return tuple(need for need in self.needs if need not in drawn | silent) + (
            ("outro",) if settings.outro in FILMED else ()
        )

    def packages(self, settings: Settings) -> list[str]:
        return ["PIL"] if settings.captions or "card" in (settings.intro, settings.outro) else []

    def inputs(self, run: Run, settings: Settings, script: Script) -> dict[str, Path]:
        """The files the video is made from, by what they are."""
        files = {"the intro": run.path(FILMED_INTRO)} if settings.intro in FILMED else {}
        for name in sorted({scene.footage for scene in script.scenes}):
            files[f"the footage {name!r}"] = run.path(footage_file(name))
        if settings.narrator != "none":
            for path, _ in narrated(script, settings):
                files[heard(path)] = run.path(path)
        if settings.outro in FILMED:
            files["the outro"] = run.path(FILMED_OUTRO)
        if settings.music:
            files["the music"] = run.resolve(settings.music)
        if settings.subscribe:
            files["the subscribe animation"] = run.resolve(settings.subscribe)
        if (library := sound_library(run, settings, script)) is not None:
            files["the sound library"] = library.folder / LIBRARY  # its levels and peaks, as well as its files
            for scene in script.scenes:
                for cue in scene.sounds:
                    if (found := library.find(cue.sound)) is None:
                        raise NotReady(f"the sound library has no {cue.sound!r} (check-script lists what it has)")
                    # (by its path in the library: two takes of one name in two folders are two sounds)
                    files[f"the sound {os.path.relpath(found[1].file, library.folder)!r}"] = found[1].file
        return files

    def plan(self, run: Run) -> dict[str, str]:
        settings, script = run.settings(), read_script(run)
        files = self.inputs(run, settings, script)
        if settings.narrator == "none" and not settings.captions:
            raise NotReady(
                "a video without a voice says what's happening in its captions, and run.json turns them off: turn them "
                "on (new RUN --captions), or give it a narrator"
            )
        missing = [what for what, path in files.items() if not path.exists()]
        if missing:
            raise NotReady(f"missing {', '.join(missing)}")
        hashes = {what: file_hash(path) for what, path in files.items()}
        # (and for a video with cards, or without a voice, how it's made: a video with neither is named as before)
        silent = settings.narrator == "none"
        kind = (
            (settings.intro, settings.outro, silent, LOOK)
            if silent or "card" in (settings.intro, settings.outro) or settings.intro == "none"
            else ()
        )
        # (and for a script with tags, that the captions leave them out: so a video made before they did is made again)
        said = [script.intro_line, script.outro_line, *(scene.text for scene in script.scenes)]
        tagged = ("captions without tags",) if any(found(text) for text in said) else ()
        # (and an animated Short's kind, which metadata.json notes: a demo's is named as before)
        tagged += (("kind", settings.kind),) if settings.kind != "demo" else ()
        # (and for captions low in the frame, or clips heard under the narration: so a video with neither keeps its name)
        tagged += (
            (("captions_at", settings.captions_at),) if settings.captions and settings.captions_at != "middle" else ()
        )
        tagged += tuple(sorted(self.effects(run, settings).items()))
        # (and the music's volumes, when there's music)
        tagged += (("music", settings.music_volume, settings.music_ending_volume),) if settings.music else ()
        # (and that it plays once: a video whose music loops is named as before)
        tagged += ("music once",) if settings.music and not settings.music_loop else ()
        # (and how loud the sound effects are, when there are any)
        tagged += (("sounds", settings.sounds_volume),) if "the sound library" in files else ()
        source = fingerprint(
            made_from(script), hashes, settings.size, settings.captions, GAP, TAIL, COLOURS, *kind, *tagged
        )
        made = {FINAL: source, METADATA: source}
        if settings.instagram_handle:
            made[INSTAGRAM_FINAL] = fingerprint(source, settings.instagram_handle)
        return made

    def card(self, run: Run, settings: Settings, text: str, footage: Path, at: float, out: Path, said: str) -> Part:
        """A card: `text` over the frame `at` seconds into `footage`, while the narration file `said` plays, or in a
        video without a voice, for as long as it takes to read."""
        from ..cards import card

        frame = still(footage, at, out.with_suffix(".still.png"))
        text = without(text)  # the narrator performs the tags: the card and the captions show only the words
        if settings.narrator == "none":
            picture = card(text, frame, out, FONT_CACHE, even(settings.size))
            return Part(picture, whole_frames(max(CARD_SHORTEST, words(text) / WORDS_PER_SECOND + GAP)))
        # Narrated: the card is the blurred still alone, and the line comes in the captions, a few words at a time
        # as it's said, rather than all of it at once on the card.
        picture = card("" if settings.captions else text, frame, out, FONT_CACHE, even(settings.size))
        speech = run.path(said)
        return Part(picture, whole_frames(duration(speech) + GAP), speech, text, speech_span(speech))

    @staticmethod
    def effects(run: Run, settings: Settings) -> dict[str, float]:
        """How loud each animated shot's own sound is under the narration, by footage name: run.json's effects, for
        a clip made by an animator whose clips carry sound effects (picks.json says whose each is). Footage you
        brought in keeps quiet: it may have speech or music of its own."""
        file = run.path(PICKS)
        if settings.kind != "animated" or settings.effects <= 0 or not file.exists():
            return {}
        from ..animators import ANIMATORS

        picks = json.loads(file.read_text())  # a take is named by its animator first: "h3-720", "omni-1.2-2"
        return {
            shot: settings.effects
            for shot, name in picks.items()
            if shot not in settings.footage  # brought in, so not the animator's any more
            and (animator := ANIMATORS.get(name.split("-")[0])) is not None
            and animator.sound
        }

    def parts(self, run: Run, settings: Settings, script: Script, work: Path) -> list[Part]:
        """The video's parts, in order. Cards are drawn into `work`."""
        if not script.scenes:
            raise NotReady("the script has no scenes")
        files = self.inputs(run, settings, script)
        silent = settings.narrator == "none"
        if settings.intro == "card":  # over where the recording starts
            first = script.scenes[0]
            footage = run.path(footage_file(first.footage))
            title = work / "title-card.png"
            parts = [
                self.card(run, settings, script.intro_line, footage, first.start or 0.0, title, CARD_NARRATION["intro"])
            ]
        elif settings.intro in FILMED:
            intro = files["the intro"]
            parts = [Part(intro, whole_frames(duration(intro)), intro, without(script.intro_line), speech_span(intro))]
        else:  # no intro: it opens on the first scene
            parts = []
        played: dict[str, float] = {}  # how far into each recording the scenes without a stretch got
        heard = self.effects(run, settings)
        for index, scene in enumerate(script.scenes):
            footage = run.path(footage_file(scene.footage))
            tail = TAIL if index == len(script.scenes) - 1 else 0
            if silent:  # read in the captions, all of it at once, across the scene
                part = Part(
                    footage,
                    whole_frames(on_screen(scene, silent) + tail),
                    text=without(scene.caption or scene.text),
                    whole=True,
                )
            else:
                speech = run.path(narration_file(index))
                length = whole_frames(duration(speech) + scene.pause + tail)
                part = Part(
                    footage, length, speech, without(scene.caption or scene.text), speech_span(speech)
                )  # words alone
            if scene.start is not None and scene.end is not None:
                part.start, part.end = scene.start, min(scene.end, duration(footage))
                if part.end - part.start < 0.1:
                    raise NotReady(f"scene {index + 1}'s stretch ({scene.start}-{scene.end} s) isn't in {footage.name}")
            else:
                part.start = played.get(scene.footage, 0.0) % duration(footage)
                if script.format == "devotional" and part.start == 0:
                    # a clip is longer than its shot: played faster, the shot has more of the action in it
                    end = min(duration(footage) - 0.03, part.length * FASTER)
                    if end > part.length:
                        part.end = end
                played[scene.footage] = part.end if part.end is not None else part.start + part.length
            part.effects = heard.get(scene.footage, 0.0)
            stretch = f"{part.start:5.1f}-{part.end:5.1f} s" if part.end is not None else f"from {part.start:.1f} s"
            print(
                f"Scene {index + 1}: {scene.footage} {stretch} at {part.speed:.2f}x, {part.length:.2f} s: {scene.text}"
            )
            parts.append(part)
        if settings.outro == "card":  # over where the recording ends
            if not script.outro_line.strip():
                raise NotReady("the script has no outro line (outro_line), for the end card")
            last = script.scenes[-1]
            footage = run.path(footage_file(last.footage))
            at = last.end if last.end is not None else duration(footage)
            end = work / "end-card.png"
            parts.append(self.card(run, settings, script.outro_line, footage, at, end, CARD_NARRATION["outro"]))
        elif "the outro" in files:
            outro = files["the outro"]
            outro_line = without(script.outro_line)
            parts.append(Part(outro, whole_frames(duration(outro)), outro, outro_line, speech_span(outro)))
        return parts

    @staticmethod
    def sound_effects(
        run: Run, settings: Settings, script: Script, parts: list[Part]
    ) -> tuple[list[Placed], list[tuple[float, float]]]:
        """The scenes' sound effects, placed in the video made of `parts` (`sounds.place`), and when the music drops
        out for them (from, to: seconds)."""
        library = sound_library(run, settings, script)
        if library is None:
            if any(scene.sounds for scene in script.scenes):
                print("The scenes' sound effects are left out: run.json has no sound library (new RUN --sounds)")
            return [], []
        first = len(parts) - len(script.scenes) - (1 if settings.outro == "card" or settings.outro in FILMED else 0)
        placed, hushes = [], []
        for index, scene in enumerate(script.scenes):
            part = parts[first + index]
            start = sum(earlier.length for earlier in parts[: first + index])
            for cue in scene.sounds:
                sound, take = library.find(cue.sound) or (None, None)
                if sound is None or take is None:
                    raise NotReady(f"the sound library has no {cue.sound!r} (check-script lists what it has)")
                try:
                    # (a word is found in what's said, not in the captions, which may be in other letters)
                    one, hush = place(
                        cue, sound, take, start, part.length, scene.text, part.said or (0.0, part.length),
                        settings.sounds_volume,
                    )  # fmt: skip
                except ValueError as problem:
                    raise NotReady(f"scene {index + 1}: {problem}") from None
                if not cue.under and isinstance(cue.at, float | int) and cue.at > part.length:
                    # (check-script can only guess how long the scene is: now it's known)
                    print(
                        f"Warning: scene {index + 1}'s {cue.sound} lands {cue.at:g} s in, past its end ({part.length:.2f} s)"
                    )
                placed.append(one)
                hushes += [hush] if hush else []
                landing = "under it" if cue.under else f"at {one.start + take.hit_at - one.skip:.2f} s"
                print(f"Scene {index + 1}: {take.file.stem} {landing}, {one.volume:+.1f} dB")
        return placed, hushes

    def make(self, run: Run, paths: list[str]) -> None:
        settings, script = run.settings(), run.script()
        music = run.resolve(settings.music) if settings.music else None
        with tempfile.TemporaryDirectory() as work, writing(run.path(FINAL)) as out:
            parts = self.parts(run, settings, script, Path(work))
            # the last scene, where the narration asks them to follow: the subscribe animation is over it, and the
            # music goes quieter under it
            ending = 1 if settings.outro == "card" or settings.outro in FILMED else 0
            at = sum(part.length for part in parts[: len(parts) - ending - 1])
            subscribe = (run.resolve(settings.subscribe), at) if settings.subscribe else None
            sounds, hushes = self.sound_effects(run, settings, script, parts)
            compose(
                parts,
                Path(work),
                out,
                size=even(settings.size),
                music=music,
                music_volume=settings.music_volume,
                music_ending=(settings.music_ending_volume, at),
                music_loop=settings.music_loop,
                captions=settings.captions,
                captions_at=CAPTION_PLACES[settings.captions_at],
                subscribe=subscribe,
                sounds=sounds,
                hushes=hushes,
            )
            seconds = duration(out)
        if settings.instagram_handle:
            from ..watermark import watermark

            with writing(run.path(INSTAGRAM_FINAL)) as out:
                watermark(run.path(FINAL), settings.instagram_handle, out)
            print(f"Made {run.path(INSTAGRAM_FINAL)}, for Instagram")
        avatar = settings.intro in FILMED or settings.outro in FILMED
        cloned = settings.narrator in (*NARRATOR_MODELS, "import")  # a voice cloned from someone's, or may be
        metadata = {
            "title": script.title,
            "description": script.description,
            # YouTube asks for this when AI makes a real person appear to say something: an avatar of you, or a voice
            # cloned from yours. Kokoro's and Gemini's voices aren't anyone's.
            "containsSyntheticMedia": avatar or cloned,
            "seconds": round(seconds, 2),
            "kind": settings.kind,  # for the insights to compare demos with animated Shorts
            **({"hook": script.hook} if script.hook else {}),
            **({"hook_kind": script.hook_kinds[script.hook]} if script.hook in script.hook_kinds else {}),
            "parts": timeline(parts, script, settings),
        }
        with writing(run.path(METADATA)) as out:
            out.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n")
        print(f"Made {run.path(FINAL)} ({seconds:.1f} s)")


def timeline(parts: list[Part], script: Script, settings: Settings) -> list[dict[str, Any]]:
    """Where each part is in the video, in seconds, and what's said in it: the intro (a filmed one or a title card),
    scene 1, ..., the outro (or the end card). An animated Short has only its scenes."""
    intro = ["intro"] if settings.intro == "card" or settings.intro in FILMED else []
    names = [*intro, *(f"scene {number}" for number in range(1, len(script.scenes) + 1))]
    names += ["outro"] * (len(parts) - len(names))
    found, at = [], 0.0
    for name, part in zip(names, parts, strict=True):
        found.append({"part": name, "start": round(at, 2), "end": round(at + part.length, 2), "said": part.text})
        at += part.length
    return found


def made_timeline(run: Run) -> list[dict[str, Any]] | None:
    """The finished video's parts (`timeline`): as metadata.json keeps them, or worked out again from the files it was
    made from, for a video assembled before it kept them. None, without them, or when the script, the settings or
    the files have changed since the video was made: their parts wouldn't be the video's."""
    metadata = run.path(METADATA)
    kept = json.loads(metadata.read_text()) if metadata.exists() else {}
    if "parts" in kept:
        return kept["parts"]
    final = run.path(FINAL)
    made = run.record(Assemble.product).files.get(FINAL)
    if not final.exists() or made is None or made.sha256 != file_hash(final):
        return None
    try:
        if Assemble().plan(run)[FINAL] != made.source:
            return None
        # parts says what it plays, for assemble, and draws the cards: into a folder that's thrown away
        with contextlib.redirect_stdout(io.StringIO()), tempfile.TemporaryDirectory() as work:
            settings, script = run.settings(), run.script()
            return timeline(Assemble().parts(run, settings, script, Path(work)), script, settings)
    except (OSError, ValueError, NotReady, subprocess.CalledProcessError):
        return None
