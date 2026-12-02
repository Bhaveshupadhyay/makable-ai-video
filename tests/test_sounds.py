"""Sound effects: the library they come from, where each cue lands, the checks, and the mix."""

import json
from pathlib import Path

import pytest

from shorts.compose import Part, Placed, music_gain, soundtrack
from shorts.run import Run, Settings
from shorts.script import Cue, Scene, Script, check
from shorts.sounds import Library, place, word_time
from shorts.stages.assemble import Assemble, made_from

from .conftest import needs_ffmpeg, speech, video
from .test_compose import mean_volume


def library(folder: Path, *, files: bool = False) -> Path:
    """A small sound library: a boom (once, loudest 0.5 s in, with a second take and one to replace), and fire (a
    background sound). With `files`, its files are made too (tones)."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "sounds.json").write_text(json.dumps({"sounds": [
        {"name": "boom", "kind": "hit", "loop": False, "volume": -3, "use": "a big moment", "takes": [
            {"file": "boom.wav", "length": 1.0, "peak_at": 0.8, "hit_at": 0.5, "title": "Boom"},
            {"file": "boom-2.wav", "length": 2.0, "peak_at": 0.2},  # no hit_at: its peak
            {"file": "boom-3.wav", "length": 2.0, "peak_at": 0.2, "status": "replace"},
        ]},
        {"name": "fire", "kind": "ambience", "loop": True, "volume": -6, "use": "fire on screen", "takes": [
            {"file": "fire.wav", "length": 2.0, "peak_at": 0.0},
        ]},
        {"name": "gone", "kind": "hit", "loop": False, "takes": [
            {"file": "gone.wav", "length": 1.0, "status": "replace"},
        ]},
    ]}))  # fmt: skip
    if files:
        speech(folder / "boom.wav", 1.0, tone=200)
        speech(folder / "boom-2.wav", 2.0, tone=250)
        speech(folder / "fire.wav", 2.0, tone=900)
    return folder


def test_a_library_has_the_takes_that_are_ok(tmp_path: Path) -> None:
    found = Library.load(library(tmp_path / "sounds"))
    assert list(found.sounds) == ["boom", "fire"]  # "gone" has no take that's ok
    sound, take = found.find("boom")
    assert (sound.volume, take.file.name, take.hit_at) == (-3.0, "boom.wav", 0.5)
    assert found.find("boom-2")[1].hit_at == 0.2
    assert found.find("boom-2")[1].file.name == "boom-2.wav"
    assert found.find("boom-3") is None and found.find("thunder") is None
    assert found.names() == ["boom", "boom-2", "fire"]


def test_a_folder_that_isnt_a_library(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        Library.load(tmp_path)
    for wrong in ('{"sounds": [{"name": "x"}]}', '{"sounds": [{"name": "x", "takes": [null]}]}'):
        (tmp_path / "sounds.json").write_text(wrong)
        with pytest.raises(ValueError, match="isn't a sound library"):
            Library.load(tmp_path)


def test_a_word_is_said_in_proportion_to_the_letters_before_it() -> None:
    assert word_time("one two three four", "three", 1.0, 3.0) == pytest.approx(1.0 + 2.0 * 8 / 18)
    assert word_time("[sigh] उसने क्रोध से देखा", "क्रोध", 0.0, 1.0) == pytest.approx(5 / 18)  # tags aren't said
    assert word_time("one two", "four", 0.0, 1.0) is None


def test_only_whole_words_are_found() -> None:
    assert word_time("the hero spoke", "he", 0.0, 1.0) is None  # not inside "the"
    assert word_time("और बालक जी उठा। वही", "जी उठा", 0.0, 1.0) == pytest.approx(8 / 19)  # words in a row, then a ।
    assert word_time('"आज से तुम देखोगे," उसका', "देखोगे", 0.0, 1.0) == pytest.approx(11 / 24)  # quotes, a comma
    assert word_time('one "two" three', "two", 0.0, 1.0) == pytest.approx(5 / 15)  # where "two" starts, not its quote
    assert word_time("Straße jetzt", "JETZT", 0.0, 1.0) == pytest.approx(7 / 12)  # where it is, not where ß→ss puts it
    nukta, joined = "नज़र", "नज़र"  # नज़र: ज + ़, and the one letter ज़
    assert nukta != joined and word_time(f"एक {nukta} पड़ी", joined, 0.0, 1.0) == pytest.approx(3 / 12)


def test_a_sound_lands_its_loudest_moment_on_its_cue(tmp_path: Path) -> None:
    found = Library.load(library(tmp_path / "sounds"))
    boom, take = found.find("boom")
    said = (0.2, 2.2)  # the words, in a 3-second scene that starts 10 s in
    on_cut, _ = place(Cue(sound="boom"), boom, take, 10.0, 3.0, "one two three", said)
    assert (on_cut.start, on_cut.volume, on_cut.skip) == (9.5, -3.0, 0.0)  # peak 0.5 s in: starts 0.5 s early
    on_word, hush = place(Cue(sound="boom", at="three", volume=-1, hush=1.5), boom, take, 10.0, 3.0, "one two three",
                          said, louder=2.0)  # fmt: skip
    landing = 10.2 + 2.0 * 8 / 13
    assert on_word.start == pytest.approx(landing - 0.5) and on_word.volume == 1.0  # its own level, 2 dB louder
    assert hush == pytest.approx((landing - 1.5, landing))
    at_end, _ = place(Cue(sound="boom", at="end"), boom, take, 10.0, 3.0, "", said)
    seconds_in, _ = place(Cue(sound="boom", at=1.0), boom, take, 10.0, 3.0, "", said)
    assert (at_end.start, seconds_in.start) == (12.5, 10.5)
    first, _ = place(Cue(sound="boom"), boom, take, 0.0, 3.0, "", said)  # before the video starts: partway in
    assert (first.start, first.skip) == (0.0, 0.5)
    fire, fire_take = found.find("fire")
    under, none = place(Cue(sound="fire", under=True, hush=1.0), fire, fire_take, 10.0, 3.0, "", said)
    assert (under.start, under.length, under.volume, none) == (10.0, 3.0, -6.0, None)
    with pytest.raises(ValueError, match="doesn't say"):
        place(Cue(sound="boom", at="four"), boom, take, 10.0, 3.0, "one two three", said)
    with pytest.raises(ValueError, match="0 or more"):  # it would play in the scene before
        place(Cue(sound="boom", at=-1.0), boom, take, 10.0, 3.0, "one two three", said)


def test_a_sound_can_stop_by_its_scenes_end(tmp_path: Path) -> None:
    found = Library.load(library(tmp_path / "sounds"))
    boom, long = found.find("boom-2")  # 2 s long, hitting 0.2 s in
    stopped, _ = place(Cue(sound="boom-2", at=0.5, until="end"), boom, long, 10.0, 1.5, "", (0.0, 1.5))
    assert (stopped.start, stopped.stop) == (pytest.approx(10.3), pytest.approx(1.2))  # 10.3 s to the end at 11.5 s
    rings, _ = place(Cue(sound="boom-2", at=0.5), boom, long, 10.0, 1.5, "", (0.0, 1.5))
    assert rings.stop is None  # on into the next scene
    over, _ = place(Cue(sound="boom-2", at=0.5, until="end"), boom, long, 10.0, 5.0, "", (0.0, 5.0))
    assert over.stop is None  # it's over before the scene is


def scripted(*cues: list[Cue], text: str = "one two three four five six seven eight nine ten") -> Script:
    scenes = [Scene(text=text, footage=f"shot-{n:02d}", sounds=list(scene)) for n, scene in enumerate(cues, 1)]
    return Script(scenes=scenes, title="T", description="D")


def test_check_script_finds_what_the_sounds_get_wrong(tmp_path: Path) -> None:
    found = Library.load(library(tmp_path / "sounds"))
    script = scripted(
        [Cue(sound="bom"), Cue(sound="boom", at="eleven"), Cue(sound="boom", at=30.0), Cue(sound="fire")],
        [Cue(sound="boom", under=True), Cue(sound="boom", hush=1.0), Cue(sound="boom", at=-1.0)],
    )
    errors, warnings = check(script, {}, sounds=found, music=False)
    assert any("'bom' isn't in the sound library (did you mean boom" in error for error in errors)
    assert any("lands on 'eleven', which scene 1 doesn't say" in error for error in errors)
    assert any("lands -1 s in: seconds into the scene are 0 or more" in error for error in errors)
    # (how long a scene is depends on its narration, which check-script can only estimate: a warning, then)
    assert any("lands 30 s in, past the scene's end as near as it can be told" in warning for warning in warnings)
    assert any("Scene 1 has 4 sounds" in warning for warning in warnings)
    assert any("'fire' is a background sound" in warning for warning in warnings)
    assert any("'boom' plays once, not as a background" in warning for warning in warnings)
    assert any("hushes the music, but the video has none" in warning for warning in warnings)
    assert any("gets busy" in warning for warning in warnings)  # 5 one-off sounds in about 8 s


def test_sounds_without_a_library_are_left_out() -> None:
    errors, warnings = check(scripted([Cue(sound="boom")]), {}, sounds=None)
    assert not [error for error in errors if "sound" in error]
    assert any("no sound library" in warning for warning in warnings)
    _, quiet = check(scripted([]), {}, sounds=None)
    assert not [warning for warning in quiet if "sound" in warning]


def test_a_video_without_sounds_keeps_its_fingerprint() -> None:
    """A scene without sound effects is fingerprinted as it was before scenes could have them: so a video made then
    isn't made again."""
    assert "sounds" not in made_from(scripted([]))["scenes"][0]
    assert made_from(scripted([Cue(sound="boom")]))["scenes"][0]["sounds"][0]["sound"] == "boom"


