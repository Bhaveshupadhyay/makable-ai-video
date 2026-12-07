"""The command line: set a video up, see where it is, and make it, a stage at a time or all that's left.

    python -m shorts me [--face PHOTO] [--music FILE] [--voice FILE]   your own files, kept for every video
                [--filmer omni|heygen|import|none] [--filmer-voice ID]   and your choices: who films you (none: no
                [--narrator elevenlabs|modal|kokoro|gemini|none]   avatar), and who speaks (none: no voice)
                [--kokoro-voice VOICE] [--gemini-voice VOICE]   in which of its own voices
                                               (in SHORTS_HOME, ~/.config/makable-shorts: see shorts/home.py),
                                               the products' notes, where run folders go, and the keys you need
    python -m shorts keys [--open]             a line in SHORTS_HOME's .env for each key your choices need, for
                                               you to fill in (see shorts/keys.py)
    python -m shorts deploy-voice              the voice API, on your own Modal account (see shorts/deploy.py)
    python -m shorts signin --url URL          sign in to a site by hand, once, for recordings --signed-in
    python -m shorts new RUN [--face PHOTO] [--music FILE] [--language hi] [--tone hype]   a run, with your files
                [--sounds FOLDER] [--sounds-volume DB]   the sound library its sound effects come from
                [--kind demo|animated]         a product demo, or an animated Short (no avatar: it opens on shot 1)
    python -m shorts drive RUN start|look|click|type|...|stop   footage recorded by driving Chrome a command
                                               at a time, as Claude Code does (see shorts/drive.py)
    python -m shorts import RUN PRODUCT FILE ...   files made elsewhere, or links to them: the script (always),
                                               footage (--name NAME), intro, outro, narration
    python -m shorts voices [--gender male]    HeyGen's voices, for run.json's filmer_voice
    python -m shorts status RUN
    python -m shorts run RUN [--paid]          every stage that's due, each in a process of its own
    python -m shorts <stage> RUN [--force]     one stage, here: record, cast, stills, film-intro, film-outro,
                                               take-voice, speak, animate, assemble
    python -m shorts animate RUN --with omni-1.1,omni-1.2 [--takes 2]   an animated Short's shots in more takes
    python -m shorts compare RUN               every take of every shot side by side (animations/compare.mp4)
    python -m shorts choose RUN SHOT|all TAKE  a take's clip as a shot's footage; or choose RUN CHARACTER 2, a
                                               character sheet's take (see shorts/stages/animate.py)
    python -m shorts prompts RUN               each still and its motion prompt, to animate elsewhere
    python -m shorts check-script RUN [FILE]   what each scene says over which stretch, and what's wrong
    python -m shorts frames RUN NAME [--every SECONDS | --at SECONDS ...]   a recording's frames, labelled
                                               with their times, in contact sheets (RUN/frames/NAME-1.png, ...):
                                               NAME final for the finished video's
    python -m shorts connect youtube|instagram [--forget]   your channel or account, once, for its numbers
                                               (see shorts/platforms.py)
    python -m shorts insights RUN [--youtube LINK] [--instagram LINK] [--days 90]   how the video did once
                                               posted, against your others, and where viewers left it
                                               (RUN/insights/: see shorts/insights.py)
    python -m shorts posts youtube|instagram [--days 90]   your Shorts or Reels, with their numbers
    python -m shorts upload RUN [--at 20:00 [--timezone Asia/Kolkata] | --privacy public]   final.mp4 to YouTube,
                                               with metadata.json's title and description, published at that
                                               time (RUN/posted.json keeps the video's id)

Keys and settings come from the environment, or from a .env file (KEY=value lines) for what the environment doesn't
set: the one in SHORTS_HOME, or one next to shorts/. Which keys depends on who films you and who speaks the narration
(`shorts.keys`): GOOGLE_CLOUD_PROJECT for Omni, signed in with `gcloud auth application-default login` (or, in
GitHub Actions, google-github-actions/auth), HEYGEN_API_KEY for HeyGen, and ELEVENLABS_API_KEY, or SHORTS_SPEECH_URL
and SHORTS_SPEECH_KEY for your own voice API (see .env.example). A video without an avatar, narrated by Kokoro or
with no voice, needs none.
"""

import argparse
import asyncio
import importlib.util
import json
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

from . import COMMAND
from .animators import ANIMATORS, take_name
from .filmers import FILMERS, heygen_voices
from .home import (
    MINE,
    accounts,
    character,
    choose,
    chosen,
    home,
    keep,
    keep_account,
    keep_character,
    mine,
    products,
    runs,
    signed_in_sites,
    site,
    sound_library,
)
from .images import IMAGE_MODELS
from .keys import add, env_file, google_signed_in, load, needed, open_in_editor
from .orchestrator import PACKAGE_ROOT, advice, elsewhere, run_all, run_stage, shorts_in, status
from .run import FINAL, METADATA, NARRATOR_MODELS, SCRIPT, SETTINGS, Run, Settings, footage_file, writing
from .script import KINDS, LANGUAGES, TONES, Cue, Script, shot_seconds, speed, words
from .sounds import Library
from .stages import STAGES, NotReady, bring_in
from .stages.animate import choose as choose_take
from .stages.animate import compare, image_prompts, more_takes, prompts
from .stages.bring_in import PRODUCTS as IMPORTABLE
from .stages.bring_in import check_script
from .voice import GEMINI_VOICES, KOKORO_VOICES

WINDOW = "the browser's window, WIDTHxHEIGHT: 720x1280 gets a site's phone layout, 1280x800 its desktop one"


def size(text: str) -> tuple[int, int]:
    """A size such as 1080x1920."""
    try:
        width, height = map(int, text.lower().split("x"))
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} isn't a size like 1080x1920") from None
    return width, height


