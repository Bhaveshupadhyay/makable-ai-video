"""The script: what's said and shown (script.json), as Claude writes it (the make-video or make-animation skill),
and the check it passes before the video is made from it.

How to write one is in skills/make-video/references/script.md, and for an animated Short, with its storyboard (the
style, the characters and each scene's shot), in skills/make-animation/references/script.md: these are the format
and the numbers the check holds it to.
"""

import difflib
import re
from collections.abc import Collection
from typing import TYPE_CHECKING, Any, Literal

from pydantic import BaseModel, Field

from .compose import GAP
from .tags import TAGS, found, known, performed, without

if TYPE_CHECKING:
    from .sounds import Library

WORDS_PER_SECOND = 2.5  # how fast the narration is spoken, near enough, and the captions read without it
NARRATION = 50  # seconds of narrated recording, between the intro and the outro
LANGUAGES = ("en", "hi")  # what a script can be written and spoken in
TONES = ("friendly", "hype")  # how it sounds: like a person talking, or excited, like a Short


class Character(BaseModel):
    """Someone who appears in an animated Short's shots, drawn once (`cast`) and the same in every still."""

    name: str  # how the shots name them: "man"
    look: str  # what they look like, in a phrase: "bald cartoon man, round face, plain blue t-shirt, grey shorts"


class Shot(BaseModel):
    """What an animated Short shows while a scene is said: a still image, then a video model's clip made from it."""

    still: str  # what the image shows: who, where, doing what, from which angle
    motion: str  # what the video model does with it: one action, and the camera's move
    characters: list[str] = []  # who's in it, by name: their character sheets are its references
    follows: bool = False  # it follows on from the shot before, in the same place: that still is a reference too
    # What the last frame shows, for a model that takes one: so the shot ends exactly there. Omni takes only a first
    # frame, so with it this is left out.
    end_still: str | None = None
    # Who animates this shot alone, if not run.json's animator: a take's name ("omni", "omni-1.2", "h3-720")
    animator: str | None = None


class Cue(BaseModel):
    """A sound effect in a scene, from the sound library (`shorts.sounds`): on a moment, or under the whole scene."""

    sound: str  # the library's name for it ("sub-boom"), or one of its takes ("sub-boom-2")
    # When its loudest moment lands: "cut" (the scene's start), "end" (its end: the next scene's cut), a word or words
    # the scene says ("क्रोध"), or seconds into the scene
    at: float | str = "cut"
    under: bool = False  # a background sound: under the whole scene instead, looped, fading in and out at its cuts
    volume: float | None = None  # how loud, in dB against the narration, in place of the library's level for it
    hush: float = Field(0.0, ge=0, le=4)  # seconds the music drops out before it lands: for the biggest hit
    # "end": it fades out by the scene's end, rather than ringing on into the next scenes (a long bell, a choir)
    until: Literal["end"] | None = None


class Scene(BaseModel):
    # What the narrator says over its stretch of a recording, one or two short sentences: or in a video without a
    # voice, what the captions say
    text: str
    # What the captions show while it's said, if not `text`: the same words in other letters, such as Hindi in Latin
    # letters (Hinglish: "agar pachchees meter oonche ped se..."), which more people read fast. Tags stay out of it.
    caption: str = ""
    footage: str  # the recording's name in run.json
    # Where in the recording the scene is, in seconds. Without them, the recording plays on from where the scene
    # before on it stopped.
    start: float | None = None
    end: float | None = None
    shot: Shot | None = None  # in an animated Short: what's shown, drawn and animated into its footage
    sounds: list[Cue] = []  # its sound effects, from the run's sound library
    # Seconds of pause after its narration, before the next scene. Shorter (0.1) where its line runs on into the next,
    # so quick cuts don't break up one sentence.
    pause: float = Field(GAP, ge=0, le=2)


