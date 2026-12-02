"""The Gemini narrator (shorts.voice.GeminiVoice): what it asks for, and one take cut into its lines."""

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from shorts.keys import needed
from shorts.media import duration, ffmpeg, pauses
from shorts.orchestrator import run_stage, status
from shorts.run import Run, narration_file
from shorts.stages.base import CURRENT, EDITED, STALE, NotReady
from shorts.voice import GeminiVoice, cut_room, cuts, cuts_by_words

from .conftest import needs_ffmpeg
from .test_kinds import card_run  # noqa: F401

LINES = ["aaaa", "bbbbbbbb", "cccc"]


def take(out: Path, *pieces: float) -> Path:
    """A recording that's a tone and a silence in turn, each as long as `pieces` says."""
    sounds = "|".join("0.3*sin(2*PI*300*t)" if not index % 2 else "0" for index in range(len(pieces))).split("|")
    inputs = [part for sound, length in zip(sounds, pieces, strict=True) for part in
              ("-f", "lavfi", "-t", str(length), "-i", f"aevalsrc={sound}:s=24000")]  # fmt: skip
    ffmpeg(*inputs, "-filter_complex", f"concat=n={len(pieces)}:v=0:a=1", "-ac", "1", out)
    return out


class Client:
    """A stand-in for Gemini's client: each answer in turn (None: no sound)."""

    def __init__(self, *answers: bytes | None) -> None:
        self.answers, self.asked = list(answers), []
        self.models = self

    def generate_content(self, **asked: Any) -> Any:
        self.asked.append(asked)
        sound = self.answers.pop(0)
        parts = [SimpleNamespace(inline_data=SimpleNamespace(data=sound))] if sound else None
        return SimpleNamespace(candidates=[SimpleNamespace(finish_reason="STOP", content=SimpleNamespace(parts=parts))])


def test_each_line_ends_at_its_own_pause_not_at_one_inside_it() -> None:
    # 2 s, then 4 s with a short pause in the middle, then 2 s, with silence at both ends
    quiet = [(0.0, 0.2), (2.2, 2.6), (4.6, 4.8), (6.8, 7.2), (9.2, 9.5)]
    assert cuts(LINES, quiet, 9.5) == [(0.2, 2.2), (2.6, 6.8), (7.2, 9.2)]
    assert cuts(["all"], quiet, 9.5) == [(0.2, 9.2)]
    with pytest.raises(ValueError, match="silent"):
        cuts(["all"], [(0.0, 1.0)], 1.0)
    with pytest.raises(ValueError, match="1 pauses, for 3 lines"):
        cuts(LINES, [(2.0, 2.4)], 8.0)


def test_a_line_starts_at_its_own_words_even_with_no_pause_before_it() -> None:
    lines = ["एक बालक को,", "एक सुबह भूख लगी।", "वह उड़ा।"]
    words = [("एक", 0.1, 0.5), ("बालक", 0.5, 1.0), ("को", 1.0, 1.3), ("एक", 1.3, 1.6), ("सुबा", 1.6, 2.2),
             ("भूख", 2.2, 2.6), ("लगी", 2.6, 3.0), ("वो", 3.4, 3.7), ("उड़ा", 3.7, 4.2)]  # fmt: skip
    quiet = [(0.6, 0.7), (3.0, 3.35)]  # a pause inside the first line, and one between the last two
    found = cuts_by_words(lines, words, quiet, 4.3)
    assert found == [(0.0, 1.3), (1.3, 3.0), (3.35, 4.3)]
    assert cut_room(0, found) == (0.03, 0.0) and cut_room(1, found) == (0.0, 0.03)  # never into the next line's words
    with pytest.raises(ValueError, match="isn't what's written"):
        cuts_by_words(lines, [("bonjour", 0.0, 2.0)], quiet, 4.3)
    with pytest.raises(ValueError, match="no words"):
        cuts_by_words(lines, [], quiet, 4.3)


@needs_ffmpeg
def test_pauses_are_found_to_the_end(tmp_path: Path) -> None:
    found = pauses(take(tmp_path / "take.wav", 1, 0.5, 1, 0.4))
    assert [pytest.approx(pair, abs=0.05) for pair in [(1.0, 1.5), (2.5, 2.9)]] == found


