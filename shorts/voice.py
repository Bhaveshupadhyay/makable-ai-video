"""The narrator's voice: a text-to-speech API speaks each scene (`ApiVoice`), in a voice cloned from a sample, or
Kokoro does, on this machine, in a voice of its own (`KokoroVoice`), or Gemini, in one of its own (`GeminiVoice`).

The API is ElevenLabs, or the voice API on your own Modal account (services/voice, with OmniVoice and Chatterbox
on GPUs: `speech_api`), so nothing here needs a GPU. The sample is the avatar's voice, taken from the intro
(`voice_sample`), or a recording of you. Kokoro is a small open model (82M parameters, Apache-2.0) that speaks on the
CPU, about as fast as it talks, and costs nothing: it needs the `kokoro` extra.
"""

import difflib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import unicodedata
from pathlib import Path
from typing import Any

from .images import patiently
from .media import duration, ffmpeg, pauses
from .run import GEMINI_TTS
from .tags import TAG, for_model, without


def voice_sample(recording: Path, out: Path, *, start: float = 0.0, length: float = 20.0) -> Path:
    """Makes a voice sample from a recording of someone talking (a video works).

    Its sound in mono, from `start` seconds in, without the silence before the talking starts, and at most
    `length` seconds of it: OmniVoice clones best from 3 to 10.
    """
    out.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg(
        "-ss", f"{start:.3f}", "-i", recording, "-vn",
        "-af", "silenceremove=start_periods=1:start_threshold=-40dB",
        "-t", f"{length:.3f}", "-ac", "1", out,
    )  # fmt: skip
    return out


def respelled(text: str, pronounce: dict[str, str]) -> str:
    """`text` as a model reads it: the words in `pronounce` respelled, keeping a capital letter. Its tags
    ("[sigh]") are left as they are, even when a word in `pronounce` is in one."""
    parts = re.split(f"({TAG.pattern})", text)  # the words, then a tag, then words...
    for index in range(0, len(parts), 2):
        for word, said in pronounce.items():
            parts[index] = re.sub(
                rf"\b{re.escape(word)}\b",
                lambda match, said=said: said[:1].upper() + said[1:] if match[0][0].isupper() else said,
                parts[index],
                flags=re.IGNORECASE,
            )
    return "".join(parts)