class Script(BaseModel):
    # What the avatar says to the camera, 14 to 20 words: or what a title card says, in fewer. An animated Short has
    # none: its first scene is the hook.
    intro_line: str = ""
    intro_setting: str = ""  # the intro's shot in one sentence: place, light, framing ("" for a card or none)
    scenes: list[Scene]
    title: str
    description: str
    # The outro: the avatar again, after the recording, or an end card. Its line is needed unless run.json's outro
    # is "none"; without a setting, it's filmed in the intro's, so the two look like one shoot.
    outro_line: str = ""
    outro_setting: str = ""
    language: str = "en"  # what it's written in (one of LANGUAGES), so it's spoken in it
    # An animated Short's storyboard: the look of every image, in a sentence, and who appears in its shots
    style: str = ""
    characters: list[Character] = []
    # An animated Short told another way than a 30-second fact: "devotional", a story from the scriptures of about a
    # minute, in quick shots, held to its own opening (`check_devotional`)
    format: Literal["", "devotional"] = ""
    hook_scenes: int = Field(1, ge=1)  # how many scenes, from the first, the hook is said over
    # Other versions of the opening line, by an id of their own ("H2": ...), for testing hooks, and the id of the one
    # this video opens with ("H1"), which metadata.json notes for the insights to compare
    hooks: dict[str, str] = {}
    hook: str = ""
    # Each hook's kind, by its id ("H1": "climax first"), one of HOOK_KINDS: metadata.json notes the one used, so the
    # insights can learn which kind of hook works on the channel
    hook_kinds: dict[str, str] = {}


def recording_length(steps: list[dict[str, Any]]) -> float:
    """How long a recording is, in seconds: until its last step ends."""
    return max((step["end"] for step in steps), default=0.0)


# What `check` holds a script to, beyond what its fields require.
INTRO_WORDS = (14, 20)  # the intro line, to fit Omni's 10-second clip
OUTRO_WORDS = 20  # at most, for the outro's clip
CARD_WORDS = 12  # at most, for a title card or an end card to read at a glance
SCENES = (3, 8)
KINDS = ("demo", "animated")
# The kinds of hook the make-video skill's references/hooks.md describes
HOOK_KINDS = (
    "climax first",
    "contrarian",
    "stop scrolling",
    "fear of missing out",
    "authority",
    "time-sensitive",
    "abstract concept",
    "did you know",
    "if you want",
    "listicle",
)  # a product demo said over recordings, or an animated Short drawn shot by shot
# An animated Short's numbers: its shots, the narration in all, and each shot's, which its clip is made to fit (the
# lengths Omni makes, and pays for by the second)
SHOTS = (4, 6)
ANIMATED_NARRATION = 30
SHOT_SECONDS = (3.0, 8.0)
# H3's: it's at its best on clips of 5 s or less, quicker to make and with less drift, so more and shorter shots
H3_SHOTS = (6, 8)
H3_SHOT_SECONDS = (3.0, 6.5)

# A devotional Short's: quick shots, for most viewers leave in its first 10 s or so
DEVOTIONAL_SHOTS = (17, 25)
DEVOTIONAL_NARRATION = 60
DEVOTIONAL_SHORTEST = 1.0  # seconds: a clip is longer, and cut
DEVOTIONAL_HOOK_WORDS = 13
DEVOTIONAL_OPENING = (10.0, 5)  # this many shots, at least, start in these first seconds
# From the start to these seconds, the longest a shot is on screen (a little over the story.md's 2 and 3 s: it's a guess)
DEVOTIONAL_PACE = ((10.0, 2.5), (25.0, 3.3))


def storyboard_limits(animator: str) -> tuple[tuple[int, int], tuple[float, float]]:
    """How many shots an animated Short has, and how long each is on screen, for the animator that makes its clips."""
    return (H3_SHOTS, H3_SHOT_SECONDS) if animator == "h3" else (SHOTS, SHOT_SECONDS)


# What a shot's image or clip mustn't be asked for: the models are already told no text or logos, and spell them wrong
NOT_SHOWN = re.compile(
    r"\b(logos?|watermarks?|brand(?:s|ed)?|trademarks?|captions?|subtitles?|text|lettering|written|typography)\b", re.I
)
# A word that says not to show it ("no text or logos"), earlier in the same sentence
NOT = re.compile(r"\b(no|not|without|never|free of)\b", re.I)
SAFE_NAME = re.compile(r"[\w-]+")  # a character's or a shot's name, which names its files: one file name, no path
SPEEDS = (0.6, 2.5)  # how much slower or faster than real time a stretch can play and still look right
SHORTEST = 1.0  # seconds: the shortest stretch of a recording a scene can be said over
SAID = re.compile(r"[\U0001F000-\U0001FAFF\u2600-\u27BF]|#\w")  # emoji and hashtags, which aren't said


