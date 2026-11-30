"""speak: each scene's narration, narration/01.wav and on, spoken by a text-to-speech API (`shorts.speech_api`):
ElevenLabs, or the voice API on your own Modal account (services/voice), or by Kokoro on this machine, or by Gemini, as
run.json's `narrator` says. In a video without an avatar, it speaks the title card's line and the end card's too
(narration/intro.wav, outro.wav).

An API speaks in the voice of the person in the intro (voice/avatar.wav, from take-voice), or with `narration_voice`
"sample" in run.json, of its `voice` sample. Its key comes from the environment (ELEVENLABS_API_KEY, or
SHORTS_SPEECH_URL and SHORTS_SPEECH_KEY); run.json's `narrator_model` is its model, unless it's the API's own, and
`narrator_options` its voice settings. Kokoro speaks in a voice of its own (`kokoro_voice`), for nothing, with no key, and
Gemini in one of its own (`gemini_voice`), in the Google Cloud project Omni uses, with a `style` in `narrator_options`. It
reads all of it in one take, cut at its pauses: so when one line changes, all of it is spoken again, for an even voice.
Only what's said whose text, voice or settings changed is spoken again.
"""

import contextlib
from pathlib import Path

from .. import COMMAND
from ..run import AVATAR_VOICE, CARD_NARRATION, Run, Settings, file_hash, fingerprint, narrated, writing
from ..voice import ApiVoice, GeminiVoice, KokoroVoice
from .base import NotReady, Stage, read_script, voice_sample

# The narrators that speak in voices of their own (each with an extra of its name), and the modules they import
PACKAGES = {"kokoro": ["kokoro", "soundfile"], "gemini": ["google.genai"]}
CARDS = {CARD_NARRATION["intro"]: "The title card", CARD_NARRATION["outro"]: "The end card"}


def what(path: str) -> str:
    """What a narration file says: "The title card", "Scene 3"."""
    return CARDS.get(path) or f"Scene {int(Path(path).stem)}"


class Speak(Stage):
    name = "speak"
    product = "narration"
    needs = ("script",)
    extra = "speech"
    where = (
        "pip install 'makable-shorts[speech]', with ELEVENLABS_API_KEY, or SHORTS_SPEECH_URL and SHORTS_SPEECH_KEY; "
        "or for Kokoro, 'makable-shorts[kokoro]'; or for Gemini, 'makable-shorts[gemini]' (see the README)"
    )

    def by(self, settings: Settings) -> str:
        return f"speak ({settings.narration_model or settings.narrator})"

    def extra_for(self, settings: Settings) -> str:
        return settings.narrator if settings.narrator in PACKAGES else self.extra

    def requires(self, settings: Settings) -> tuple[str, ...]:
        intro = (
            settings.narrator not in PACKAGES
            and settings.narration_voice == "intro"
            and settings.intro not in ("card", "none")
        )
        return self.needs + (("avatar-voice",) if intro else ())

    def packages(self, settings: Settings) -> list[str]:
        return PACKAGES.get(settings.narrator, ["httpx"])

    def sample(self, run: Run, settings: Settings) -> Path:
        """The voice an API speaks the narration in."""
        if settings.narration_voice == "sample":
            return voice_sample(run, settings)
        if settings.intro in ("card", "none"):
            raise NotReady(
                f"there's no avatar in this video to take its voice from: narrate in yours ({COMMAND} new RUN "
                f"--narration-voice sample, with {COMMAND} me --voice SAMPLE), or with Kokoro or Gemini (--narrator kokoro, gemini)"
            )
        if not run.path(AVATAR_VOICE).exists():
            raise NotReady(f"{AVATAR_VOICE} isn't made yet: {COMMAND} take-voice {run.folder}")
        return run.path(AVATAR_VOICE)

    def voice(self, run: Run) -> ApiVoice | GeminiVoice | KokoroVoice:
        """The narrator, set up: an API's voice is cloned when it first speaks, and Kokoro loads then."""
        settings = run.settings()
        language = read_script(run).language
        if settings.narrator == "kokoro":
            try:
                return KokoroVoice(settings.kokoro_voice, language, settings.pronounce, **settings.narrator_options)
            except ValueError as problem:
                raise NotReady(f"{problem} (run.json's kokoro_voice)") from problem
        if settings.narrator == "gemini":
            try:
                return GeminiVoice(
                    settings.gemini_voice,
                    language,
                    settings.pronounce,
                    settings.narration_model,
                    **settings.narrator_options,
                )
            except ValueError as problem:
                raise NotReady(f"{problem} (run.json's narrator_options)") from problem
        return ApiVoice(
            self.sample(run, settings),
            language,
            settings.narration_model,
            settings.reference_text,
            settings.pronounce,
            narrator=settings.narrator,
            **settings.narrator_options,
        )

    def plan(self, run: Run) -> dict[str, str]:
        voice = self.voice(run)
        if not isinstance(voice, ApiVoice):
            made_with: tuple[str, ...] = (voice.settings,)
        else:
            made_with = ("api", voice.settings, file_hash(voice.reference))
        lines = narrated(read_script(run), run.settings())
        if isinstance(voice, GeminiVoice):  # one take of all of it
            made_with += tuple(voice.spoken(text) for _, text in lines)
        return {path: fingerprint(*made_with, voice.spoken(text)) for path, text in lines}

    def make(self, run: Run, paths: list[str]) -> None:
        voice = self.voice(run)
        failed: tuple[type[Exception], ...] = ()  # what an API raises when it says no
        if isinstance(voice, ApiVoice):
            from ..speech_api import SpeechAPIError  # httpx, which Kokoro's environment needn't have

            failed = (SpeechAPIError,)
        elif isinstance(voice, GeminiVoice):
            failed = (RuntimeError,)
        lines = narrated(run.script(), run.settings())
        due = [(path, text) for path, text in lines if path in paths or isinstance(voice, GeminiVoice)]
        for path, text in due:
            if not voice.spoken(text).strip():  # only tags this narrator leaves out, say
                raise NotReady(f"{what(path)} has nothing for {voice.name} to say: {text!r}")
        try:
            if isinstance(
                voice, GeminiVoice
            ):  # one take of all of it, but only the files asked for: not one edited by hand
                for path, text in due:
                    if path in paths:
                        print(f"{what(path)}: {text}")
                with contextlib.ExitStack() as files:
                    outs = [files.enter_context(writing(run.path(path))) if path in paths else None for path, _ in due]
                    voice.say_all([text for _, text in due], outs)
            else:
                for path, text in due:
                    print(f"{what(path)}: {text}")
                    with writing(run.path(path)) as out:
                        voice.say(text, out)
        except failed as error:
            raise NotReady(str(error) if isinstance(voice, GeminiVoice) else f"the voice API: {error}") from error
        finally:
            try:
                voice.close()
            except failed as error:
                print(f"Warning: the voice is still in the API, since it couldn't be deleted: {error}")
