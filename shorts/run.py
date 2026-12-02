"""The run folder: the one thing the stages share, and the contract between them.

Each stage is a program of its own (`python -m shorts <stage> RUN`), with its own packages, that reads files
from a video's run folder and writes others there, under these names and in these formats. No stage calls or
imports another, so anything that writes a file under its name can stand in for the stage that makes it:
`python -m shorts import` brings in files made elsewhere (the script Claude writes, a clip from the Gemini app,
scenes spoken by another tool).

    run.json                         the settings: what the video is made from (yours to edit)
    me/face.png, music.mp3, ...      your photo, music and voice, copied in from `me`'s as the run was made
                                     (the sound library stays where it is: run.json's `sounds` names it)
    footage/<name>.mp4               each recording the scenes are said over, and
    footage/<name>.steps.json        what happens in it when (browser-use's steps), if that's known: or in an
                                     animated Short, each shot's clip (footage/shot-01.mp4, ...), animated from
    cast/<name>.png                  its characters' sheets, and its stills (shorts.stages.animate)
    stills/<shot>.png
    animations/<take>/<shot>.mp4     each take of each shot, to compare and choose from (picks.json notes which)
    script.json                      what's said (`script.Script`): the intro and outro lines, and each scene
    intro/filmed.mp4                 a clip of you saying the intro line (Omni's, HeyGen's), used as filmed
    outro/filmed.mp4                 and the outro line (a video without an avatar has cards instead, which
                                     assemble draws: intro and outro "card")
    voice/avatar.wav                 the intro's voice, to speak the narration in (with narration_voice "intro")
    narration/01.wav, 02.wav, ...    each scene's narration (none, with narrator "none")
    narration/intro.wav, outro.wav   the title card's line, and the end card's, said over the cards
    final.mp4, metadata.json         the video, and what to upload it with (and where each part is in it)
    insights/youtube.json, ...       how it did once posted, fetched by `python -m shorts insights` (shorts.insights)
    .records/<product>.json          what made each of a product's files, and from what
    .gitignore                       all of it: a run folder stays out of git (`Run.make`)

A product is the files one stage makes. Its record notes, for each file, a fingerprint of what it was made
from and of the file as written. So a file is out of date when what it would be made from now differs (the
scene's text, the voice sample, a setting), and only that file is made again. A file that changed since it
was written was edited by hand: it's kept as it is.
"""

import contextlib
import hashlib
import json
import os
import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

from .home import MINE, chosen, home, mine, sound_library
from .script import Script

SETTINGS = "run.json"
SCRIPT = "script.json"
FILMED_INTRO = "intro/filmed.mp4"
FILMED_OUTRO = "outro/filmed.mp4"
AVATAR_VOICE = "voice/avatar.wav"
CARD_NARRATION = {"intro": "narration/intro.wav", "outro": "narration/outro.wav"}  # a card's line, spoken
FINAL = "final.mp4"
INSTAGRAM_FINAL = "final-instagram.mp4"  # final.mp4 with your Instagram handle over it (shorts.watermark)
METADATA = "metadata.json"
RECORDS = ".records"

PICKS = "picks.json"

# What each stage makes, in the order they're made: an animated Short's footage is drawn from its script, and
# animated as long as its narration.
PRODUCTS = ("footage", "script", "intro", "outro", "avatar-voice", "narration", "video")
ANIMATED_PRODUCTS = ("script", "cast", "stills", "intro", "outro", "avatar-voice", "narration", "footage", "video")


def products(settings: "Settings") -> tuple[str, ...]:
    """The products, in the order they're made for a run of this kind."""
    return ANIMATED_PRODUCTS if settings.kind == "animated" else PRODUCTS


def cast_file(name: str) -> str:
    """A character's sheet, the one every still is drawn from."""
    return f"cast/{name}.png"


def cast_take_file(name: str, number: int) -> str:
    return f"cast/{name}-take-{number}.png"


def still_file(shot: str, *, end: bool = False) -> str:
    """A shot's still (its first frame), or its end still (its last)."""
    return f"stills/{shot}{'-end' if end else ''}.png"