TAGS_A_VIDEO = 3  # at most: a tag here and there lands, one on every line sounds put on
CUES_A_SCENE = 3  # sound effects in one scene, at most, before it sounds busy
SECONDS_A_SOUND = 2.5  # a one-off sound every 2.5 s at most, on average: a good Short has one every 4 or so
SHIMMERS = 1  # shimmers in a video, at most: more sound put on
HUSHES = 2  # moments the music drops out, at most: it works because it's rare


def words(text: str) -> int:
    """How many words are said: tags aren't words."""
    return len(without(text).split())


def on_screen(scene: Scene, silent: bool = False) -> float:
    """How long a scene lasts, in seconds, near enough: as long as its narration and a pause. In a video without a
    voice (`silent`), its stretch plays at its own speed, or slower if its words take longer to read."""
    said = words(scene.text) / WORDS_PER_SECOND + (GAP if silent else scene.pause)
    if silent and scene.start is not None and scene.end is not None:
        return max(scene.end - scene.start, said)
    return said


def speed(scene: Scene, silent: bool = False) -> float | None:
    """How fast a scene's stretch will play, near enough (1: real time), or None for a scene without one.
    `assemble` plays it for as long as the narration and a pause (`on_screen`)."""
    if scene.start is None or scene.end is None:
        return None
    return (scene.end - scene.start) / on_screen(scene, silent)


