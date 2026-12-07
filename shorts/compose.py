"""Putting the video together with ffmpeg: parts one after another, with captions, music and sound effects.

A part is footage on screen while something is heard: the intro and its speech, a scene's stretch of a
recording and its narration, or a recording and its own sound. Its footage can be a picture (a title card), held
for as long as the part lasts. A stretch with an end is sped up or slowed
down to last as long as its part, so what's said is on screen while it's said; without one, the footage
plays at its own speed from `start`, looping if it's shorter. Footage the frame's shape fills it, cropped a
little; any other is shown whole over a blurred, darker copy of itself.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from .media import corner_colour, ffmpeg, frame_size, has_sound

FPS = 30
SIZE = (1080, 1920)  # YouTube Shorts and Instagram Reels
GAP = 0.35  # seconds of pause after each scene's narration
TAIL = 1.0  # extra seconds on the last scene
SAME_SHAPE = 0.05  # how far footage's width:height can be from the frame's (a share of it) and still fill it
FONT_CACHE = Path.home() / ".cache" / "makable-shorts"
PICTURES = (".png", ".jpg", ".jpeg")  # footage that's a picture, held on screen
# Every part in the same colours: limited-range BT.709. Footage comes in either range (screen recordings are often
# full range, filmed clips limited), and where the parts' colours change, ffmpeg starts compose's filters over,
# without the captions it has already read: the captions after it are lost.
COLOURS = (
    "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,"
    "setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709"
)

# Where the captions' middle is, down the frame (run.json's captions_at): the middle is above the title and buttons
# Shorts and Reels draw over the bottom; "bottom" is as low as they can be and still clear them.
CAPTION_PLACES = {"middle": 0.62, "bottom": 0.78}


@dataclass
class Part:
    """A stretch of the video: `footage` on screen for `length` seconds while `speech` plays from its start."""

    footage: Path
    length: float  # seconds on screen
    speech: Path | None = None  # what's heard (the footage itself, for its own sound); None: silence
    text: str = ""  # what's said, for the captions
    said: tuple[float, float] | None = None  # when in `speech` the words start and end; None: all along
    whole: bool = False  # the caption all at once, not a few words at a time with the speech: for text not heard
    start: float = 0.0  # where in the footage to start
    end: float | None = None  # where to end, fitting start to end to `length`; None: at the footage's own speed
    # the footage's own sound, quietly under the speech (an animated Short's sound effects): its volume, 0 for none
    effects: float = 0.0

    @property
    def speed(self) -> float:
        return 1.0 if self.end is None else (self.end - self.start) / self.length


@dataclass(frozen=True)
class Placed:
    """A sound effect in the mix: `file`, from `skip` seconds into it, starting `start` seconds into the video, at
    `volume` dB. It plays once, to its end or for `stop` seconds, fading out by then; or, with a `length`, loops for
    that many seconds (a background sound under a scene), fading in and out."""

    file: Path
    start: float
    volume: float = 0.0
    skip: float = 0.0
    length: float | None = None
    stop: float | None = None


LOOP_FADE = 0.3  # seconds a background sound takes to fade in, and out, at its scene's cuts
STOP_FADE = 0.4  # seconds a sound takes to fade out when it stops before its end
HUSH_DOWN = 0.15  # seconds the music takes to drop out before a hush, and to come back after it
HUSH_UP = 0.4


def whole_frames(seconds: float) -> float:
    """Rounds to whole frames, so the parts' lengths add up exactly."""
    return round(seconds * FPS) / FPS


def even(size: tuple[int, int]) -> tuple[int, int]:
    """The nearest frame size at or under `size` that yuv420p can have: even numbers."""
    return size[0] // 2 * 2, size[1] // 2 * 2


def fills(size: tuple[int, int], frame: tuple[int, int]) -> bool:
    """Whether footage of `size` is near enough the frame's shape to fill it, cropped a little."""
    return abs(size[0] / size[1] - frame[0] / frame[1]) <= SAME_SHAPE * frame[0] / frame[1]