def positive(text: str) -> int:
    """A whole number above 0."""
    number = int(text)
    if number < 1:
        raise argparse.ArgumentTypeError(f"{text} isn't 1 or more")
    return number


def character_argument(text: str) -> tuple[str, str]:
    """NAME=SHEET, a mascot's sheet to keep, or NAME=, to forget it."""
    name, equals, sheet = text.partition("=")
    if not equals or not name:
        raise argparse.ArgumentTypeError(f"{text!r}: give NAME=SHEET, or NAME= to forget a mascot")
    return name, sheet


def option(text: str) -> tuple[str, float | bool | str]:
    """A narrator option such as exaggeration=0.9, use_speaker_boost=true (ElevenLabs') or a word."""
    key, _, value = text.partition("=")
    if not key or not value:
        raise argparse.ArgumentTypeError(f"{text!r} isn't an option like exaggeration=0.9")
    if value.lower() in ("true", "false"):
        return key, value.lower() == "true"
    try:
        return key, float(value)
    except ValueError:
        return key, value


def respelling(text: str) -> tuple[str, str]:
    """A word and how the narrator should read it, such as nginx=engine-x."""
    word, _, said = text.partition("=")
    if not word or not said:
        raise argparse.ArgumentTypeError(f"{text!r} isn't a respelling like nginx=engine-x")
    return word, said


def new(run: Run, args: argparse.Namespace) -> None:
    """Writes run.json, or changes the settings given in it."""
    settings = run.settings()
    updates = {key: getattr(args, key) for key in Settings.model_fields if getattr(args, key, None) is not None}
    # (footage, narrator options and respellings come in one at a time, and are added to what's there)
    for key in ("face", "voice", "music", "subscribe"):  # "" for none
        if key in updates:
            updates[key] = run.relative(Path(updates[key])) if updates[key] else None
    if "sounds" in updates:  # a folder kept elsewhere, as it is: where it is ("" for none)
        updates["sounds"] = str(Path(updates["sounds"]).expanduser().resolve()) if updates["sounds"] else None
    for item in args.footage_items or []:
        name, _, source = item.partition("=")
        settings.footage[name] = run.relative(Path(source))
    another = updates.get("narrator", settings.narrator) != settings.narrator
    if another and "narrator_model" not in updates:
        updates["narrator_model"] = None  # another API: its own model, not the one the last API spoke with
    if updates.get("animator", settings.animator) != settings.animator and "animator_model" not in updates:
        updates["animator_model"] = None  # another animator: its own versions, not the last one's
    if another or args.narrator_option:  # another narrator's options are its own: Kokoro takes none of an API's
        updates["narrator_options"] = {
            **({} if another else settings.narrator_options),
            **dict(args.narrator_option or []),
        }
    if args.respellings:
        updates["pronounce"] = {**(settings.pronounce or {}), **dict(args.respellings)}
    if updates.get("kind") == "animated" and settings.kind != "animated":  # no avatar: it opens on its first shot
        updates.setdefault("intro", "none")
        updates.setdefault("outro", "none")
    changed = settings.model_copy(update=updates)
    if changed.intro in ("card", "none") and changed.narrator in NARRATOR_MODELS and "narration_voice" not in updates:
        updates["narration_voice"] = "sample"  # no avatar to take a voice from: an API speaks in yours
    # (model_copy doesn't validate what it's given: so a value run.json can't hold is refused before it's written)
    run.save_settings(Settings.model_validate(settings.model_copy(update=updates).model_dump()))
    print(run.path(SETTINGS).read_text())


# Who can film you and who can speak the narration, for `me` to keep, as it says them.
FILMED_BY = {
    "omni": "Gemini Omni, in your Google Cloud project (about $1 a clip)",
    "heygen": "HeyGen, from your HeyGen API balance",
    "import": "clips you film elsewhere and bring in",
    "none": "no one: no avatar, the video opens on a title card",
}
NARRATED_BY = {
    "elevenlabs": "ElevenLabs",
    "modal": "your own voice API, on Modal",
    "kokoro": "Kokoro, on this machine, for nothing",
    "gemini": "Gemini, in your Google Cloud project",
    "none": "no one: no voice, the captions say it",
}
ANIMATED_BY = {
    "omni": "Gemini Omni, in your Google Cloud project ($0.07 a second)",
    "h3": "MiniMax H3, on your own Modal GPU, with sound effects (about 2.5 ¢ a second at 720p)",
    "import": "you, elsewhere (the Gemini website, for free), bringing each clip in",
}
IMAGE_MODEL_DEFAULT = Settings.model_fields["image_model"].default
CHOOSE = f"{COMMAND} me --filmer {'|'.join(FILMED_BY)} --narrator {'|'.join(NARRATED_BY)}"
UNASKED = ("SHORTS_SPEECH_URL", "SHORTS_SPEECH_KEY")  # the keys deploy-voice sets, not you