@needs_ffmpeg
def test_one_take_is_cut_into_its_lines(tmp_path: Path) -> None:
    pytest.importorskip("google.genai")
    sound = take(tmp_path / "take.wav", 2, 0.4, 4, 0.4, 2).read_bytes()
    client = Client(None, sound)  # no sound, then a take
    voice = GeminiVoice("hi-in-tutor-11", "hi", {"bbbbbbbb": "bbbb bbbb"}, client=client, style="brisk")
    outs = [tmp_path / f"{number}.wav" for number in range(3)]
    voice.say_all(LINES, outs)
    assert [duration(out) for out in outs] == pytest.approx([2.05, 4.1, 2.05], abs=0.08)  # with no pause between them
    asked = client.asked[-1]
    part = asked["contents"].parts[0]
    assert (part.text, part.speech_metadata.style) == ("aaaa\nbbbb bbbb\ncccc", "brisk")
    speech = asked["config"].speech_config
    assert (speech.language_code, speech.voice_config.prebuilt_voice_config.voice_name) == ("hi-IN", "hi-in-tutor-11")


@needs_ffmpeg
def test_pauses_are_shortened_and_the_sound_is_sharpened(tmp_path: Path) -> None:
    pytest.importorskip("google.genai")
    sound = take(tmp_path / "take.wav", 2, 0.5, 2, 0.8, 2).read_bytes()
    plain, sharp = tmp_path / "plain.wav", tmp_path / "sharp.wav"
    GeminiVoice(client=Client(sound)).say_all(["aaaa"], [plain])
    GeminiVoice(client=Client(sound), sharpen=True, max_pause=0.2).say_all(["aaaa"], [sharp])
    assert duration(plain) == pytest.approx(7.3, abs=0.1)
    assert all(end - start < 0.35 for start, end in pauses(sharp)) and duration(sharp) == pytest.approx(6.4, abs=0.25)
    assert sharp.read_bytes() != plain.read_bytes()


@needs_ffmpeg
def test_shortening_a_pause_in_one_line_never_moves_the_next_lines_cut(tmp_path: Path) -> None:
    pytest.importorskip("google.genai")
    # the first line has a pause of its own, longer than max_pause; the last is the only one 1 s long
    sound = take(tmp_path / "take.wav", 2, 0.5, 2, 0.8, 3, 0.8, 1).read_bytes()
    outs = [tmp_path / f"{number}.wav" for number in range(3)]
    voice = GeminiVoice(client=Client(sound), sharpen=True, max_pause=0.2)
    voice.say_all(["aaaaaaaa", "bbbbbb", "cc"], outs)
    assert [duration(out) for out in outs] == pytest.approx([4.25, 3.05, 1.05], abs=0.15)


@needs_ffmpeg
def test_lines_are_spoken_alone_if_no_take_can_be_cut(tmp_path: Path) -> None:
    pytest.importorskip("google.genai")
    whole = take(tmp_path / "take.wav", 3).read_bytes()
    client = Client(*[whole] * 6)
    GeminiVoice(client=client).say_all(LINES, [tmp_path / f"{number}.wav" for number in range(3)])
    assert [asked["contents"].parts[0].text for asked in client.asked[3:]] == LINES


@needs_ffmpeg
def test_a_silent_take_is_read_again_and_silence_is_never_saved(tmp_path: Path) -> None:
    pytest.importorskip("google.genai")
    silent = tmp_path / "silent.wav"
    ffmpeg("-f", "lavfi", "-t", "1", "-i", "anullsrc=r=24000:cl=mono", silent)
    spoken, out = take(tmp_path / "take.wav", 2).read_bytes(), tmp_path / "out.wav"
    client = Client(silent.read_bytes(), spoken)
    GeminiVoice(client=client).say_all(["aaaa"], [out])
    assert len(client.asked) == 2 and duration(out) == pytest.approx(2, abs=0.1)
    with pytest.raises(RuntimeError, match="Gemini spoke nothing"):
        GeminiVoice(client=Client(*[silent.read_bytes()] * 6)).say_all(["aaaa"], [tmp_path / "none.wav"])
    assert not (tmp_path / "none.wav").exists()

    whole = take(tmp_path / "whole.wav", 3).read_bytes()  # heard, but with no pause to cut it at
    client = Client(*[whole] * 3, silent.read_bytes(), spoken, spoken)  # then the first line alone is silent once
    GeminiVoice(client=client).say_all(["aaaa", "bbbb"], [out, tmp_path / "second.wav"])
    assert [asked["contents"].parts[0].text for asked in client.asked[3:]] == ["aaaa", "aaaa", "bbbb"]
    assert duration(out) == pytest.approx(2, abs=0.1)