class ApiVoice:
    """The narrator: a text-to-speech API, ElevenLabs' or one with its shape, such as ours on Modal (`speech_api`,
    set up from the environment). The voice is cloned there from the sample when the first scene is spoken, and
    deleted by `close`, since each video's avatar voice is a new one (and ElevenLabs caps how many voices an account
    keeps).

    What it speaks is named by the model, the language, the transcript and the settings, not by the API's URL: so a
    machine without the URL can tell what's up to date, and switching APIs means switching models anyway.
    """

    def __init__(
        self,
        reference: Path,
        language: str = "en",
        model: str = "omnivoice",
        transcript: str | None = None,
        pronounce: dict[str, str] | None = None,
        api=None,
        narrator: str = "modal",
        **settings: float | bool | str,
    ) -> None:
        """
        Args:
            reference: The voice sample: 3 to 10 seconds for OmniVoice.
            language: What it speaks: sent as the voice's "language" label, which ElevenLabs takes too (unlike
                `language_code`, which most of its models refuse) and our API speaks in.
            model: The API's model: "omnivoice" or "chatterbox" on ours, ElevenLabs' own on theirs.
            transcript: What's said in the sample, for OmniVoice (None: Whisper hears it, on the API's side).
            pronounce: Words the model says wrong, spelled the way they're said, such as a product's name:
                {"nginx": "engine x"}. Only what it reads changes, not the captions.
            api: A `speech_api.SpeechAPI`; by default, the narrator's (`SpeechAPI.from_environment`), when the first
                scene is spoken.
            narrator: Whose API it is, by default: "elevenlabs", or "modal" (yours).
            settings: The API's `voice_settings`, as it takes them: OmniVoice's `speed`, ElevenLabs' `stability`.
        """
        self.reference = Path(reference)
        self.language = language
        self.model = model
        self.transcript = transcript
        self.pronounce = pronounce or {}
        self.tts_options = settings
        self.api = api
        self.narrator = narrator
        self.voice_id: str | None = None

    @property
    def name(self) -> str:
        """Who speaks: the model."""
        return self.model

    @property
    def settings(self) -> str:
        """The model, the language, the transcript and the settings, for naming what's spoken with them."""
        return repr(("api", self.model, self.language, self.transcript, sorted(self.tts_options.items())))

    def spoken(self, text: str) -> str:
        """`text` as the model reads it: its tags as the model takes them (`tags.for_model`: OmniVoice performs
        them, other models get none), and the words in `pronounce` respelled, keeping a capital letter."""
        return respelled(for_model(text, self.model), self.pronounce)

    def say(self, text: str, out: Path) -> Path:
        """Speaks `text` in the sample's voice, through the API, and saves it as WAV."""
        from .speech_api import MAX_SAMPLE, SpeechAPI, SpeechAPIError  # httpx, which Kokoro's environment needn't have

        if self.api is None:
            self.api = SpeechAPI.from_environment(self.narrator)
        if self.voice_id is None:
            name = f"makable-shorts {self.reference.stem}"
            with tempfile.TemporaryDirectory() as work:
                # Sent as WAV, whatever the sample is: an m4a keeps its index at the end, which the API can't read
                sample = Path(work) / "sample.wav"
                ffmpeg("-i", self.reference, "-vn", "-ac", "1", sample)
                if sample.stat().st_size > MAX_SAMPLE:  # WAV is far larger than an m4a or an MP3 of the same voice
                    raise SpeechAPIError(
                        f"the voice sample {self.reference.name} is {duration(sample):.0f} s long, over "
                        f"{MAX_SAMPLE // 1024 // 1024} MB as WAV: use a shorter one (3 to 10 s clones best)"
                    )
                self.voice_id = self.api.add_voice(name, sample, self.transcript, self.language)
        mp3 = self.api.speak(self.voice_id, self.spoken(text), self.model, settings=self.tts_options)
        with tempfile.TemporaryDirectory() as work:
            speech = Path(work) / "speech.mp3"
            speech.write_bytes(mp3)
            ffmpeg("-i", speech, "-ac", "1", out)
        return out

    def close(self) -> None:
        """Deletes the voice from the API."""
        if self.api is not None and self.voice_id is not None:
            self.api.delete_voice(self.voice_id)
            self.voice_id = None


def cuts(lines: list[str], quiet: list[tuple[float, float]], length: float) -> list[tuple[float, float]]:
    """Where each of `lines` is in a recording of all of them, read in one take: (start, end), in seconds, without the
    pauses between them.

    A line ends at a pause. Which one is worked out from how long each line is (a take says about as many letters a
    second all through), and from how long the pause is: a longer one is likelier to end a line. A line given the wrong
    pause starts or ends a few words off, but no word is cut: the lines one after another are still the whole take.

    Args:
        lines: What's said, in order.
        quiet: The take's pauses (`media.pauses`).
        length: How long the take is.

    Raises:
        ValueError: The take is silent, or has fewer pauses than there are lines to end at them.
    """
    start = quiet[0][1] if quiet and quiet[0][0] < 0.05 else 0.0
    end = quiet[-1][0] if quiet and quiet[-1][1] > length - 0.05 else length
    if end <= start:
        raise ValueError("the take is silent")
    inner = [(one, two) for one, two in quiet if one > start and two < end]
    if len(inner) < len(lines) - 1:
        raise ValueError(f"the take has {len(inner)} pauses, for {len(lines)} lines")
    # how long it has talked by each pause, without the pauses: before the first one, 0, and after the last, all of it
    talked = [one - start - sum(b - a for a, b in inner[:number]) for number, (one, _) in enumerate(inner)]
    whole = end - start - sum(two - one for one, two in inner)
    sizes = [len(re.sub(r"[\W_]", "", unicodedata.normalize("NFC", line))) or 1 for line in lines]
    due = [whole * size / sum(sizes) for size in sizes]

    def off(number: int, seconds: float) -> float:
        """How unlikely line `number` is to last `seconds`."""
        return (seconds - due[number]) ** 2 / due[number]

    # the likeliest way to end the lines so far, for each pause the last of them may end at: (cost, the pauses)
    best: dict[int, tuple[float, tuple[int, ...]]] = {-1: (0.0, ())}
    for number in range(len(lines) - 1):
        found = {}
        for pause in range(number, len(inner)):
            bonus = PAUSE_WEIGHT * min(inner[pause][1] - inner[pause][0], LONG_PAUSE)
            ways = [
                (cost + off(number, talked[pause] - (talked[last] if last >= 0 else 0.0)) - bonus, (*taken, pause))
                for last, (cost, taken) in best.items()
                if last < pause
            ]
            if ways:
                found[pause] = min(ways)
        best = found
    last_line = len(lines) - 1
    _, taken = min(
        (cost + off(last_line, whole - (talked[last] if last >= 0 else 0.0)), taken)
        for last, (cost, taken) in best.items()
    )
    ends = [inner[pause] for pause in taken]
    starts = [start, *(two for _, two in ends)]
    return list(zip(starts, [*(one for one, _ in ends), end], strict=True))