def test_the_music_drops_out_through_a_hush() -> None:
    gain = music_gain(-20.0, None, [(5.0, 6.5)])
    assert gain.startswith("volume='0.100000*if(lt(t,4.850),1,") and "if(lt(t,6.500),0," in gain
    assert music_gain(-20.0, None) == "volume=0.100000"  # as before, without one


@needs_ffmpeg
def test_a_sound_effect_is_heard_where_its_placed(tmp_path: Path) -> None:
    sounds = library(tmp_path / "sounds", files=True)
    parts = [Part(video(tmp_path / f"{n}.mp4", 3), 3.0) for n in range(2)]  # 6 s, no speech
    music = speech(tmp_path / "music.wav", 2, tone=330)
    out = soundtrack(
        parts, tmp_path / "mix.wav", music, -20.0, None,
        [Placed(sounds / "boom.wav", 4.0, 0.0), Placed(sounds / "fire.wav", 0.5, -6.0, length=2.0)],
        [(2.8, 3.8)],
    )  # fmt: skip
    boom, fire, hushed, plain = (mean_volume(out, a, b) for a, b in ((4.2, 4.8), (1.0, 2.0), (3.0, 3.6), (5.4, 5.9)))
    assert boom > plain + 10  # the boom over the music alone
    assert fire > plain + 5  # the fire, looped to its 2 s
    assert hushed < plain - 20  # the music dropped out


