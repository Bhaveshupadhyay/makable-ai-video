"""An animated Short's storyboard: its style, its characters and each scene's shot, and the rules it's held to."""

from pathlib import Path

import pytest

from shorts.media import duration
from shorts.run import FINAL, Run, Settings
from shorts.script import Character, Scene, Script, Shot, check
from shorts.stages.assemble import Assemble
from shorts.stages.bring_in import bring_in, check_script

from .conftest import needs_ffmpeg, speech, video

LINE = "one two three four five six seven eight nine ten eleven twelve thirteen"  # 13 words: about 5.6 s on screen
STYLE = "Stylized 3D medical-explainer CGI, glossy, soft studio light, cyan-to-white gradient background"


def shot(number: int, *, words: int = 13, characters: tuple[str, ...] = ("man",), **change: str) -> Scene:
    picture = {"still": "The man sits under a tall palm, eyes closed", "motion": "Camera tilts up the trunk"}
    return Scene(
        text=" ".join((LINE.split() * 3)[:words]),
        footage=f"shot-{number:02d}",
        shot=Shot(**(picture | change), characters=list(characters)),
    )


def storyboard(*scenes: Scene) -> Script:
    scenes = scenes or tuple(shot(number) for number in range(1, 6))
    return Script(
        style=STYLE,
        characters=[Character(name="man", look="bald cartoon man, plain blue t-shirt, grey shorts")],
        scenes=list(scenes),
        title="Can a coconut break your skull?",
        description="D",
    )


def checked(script: Script) -> tuple[list[str], list[str]]:
    return check(script, {}, kind="animated")


def test_a_storyboard_that_fits() -> None:
    assert checked(storyboard()) == ([], [])


def test_it_opens_on_its_first_shot_so_it_has_no_intro_line() -> None:
    script = storyboard()
    script.intro_line = "Hello there."
    _, warnings = checked(script)
    assert warnings == ["The intro line isn't used: an animated Short opens on its first shot, so the hook is its text"]


def test_what_a_storyboard_cant_be_made_from() -> None:
    script = storyboard(
        shot(1),
        shot(2, characters=("man", "doctor")),  # no such character
        shot(3, still="A coconut with the brand logo on it"),
        shot(4, motion=""),
        Scene(text=LINE, footage="shot-05"),  # no shot
        shot(4),  # the same clip as scene 4
    )
    script.style = ""
    errors, _ = checked(script)
    assert errors == [
        'The storyboard has no style: one sentence on how every image looks ("Stylized 3D CGI, ...")',
        "Scene 2's shot has 'doctor', who isn't one of the characters (man)",
        "Scene 4's shot needs both a still and a motion",
        "Scene 5 has no shot: what it shows (still) and how it moves (motion)",
        "Scenes 4 and 6 are both 'shot-04': each shot is its own clip",
        "Scene 3's still mentions 'brand': describe only pictures. The models are already told to show no text, "
        "captions or logos, and draw them wrong if asked",
    ]


def test_text_in_a_character_or_the_style_is_refused_too() -> None:
    script = storyboard()
    script.characters[0].look += ", a t-shirt with text on it"
    script.style += ", with captions"
    errors, _ = checked(script)
    assert [error.split(":")[0] for error in errors] == [
        "The style mentions 'captions'",
        "The character 'man' mentions 'text'",
    ]


def test_each_shot_fits_a_clip_and_the_short_its_length() -> None:
    script = storyboard(shot(1, words=3), shot(2, words=13), shot(3, words=25))
    _, warnings = checked(script)
    assert warnings == [
        "The script has 3 shots: 4 to 6 tell a 30-second story",
        "The narration is about 16 s long: aim for about 30 s",
        "Scene 1's shot is about 1.5 s: 3 to 8 s fits the clips a video model makes (say more over it, or join it to "
        "the next)",
        "Scene 3's shot is about 10.3 s: 3 to 8 s fits the clips a video model makes (say less, or split it)",
    ]