def letters(text: str) -> str:
    """`text`'s letters and marks alone, for comparing what's written with what's heard."""
    return re.sub(r"[\W_]", "", unicodedata.normalize("NFC", text).lower())


def cuts_by_words(
    lines: list[str], words: list[tuple[str, float, float]], quiet: list[tuple[float, float]], length: float
) -> list[tuple[float, float]]:
    """Where each of `lines` is in a recording of all of them, as `cuts` says, from the words heard in it.

    What was heard is matched to what's written letter by letter (a word is often spelled another way), and a line
    starts at the word its first letters match. It ends at the pause before that word, if there's one near it, or else
    just where the word starts, so a line the narrator ran into the next is still cut between the right words.

    Args:
        lines: What's said, in order.
        words: The words heard: (word, start, end), in seconds.
        quiet: The take's pauses (`media.pauses`).
        length: How long the take is.

    Raises:
        ValueError: The take is silent, or too little of what was heard is what's written.
    """
    if not words:
        raise ValueError("no words were heard in the take")
    start = quiet[0][1] if quiet and quiet[0][0] < 0.05 else 0.0
    end = quiet[-1][0] if quiet and quiet[-1][1] > length - 0.05 else length
    if end <= start:
        raise ValueError("the take is silent")
    written = [letters(line) for line in lines]
    heard = [letters(word) for word, _, _ in words]
    owner = [number for number, word in enumerate(heard) for _ in word]  # the word each letter heard is in
    blocks = difflib.SequenceMatcher(None, "".join(written), "".join(heard), autojunk=False).get_matching_blocks()
    if sum(block.size for block in blocks) < HEARD * len("".join(written)):
        raise ValueError("what was heard isn't what's written")
    match = {block.a + offset: block.b + offset for block in blocks for offset in range(block.size)}

    found, at, last = [], 0, 0
    for line in written[:-1]:
        at += len(line)
        # the letters heard around the next line's start: the last one before it, and the first one in it or after
        earlier = max((letter for letter in match if letter < at), default=None)
        later = min((letter for letter in match if letter >= at), default=None)
        if later is None or (earlier is None and later >= at + NEAR):
            raise ValueError("a line's first words weren't heard")
        if later == at:
            place = match[at]
        elif earlier is None:  # taken back to its line's start, a little way before
            place = max(match[later] - (later - at), 0)
        elif earlier == at - 1 and (match[earlier] + 1 == len(owner) or owner[match[earlier]] != owner[match[earlier] + 1]):
            place = match[earlier] + 1  # the line before was heard to its end: this one starts at the very next word
        else:  # its first letters were heard as others, maybe more or fewer: where it falls between the two
            share = (at - earlier) / (later - earlier)
            place = round(match[earlier] + share * (match[later] - match[earlier]))
        word = owner[min(place, len(owner) - 1)]
        if word and place - owner.index(word) > len(heard[word]) / 2:  # it's nearer the next word's start
            word = min(word + 1, len(words) - 1)
        if word <= last:
            raise ValueError("a line has no words of its own")
        last, said = word, words[word][1]
        pause = min(
            (gap for gap in quiet if gap[0] - CUT_NEAR <= said <= gap[1] + CUT_NEAR and gap[0] > start and gap[1] < end),
            key=lambda gap: abs((gap[0] + gap[1]) / 2 - said),
            default=(said, said),
        )
        found.append(pause)
    starts = [start, *(two for _, two in found)]
    ends = [*(one for one, _ in found), end]
    if any(two <= one for one, two in zip(starts, ends, strict=True)):
        raise ValueError("a line has no length")
    return list(zip(starts, ends, strict=True))