def show_me(args: argparse.Namespace) -> None:
    """Keeps the files and the choices given (or forgets those given as ""), then says what's kept for every video,
    and which keys the choices need (never what they are)."""
    for kind in MINE:
        file = getattr(args, kind)
        if file and not Path(file).expanduser().is_file():
            sys.exit(f"me: there's no file {file}")
        try:
            if file is not None:
                keep(kind, Path(file) if file else None)
        except ValueError as problem:
            sys.exit(f"me: {problem}")
    for name, file in args.characters or []:
        try:
            keep_character(name, Path(file) if file else None)
        except (ValueError, FileNotFoundError) as problem:
            sys.exit(f"me: {problem}")
    given = {
        "filmer": args.filmer,
        "filmer_voice": args.filmer_voice,
        "narrator": args.narrator,
        "kokoro_voice": args.kokoro_voice,
        "gemini_voice": args.gemini_voice,
        "image_model": args.image_model,
        "animator": args.animator,
    }
    choices = choose(**given) if any(value is not None for value in given.values()) else chosen()
    kept = mine()
    print(home())
    for kind in MINE:
        print(f"  {kind:10} {kept.get(kind, '(none)')}")
    filmer, narrator = choices.get("filmer"), choices.get("narrator")
    filmed = FILMED_BY[filmer] if filmer else f"(not chosen: {COMMAND} me --filmer {'|'.join(FILMED_BY)})"
    if filmer == "heygen":
        voice = choices.get("filmer_voice")
        filmed += (
            f", in its voice {voice}" if voice else f": pick its voice ({COMMAND} voices, then me --filmer-voice ID)"
        )
    narrated = NARRATED_BY[narrator] if narrator else f"(not chosen: {COMMAND} me --narrator {'|'.join(NARRATED_BY)})"
    if narrator in ("kokoro", "gemini"):
        voice = choices.get(f"{narrator}_voice")
        narrated += f", in its voice {voice}" if voice else ", in its own voice for the video's language"
    elif narrator in ("elevenlabs", "modal"):
        narrated += ", in your voice sample's" if filmer == "none" else ", in your avatar's voice"
    print(f"  {'filmer':10} {filmed}")
    print(f"  {'narrator':10} {narrated}")
    drawn, animator = choices.get("image_model"), choices.get("animator")  # for an animated Short
    if drawn or animator:
        print(f"  {'images':10} {drawn or IMAGE_MODEL_DEFAULT}")
        print(f"  {'animator':10} {ANIMATED_BY.get(animator or 'omni')}")
    mascots = sorted((home() / "me" / "characters").glob("*.png"))
    if mascots:
        print(f"  {'mascots':10} {', '.join(sheet.stem for sheet in mascots if character(sheet.stem))}")
    library = sound_library()
    try:
        sounds = (
            f"{library} ({len(Library.load(library).sounds)} sounds)" if library else "(none: see shorts/sounds.py)"
        )
    except ValueError as problem:
        sounds = f"{library}: can't be read ({problem})"
    print(f"  {'sounds':10} {sounds}")
    notes = products() or {"(none)": ""}  # each product's notes, with where they are: in SHORTS_HOME or the project
    width = max(map(len, notes))
    for line, (name, path) in enumerate(notes.items()):
        print(f"  {'' if line else 'products':10} {name:{width}}  {path}".rstrip())
    print(f"  {'runs':10} {runs()}")
    print(f"  {'signed in':10} {', '.join(signed_in_sites()) or '(nowhere)'}")
    connected = [
        f"{name} ({kept.get('title') or '@' + str(kept.get('username'))})" for name, kept in accounts().items()
    ]
    print(f"  {'connected':10} {', '.join(connected) or f'(nothing: {COMMAND} connect youtube|instagram)'}")
    if not (filmer and narrator):
        print(f"  {'keys':10} (they depend on who films you and who speaks: choose them first)")
        return
    keys = needed(choices)
    unset = [key for key in keys if not os.environ.get(key)]
    print(f"  {'keys':10} set: {', '.join(key for key in keys if key not in unset) or 'none'}")
    where = f" (in {env_file()}: `{COMMAND} keys --open` adds their lines)" if unset else ""
    print(f"  {'':10} not set: {', '.join(unset) or 'none'}{where}")
    if filmer == "omni" or narrator == "gemini":
        signed = "signed in" if google_signed_in() else "not signed in: gcloud auth application-default login"
        print(f"  {'google':10} {signed}")


def show_keys(args: argparse.Namespace) -> None:
    """Adds a line to SHORTS_HOME's .env for each key your choices need, then says which are still empty, and with
    --open, opens it in your text editor if you've some to fill in."""
    choices = chosen()
    # (an animated Short has no one filming you: its animator stands in for the filmer)
    if "narrator" not in choices or not {"filmer", "animator"} & choices.keys():
        sys.exit(f"keys: choose who films you and who speaks the narration first: {CHOOSE}")
    file, keys = env_file(), needed(choices)
    empty = add(keys, file)
    print(file)
    for key in keys:
        print(f"  {key:22} {'empty' if key in empty else 'set'}")
    if not keys:
        print("  (your choices need no keys)")
    if set(UNASKED) & set(empty):
        print(f"`{COMMAND} deploy-voice` deploys your voice API to Modal, and sets {' and '.join(UNASKED)}")
    on_google = "omni" in (choices.get("filmer"), choices.get("animator")) or "image_model" in choices
    on_google = on_google or choices.get("narrator") == "gemini"
    if on_google and not google_signed_in():
        print(
            "Google Cloud has no sign-in here yet: sign in once, in a terminal, with gcloud auth application-default login"
        )
    if args.open and set(empty) - set(UNASKED):
        print("Opened it in your text editor" if open_in_editor(file) else "Open it in a text editor to fill it in")


def sign_in(args: argparse.Namespace) -> None:
    """Signs in to a site by hand (`shorts.signin`), or forgets its sign-in."""
    from .signin import forget

    if args.forget:
        print(f"Forgot the sign-in to {site(args.url)}" if forget(args.url) else f"No sign-in to {site(args.url)}")
        return
    if importlib.util.find_spec("browser_use") is None:  # for the Chrome browser-use records with
        browse_elsewhere()
    from .signin import sign_in

    print(f"Chrome is open on {args.url}: sign in there, then close the window.", flush=True)
    profile = sign_in(args.url)
    print(f"Kept what {site(args.url)} saved, in {profile}: recordings with --signed-in start from it")


def show_status(run: Run) -> None:
    entries = status(run)
    print(run.folder)
    for entry in entries:
        print(f"  {entry.product:13} {entry.stage.name:14} {entry.summary()}")
    waiting = next((entry for entry in entries if not entry.ready), None)
    print(f"Next: {advice(run, waiting)}" if waiting and not waiting.waiting else "")