def check(
    script: Script,
    lengths: dict[str, float | None],
    timed: Collection[str] = (),
    *,
    outro: bool = False,
    cards: Collection[str] = (),
    silent: bool = False,
    narrator: str | None = None,
    kind: str = "demo",
    intro: bool = True,
    animator: str = "omni",
    sounds: "Library | None" = None,
    music: bool = True,
) -> tuple[list[str], list[str]]:
    """What's wrong with a script, checked against the recordings it's said over: errors (the video can't be
    made from it as it is) and warnings (it can, but it may not look or sound right).

    Args:
        script: The script.
        lengths: Each recording the run has, by name, and how long it is in seconds (None: not known yet).
            With none, the scenes' recordings aren't checked.
        timed: The recordings that have steps: a scene said over one of them says where (`start`, `end`).
        outro: Whether the video has an outro (run.json's outro isn't "none"), which needs a line.
        cards: Which of "intro" and "outro" are cards, not clips (a video without an avatar).
        silent: Whether the video has no voice: its scenes are read, in the captions, not heard.
        narrator: The model that speaks the narration ("omnivoice", "chatterbox", "kokoro", "" for none), so tags
            it would leave out are warned about (None: not checked).
        kind: The run's kind (one of KINDS): an animated Short's storyboard is checked too (`check_storyboard`), and
            it has no intro, opening on its first shot.
        intro: Whether the video has an intro (run.json's intro isn't "none"): one without opens on its first scene.
        animator: Who animates an animated Short's stills (run.json's animator): its clips set how many shots there
            are, and how long each is.
        sounds: The run's sound library, which the scenes' sound effects come from (None: it has none).
        music: Whether the video has music, for a sound effect to hush.
    """
    errors: list[str] = []
    warnings: list[str] = []
    animated = kind == "animated"
    opens = intro and not animated  # with the intro line: or without, with the first scene's
    if not opens:
        if script.intro_line.strip():
            warnings.append(
                "The intro line isn't used: an animated Short opens on its first shot, so the hook is its text"
                if animated
                else "The intro line isn't used: run.json's intro is \"none\", so the video opens on its first scene"
            )
    elif not script.intro_line.strip():
        errors.append("The intro line is empty")
    elif "intro" in cards:
        if words(script.intro_line) > CARD_WORDS:
            warnings.append(f"The title card's line has {words(script.intro_line)} words: keep it to {CARD_WORDS}")
    elif not INTRO_WORDS[0] <= words(script.intro_line) <= INTRO_WORDS[1]:
        warnings.append(f"The intro line has {words(script.intro_line)} words: 14 to 20 fit Omni's 10-second clip")
    if outro and not script.outro_line.strip():
        errors.append('The outro line is empty, and run.json wants an outro (or set its outro to "none")')
    if "outro" in cards and words(script.outro_line) > CARD_WORDS:
        warnings.append(f"The end card's line has {words(script.outro_line)} words: keep it to {CARD_WORDS}")
    elif words(script.outro_line) > OUTRO_WORDS:
        warnings.append(f"The outro line has {words(script.outro_line)} words: keep it to {OUTRO_WORDS} or fewer")
    devotional = animated and script.format == "devotional"
    shots = DEVOTIONAL_SHOTS if devotional else storyboard_limits(animator)[0]
    if animated and not shots[0] <= len(script.scenes) <= shots[1]:
        warnings.append(
            f"The script has {len(script.scenes)} shots: {shots[0]} to {shots[1]} tell a "
            + ("devotional story" if devotional else "30-second story")
            + (" with H3's short clips" if animator == "h3" and not devotional else "")
        )
    elif not animated and not SCENES[0] <= len(script.scenes) <= SCENES[1]:
        warnings.append(f"The script has {len(script.scenes)} scenes: {SCENES[0]} to {SCENES[1]} tell a minute's story")

    stretches: dict[str, list[tuple[float, float, int]]] = {}  # each recording's stretches so far, and their scenes
    for number, scene in enumerate(script.scenes, 1):
        if lengths and scene.footage not in lengths:
            errors.append(f"Scene {number} is said over {scene.footage!r}, which isn't one of {', '.join(lengths)}")
            continue
        if scene.start is None or scene.end is None:
            if scene.footage in timed:
                errors.append(f"Scene {number} has no start and end, though {scene.footage!r} has steps")
            continue
        stretch, length = f"{scene.start:g}-{scene.end:g} s", lengths.get(scene.footage)
        if scene.end - scene.start < SHORTEST:
            errors.append(f"Scene {number}'s stretch ({stretch}) is shorter than {SHORTEST:g} s")
        elif scene.start < 0 or (length is not None and scene.end > length + 0.05):
            bounds = f" (0-{length:.1f} s)" if length is not None else ""
            errors.append(f"Scene {number}'s stretch ({stretch}) isn't all in {scene.footage!r}{bounds}")
        rate = speed(scene, silent)
        if rate is not None and not SPEEDS[0] <= rate <= SPEEDS[1]:
            fix = "say more over it, or take a shorter stretch" if rate > SPEEDS[1] else "say less, or take more"
            warnings.append(f"Scene {number}'s stretch would play at about {rate:.1f}x: {fix}")
        before = stretches.setdefault(scene.footage, [])
        for start, end, other in before:
            if scene.start < end - 0.05 and start < scene.end - 0.05:
                errors.append(f"Scenes {other} and {number} overlap in {scene.footage!r}: the stretches never do")
        if before and scene.start < before[-1][0]:
            warnings.append(f"Scene {number} goes back to before scene {before[-1][2]} in {scene.footage!r}")
        before.append((scene.start, scene.end, number))

    known = [length for length in lengths.values() if length is not None]
    target = DEVOTIONAL_NARRATION if devotional else ANIMATED_NARRATION if animated else min(NARRATION, sum(known)) if known else NARRATION
    if silent:
        seconds = sum(on_screen(scene, silent) for scene in script.scenes)
        long = f"The scenes last about {seconds:.0f} s"
    else:
        seconds = sum(words(scene.text) for scene in script.scenes) / WORDS_PER_SECOND
        long = f"The narration is about {seconds:.0f} s long"
    if abs(seconds - target) > 0.25 * target:
        warnings.append(f"{long}: aim for about {target:.0f} s")
    if len(script.title) >= 70:
        warnings.append(f"The title has {len(script.title)} characters: YouTube shows fewer than 70")
    said = [script.intro_line, script.outro_line, *(scene.text for scene in script.scenes)]
    if any(SAID.search(text) for text in said):
        cant = "the captions can't show" if silent else "the narrator can't say"
        warnings.append(f"Something that's said has an emoji or a hashtag, which {cant}")
    if silent and any(not scene.text.strip() for scene in script.scenes):
        warnings.append("A scene has no text: without a voice, the captions are all that says what's happening")
    check_tags(script, errors, warnings, cards=cards, narrator=narrator, outro=outro or "outro" in cards, intro=opens)
    check_hook(script, errors, warnings, opens=opens)
    if animated:
        check_storyboard(script, errors, warnings, animator)
        if devotional:
            check_devotional(script, warnings, animator)
    check_sounds(script, errors, warnings, sounds, music=music, silent=silent, opens=opens)
    return errors, warnings