def cut_room(number: int, found: list[tuple[float, float]]) -> tuple[float, float]:
    """The seconds to keep before and after line `number`: CUT_ROOM, but never into the line beside it."""
    start, end = found[number]
    before = (start - found[number - 1][1]) / 2 if number else CUT_ROOM
    after = (found[number + 1][0] - end) / 2 if number + 1 < len(found) else CUT_ROOM
    return min(before, CUT_ROOM), min(after, CUT_ROOM)


def heard_words(take: Path, language: str) -> list[tuple[str, float, float]]:
    """The words said in `take`, and when (`shorts.words`, in its own environment).

    Raises:
        ValueError: There's no such environment here, or it couldn't hear them.
    """
    python = os.environ.get("SHORTS_WORDS_PYTHON")
    if not python:
        raise ValueError("SHORTS_WORDS_PYTHON isn't set")
    with tempfile.TemporaryDirectory() as work:
        sound = Path(work) / "take.wav"
        ffmpeg("-i", take, "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", sound)
        result = subprocess.run(
            [python, "-m", "shorts.words", str(sound), language], capture_output=True, text=True, timeout=1800
        )
    if result.returncode != 0:
        raise ValueError(f"Whisper failed: {(result.stderr.strip().splitlines() or ['no reason given'])[-1]}")
    return [(word, start, end) for word, start, end in json.loads(result.stdout.strip().splitlines()[-1])]


KOKORO = "hexgrad/Kokoro-82M"  # its weights, on Hugging Face: downloaded once, the first time it speaks
KOKORO_VOICES = {"en": "af_heart", "hi": "hf_alpha"}  # its voice for each language, unless run.json names another
# What each of its voices speaks, by the voice's first letter: af_heart is American English, bm_george British
# English, hm_omega Hindi. Its other languages aren't ones a script is written in.
KOKORO_LANGUAGES = {"a": "en", "b": "en", "h": "hi"}
KOKORO_RATE = 24000  # samples a second
ESPEAK_PATH = 150  # bytes: espeak-ng keeps its data folder's path in 160, with a file's name after it


class KokoroVoice:
    """The narrator: Kokoro, on this machine's CPU, in one of its own voices (it can't clone yours). Free: the model
    downloads once (about 330 MB), and a minute of narration takes about a minute to speak.

    What it speaks is named by the voice and its settings, as `ApiVoice`'s is by its model.
    """

    def __init__(
        self, voice: str | None = None, language: str = "en", pronounce: dict[str, str] | None = None, **settings: float
    ) -> None:
        """
        Args:
            voice: One of Kokoro's voices for `language`, such as "am_michael" (None: KOKORO_VOICES').
            language: What it speaks: one of KOKORO_LANGUAGES'.
            pronounce: Words it says wrong, spelled the way they're said, as for `ApiVoice`.
            settings: Its pipeline's options: `speed` (1 by default).

        Raises:
            ValueError: The voice isn't one of Kokoro's for the language.
        """
        self.voice = voice or KOKORO_VOICES.get(language, "")
        speaks = KOKORO_LANGUAGES.get(self.voice[:1])
        if speaks != language:
            yours = ", ".join(f"{name} ({code})" for code, name in KOKORO_VOICES.items())
            said = f"speaks {speaks}" if speaks else "isn't one of its voices for en or hi"
            raise ValueError(f"Kokoro's voice {self.voice!r} {said}, and the script is in {language}: {yours}, say")
        self.language = language
        self.pronounce = pronounce or {}
        self.tts_options = settings
        self.pipeline = None

    @property
    def name(self) -> str:
        return "Kokoro"

    @property
    def settings(self) -> str:
        """The voice and the settings, for naming what's spoken with them."""
        return repr(("kokoro", self.voice, sorted(self.tts_options.items())))

    def spoken(self, text: str) -> str:
        """`text` as Kokoro reads it: without tags, which it would read out, and with `pronounce`'s words."""
        return respelled(without(text), self.pronounce)

    def say(self, text: str, out: Path) -> Path:
        """Speaks `text` in its voice, and saves it as WAV."""
        import numpy
        import soundfile

        if self.pipeline is None:
            from kokoro import KPipeline

            espeak_data()
            self.pipeline = KPipeline(lang_code=self.voice[0], repo_id=KOKORO)
        said = [
            numpy.asarray(audio)
            for _, _, audio in self.pipeline(self.spoken(text), voice=self.voice, **self.tts_options)
        ]
        soundfile.write(out, numpy.concatenate(said), KOKORO_RATE)
        return out

    def close(self) -> None:
        """Nothing to let go of: the model is on this machine."""