def cued(cue: Cue) -> str:
    """A scene's sound effect, as check-script lists it: "sub-boom on 'क्रोध', -3 dB, hushing 1.5 s"."""
    when = "under it" if cue.under else {"cut": "on the cut", "end": "at the end"}.get(str(cue.at), "")
    when = when or (f"{cue.at:g} s in" if isinstance(cue.at, float | int) else f"on {cue.at!r}")
    level = f", {cue.volume:+g} dB" if cue.volume is not None else ""
    hushing = f", hushing the music {cue.hush:g} s" if cue.hush else ""
    return f"{cue.sound} {when}{level}{hushing}" + (", stopping by the end" if cue.until else "")


def show_check(run: Run, file: Path | None) -> bool:
    """Prints what each scene says over which stretch, and how fast it'll play, then what's wrong with the
    script (run.json's, or `file`). Returns whether the video can be made from it."""
    script = Script.model_validate_json((file or run.path(SCRIPT)).read_text())
    settings = run.settings()
    intro, outro = (
        ("Title card" if settings.intro == "card" else "Intro"),
        ("End card" if settings.outro == "card" else "Outro"),
    )
    if settings.intro != "none":
        print(f"{intro}, {words(script.intro_line)} words: {script.intro_line}")
    if script.style:
        print(f"Style: {script.style}")
    for one in script.characters:
        print(f"Character {one.name}: {one.look}")
    for number, scene in enumerate(script.scenes, 1):
        rate = speed(scene, silent=settings.narrator == "none")
        where = f"{scene.start:5.1f}-{scene.end:5.1f} s at {rate:.1f}x" if rate is not None else "(no stretch)"
        if settings.kind == "animated":
            where = f"about {shot_seconds(scene):.1f} s"
        print(f"Scene {number}: {scene.footage} {where}, {words(scene.text)} words: {scene.text}")
        if scene.shot and settings.kind == "animated":
            print(f"  still: {scene.shot.still}\n  motion: {scene.shot.motion}")
        if scene.sounds:
            print("  sounds: " + "; ".join(cued(cue) for cue in scene.sounds))
    if script.outro_line:
        print(f"{outro}, {words(script.outro_line)} words: {script.outro_line}")
    errors, warnings = check_script(run, script)
    for warning in warnings:
        print(f"Warning: {warning}")
    for error in errors:
        print(f"Error: {error}")
    print("" if errors or warnings else "Nothing wrong")
    return not errors


def show_frames(run: Run, name: str, times: list[float] | None, every: float, width: int) -> None:
    """Saves contact sheets of a recording's frames (30 to a sheet) in RUN/frames, and prints where."""
    from .sheet import contact_sheet, times_every

    footage = run.settings().footage
    # recorded, or an animated Short's shot; or "final", the video itself
    video = run.path(FINAL) if name == "final" else run.path(footage_file(name))
    if name not in footage and not video.exists():
        raise NotReady(f"run.json has no footage {name!r}: {', '.join(footage) or 'it names none'}")
    video = video if video.exists() else run.resolve(footage[name])
    if not video.exists():
        raise NotReady(f"the footage {name!r} isn't there yet: {video}")
    times = times or times_every(video, every)
    for number, first in enumerate(range(0, len(times), 30), 1):
        sheet = contact_sheet(video, times[first : first + 30], run.path(f"frames/{name}-{number}.png"), width=width)
        print(f"{sheet}: {times[first]:g}-{times[first : first + 30][-1]:g} s")


def connect(platform: str, forget: bool) -> None:
    """Connects your YouTube channel or Instagram account (`shorts.platforms`), or forgets it."""
    from .platforms import connect_instagram, connect_youtube

    if forget:
        keep_account(platform, None)
        print(f"Forgot {platform}")
    elif platform == "youtube":
        print(f"Connected YouTube: {connect_youtube()['title']}, kept in {home() / 'accounts'}")
    else:
        print(f"Connected Instagram: @{connect_instagram()['username']}, kept in {home() / 'accounts'}")


def show_insights(run: Run, links: dict[str, str | None], days: int) -> None:
    """Fetches how the video did on each platform it's posted on, keeps it in RUN/insights/, and prints it."""
    from .insights import find_on_youtube, instagram, report, youtube
    from .platforms import Instagram, YouTube
    from .stages.assemble import made_timeline

    made = json.loads(run.path(METADATA).read_text()) if run.path(METADATA).exists() else {}
    posted = json.loads(run.path(POSTED).read_text()) if run.path(POSTED).exists() else {}
    for platform, link in links.items():  # a video looked at before is the same post, unless it's given
        kept = run.path(f"insights/{platform}.json")
        if not link and kept.exists():
            links[platform] = json.loads(kept.read_text())["id"]
        elif not link and posted.get(platform):  # uploaded by `upload`
            links[platform] = posted[platform]["id"]
    if not any(links.values()) and made.get("title"):  # posted on YouTube with the title its script gave it
        links["youtube"] = find_on_youtube(YouTube.connected(), made["title"])
        if not links["youtube"]:
            raise ValueError(f"none of your 50 newest videos is titled {made['title']!r}: give its --youtube LINK")
    if not any(links.values()):
        raise ValueError("which video? Give its --youtube LINK, its --instagram LINK, or both")
    parts = made_timeline(run)
    for platform, link in links.items():
        if not link:
            continue
        if platform == "youtube":
            found = youtube(YouTube.connected(), link, days=days)
        else:
            found = instagram(Instagram.connected(), link, days=days, seconds=made.get("seconds"))
        with writing(run.path(f"insights/{platform}.json")) as out:
            out.write_text(json.dumps(found, indent=1, ensure_ascii=False) + "\n")
        print(report(found, parts, made.get("seconds")))
        print(f"(all of it in {run.path(f'insights/{platform}.json')})\n")


POSTED = "posted.json"  # where a run's video was uploaded: {"youtube": {"id", "link", "publish_at", "privacy"}}