def check_sounds(
    script: Script,
    errors: list[str],
    warnings: list[str],
    library: "Library | None",
    *,
    music: bool,
    silent: bool,
    opens: bool,
) -> None:
    """What's wrong with the scenes' sound effects, added to `errors` and `warnings` (see `check`): sounds the
    library doesn't have, words a scene doesn't say, too many sounds for a scene or a video, and a shimmer in the hook
    (the first `hook_scenes`, or none of the scenes if the video `opens` with an intro)."""
    from .sounds import MOMENTS, word_time

    cues = [(number, scene, cue) for number, scene in enumerate(script.scenes, 1) for cue in scene.sounds]
    if not cues:
        return
    if library is None:
        warnings.append(
            "The scenes have sound effects, but run.json has no sound library (new RUN --sounds FOLDER): they're "
            "left out"
        )
        return
    names = library.names()
    shimmers = []  # the scene of each, whichever take it asks for
    for number, scene in enumerate(script.scenes, 1):
        if len(scene.sounds) > CUES_A_SCENE:
            warnings.append(f"Scene {number} has {len(scene.sounds)} sounds: keep it to {CUES_A_SCENE} or fewer")
    for number, scene, cue in cues:
        where = f"Scene {number}'s sound {cue.sound!r}"
        found = library.find(cue.sound)
        if found and found[0].name == "shimmer":
            shimmers.append(number)
        if found is None:
            close = difflib.get_close_matches(cue.sound, names, 3)
            hint = f" (did you mean {', '.join(close)}?)" if close else ""
            errors.append(f"{where} isn't in the sound library{hint}")
        elif cue.under and not found[0].loop:
            warnings.append(f"{where} plays once, not as a background: under, it loops, which may not sound right")
        elif not cue.under and found[0].loop:
            warnings.append(f"{where} is a background sound, {found[1].length:g} s long: put it under the scene")
        if cue.under:
            if cue.hush or cue.until:
                warnings.append(f"{where} is under the scene, so its hush or until does nothing")
            continue
        if cue.until and cue.at == "end":
            errors.append(f"{where} lands at the scene's end, so it can't stop by then: leave out until")
        if isinstance(cue.at, str) and cue.at not in MOMENTS:
            if word_time(scene.text, cue.at, 0.0, 1.0) is None:
                errors.append(f"{where} lands on {cue.at!r}, which scene {number} doesn't say: quote its words")
            elif silent:
                warnings.append(f"{where} lands on a word, but the video has no voice: it lands as the words are read")
        elif isinstance(cue.at, float | int) and cue.at < 0:
            errors.append(f"{where} lands {cue.at:g} s in: seconds into the scene are 0 or more")
        elif isinstance(cue.at, float | int) and cue.at > on_screen(scene, silent) + 0.5:
            # (the scene lasts as long as its narration, which isn't known here: this is near enough)
            warnings.append(
                f"{where} lands {cue.at:g} s in, past the scene's end as near as it can be told (about "
                f"{on_screen(scene, silent):.1f} s): it may play in the next scene"
            )
        if cue.hush and not music:
            warnings.append(f"{where} hushes the music, but the video has none (new RUN --music FILE)")
    once = sum(1 for _, _, cue in cues if not cue.under)
    seconds = sum(on_screen(scene, silent) for scene in script.scenes)
    if once > seconds / SECONDS_A_SOUND:
        warnings.append(
            f"{once} sounds in about {seconds:.0f} s, one every {seconds / once:.1f} s: more than one every "
            f"{SECONDS_A_SOUND:g} s gets busy (a good Short has one every 4 or so)"
        )
    if len(shimmers) > SHIMMERS:
        scenes = ", ".join(map(str, shimmers))
        warnings.append(
            f"{len(shimmers)} shimmers (scenes {scenes}): {SHIMMERS} at most, where something divine appears on screen"
        )
    if not opens:
        for number in sorted({number for number in shimmers if number <= script.hook_scenes}):
            warnings.append(f"Scene {number} has a shimmer in the hook: use a braam or an impact there, or nothing")
    hushed = sum(1 for _, _, cue in cues if cue.hush and not cue.under)
    if hushed > HUSHES:
        warnings.append(f"The music drops out {hushed} times: keep it to {HUSHES}, for the biggest moments")