# Its voice for each language, unless run.json names another: it has hundreds, most of one language each, in one of its
# regions' accents ("hi-in-storyteller-5"). 30 speak any language ("Charon").
GEMINI_VOICES = {"en": "Charon", "hi": "hi-in-tutor-11"}
GEMINI_LANGUAGES = {"en": "en-US", "hi": "hi-IN"}  # what it calls the language a script is in
PAUSE_WEIGHT = 0.5  # how much likelier a longer pause is to end a line (`cuts`), up to LONG_PAUSE seconds
LONG_PAUSE = 0.8
HEARD = 0.6  # how much of what's written Whisper must have heard, to cut by its words (`cuts_by_words`)
NEAR = 8  # letters of a line to look for the first one that was heard in
CUT_NEAR = 0.25  # seconds between a word's start and a pause that counts as the one before it
CUT_ROOM = 0.03  # seconds of the pause kept on each side of a line, so no sound's start or end is lost
# What `sharpen` does to a take: less low, muddy sound and more treble, evened out, as loud as YouTube plays, peaks limited.
# No filter changes how long it is, so the take's cuts stay right.
SHARPER = (
    "highpass=f=80,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1:g=4,highshelf=f=7500:g=3,"
    "acompressor=threshold=-22dB:ratio=4:attack=5:release=100:makeup=6,loudnorm=I=-13:TP=-1:LRA=5,aresample=48000,"
    "volume=3dB,alimiter=limit=0.85:level=0:attack=3:release=60"
)
GEMINI_OPTIONS = {"style", "sharpen", "max_pause"}
GEMINI_TAKES = 3  # how many times it's asked for a line, when it answers with no sound