def animation_file(take: str, shot: str) -> str:
    return f"animations/{take}/{shot}.mp4"


def footage_file(name: str) -> str:
    return f"footage/{name}.mp4"


def steps_file(name: str) -> str:
    return f"footage/{name}.steps.json"


def narration_file(index: int) -> str:
    """Scene `index`'s narration, counting from 0: narration/01.wav for the first."""
    return f"narration/{index + 1:02d}.wav"


# The model each narrator's API speaks with, unless run.json's narrator_model names another. They clone a voice: the
# avatar's, or yours.
NARRATOR_MODELS = {"modal": "omnivoice", "elevenlabs": "eleven_multilingual_v2"}
GEMINI_TTS = "gemini-3.8-flash-tts"  # Gemini's, which speaks in voices of its own


class Settings(BaseModel):
    """What a video is made from (run.json). Paths are relative to the run folder, or absolute."""

    # What kind of video (one of script.KINDS): a product demo, said over recordings, or an animated Short, whose
    # footage is drawn and animated shot by shot (cast, stills, animate, choose: shorts.stages.animate)
    kind: Literal["demo", "animated"] = "demo"
    language: str = "en"  # what the script is written and spoken in: one of script.LANGUAGES
    tone: str = "friendly"  # how the script sounds: one of script.TONES
    footage: dict[str, str] = {}  # each recording, by name: a file to copy in (drive brings its recordings in)
    # intro/filmed.mp4: who films it (shorts.filmers: Gemini Omni, HeyGen; about $1 a clip), or you bring it in. Or
    # no avatar: a title card, the intro line in big letters over a still of the recording (shorts.cards). Or none:
    # the video opens on its first scene, as an animated Short does.
    intro: Literal["omni", "heygen", "import", "card", "none"] = "omni"
    # outro/filmed.mp4: the same, an end card with the outro line, or no outro
    outro: Literal["omni", "heygen", "import", "card", "none"] = "omni"
    filmer_voice: str | None = None  # the voice the filmer gives you, for one that takes one: HeyGen's voice_id
    # Who speaks narration/*.wav: a text-to-speech API (shorts.speech_api: ElevenLabs, or the voice API on your own
    # Modal account), Kokoro on this machine (free, in a voice of its own: kokoro_voice), Gemini in your Google Cloud
    # project (in one of its own: gemini_voice), or you bring it in. Or
    # nobody: a video with no voice, whose scenes are read in the captions. An API speaks in the voice of the person
    # in the intro (voice/avatar.wav), or of the `voice` sample, with narration_voice "sample".
    narrator: Literal["modal", "elevenlabs", "kokoro", "gemini", "import", "none"] = "modal"
    narration_voice: Literal["intro", "sample"] = "intro"
    kokoro_voice: str | None = None  # Kokoro's voice, such as "am_michael" (None: its own for the language, voice.py)
    gemini_voice: str | None = None  # Gemini's voice, such as "Charon" (None: its own for the language, voice.py)
    narrator_model: str | None = None  # the API's model (None: its own, NARRATOR_MODELS'): "chatterbox", say
    # the API's voice_settings (OmniVoice's speed, say), or Gemini's: style, sharpen, max_pause
    narrator_options: dict[str, float | bool | str] = {}
    pronounce: dict[str, str] | None = None  # words the narrator says wrong, respelled: the product's name, say
    reference_text: str | None = None  # what's said in the voice sample, for OmniVoice (None: Whisper hears it)
    # Your own files, `python -m shorts me`'s for a new run unless it's given others (shorts.home):
    face: str | None = None  # a photo of you, for whoever films you
    voice: str | None = None  # a sample of you talking, 3 to 10 seconds (with narration_voice "sample")
    music: str | None = None  # played quietly under the video
    # how loud the music is, in dB (its gain, as a video editor sets it): under the video, and from the last scene,
    # where the narration asks them to follow, on
    music_volume: float = Field(-27.0, le=0, allow_inf_nan=False)
    music_ending_volume: float = Field(-33.7, le=0, allow_inf_nan=False)
    music_loop: bool = True  # looped under the whole video, or (False) played once from the start: a devotional Short's
    # a subscribe animation on a green screen, shown over the last scene (its call to follow) with the green taken out
    subscribe: str | None = None
    # the sound library the scenes' sound effects come from: a folder with sounds.json (shorts.sounds), your own
    # (SHORTS_HOME/sounds) unless it's given another; and how much louder (or quieter, below 0) they all play, in dB
    sounds: str | None = None
    sounds_volume: float = Field(0.0, ge=-30, le=12, allow_inf_nan=False)
    size: tuple[int, int] = (1080, 1920)  # the video's width and height
    # An animated Short's: the model that draws the characters and the stills (shorts.images), how many takes of each
    # character's sheet it draws to choose from, and who animates the stills (shorts.animators; "import": you do,
    # elsewhere), with which of its versions (None: its own)
    image_model: str = "gemini-nano-banana-2.1"
    cast_takes: int = Field(3, ge=1)
    animator: Literal["omni", "h3", "import"] = "omni"
    animator_model: str | None = None
    # how loud an animated Short's clips' own sound effects are under the narration: 0, none, unless you want them
    effects: float = Field(0.0, ge=0, le=1)
    captions: bool = True
    captions_at: Literal["middle", "bottom"] = "middle"  # where the captions are: the frame's middle, or low down
    # your Instagram handle ("@name"): assemble also makes final-instagram.mp4, with it drifting faintly over the video
    instagram_handle: str | None = None

    @property
    def narration_model(self) -> str:
        """The model the narrator speaks with: narrator_model, or its API's own."""
        return self.narrator_model or {**NARRATOR_MODELS, "gemini": GEMINI_TTS}.get(self.narrator, "")

    @model_validator(mode="before")
    @classmethod
    def _engine_narrators(cls, data: Any) -> Any:
        """A run.json from before the voice API, whose narrator named its engine ("chatterbox", "omnivoice"): that
        engine is now the API's model. It wins over narrator_model, which those files wrote out unused. And one
        from before ElevenLabs was a choice, whose narrator was "api": the voice API at SHORTS_SPEECH_URL."""
        if isinstance(data, dict) and data.get("narrator") in ("chatterbox", "omnivoice"):
            data = {**data, "narrator": "modal", "narrator_model": data["narrator"]}
        if isinstance(data, dict) and data.get("narrator") == "api":
            data = {**data, "narrator": "modal"}
        return data