def check_hook(script: Script, errors: list[str], warnings: list[str], *, opens: bool) -> None:
    """Whether the hook the script names (`hook`) is one of its `hooks`, and what the video opens with (the intro
    line, or without an intro, the first scene's text): metadata.json names it, for the insights to compare hooks.
    And whether each hook's kind (`hook_kinds`) is one of HOOK_KINDS, for a hook there is."""
    for name, kind in script.hook_kinds.items():
        if name not in script.hooks:
            errors.append(f"hook_kinds names {name!r}, which isn't one of the hooks")
        elif kind not in HOOK_KINDS:
            errors.append(f"The hook {name!r}'s kind, {kind!r}, isn't one of: {', '.join(HOOK_KINDS)}")
    if unknown := [name for name in script.hooks if name not in script.hook_kinds]:
        warnings.append(
            f"No kind for the hook{'s' if len(unknown) > 1 else ''} {', '.join(unknown)} in hook_kinds: "
            "name each, so the insights can learn which kind works"
        )
    if not script.hook:
        return
    if script.hook not in script.hooks:
        errors.append(
            f"The hook {script.hook!r} isn't one of the hooks ({', '.join(script.hooks) or 'there are none'})"
        )
        return
    opening = script.intro_line if opens else (script.scenes[0].text if script.scenes else "")
    openings = [opening]
    if not opens and script.format == "devotional":  # said over several quick shots, so it may be written whole
        openings.append(" ".join(scene.text for scene in script.scenes[: script.hook_scenes]))
    hook = " ".join(without(script.hooks[script.hook]).split())
    if hook not in [" ".join(without(text).split()) for text in openings]:
        where = "the intro line" if opens else "the first scene's text"
        errors.append(f"The hook {script.hook!r} isn't what the video opens with: make it {where}, or name another")


def asks_for(text: str) -> str | None:
    """What `text` asks a model to show that it mustn't (text, a logo, ...), unless it says not to ("no text")."""
    for match in NOT_SHOWN.finditer(text):
        sentence = re.split(r"[.;:!?]|\bbut\b", text[: match.start()])[-1]
        if not NOT.search(sentence):
            return match.group(0)
    return None


def shot_seconds(scene: Scene) -> float:
    """How long a shot is on screen, near enough: its narration and a pause (`on_screen`)."""
    return on_screen(scene)


def check_devotional(script: Script, warnings: list[str], animator: str = "omni") -> None:
    """Whether a devotional Short opens fast enough, added to `warnings`: its hook's words, and how long each shot is
    on screen in its first 25 seconds. And whether H3 animates any of it: its prompts are written for Omni."""
    by_h3 = [
        str(number)
        for number, scene in enumerate(script.scenes, 1)
        if scene.shot and (scene.shot.animator or animator).split("-")[0] == "h3"
    ]
    if by_h3:
        warnings.append(
            f"H3 animates scene{'s' if len(by_h3) > 1 else ''} {', '.join(by_h3)}: a devotional Short's clips are asked "
            "for as Omni films them, and played faster, without their sound"
        )
    if "hook_scenes" not in script.model_fields_set:
        warnings.append("hook_scenes isn't set: say how many scenes the hook is said over, so its words are counted")
    said = sum(words(scene.text) for scene in script.scenes[: script.hook_scenes])
    if said > DEVOTIONAL_HOOK_WORDS:
        warnings.append(
            f"The hook (scenes 1 to {script.hook_scenes}) has {said} words: {DEVOTIONAL_HOOK_WORDS} at most, so it's over by about 5 s"
        )
    at, opening = 0.0, 0
    for number, scene in enumerate(script.scenes, 1):
        seconds = shot_seconds(scene)
        opening += at < DEVOTIONAL_OPENING[0]
        longest = next((longest for until, longest in DEVOTIONAL_PACE if at < until), None)
        if longest is not None and seconds > longest + 0.05:
            warnings.append(
                f"Scene {number} starts at about {at:.0f} s and is on screen about {seconds:.1f} s: {longest:g} s at most there "
                "(split it at a comma)"
            )
        at += seconds
    if opening < DEVOTIONAL_OPENING[1]:
        warnings.append(
            f"{opening} shots start in the first {DEVOTIONAL_OPENING[0]:g} s: {DEVOTIONAL_OPENING[1]} at least (6 or 7 is best)"
        )