def upload(run: Run, at: str | None, timezone: str | None, privacy: str, category: str | None, again: bool) -> None:
    """Uploads the run's final.mp4 to YouTube, with metadata.json's title, description and hashtags, and keeps the
    video's id in RUN/posted.json, which `insights` reads. Once only, unless `again`."""
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

    from .platforms import PEOPLE_AND_BLOGS, YouTube, hashtags, publish_time

    video, made = run.path(FINAL), run.path(METADATA)
    if not video.exists() or not made.exists():
        raise NotReady(f"there's no {FINAL} with its {METADATA} yet: make the video first ({COMMAND} run RUN)")
    posted = json.loads(run.path(POSTED).read_text()) if run.path(POSTED).exists() else {}
    if posted.get("youtube") and not again:
        raise ValueError(f"it's on YouTube already ({posted['youtube']['link']}): --again uploads it once more")
    try:
        zone = ZoneInfo(timezone) if timezone else None
    except ZoneInfoNotFoundError:
        raise ValueError(f"{timezone!r} isn't a time zone (Asia/Kolkata, Europe/London, ...)") from None
    when = publish_time(at, zone) if at else None
    about = json.loads(made.read_text())
    title, description = about["title"], about.get("description", "")
    language = run.settings().language
    found = YouTube.connected().upload(
        video,
        title=title,
        description=description,
        tags=hashtags(title, description),
        publish_at=when,
        privacy=privacy,
        category=category or PEOPLE_AND_BLOGS,
        synthetic=about.get("containsSyntheticMedia", True),
        language=language,
    )
    status = found.get("status", {})
    posted["youtube"] = {
        "id": found["id"],
        "link": f"https://youtube.com/shorts/{found['id']}",
        "privacy": status.get("privacyStatus", "private" if when else privacy),
        "publish_at": status.get("publishAt") or (when.isoformat() if when else None),
        "uploaded": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    with writing(run.path(POSTED)) as out:
        out.write_text(json.dumps(posted, indent=1) + "\n")
    shown = posted["youtube"]
    print(
        f"Uploaded: {shown['link']} ({shown['privacy']}" + (f", public at {when:%Y-%m-%d %H:%M %Z})" if when else ")")
    )


def show_posts(platform: str, days: int) -> None:
    from .insights import instagram_reels, listing, youtube_shorts
    from .platforms import Instagram, YouTube

    if platform == "youtube":
        print(listing(youtube_shorts(YouTube.connected(), days=days)))
    else:
        print(listing(instagram_reels(Instagram.connected(), days=days)))


def browse_python() -> tuple[str, dict[str, str]]:
    """A Python with browser-use, and the environment to run shorts in it: this one, or SHORTS_BROWSE_PYTHON's
    (browser-use pins its own packages)."""
    if importlib.util.find_spec("browser_use") is not None:
        return sys.executable, dict(os.environ)
    python = os.path.expanduser(os.environ.get("SHORTS_BROWSE_PYTHON", ""))
    install = "uv venv ~/browse-env --python 3.12 && uv pip install --python ~/browse-env -e '.[browse]'"
    if os.environ.get("SHORTS_BROWSE_SENT"):  # this is that Python, and it hasn't browser-use either
        raise NotReady(f"SHORTS_BROWSE_PYTHON ({sys.executable}) hasn't browser-use either: {install}")
    if not python:
        raise NotReady(
            f"browser-use isn't installed here: set SHORTS_BROWSE_PYTHON to the Python of one that has it ({install})"
        )
    paths = [str(PACKAGE_ROOT), *filter(None, [os.environ.get("PYTHONPATH")])]
    return python, {**os.environ, "PYTHONPATH": os.pathsep.join(paths), "SHORTS_BROWSE_SENT": "1"}


def browse_elsewhere() -> None:
    """Runs this command in SHORTS_BROWSE_PYTHON, when this Python hasn't browser-use."""
    python, environment = browse_python()
    sys.exit(subprocess.run([python, "-m", "shorts", *sys.argv[1:]], env=environment).returncode)


# What each of drive's commands asks Chrome for: one of browser-use's actions, and its parameters.
ACTIONS = {
    "click": lambda args: ("click", {"index": args.number}),
    "type": lambda args: ("input", {"index": args.number, "text": args.text, "clear": not args.add}),
    "keys": lambda args: ("send_keys", {"keys": args.keys}),
    "scroll": lambda args: (
        "scroll",
        {"down": args.direction == "down", "pages": args.pages, **({"index": args.number} if args.number else {})},
    ),
    "tab": lambda args: ("switch", {"tab_id": args.tab}),
    "open": lambda args: ("navigate", {"url": args.url, "new_tab": args.new_tab}),
    "act": lambda args: (args.action_name, json.loads(args.params)),
}


def drive(run: Run, args: argparse.Namespace) -> None:
    """One of drive's commands (see shorts.drive): prints what the driver says, and the page as it is now."""
    from . import drive as driver

    goal = {"goal": args.goal} if getattr(args, "goal", None) else {}
    if args.step == "serve":
        chrome = driver.Driver(run, args.name, args.url, args.signed_in, args.window)
        asyncio.run(driver.serve(chrome, driver.driving_file(run, args.name)))
    elif args.step == "start":
        print(driver.start(run, args.name, args.url, args.signed_in, args.window, *browse_python()))
    elif args.step in ACTIONS:
        action, params = ACTIONS[args.step](args)
        spotlight = {"spotlight": True} if getattr(args, "spotlight", False) else {}
        print(driver.send(run, args.name, "act", action=action, params=params, **goal, **spotlight))
    elif args.step in ("wait", "hold"):
        print(driver.send(run, args.name, args.step, seconds=args.seconds, **goal))
    elif args.step == "wait-for":
        print(driver.send(run, args.name, "wait-for", text=args.text, timeout=args.timeout, **goal))
    elif args.step == "stop":
        print(driver.send(run, args.name, "stop", report=args.report, success=not args.failed))
    else:
        print(driver.send(run, args.name, args.step))


def main() -> None:
    for env in (env_file(), PACKAGE_ROOT / ".env"):  # first: the options' defaults come from the environment too
        load(env)
    parser = argparse.ArgumentParser(prog=COMMAND, description="Make a 1-minute video, stage by stage.")
    commands = parser.add_subparsers(dest="command", required=True)

    setup = commands.add_parser("new", help="write run.json, or change settings in it")
    setup.add_argument("run", type=Path)
    setup.add_argument("--footage", dest="footage_items", action="append", metavar="NAME=FILE")
    setup.add_argument("--face", help="a photo of you, for Omni")
    setup.add_argument("--voice", help="a sample of you talking, for --narration-voice sample")
    setup.add_argument("--music", help='music to play quietly under the video ("" for none)')
    setup.add_argument("--music-volume", type=float, help="the music's volume under the video, in dB (-27)")
    setup.add_argument(
        "--music-ending-volume", type=float, help="the music's volume from the last scene on, in dB (-33.7)"
    )
    setup.add_argument(
        "--music-loop",
        action=argparse.BooleanOptionalAction,
        help="loop the music under the whole video, or play it once",
    )
    setup.add_argument(
        "--subscribe", help='a green-screen subscribe animation, shown over the last scene ("" for none)'
    )
    setup.add_argument(
        "--sounds", metavar="FOLDER", help='the sound library the scenes\' sound effects come from ("" for none)'
    )
    setup.add_argument(
        "--sounds-volume", type=float, metavar="DB", help="how much louder all the sound effects play, in dB (0)"
    )
    setup.add_argument("--kind", choices=KINDS, help="a product demo (the default), or an animated Short")
    setup.add_argument("--image-model", choices=IMAGE_MODELS, help="what draws an animated Short's images")
    setup.add_argument("--cast-takes", type=positive, help="how many takes of each character's sheet to draw (3)")
    setup.add_argument("--animator", choices=ANIMATED_BY, help="who animates the stills: omni, h3, or you (import)")
    setup.add_argument(
        "--animator-model",
        help="the animator's version: "
        + "; ".join(f"{name} {', '.join(found.versions)}" for name, found in ANIMATORS.items()),
    )
    setup.add_argument(
        "--effects", type=float, help="how loud the clips' own sound effects are under the narration, 0 to 1 (0.35)"
    )
    setup.add_argument("--language", choices=LANGUAGES)
    setup.add_argument("--tone", choices=TONES)
    setup.add_argument(
        "--intro", choices=[*FILMERS, "import", "card", "none"], help="who films the intro, a title card, or none"
    )
    setup.add_argument(
        "--outro", choices=[*FILMERS, "import", "card", "none"], help="who films the outro, a card, or none"
    )
    setup.add_argument("--filmer-voice", help=f"the filmer's voice, for HeyGen: a voice_id ({COMMAND} voices)")
    setup.add_argument(
        "--narrator", choices=[*NARRATOR_MODELS, "kokoro", "gemini", "import", "none"], help="who speaks, or none"
    )
    setup.add_argument("--narration-voice", choices=["intro", "sample"], help="the intro's voice, or --voice's")
    setup.add_argument("--kokoro-voice", help=f"Kokoro's voice: {', '.join(KOKORO_VOICES.values())}, am_michael, ...")
    setup.add_argument("--gemini-voice", help=f"Gemini's voice: {', '.join(GEMINI_VOICES.values())}, ...")
    models = ", ".join(f"{model!r} on {narrator}" for narrator, model in NARRATOR_MODELS.items())
    setup.add_argument("--narrator-model", help=f"the voice API's model, if not its own ({models})")
    setup.add_argument("--narrator-option", type=option, action="append", metavar="KEY=VALUE")
    setup.add_argument("--pronounce", dest="respellings", type=respelling, action="append", metavar="WORD=SAID")
    setup.add_argument("--reference-text", help="what's said in the voice sample, for OmniVoice")
    setup.add_argument("--size", type=size, help="the video's width x height (default 1080x1920)")
    setup.add_argument("--captions", action=argparse.BooleanOptionalAction)
    setup.add_argument("--captions-at", choices=("middle", "bottom"), help="where the captions are (middle)")
    setup.add_argument(
        "--caption-style",
        choices=("plain", "highlight"),
        help="white words with an outline (plain), or the word being said in big yellow, Latin letters only (highlight)",
    )

    me = commands.add_parser("me", help="your own files and choices, kept for every video, and the keys you need")
    for kind, what in (
        ("face", "a photo of you, for whoever films you"),
        ("music", "music to play quietly under your videos"),
        ("voice", "a sample of you talking, 3 to 10 seconds, to narrate in your voice"),
        ("subscribe", "a green-screen subscribe animation, shown over the last scene of your videos"),
    ):
        me.add_argument(f"--{kind}", metavar="FILE", help=f'{what} ("" to forget it)')
    me.add_argument("--filmer", choices=FILMED_BY, help="who films your intro and outro, from your photo")
    me.add_argument("--filmer-voice", metavar="ID", help=f"HeyGen's voice to film you in ({COMMAND} voices)")
    me.add_argument("--narrator", choices=NARRATED_BY, help="who speaks the narration, or none")
    me.add_argument("--kokoro-voice", metavar="VOICE", help='Kokoro\'s voice, such as am_michael ("" for its own)')
    me.add_argument("--gemini-voice", metavar="VOICE", help='Gemini\'s voice, such as Charon ("" for its own)')
    me.add_argument("--image-model", choices=IMAGE_MODELS, help="what draws an animated Short's characters and stills")
    me.add_argument("--animator", choices=ANIMATED_BY, help="who animates an animated Short's stills")
    me.add_argument(
        "--character",
        dest="characters",
        type=character_argument,
        action="append",
        metavar="NAME=SHEET",
        help="a mascot's character sheet (a PNG), for every animated Short it's in (\"NAME=\" to forget it)",
    )

    keyed = commands.add_parser("keys", help="add the keys your choices need to your .env, for you to fill in")
    keyed.add_argument("--open", action="store_true", help="open it in your text editor, if there's a key to fill in")

    commands.add_parser("deploy-voice", help="deploy the voice API to your own Modal account, and keep its key")

    signing = commands.add_parser("signin", help="sign in to a site by hand, once, for recordings --signed-in")
    signing.add_argument("--url", required=True, help="the site's page to sign in on")
    signing.add_argument("--forget", action="store_true", help="delete the site's sign-in instead")

    commands.add_parser("status", help="what's made, and what's next").add_argument("run", type=Path)

    everything = commands.add_parser("run", help="every stage that's due, each in a process of its own")
    everything.add_argument("run", type=Path)
    everything.add_argument(
        "--paid", action="store_true", help="film the intro and outro, or animate the shots, too, if due"
    )

    chose = commands.add_parser("choose", help="a take as the one used: a shot's clip, or a character's sheet")
    chose.add_argument("run", type=Path)
    chose.add_argument("what", help="a shot (shot-01), all of them (all), or a character (man)")
    chose.add_argument("pick", help="the take: omni-1.2 for a shot, a number for a character's sheet")
    commands.add_parser("compare", help="every take of every shot, side by side").add_argument("run", type=Path)
    shown = commands.add_parser("prompts", help="each still and its motion prompt, to animate elsewhere")
    shown.add_argument("run", type=Path)
    shown.add_argument("--stills", action="store_true", help="every image's prompt instead, before it's drawn")

    imported = commands.add_parser("import", help="bring in files made elsewhere")
    imported.add_argument("run", type=Path)
    imported.add_argument("product", choices=IMPORTABLE)
    imported.add_argument("files", nargs="+", help="files, or links to them")
    imported.add_argument("--name", help="the footage's name, as the script calls it")
    imported.add_argument("--as-given", action="store_true", help="narration in the order given, not by number")

    checked = commands.add_parser("check-script", help="what each scene says over which stretch, and what's wrong")
    checked.add_argument("run", type=Path)
    checked.add_argument("file", type=Path, nargs="?", help="a script to check before it's brought in")

    frames = commands.add_parser("frames", help="a recording's frames, labelled with their times, in contact sheets")
    frames.add_argument("run", type=Path)
    frames.add_argument("name", help="the footage's name, as run.json calls it, or final for the video")
    frames.add_argument("--at", type=float, nargs="+", metavar="SECONDS", help="these times (default: --every)")
    frames.add_argument("--every", type=float, default=2.5, metavar="SECONDS", help="a frame this often")
    frames.add_argument("--width", type=int, default=240, help="each frame's width in pixels (larger to read text)")

    platforms = ("youtube", "instagram")  # shorts.platforms.PLATFORMS, without its httpx
    connecting = commands.add_parser("connect", help="connect your YouTube channel or Instagram account, once")
    connecting.add_argument("platform", choices=platforms)
    connecting.add_argument("--forget", action="store_true", help="forget it instead")

    looking = commands.add_parser("insights", help="how a posted video did, and where viewers left it")
    looking.add_argument("run", type=Path, help="the video's run folder (any folder, for a video made elsewhere)")
    looking.add_argument("--youtube", metavar="LINK", help="its link on YouTube, or its id")
    looking.add_argument("--instagram", metavar="LINK", help="its link on Instagram")
    looking.add_argument("--days", type=int, default=90, help="compare it with your videos posted in these days")

    uploading = commands.add_parser("upload", help="upload the video to YouTube, now or scheduled")
    uploading.add_argument("run", type=Path)
    uploading.add_argument("--at", metavar="TIME", help="publish it then: 20:00 (the next one), or 2026-12-01 20:00")
    uploading.add_argument("--timezone", metavar="ZONE", help="--at's time zone, such as Asia/Kolkata (this machine's)")
    uploading.add_argument(
        "--privacy", choices=["private", "unlisted", "public"], default="private", help="without --at (private)"
    )
    uploading.add_argument("--category", metavar="ID", help="YouTube's category id (22, People & Blogs)")
    uploading.add_argument("--again", action="store_true", help="upload it even if it's been uploaded")

    posting = commands.add_parser("posts", help="your Shorts or Reels, with their numbers")
    posting.add_argument("platform", choices=platforms)
    posting.add_argument("--days", type=int, default=90, help="those posted in these last days")

    voices = commands.add_parser("voices", help="HeyGen's voices, for run.json's filmer_voice")
    voices.add_argument("--language", default="English", help='such as "English" or "Hindi" ("" for all)')
    voices.add_argument("--gender", choices=["male", "female"])

    driving = commands.add_parser("drive", help="record footage by driving Chrome a command at a time (Claude Code)")
    driving.add_argument("run", type=Path)
    steps = driving.add_subparsers(dest="step", required=True, metavar="COMMAND")

    def step(name: str, help: str, *, goal: bool = True) -> argparse.ArgumentParser:
        command = steps.add_parser(name, help=help)
        command.add_argument("--name", default="demo", help="the footage's name, as the script calls it")
        if goal:
            command.add_argument("--goal", help="what the step is for, as the steps file keeps it")
        return command

    for name, help in (("start", "open Chrome on --url and start recording"), ("serve", "(what start runs)")):
        opening = step(name, help, goal=False)
        opening.add_argument("--url", required=True, help="the page it starts on: the product's")
        opening.add_argument("--signed-in", action="store_true", help="signed in, as `signin` left the site")
        opening.add_argument("--window", type=size, default=(720, 1280), help=WINDOW)
    step("look", "the page: its tabs, its elements by number, and a screenshot", goal=False)
    clicking = step("click", "click an element")
    clicking.add_argument("number", type=int)
    typing = step("type", "type into an element (it's emptied first, unless --add)")
    typing.add_argument("number", type=int)
    typing.add_argument("text")
    typing.add_argument("--add", action="store_true", help="add to what's in it")
    for command in (clicking, typing):
        command.add_argument(
            "--spotlight", action="store_true", help="blur and dim the rest of the page meanwhile (not for a button)"
        )
    step("keys", "press keys, such as Enter or Control+a").add_argument("keys")
    scrolling = step("scroll", "scroll the page, or the element --number")
    scrolling.add_argument("direction", choices=["down", "up"])
    scrolling.add_argument("--pages", type=float, default=1.0, help="how far, in windows")
    scrolling.add_argument("--number", type=int, help="an element to scroll inside")
    step("wait", "wait, keeping only what changes on the page").add_argument("seconds", type=float)
    step("hold", "stay on the page, all of it kept: to end on the result").add_argument("seconds", type=float)
    until = step("wait-for", "wait until the page shows some text (fails if it never does)")
    until.add_argument("text")
    until.add_argument("--timeout", type=float, default=240.0, metavar="SECONDS")
    step("tab", "switch to a tab, by the id `look` shows").add_argument("tab")
    opening = step("open", "go to an address")
    opening.add_argument("url")
    opening.add_argument("--new-tab", action="store_true")
    other = step("act", "any other of browser-use's actions, such as go_back")
    other.add_argument("action_name", metavar="action")
    other.add_argument("params", nargs="?", default="{}", help="its parameters, as JSON")
    stopping = step("stop", "end the recording and bring it in as the footage", goal=False)
    stopping.add_argument("--report", default="", help="what it showed, and anything that went wrong")
    stopping.add_argument("--failed", action="store_true", help="it didn't show what it was for")

    for name, stage in STAGES.items():
        one = commands.add_parser(name, help=f"make the {stage.product}, here")
        one.add_argument("run", type=Path)
        one.add_argument("--force", action="store_true", help="make every file again, edited ones too")
        if name == "animate":
            one.add_argument(
                "--with", dest="with_takes", metavar="TAKES", help="more takes to compare: omni-1.1,omni-1.2"
            )
            one.add_argument("--takes", type=positive, default=1, help="how many takes of each (into animations/)")

    args = parser.parse_args()
    if args.command == "me":
        show_me(args)
        return
    if args.command == "keys":
        show_keys(args)
        return
    if args.command == "deploy-voice":
        from .deploy import deploy_voice, health

        try:
            address = deploy_voice()
        except (RuntimeError, FileNotFoundError) as problem:  # Modal said no, or there's no uv to run it with
            sys.exit(f"deploy-voice: {problem}")
        print(
            f"Your voice API is at {address}, speaking with {health(address)}: its address and key are in {env_file()}"
        )
        return
    if args.command == "signin":
        try:
            sign_in(args)
        except (NotReady, ValueError, RuntimeError) as problem:
            sys.exit(f"signin: {problem}")
        return
    if args.command in ("connect", "posts"):
        try:
            if args.command == "connect":
                connect(args.platform, args.forget)
            else:
                show_posts(args.platform, args.days)
        except (ValueError, RuntimeError) as problem:  # not set up, or the platform said no
            sys.exit(f"{args.command}: {problem}")
        return
    if args.command == "voices":
        try:
            found = heygen_voices(args.language or None, args.gender)
        except (ValueError, RuntimeError) as problem:  # no key, or HeyGen said no
            sys.exit(f"voices: {problem}")
        for voice in found:
            about = f"{voice['name']} ({voice['language']}, {voice['gender']})"
            print(f"{voice['voice_id']}  {about}  {voice.get('preview_audio_url') or ''}")
        return
    run = Run(args.run)
    if args.command not in ("status", "check-script"):  # the rest write to it
        run.make()
    try:
        if args.command == "new":
            new(run, args)
        elif args.command == "status":
            show_status(run)
        elif args.command == "run":
            sys.exit(0 if run_all(run, paid=args.paid) else 1)
        elif args.command == "import":
            bring_in(run, args.product, args.files, name=args.name, as_given=args.as_given)
        elif args.command == "check-script":
            sys.exit(0 if show_check(run, args.file) else 1)
        elif args.command == "choose":
            choose_take(run, args.what, args.pick)
        elif args.command == "compare":
            compare(run)
        elif args.command == "prompts":
            print("\n".join(image_prompts(run) if args.stills else prompts(run)))
        elif args.command == "animate" and (args.with_takes or args.takes > 1):
            settings = run.settings()  # without --with, more takes of run.json's own
            names = (args.with_takes or take_name(settings.animator, settings.animator_model)).split(",")
            more_takes(run, [name.strip() for name in names if name.strip()], args.takes)
        elif args.command == "frames":
            show_frames(run, args.name, args.at, args.every, args.width)
        elif args.command == "drive":
            drive(run, args)
        elif args.command == "upload":
            try:
                upload(run, args.at, args.timezone, args.privacy, args.category, args.again)
            except RuntimeError as problem:  # YouTube said no
                sys.exit(f"upload: {problem}")
        elif args.command == "insights":
            try:
                show_insights(run, {"youtube": args.youtube, "instagram": args.instagram}, args.days)
            except RuntimeError as problem:  # the platform said no
                sys.exit(f"insights: {problem}")
        elif python := elsewhere(run, args.command):  # in the Python with its packages
            sys.exit(shorts_in(python, *sys.argv[1:]))
        else:
            run_stage(run, args.command, force=args.force)
    except (NotReady, ValueError, FileNotFoundError) as problem:
        sys.exit(f"{args.command}: {problem}")


if __name__ == "__main__":
    main()