def test_it_takes_only_a_style_and_says_when_theres_no_sound(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="max_pause, sharpen, style: not speed"):
        GeminiVoice(speed=1.1)
    for wrong in ({"sharpen": "yes"}, {"max_pause": 0.0}, {"max_pause": "short"}, {"max_pause": float("nan")}):
        with pytest.raises(ValueError, match="Gemini's (sharpen|max_pause) is"):
            GeminiVoice(**wrong)
    pytest.importorskip("google.genai")
    with pytest.raises(RuntimeError, match="Gemini spoke nothing"):
        GeminiVoice(client=Client(None, None, None)).say("aaaa", tmp_path / "out.wav")


@needs_ffmpeg
def test_a_run_gemini_narrates(card_run: Run, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    spoken: list[list[str]] = []

    def say_all(voice: GeminiVoice, lines: list[str], outs: list[Path | None]) -> None:
        spoken.append(lines)
        for out in outs:
            if out is not None:
                take(out, 1 + len(spoken))

    monkeypatch.setattr(GeminiVoice, "say_all", say_all)
    settings = card_run.settings().model_copy(update={"narrator": "gemini", "narrator_options": {"style": "slow"}})
    card_run.save_settings(settings)
    run_stage(card_run, "speak")
    assert len(spoken) == 1 and len(spoken[0]) == 4  # the cards and both scenes, in one take
    files = {entry.product: entry for entry in status(card_run)}["narration"].files
    assert set(files.values()) == {CURRENT}

    written = card_run.script()
    written.scenes[1].text = "Another line."
    card_run.path("script.json").write_text(written.model_dump_json())
    files = {entry.product: entry for entry in status(card_run)}["narration"].files
    assert set(files.values()) == {STALE}  # one line changed: all of it again, in one voice

    mine = card_run.path(narration_file(0))  # edited by hand: the rest is spoken again around it
    take(mine, 0.5)
    edited = mine.read_bytes()
    run_stage(card_run, "speak")
    assert len(spoken[-1]) == 4 and mine.read_bytes() == edited  # all of it is read, but this isn't written over
    files = {entry.product: entry for entry in status(card_run)}["narration"].files
    assert files.pop(narration_file(0)) == EDITED and set(files.values()) == {CURRENT}
    run_stage(card_run, "speak", force=True)
    assert mine.read_bytes() != edited
    card_run.save_settings(settings.model_copy(update={"narrator_options": {"speed": 1.1}}))
    with pytest.raises(NotReady, match="Gemini's options are"):
        run_stage(card_run, "speak")


def test_it_needs_a_google_cloud_project() -> None:
    assert needed({"filmer": "none", "narrator": "gemini"}) == ["GOOGLE_CLOUD_PROJECT"]


def test_a_line_whose_first_words_were_heard_as_others_is_cut_between_those_around_them() -> None:
    lines = ["aaaaaaaaaa", "xxxxxxxxxxbbbbbbbbbb", "cccccccccc"]
    words = [("aaaaaaaaaa", 0.0, 1.0), ("yyyyyyyyyy", 1.0, 2.0), ("bbbbbbbbbb", 2.0, 3.0), ("cccccccccc", 3.0, 4.0)]
    assert cuts_by_words(lines, words, [], 4.0) == [(0.0, 1.0), (1.0, 3.0), (3.0, 4.0)]


def test_a_line_starts_at_the_next_word_where_the_one_before_was_heard_to_its_end() -> None:
    lines = ["a" * 10, "x" * 10 + "b" * 10, "c" * 10]  # its first words were heard as more letters than they have
    words = [("a" * 10, 0.0, 0.9), ("y", 1.0, 1.5), ("z" * 19, 1.5, 2.0), ("b" * 10, 2.0, 3.0), ("c" * 10, 3.1, 4.0)]
    assert cuts_by_words(lines, words, [(0.9, 1.0), (3.0, 3.1)], 4.0) == [(0.0, 0.9), (1.0, 3.0), (3.1, 4.0)]
    # and with a letter that was heard right only a little way in
    lines = ["a" * 10, "x" * 4 + "b" * 10]
    words = [("a" * 10, 0.0, 1.0), ("y" * 12, 1.0, 2.0), ("b" * 10, 2.0, 3.0)]
    assert cuts_by_words(lines, words, [], 3.0) == [(0.0, 1.0), (1.0, 3.0)]


def test_a_line_whose_opening_and_the_end_before_it_were_both_misheard_is_cut_between_them() -> None:
    lines = ["a" * 10 + "w" * 6, "x" * 6 + "b" * 10]  # six letters either side, heard as twelve
    words = [("a" * 10, 0.0, 1.0), ("y" * 12, 1.0, 2.0), ("z" * 12, 2.0, 3.0), ("b" * 10, 3.0, 4.0)]
    assert cuts_by_words(lines, words, [], 4.0) == [(0.0, 2.0), (2.0, 4.0)]