def check_storyboard(script: Script, errors: list[str], warnings: list[str], animator: str = "omni") -> None:
    """What's wrong with an animated Short's storyboard, added to `errors` and `warnings` (see `check`): its style,
    its characters, and each scene's shot."""
    lasts = storyboard_limits(animator)[1]
    if script.format == "devotional":
        lasts = (DEVOTIONAL_SHORTEST, lasts[1])
    if not script.style.strip():
        errors.append('The storyboard has no style: one sentence on how every image looks ("Stylized 3D CGI, ...")')
    names = [character.name for character in script.characters]
    for name in dict.fromkeys(name for name in names if names.count(name) > 1):
        errors.append(f"Two characters are called {name!r}: each needs a name of its own")
    for character in script.characters:
        if not SAFE_NAME.fullmatch(character.name):
            errors.append(f"The character {character.name!r} needs a name of letters, digits, - and _: it names files")
        if not character.look.strip():
            errors.append(f"The character {character.name!r} needs a look")
    asked = [("The style", script.style)]
    asked += [(f"The character {character.name!r}", character.look) for character in script.characters]
    shots: dict[str, int] = {}
    for number, scene in enumerate(script.scenes, 1):
        shot = scene.shot
        if not SAFE_NAME.fullmatch(scene.footage):
            errors.append(
                f"Scene {number}'s footage {scene.footage!r} needs a name of letters, digits, - and _ (shot-01)"
            )
        if shot is None:
            errors.append(f"Scene {number} has no shot: what it shows (still) and how it moves (motion)")
            continue
        if scene.footage in shots:
            errors.append(
                f"Scenes {shots[scene.footage]} and {number} are both {scene.footage!r}: each shot is its own clip"
            )
        shots.setdefault(scene.footage, number)
        if not shot.still.strip() or not shot.motion.strip():
            errors.append(f"Scene {number}'s shot needs both a still and a motion")
        for name in dict.fromkeys(name for name in shot.characters if name not in names):
            errors.append(
                f"Scene {number}'s shot has {name!r}, who isn't one of the characters ({', '.join(names) or 'none'})"
            )
        asked += [(f"Scene {number}'s {part}", text or "") for part, text in
                  (("still", shot.still), ("motion", shot.motion), ("end still", shot.end_still))]  # fmt: skip
        seconds = shot_seconds(scene)
        if not lasts[0] <= seconds <= lasts[1]:
            fix = "say more over it, or join it to the next" if seconds < lasts[0] else "say less, or split it"
            warnings.append(
                f"Scene {number}'s shot is about {seconds:.1f} s: {lasts[0]:g} to {lasts[1]:g} s fits the "
                f"clips a video model makes ({fix})"
            )
    for where, text in asked:
        if asked_for := asks_for(text):
            errors.append(
                f"{where} mentions {asked_for!r}: describe only pictures. The models are already told to show no "
                "text, captions or logos, and draw them wrong if asked"
            )


def check_tags(
    script: Script,
    errors: list[str],
    warnings: list[str],
    *,
    cards: Collection[str],
    narrator: str | None,
    outro: bool = True,
    intro: bool = True,
) -> None:
    """What's wrong with the script's tags ("[laughter]"), added to `errors` and `warnings` (see `check`). The intro
    line is checked only if the video has an intro, and the outro line only if it has an outro."""
    lines = [("The intro line", script.intro_line, "intro")] if intro else []
    lines += [(f"Scene {number}", scene.text, "") for number, scene in enumerate(script.scenes, 1)]
    lines += [("The outro line", script.outro_line, "outro")] if outro else []
    choices = ", ".join(sorted(performed()))
    every = []
    for where, text, part in lines:
        tags = found(text)
        every += tags
        for tag in dict.fromkeys(tag for tag in tags if not known(tag)):
            errors.append(
                f"{where} has {tag}, which no narrator performs: swap it for the closest in meaning of {choices}, "
                "or remove it, and tell the user"
            )
        if tags and not without(text).strip():
            errors.append(f"{where} has only {', '.join(tags)}: it needs words too, for the captions")
        if tags and part and part not in cards:
            errors.append(
                f"{where} has {', '.join(tags)}: the {part} is filmed (Omni, HeyGen or your own clip), "
                "and only the narrator performs tags"
            )
    if len(every) > TAGS_A_VIDEO:
        warnings.append(f"The script has {len(every)} tags: keep it to {TAGS_A_VIDEO} or fewer, or they sound put on")
    if every and narrator is not None and narrator not in TAGS:
        warnings.append(
            f"The tags are left out for {narrator or 'a video without a voice'}: only OmniVoice performs them"
        )