def narrated(script: Script, settings: Settings) -> list[tuple[str, str]]:
    """What the narrator says, file by file (paths in the run folder, with their text): the title card's line, each
    scene, and the end card's line. The narration's files, unless the video has no voice (narrator "none")."""
    lines = [(CARD_NARRATION["intro"], script.intro_line)] if settings.intro == "card" else []
    lines += [(narration_file(index), scene.text) for index, scene in enumerate(script.scenes)]
    if settings.outro == "card" and script.outro_line.strip():
        lines.append((CARD_NARRATION["outro"], script.outro_line))
    return lines


class Made(BaseModel):
    """A file a stage wrote."""

    by: str  # the stage, as it calls itself: "speak (omnivoice)", "import"
    source: str  # a fingerprint of what it was made from
    sha256: str  # of the file as it was written


class Record(BaseModel):
    """A product's record (.records/<product>.json). Only the stage making the product writes it."""

    files: dict[str, Made] = {}  # by path in the run folder


def fingerprint(*parts: Any) -> str:
    """A short fingerprint of what something is made from (anything JSON can write)."""
    text = json.dumps(parts, sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


_hashes: dict[tuple[str, int, int], str] = {}


def file_hash(path: Path) -> str:
    """The SHA-256 of a file's contents, worked out once for each version of the file."""
    stat = path.stat()
    key = (str(path.resolve()), stat.st_size, stat.st_mtime_ns)
    if key not in _hashes:
        digest = hashlib.sha256()
        with path.open("rb") as file:
            while chunk := file.read(1 << 20):
                digest.update(chunk)
        _hashes[key] = digest.hexdigest()
    return _hashes[key]


@contextlib.contextmanager
def writing(path: Path) -> Iterator[Path]:
    """A name to write `path` under, moved into place only if the writing works: a stage that fails halfway
    never leaves a file that looks made. It keeps the extension, for tools that go by it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.stem}.part{path.suffix}")
    try:
        yield temporary
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


class Run:
    """A video's run folder."""

    def __init__(self, folder: Path | str) -> None:
        self.folder = Path(folder)

    def make(self) -> None:
        """Makes the run folder, if it isn't there, with a .gitignore that keeps all of it out of git: in a product's
        repo (.makable-shorts/runs/), its recordings and clips would be far too big to commit."""
        self.folder.mkdir(parents=True, exist_ok=True)
        ignore = self.folder / ".gitignore"
        if not ignore.exists():
            ignore.write_text("# a video's run folder (makable-shorts): too big to commit\n*\n")

    def path(self, name: str) -> Path:
        """A file in the run folder, by its name in the contract."""
        return self.folder / name

    def resolve(self, value: str) -> Path:
        """A path from the settings: relative to the run folder, or absolute."""
        return (self.folder / Path(value).expanduser()).resolve()

    def relative(self, path: Path) -> str:
        """`path` as the settings keep it: relative to the run folder, so a copy of the folder elsewhere works."""
        return os.path.relpath(Path(path).expanduser().resolve(), self.folder.resolve())

    def settings(self) -> Settings:
        """run.json's settings. A run without one yet has your own photo, music and voice, and who you chose to
        film you and speak the narration (`me`'s, shorts.home), whichever command makes it: `new`, or a recording
        brought in first."""
        file = self.path(SETTINGS)
        if file.exists():
            return Settings.model_validate_json(file.read_text())
        yours: dict[str, Any] = {kind: str(path) for kind, path in mine().items()}
        if (
            library := sound_library()
        ):  # where it is, whatever folder the run is made from (SHORTS_HOME may be relative)
            yours["sounds"] = str(library.resolve())
        choices = chosen()
        if "filmer" in choices:  # no one: no avatar, but cards
            filmed = "card" if choices["filmer"] == "none" else choices["filmer"]
            yours |= {"intro": filmed, "outro": filmed}
        kept = ("filmer_voice", "narrator", "kokoro_voice", "gemini_voice", "image_model", "animator")
        yours |= {name: choices[name] for name in kept if name in choices}
        if choices.get("filmer") == "none" and choices.get("narrator") in NARRATOR_MODELS:
            yours["narration_voice"] = "sample"  # there's no avatar to take a voice from: it's yours
        return Settings(**yours)

    def save_settings(self, settings: Settings) -> None:
        """Writes run.json, with a copy of any of your own files (`me`'s) it names: so the run keeps them as they
        were, whatever you keep later, and works in a copy of the folder elsewhere."""
        self.folder.mkdir(parents=True, exist_ok=True)
        yours, copied = (home() / "me").resolve(), {}
        for kind in MINE:
            value = getattr(settings, kind)
            if value and self.resolve(value).parent == yours:
                copied[kind] = f"me/{self.resolve(value).name}"
                with writing(self.path(copied[kind])) as out:  # a failed copy leaves the run's own as it was
                    shutil.copyfile(self.resolve(value), out)
        with writing(self.path(SETTINGS)) as out:
            out.write_text(settings.model_copy(update=copied).model_dump_json(indent=2) + "\n")

    def script(self) -> Script:
        return Script.model_validate_json(self.path(SCRIPT).read_text())

    def record(self, product: str) -> Record:
        file = self.folder / RECORDS / f"{product}.json"
        return Record.model_validate_json(file.read_text()) if file.exists() else Record()

    def save_record(self, product: str, record: Record) -> None:
        with writing(self.folder / RECORDS / f"{product}.json") as out:
            out.write_text(record.model_dump_json(indent=1) + "\n")