@needs_ffmpeg
def test_assemble_places_each_scenes_sounds(tmp_path: Path) -> None:
    run = Run(tmp_path / "run")
    sounds = library(tmp_path / "sounds", files=True)
    settings = Settings(kind="animated", intro="none", outro="none", sounds=str(sounds), sounds_volume=-2)
    script = scripted(
        [Cue(sound="fire", under=True)], [Cue(sound="boom-2", at="three", hush=1.0)], text="one two three"
    )
    parts = [Part(Path("a.mp4"), 3.0, text="one two three", said=(0.0, 2.6)) for _ in range(2)]
    placed, hushes = Assemble.sound_effects(run, settings, script, parts)
    landing = 3.0 + 2.6 * 8 / 13  # scene 2 starts at 3 s; "three" is 8 of its 13 letters in
    assert placed == [
        Placed(sounds / "fire.wav", 0.0, -8.0, length=3.0),
        Placed(sounds / "boom-2.wav", pytest.approx(landing - 0.2), -5.0),  # the take's peak 0.2 s in
    ]
    assert hushes == [pytest.approx((landing - 1.0, landing))]
    assert Assemble.sound_effects(run, settings.model_copy(update={"sounds": None}), script, parts) == ([], [])


def test_the_usual_pause_isnt_in_the_fingerprint_and_a_shorter_one_is() -> None:
    script = scripted([])
    assert "pause" not in made_from(script)["scenes"][0]
    script.scenes[0].pause = 0.1
    assert made_from(script)["scenes"][0]["pause"] == 0.1


def test_what_a_script_is_checked_by_isnt_in_the_fingerprint() -> None:
    script = scripted([])
    assert not {"format", "hook_scenes"} & made_from(script).keys()
    script.format = "devotional"  # its clips play faster
    assert made_from(script)["format"] == "devotional"


def with_shimmer(folder: Path) -> Library:
    """The small library, with a shimmer too: its takes' file names don't all say so."""
    kept = json.loads((library(folder) / "sounds.json").read_text())
    takes = [{"file": f"{name}.mp3", "length": 3.0, "peak_at": 0.5} for name in ("glimmer", "shimmer-2", "sparkle")]
    kept["sounds"].append({"name": "shimmer", "kind": "divine", "loop": False, "volume": -8, "takes": takes})
    (folder / "sounds.json").write_text(json.dumps(kept))
    return Library.load(folder)


def test_more_than_one_shimmer_is_warned_about(tmp_path: Path) -> None:
    found = with_shimmer(tmp_path / "sounds")

    def warned(*names: str) -> list[str]:
        scenes = [[], *([Cue(sound=name)] for name in names)]
        return [w for w in check(scripted(*scenes), {}, sounds=found)[1] if "shimmer" in w]

    assert warned("shimmer") == []
    two = ["2 shimmers (scenes 2, 3): 1 at most, where something divine appears on screen"]
    assert warned("shimmer", "shimmer-2") == two
    assert warned("glimmer", "sparkle") == two  # takes named after something else
    assert warned("shimmer", "boom") == []


def test_a_shimmer_in_the_hook_is_warned_about(tmp_path: Path) -> None:
    found = with_shimmer(tmp_path / "sounds")

    def warned(script: Script, *, intro: bool = False) -> list[str]:
        return [w for w in check(script, {}, sounds=found, intro=intro)[1] if "shimmer" in w]

    script = scripted([], [Cue(sound="sparkle")], [])
    assert warned(script) == []  # the hook is the first scene
    script.hook_scenes = 2
    assert warned(script) == ["Scene 2 has a shimmer in the hook: use a braam or an impact there, or nothing"]
    assert warned(script, intro=True) == []  # the intro is the hook