def fit(size: tuple[int, int], frame: tuple[int, int]) -> str:
    """The filters that scale footage of `size` to the frame."""
    width, height = frame
    if fills(size, frame):
        return f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}"
    small = f"{width // 4}:{height // 4}"
    blur = max(1, min(12, min(width, height) // 16 - 1))  # boxblur's radius must stay under a quarter of the
    # small copy's size (its colour is at half size): 12 for a 1080x1920 frame
    return (
        f"split[a][b];"
        f"[a]scale={small}:force_original_aspect_ratio=increase,crop={small},boxblur={blur}:2,scale={width}:{height},"
        f"eq=brightness=-0.12[bg];"
        f"[b]scale={width}:{height}:force_original_aspect_ratio=decrease[fg];"
        f"[bg][fg]overlay=(W-w)/2:(H-h)/2"
    )


def render_part(part: Part, out: Path, frame: tuple[int, int] = SIZE) -> Path:
    """Encodes one part's picture (no sound), holding the last frame if the footage runs out."""
    if part.footage.suffix.lower() in PICTURES:
        source = ["-loop", "1", "-framerate", str(FPS), "-i", part.footage]
        timing = ""
    elif part.end is None:
        source = ["-stream_loop", "-1", "-ss", f"{part.start:.3f}", "-i", part.footage]
        timing = ""
    else:
        source = ["-ss", f"{part.start:.3f}", "-to", f"{part.end:.3f}", "-i", part.footage]
        timing = f"setpts=(PTS-STARTPTS)/{part.speed:.6f},"
    ffmpeg(
        *source,
        "-filter_complex",
        f"[0:v]{timing}fps={FPS},{fit(frame_size(part.footage), frame)},setsar=1,{COLOURS},"
        f"tpad=stop_mode=clone:stop_duration={part.length:.3f}[v]",
        "-map", "[v]", "-t", f"{part.length:.3f}", "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", out,
    )  # fmt: skip
    return out


MUSIC_DIP = 0.3  # seconds the music takes to go from its volume to its ending volume


def silence(start: float, end: float) -> str:
    """An ffmpeg expression of time that's 1, and 0 from `start` to `end` seconds: the music dropping out (a hush)
    just before `start`, and coming back over a moment after `end`."""
    down, up = start - HUSH_DOWN, end + HUSH_UP
    return (
        f"if(lt(t,{down:.3f}),1,if(lt(t,{start:.3f}),({start:.3f}-t)/{HUSH_DOWN},"
        f"if(lt(t,{end:.3f}),0,if(lt(t,{up:.3f}),(t-{end:.3f})/{HUSH_UP},1))))"
    )


def music_gain(volume: float, ending: tuple[float, float] | None, hushes: Sequence[tuple[float, float]] = ()) -> str:
    """ffmpeg's volume filter for music at `volume` dB, and from `ending`'s time on at its volume (dB), with a short
    slope between so it doesn't click; silent through each of `hushes` (from, to: seconds)."""
    start = 10 ** (volume / 20)
    if ending is None and not hushes:
        return f"volume={start:.6f}"
    level = f"{start:.6f}"
    if ending is not None:
        end, at = 10 ** (ending[0] / 20), ending[1]
        slope = f"{start:.6f}+({end:.6f}-{start:.6f})*(t-{at:.3f})/{MUSIC_DIP}"
        level = f"if(lt(t,{at:.3f}),{start:.6f},if(lt(t,{at + MUSIC_DIP:.3f}),{slope},{end:.6f}))"
    level += "".join(f"*{silence(*hush)}" for hush in hushes)
    return f"volume='{level}':eval=frame"


def effect(source: int, placed: Placed) -> str:
    """The filters that place a sound effect (ffmpeg's input `source`) in the mix: cut, looped, at its volume, and
    delayed to its start."""
    if placed.length is not None:  # under a scene: looped (the input is) to its length, fading in and out
        fade = min(LOOP_FADE, placed.length / 2)
        shape = (
            f"atrim=0:{placed.length:.3f},asetpts=PTS-STARTPTS,afade=t=in:d={fade:.3f},"
            f"afade=t=out:st={placed.length - fade:.3f}:d={fade:.3f}"
        )
    elif placed.stop is not None:  # played for a while, fading out by then
        fade = min(STOP_FADE, placed.stop / 2)
        shape = (
            f"atrim=start={placed.skip:.3f}:end={placed.skip + placed.stop:.3f},asetpts=PTS-STARTPTS,"
            f"afade=t=out:st={placed.stop - fade:.3f}:d={fade:.3f}"
        )
    else:
        shape = f"atrim=start={placed.skip:.3f},asetpts=PTS-STARTPTS" if placed.skip > 0 else "anull"
    return (
        f"[{source}:a]aresample=48000,aformat=channel_layouts=stereo,{shape},volume={placed.volume:.2f}dB,"
        f"adelay={round(placed.start * 1000)}:all=1"
    )


def soundtrack(
    parts: list[Part],
    out: Path,
    music: Path | None = None,
    music_volume: float = -27.0,
    music_ending: tuple[float, float] | None = None,
    sounds: Sequence[Placed] = (),
    hushes: Sequence[tuple[float, float]] = (),
    music_loop: bool = True,
) -> Path:
    """Lays each part's speech at its start (padded to its length), adds music and sound effects, and evens out the
    loudness. The music plays at `music_volume` dB, and from `music_ending`'s time on at its volume (dB), if it's
    given, looped to the video's length unless `music_loop` is off (then once, from the start); it drops out through
    each of `hushes` (from, to: seconds into the video). A sound effect that starts after the video ends is left out,
    and one that rings on past it is cut off."""
    inputs: list[str | Path] = []
    chains = []
    count = 0  # the inputs so far

    def given(*media: str | Path) -> int:
        nonlocal count
        inputs.extend(media)
        count += 1
        return count - 1

    for index, part in enumerate(parts):
        if part.speech is not None and has_sound(part.speech):
            said = given("-i", part.speech)
        else:
            said = given("-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000")
        heard = f"[{said}:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{part.length:.3f}"
        # the footage's own sound under it, from where the part starts in it: only at its own speed, so it's in step
        if part.effects > 0 and part.speed == 1.0 and has_sound(part.footage):
            own = given("-i", part.footage)
            chains.append(f"{heard}[s{index}]")
            chains.append(
                f"[{own}:a]aresample=48000,aformat=channel_layouts=stereo,atrim={part.start:.3f}:"
                f"{part.start + part.length:.3f},asetpts=PTS-STARTPTS,volume={part.effects},apad,"
                f"atrim=0:{part.length:.3f}[e{index}]"
            )
            chains.append(f"[s{index}][e{index}]amix=inputs=2:duration=first:normalize=0[p{index}]")
        else:
            chains.append(f"{heard}[p{index}]")
    labels = "".join(f"[p{index}]" for index in range(len(parts)))
    graph = ";".join(chains) + f";{labels}concat=n={len(parts)}:v=0:a=1[voice]"
    total = sum(part.length for part in parts)
    heard = ["[voice]"]  # first: the mix lasts as long as it does
    if music is not None:
        tune = given(*(("-stream_loop", "-1") if music_loop else ()), "-i", music)
        graph += (
            f";[{tune}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{total:.3f},"
            f"{music_gain(music_volume, music_ending, hushes)},afade=t=out:st={max(total - 2, 0):.3f}:d=2[music]"
        )
        heard.append("[music]")
    for number, placed in enumerate(sound for sound in sounds if sound.start < total):
        source = given(*(("-stream_loop", "-1") if placed.length is not None else ()), "-i", placed.file)
        graph += f";{effect(source, placed)}[x{number}]"
        heard.append(f"[x{number}]")
    mixed = "[voice]"
    if len(heard) > 1:
        graph += f";{''.join(heard)}amix=inputs={len(heard)}:duration=first:normalize=0[mixed]"
        mixed = "[mixed]"
    # -14 LUFS is what YouTube and Instagram play at. loudnorm works at 192 kHz, hence the resample.
    graph += f";{mixed}loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[out]"
    ffmpeg(*inputs, "-filter_complex", graph, "-map", "[out]", "-c:a", "pcm_s16le", out)
    return out


def keyed(clip: Path, size: tuple[int, int]) -> str:
    """The filters that take a green-screen clip's green out (the colour of its corner) and fit it across a frame of
    `size`: a wide clip, whose button is in its middle, a little wider than the frame, with its sides cut off."""
    width, _ = size
    wide = frame_size(clip)[0] > frame_size(clip)[1]
    fit = f"scale={even((round(width * 1.25), 2))[0]}:-2,crop={width}:ih" if wide else f"scale={width}:-2"
    return f"chromakey={corner_colour(clip)}:0.13:0.06,despill=type=green,{fit},format=yuva420p"


def compose(
    parts: list[Part],
    workdir: Path,
    out: Path,
    *,
    size: tuple[int, int] = SIZE,
    music: Path | None = None,
    music_volume: float = -27.0,
    music_ending: tuple[float, float] | None = None,
    captions: bool = True,
    captions_at: float = CAPTION_PLACES["middle"],
    caption_style: str = "plain",
    subscribe: tuple[Path, float] | None = None,
    sounds: Sequence[Placed] = (),
    hushes: Sequence[tuple[float, float]] = (),
    music_loop: bool = True,
) -> Path:
    """Makes the MP4 from the parts, in order: `size` (even numbers), captions of what's said (in `caption_style`,
    shorts.captions), music (at
    `music_volume` dB, and from `music_ending`'s time on at its volume, dropping out through `hushes`, and looped unless `music_loop` is off) and sound
    effects (`sounds`); and `subscribe`, a green-screen animation and when it starts, keyed out and laid over the
    middle of the frame."""
    workdir.mkdir(parents=True, exist_ok=True)
    pictures = [render_part(part, workdir / f"part-{index}.mp4", size) for index, part in enumerate(parts)]
    listing = workdir / "parts.ffconcat"
    listing.write_text("ffconcat version 1.0\n" + "".join(f"file {picture.name}\n" for picture in pictures))
    audio = soundtrack(parts, workdir / "soundtrack.wav", music, music_volume, music_ending, sounds, hushes, music_loop)

    inputs: list[str | Path] = ["-f", "concat", "-i", listing, "-i", audio]
    picture = ["-map", "0:v"]
    if captions:
        from .captions import Caption, highlighted, load_font, render, timed  # Pillow, only for captions

        spread = highlighted if caption_style == "highlight" else timed

        timings: list[Caption] = []
        at = 0.0
        for part in parts:
            if part.text:
                begin, end = part.said or (0.0, part.length)
                begin, end = at + begin, at + min(end, part.length)
                timings += [Caption(part.text, begin, end)] if part.whole else spread(part.text, begin, end)
            at += part.length
        inputs += [
            "-f",
            "concat",
            "-i",
            render(timings, workdir / "captions", load_font(FONT_CACHE), size, captions_at, FONT_CACHE),
        ]
        picture = ["-filter_complex", "[0:v][2:v]overlay=0:0:eof_action=pass,format=yuv420p[v]", "-map", "[v]"]
    if subscribe is not None:
        clip, at = subscribe
        under = "[0:v][2:v]overlay=0:0:eof_action=pass[under];" if captions else "[0:v]null[under];"
        inputs += ["-itsoffset", f"{at:.3f}", "-i", clip]
        graph = (
            under
            + f"[{3 if captions else 2}:v]{keyed(clip, size)}[over];"
            + ("[under][over]overlay=(W-w)/2:(H-h)/2:eof_action=pass,format=yuv420p[v]")
        )
        picture = ["-filter_complex", graph, "-map", "[v]"]
    ffmpeg(
        *inputs, *picture, "-map", "1:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{sum(part.length for part in parts):.3f}", out,
    )  # fmt: skip
    return out