def test_with_h3_a_short_has_more_and_shorter_shots() -> None:
    # 7 words: about 3.1 s on screen, a short H3 clip; 6 of them, as many as H3's short clips tell 30 seconds in
    script = storyboard(*(shot(number, words=7) for number in range(1, 7)))
    _, warnings = check(script, {}, kind="animated", animator="h3")
    assert "shot is about" not in " ".join(warnings) and "shots:" not in " ".join(warnings)
    _, warnings = check(script, {}, kind="animated")  # Omni makes 3 s clips too
    assert "shot is about" not in " ".join(warnings)
    _, warnings = check(storyboard(), {}, kind="animated", animator="h3")
    assert "The script has 5 shots: 6 to 8 tell a 30-second story with H3's short clips" in warnings


def test_a_demo_isnt_held_to_the_storyboard() -> None:
    script = storyboard()
    script.style = ""
    errors, _ = check(script, {})
    assert errors == ["The intro line is empty"]  # a demo's own rule, and none of the storyboard's


@pytest.fixture
def animated(run: Run) -> Run:
    run.save_settings(Settings(kind="animated", intro="none", outro="none", size=(180, 320), captions=False))
    return run


def test_an_animated_runs_script_isnt_checked_against_recordings(animated: Run, tmp_path: Path) -> None:
    # A recording the shots aren't said over: a demo's script would be refused for it
    animated.save_settings(
        animated.settings().model_copy(update={"footage": {"demo": str(video(tmp_path / "r.mp4", 2))}})
    )
    assert check_script(animated, storyboard()) == ([], [])


@needs_ffmpeg
def test_an_animated_short_opens_on_its_first_shot(animated: Run, tmp_path: Path) -> None:
    script = storyboard(shot(1), shot(2))
    (tmp_path / "script.json").write_text(script.model_dump_json())
    bring_in(animated, "script", [tmp_path / "script.json"])
    for number in (1, 2):
        bring_in(animated, "footage", [video(tmp_path / f"clip-{number}.mp4", 6)], name=f"shot-{number:02d}")
    bring_in(animated, "narration", [speech(tmp_path / "1.wav", 5), speech(tmp_path / "2.wav", 4, 550)])

    assert [part.text for part in Assemble().parts(animated, animated.settings(), animated.script(), tmp_path)] == [
        script.scenes[0].text,
        script.scenes[1].text,
    ]
    Assemble().make(animated, [FINAL])
    assert duration(animated.path(FINAL)) == pytest.approx((5 + 0.35) + (4 + 0.35 + 1), abs=0.05)


def test_names_name_files_so_they_never_leave_the_run_folder() -> None:
    script = storyboard(shot(1, characters=("../../poster",)), shot(2), shot(3), shot(4))
    script.characters[0].name = "../../poster"
    script.scenes[1].footage = "../outside"
    errors, _ = checked(script)
    assert "The character '../../poster' needs a name of letters, digits, - and _: it names files" in errors
    assert "Scene 2's footage '../outside' needs a name of letters, digits, - and _ (shot-01)" in errors


def test_saying_not_to_show_text_is_fine() -> None:
    script = storyboard()
    script.style += ", no text or logos anywhere"
    script.scenes[0].shot.still += ", without captions"
    assert checked(script) == ([], [])
    script.scenes[1].shot.still = "No blood. A sign with text on it"  # a new sentence asks for it
    assert checked(script)[0][0].startswith("Scene 2's still mentions 'text'")


def test_the_hook_named_is_what_the_video_opens_with() -> None:
    script = storyboard()
    script.hooks = {"H1": script.scenes[0].text, "H2": "Something else entirely."}
    script.hook_kinds = {"H1": "did you know", "H2": "contrarian"}
    script.hook = "H1"
    assert checked(script) == ([], [])
    script.hook = "H2"
    assert checked(script)[0] == [
        "The hook 'H2' isn't what the video opens with: make it the first scene's text, or name another"
    ]
    script.hook = "H9"
    assert checked(script)[0] == ["The hook 'H9' isn't one of the hooks (H1, H2)"]


def test_each_hook_has_a_kind_of_hook() -> None:
    script = storyboard()
    script.hooks = {"H1": script.scenes[0].text, "H2": "Something else entirely."}
    script.hook = "H1"
    script.hook_kinds = {"H1": "climax first"}
    assert checked(script) == (
        [],
        ["No kind for the hook H2 in hook_kinds: name each, so the insights can learn which kind works"],
    )
    script.hook_kinds = {"H1": "climax first", "H2": "did you know"}
    assert checked(script) == ([], [])
    script.hook_kinds = {"H1": "shock", "H2": "did you know", "H3": "listicle"}
    errors = checked(script)[0]
    assert errors[0].startswith("The hook 'H1''s kind, 'shock', isn't one of: climax first, contrarian")
    assert errors[1] == "hook_kinds names 'H3', which isn't one of the hooks"