class GeminiVoice:
    """The narrator: Gemini's text to speech, in one of its own voices (it clones nobody's), in the Google Cloud project
    Omni uses (GOOGLE_CLOUD_PROJECT).

    It reads the whole narration in one take, cut into its lines by the words heard in it (`say_all`): a line at a time, it starts each one afresh,
    slower and in another tone. What it speaks is named by the model, the voice and the style, as `ApiVoice`'s is by its
    settings.
    """

    def __init__(
        self,
        voice: str | None = None,
        language: str = "en",
        pronounce: dict[str, str] | None = None,
        model: str = GEMINI_TTS,
        client: Any = None,
        **settings: float | bool | str,
    ) -> None:
        """
        Args:
            voice: One of Gemini's voices, such as "Charon" (None: GEMINI_VOICES' for the language).
            language: What it speaks: one of GEMINI_LANGUAGES'.
            pronounce: Words it says wrong, spelled the way they're said, as for `ApiVoice`.
            model: The model that speaks.
            client: A `google.genai.Client` (a test's); by default, Omni's (`filmers.omni_client`), when the first
                scene is spoken.
            settings: `style`, how every line is said, in English ("a seasoned storyteller, brisk pace"); `sharpen`,
                whether the sound is made crisper and louder (SHARPER); and `max_pause`, the longest pause inside a
                line, in seconds (longer ones are shortened to it).

        Raises:
            ValueError: A setting that isn't one of these, or isn't a value it takes.
        """
        others = sorted(settings.keys() - GEMINI_OPTIONS)
        if others:
            raise ValueError(f"Gemini's options are {', '.join(sorted(GEMINI_OPTIONS))}: not {', '.join(others)}")
        sharpen, max_pause = settings.get("sharpen", False), settings.get("max_pause")
        if not isinstance(sharpen, bool):
            raise ValueError(f"Gemini's sharpen is true or false: not {sharpen}")
        if max_pause is not None and (
            isinstance(max_pause, (bool, str)) or not math.isfinite(max_pause) or max_pause <= 0
        ):
            raise ValueError(f"Gemini's max_pause is seconds, above 0: not {max_pause}")
        self.voice = voice or GEMINI_VOICES[language]
        self.language = language
        self.pronounce = pronounce or {}
        self.model = model
        self.client = client
        self.style = str(settings.get("style", ""))
        self.sharpen = sharpen
        self.max_pause = max_pause

    @property
    def name(self) -> str:
        return "Gemini"

    @property
    def settings(self) -> str:
        """The model, the voice, the language and the options, for naming what's spoken with them."""
        return repr(("gemini", self.model, self.voice, self.language, self.style, self.sharpen, self.max_pause))

    def spoken(self, text: str) -> str:
        """`text` as Gemini reads it: without tags, which are OmniVoice's, and with `pronounce`'s words."""
        return respelled(without(text), self.pronounce)

    def say_all(self, lines: list[str], outs: list[Path | None]) -> None:
        """Speaks `lines` in one take, and saves each to its own file of `outs` (None: it's read, but not saved), as WAV,
        without the pauses between them (`assemble` has its own). If no take has enough pauses to cut it at, it speaks them one at a time.

        Raises:
            ValueError, RuntimeError: as `say`.
        """
        with tempfile.TemporaryDirectory() as work:
            for _ in range(GEMINI_TAKES):
                take = self.say("\n".join(" ".join(line.split()) for line in lines), Path(work) / "take.wav")
                length = duration(take)
                try:
                    found = self.cut(lines, take, length)
                except ValueError as problem:
                    print(f"Reading it again: {problem}")
                    continue
                take = self.sharpened(take, Path(work) / "sharp.wav")
                for number, ((start, end), out) in enumerate(zip(found, outs, strict=True)):
                    if out is None:
                        continue
                    before, after = cut_room(number, found)
                    start, end = max(start - before, 0.0), min(end + after, length)
                    self.shortened(take, out, "-ss", f"{start:.3f}", "-to", f"{end:.3f}")
                return
        print("No take could be cut into its lines: speaking them one at a time")
        with tempfile.TemporaryDirectory() as work:
            for line, out in zip(lines, outs, strict=True):
                if out is None:
                    continue
                said = self.heard(line, Path(work) / "line.wav")
                self.shortened(self.sharpened(said, Path(work) / "sharp.wav"), out)

    def cut(self, lines: list[str], take: Path, length: float) -> list[tuple[float, float]]:
        """Where each line is in `take`: from the words heard in it, or if they can't be, from its pauses."""
        said, quiet = [self.spoken(line) for line in lines], pauses(take)
        if len(lines) > 1:
            try:
                return cuts_by_words(said, heard_words(take, self.language), quiet, length)
            except (ValueError, OSError, subprocess.TimeoutExpired) as problem:
                print(f"Cutting the narration at its pauses, since its words can't be found: {problem}")
        return cuts(said, quiet, length)

    def heard(self, line: str, out: Path) -> Path:
        """Speaks one line alone, again if it comes back silent: RuntimeError if it always does."""
        for _ in range(GEMINI_TAKES):
            said = self.say(line, out)
            try:
                cuts([line], pauses(said), duration(said))
            except ValueError as problem:
                print(f"Speaking it again: {problem}")
                continue
            return said
        raise RuntimeError(f"Gemini spoke nothing (silence, {GEMINI_TAKES} times): {line!r}")

    def sharpened(self, take: Path, out: Path) -> Path:
        """`take` made crisper and louder, with `sharpen`: or as it is."""
        if not self.sharpen:
            return take
        ffmpeg("-i", take, "-af", SHARPER, "-ac", "1", out)
        return out

    def shortened(self, take: Path, out: Path, *stretch: str) -> None:
        """Saves `take` (or a stretch of it, as ffmpeg's options say) to `out`, with its pauses no longer than
        `max_pause`."""
        # (it keeps stop_duration of a pause, and stop_silence more: half of it each)
        longest = f"{self.max_pause / 2:g}" if self.max_pause else ""
        short = f"silenceremove=stop_periods=-1:stop_duration={longest}:stop_silence={longest}:stop_threshold=-36dB"
        # (the stretch before -i: after it, ffmpeg would take it from the sound with its pauses already shortened)
        ffmpeg(*stretch, "-i", take, *(("-af", f"{short}:detection=rms") if longest else ()), out)

    def say(self, text: str, out: Path) -> Path:
        """Speaks `text` in its voice, and saves it as WAV.

        Raises:
            ValueError: GOOGLE_CLOUD_PROJECT isn't set, or Google Cloud isn't signed in to.
            RuntimeError: Gemini refused, or answered with no sound.
        """
        from google.auth.exceptions import DefaultCredentialsError
        from google.genai import errors, types

        if self.client is None:
            from .filmers import omni_client

            self.client = omni_client()
        part = types.Part(
            text=self.spoken(text),
            speech_metadata=types.SpeechMetadata(style=self.style) if self.style else None,
        )
        voice = types.VoiceConfig(prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=self.voice))
        config = types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(language_code=GEMINI_LANGUAGES[self.language], voice_config=voice),
        )
        contents = types.Content(role="user", parts=[part])
        reason: Any = None
        for _ in range(GEMINI_TAKES):
            try:
                answer = patiently(
                    lambda: self.client.models.generate_content(model=self.model, contents=contents, config=config)
                )
            except DefaultCredentialsError as error:
                raise ValueError(
                    "Sign in to Google Cloud once, for Gemini: gcloud auth application-default login"
                ) from error
            except errors.APIError as error:
                raise RuntimeError(f"Gemini: {error}") from error
            found = answer.candidates[0] if answer.candidates else None
            reason = found.finish_reason if found else answer.prompt_feedback
            for piece in (found.content.parts or []) if found and found.content else []:
                data = piece.inline_data.data if piece.inline_data else None
                if data:
                    with tempfile.TemporaryDirectory() as work:
                        speech = Path(work) / "speech.wav"  # a WAV file, which the 3.8 models answer with
                        speech.write_bytes(data)
                        ffmpeg("-i", speech, "-ac", "1", out)
                    return out
        raise RuntimeError(f"Gemini spoke nothing ({reason}): {text!r}")

    def close(self) -> None:
        """Nothing to let go of: no voice is made."""


def espeak_data() -> None:
    """Points espeak-ng, which Kokoro reads some words with (and Hindi), at its data: the copy that comes with it, or
    when that's in folders too deep for espeak-ng to find it (`ESPEAK_PATH`), a copy in the temp folder. espeak-ng
    looks for a path that's too long in the folder it was built in instead, and quits."""
    import espeakng_loader
    from phonemizer.backend.espeak.wrapper import EspeakWrapper

    data = Path(espeakng_loader.get_data_path())
    if len(str(data).encode()) > ESPEAK_PATH:
        copy = Path(tempfile.gettempdir()) / "makable-shorts-espeak-ng-data"
        if not (copy / "phontab").exists():
            part = copy.with_name(f".{copy.name}.part")  # first, so a copy that fails isn't taken for one
            shutil.rmtree(part, ignore_errors=True)
            shutil.copytree(data, part)
            shutil.rmtree(copy, ignore_errors=True)
            part.rename(copy)
        data = copy
    EspeakWrapper.set_data_path(str(data))