def test_a_demo_without_an_intro_needs_no_intro_line() -> None:
    script = storyboard()
    assert "The intro line is empty" not in check(script, {}, intro=False)[0]


def test_a_scene_with_a_shorter_pause_is_on_screen_for_less() -> None:
    from shorts.script import Scene, on_screen

    usual = Scene(text="one two three four five", footage="shot-01")
    quick = usual.model_copy(update={"pause": 0.1})
    assert on_screen(usual) == pytest.approx(2.35)
    assert on_screen(quick) == pytest.approx(2.1)
    assert on_screen(quick, silent=True) == pytest.approx(2.35)  # read, not heard: its own pace


def quick(number: int, words: int) -> Scene:
    return shot(number, words=words).model_copy(update={"pause": 0.1})


def devotional(*scenes: Scene, hook_scenes: int = 3) -> Script:
    return storyboard(*scenes).model_copy(update={"format": "devotional", "hook_scenes": hook_scenes})


OPENING = [quick(number, 4) for number in range(1, 7)]  # 1.7 s each
EARLY = [quick(number, 7) for number in range(7, 13)]  # 2.9 s each, to about 27 s
REST = [shot(number, words=11) for number in range(13, 20)]


def test_a_devotional_storyboard_that_fits() -> None:
    assert check(devotional(*OPENING, *EARLY, *REST), {}, kind="animated") == ([], [])


def test_a_devotional_storyboard_that_opens_slowly() -> None:
    slow = [quick(1, 7), quick(2, 7), quick(3, 4), *OPENING[3:], shot(7, words=11), *EARLY[1:], *REST]
    _, warnings = check(devotional(*slow), {}, kind="animated")
    assert warnings == [
        "The hook (scenes 1 to 3) has 18 words: 13 at most, so it's over by about 5 s",
        "Scene 1 starts at about 0 s and is on screen about 2.9 s: 2.5 s at most there (split it at a comma)",
        "Scene 2 starts at about 3 s and is on screen about 2.9 s: 2.5 s at most there (split it at a comma)",
        "Scene 7 starts at about 13 s and is on screen about 4.8 s: 3.3 s at most there (split it at a comma)",
    ]


def test_a_devotional_hook_may_be_written_whole() -> None:
    script = devotional(*OPENING, *EARLY, *REST)
    script.hooks, script.hook, script.hook_kinds = {"H1": " ".join(s.text for s in OPENING[:3])}, "H1", {"H1": "climax first"}
    assert check(script, {}, kind="animated") == ([], [])
    script.hooks["H1"] = OPENING[0].text  # or as its first shot's piece
    assert check(script, {}, kind="animated") == ([], [])


def test_a_devotional_storyboard_with_few_opening_shots_and_no_hook_scenes() -> None:
    script = storyboard(*[shot(number, words=10) for number in range(1, 19)]).model_copy(update={"format": "devotional"})
    _, warnings = check(script, {}, kind="animated")
    assert "hook_scenes isn't set: say how many scenes the hook is said over, so its words are counted" in warnings
    assert "3 shots start in the first 10 s: 5 at least (6 or 7 is best)" in warnings


def test_a_devotional_storyboard_animated_by_h3() -> None:
    script = devotional(*OPENING, *EARLY, *REST)
    _, warnings = check(script, {}, kind="animated", animator="h3")
    assert len(warnings) == 1 and warnings[0].startswith("H3 animates scenes 1, 2, 3")
    script.scenes[1] = script.scenes[1].model_copy(deep=True)
    script.scenes[1].shot.animator = "h3-480"  # one shot of an Omni run
    _, warnings = check(script, {}, kind="animated")
    assert len(warnings) == 1 and warnings[0].startswith("H3 animates scene 2:")
    for scene in script.scenes:
        scene.shot.animator = "omni-1.2"  # every shot of an H3 run
    assert check(script, {}, kind="animated", animator="h3") == ([], [])
