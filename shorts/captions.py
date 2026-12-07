"""Captions: a few words at a time, spread across each spoken part, drawn with Pillow.

Two styles: "plain", white words with a black outline; and "highlight", up to three words in small white
handwriting with the word being said in big, bouncy yellow letters, as in hand-drawn story Reels. Its fonts (Chewy and
Gochi Hand) have Latin letters only: give a Hindi line its `caption` in Hinglish.

Drawn as images rather than with ffmpeg's subtitles filter, because not every ffmpeg build has
libass (Homebrew's doesn't). The pictures become one video stream through an ffconcat list.
"""

import os
import re
import tempfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SIZE = (1080, 1920)  # the frame the captions are drawn for, by default
FONT_URL = "https://github.com/google/fonts/raw/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf"
# the highlight style's fonts: the word being said, and the words around it
HIGHLIGHT_FONTS = {
    "said": ("Chewy-Regular.ttf", "https://github.com/google/fonts/raw/main/apache/chewy/Chewy-Regular.ttf"),
    "around": ("GochiHand-Regular.ttf", "https://github.com/google/fonts/raw/main/ofl/gochihand/GochiHand-Regular.ttf"),
}
YELLOW = (250, 210, 20, 255)
CENTER_Y = 0.62  # above the title and buttons Shorts and Reels draw over the bottom


@dataclass
class Caption:
    text: str
    start: float
    end: float
    words: tuple[str, ...] = ()  # the highlight style: the words on screen, and which of them is being said
    said: int = -1


def chunk_words(text: str, max_words: int = 3, max_chars: int = 16) -> list[str]:
    """Splits text into short chunks, ending one at every punctuation mark."""
    chunks: list[str] = []
    current: list[str] = []
    for word in text.split():
        if current and (len(current) == max_words or len(" ".join([*current, word])) > max_chars):
            chunks.append(" ".join(current))
            current = []
        current.append(word)
        if re.search(r"[.!?,;:]$", word):
            chunks.append(" ".join(current))
            current = []
    if current:
        chunks.append(" ".join(current))
    return chunks


def timed(text: str, start: float, end: float) -> list[Caption]:
    """Spreads the chunks of `text` over [start, end], each for a time in proportion to its length."""
    chunks = chunk_words(text)
    weights = [len(chunk) + 3 for chunk in chunks]
    captions = []
    at = start
    for chunk, weight in zip(chunks, weights, strict=True):
        length = (end - start) * weight / sum(weights)
        captions.append(Caption(chunk, at, at + length))
        at += length
    return captions


def download(url: str, path: Path, timeout: float = 60.0) -> Path:
    """`url` saved at `path`, once: written to a temporary file beside it first and moved into place when it's
    whole, so a download that stops (or times out after `timeout` seconds of silence) leaves nothing half-written."""
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, partial = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".part")
    try:
        with os.fdopen(handle, "wb") as out, urllib.request.urlopen(url, timeout=timeout) as response:
            while chunk := response.read(1 << 16):
                out.write(chunk)
        os.replace(partial, path)
    finally:
        Path(partial).unlink(missing_ok=True)
    return path


def word_groups(words: list[str], most: int = 3) -> list[list[int]]:
    """The words' indexes, in groups of up to `most`, ending a group at every punctuation mark."""
    groups: list[list[int]] = [[]]
    for index, word in enumerate(words):
        groups[-1].append(index)
        if len(groups[-1]) == most or re.search(r"[.!?,;:\u0964]\W*$", word):
            groups.append([])
    return [group for group in groups if group]


def highlighted(text: str, start: float, end: float) -> list[Caption]:
    """The highlight style: one caption a word, spread over [start, end] in proportion to the words' lengths, each
    showing its group of up to 3 words with itself as the one being said."""
    words = text.split()
    weights = [len(re.sub(r"\W", "", word)) + 2 for word in words]
    times, at = [], start
    for weight in weights:
        length = (end - start) * weight / sum(weights)
        times.append((at, at + length))
        at += length
    captions = []
    for group in word_groups(words):
        shown = tuple(words[index] for index in group)
        for place, index in enumerate(group):
            captions.append(Caption(" ".join(shown), *times[index], words=shown, said=place))
    return captions


def highlight_font(cache: Path, role: str, size: int) -> ImageFont.FreeTypeFont:
    """The highlight style's font for the word being `said` or the words `around` it, downloaded once into `cache`."""
    name, url = HIGHLIGHT_FONTS[role]
    return ImageFont.truetype(str(download(url, cache / name)), size)


def draw_highlighted(
    words: tuple[str, ...], said: int, cache: Path, size: tuple[int, int] = SIZE, at: float = CENTER_Y
) -> Image.Image:
    """One highlight caption: the words on one baseline `at` (a fraction of the height) down the frame, the one
    being said big and yellow, the rest small and white, with a soft shadow; smaller until they fit the frame."""
    width, height = size
    image, shadow = Image.new("RGBA", size), Image.new("RGBA", size)
    pen, shade = ImageDraw.Draw(image), ImageDraw.Draw(shadow)
    full = scale = width / SIZE[0]  # the fonts' sizes are for a 1080-wide frame
    while True:
        fonts = [
            highlight_font(cache, "said", round(118 * scale)) if index == said
            else highlight_font(cache, "around", round(72 * scale))
            for index in range(len(words))
        ]  # fmt: skip
        gap = 20 * scale
        widths = [pen.textlength(word, font=font) for word, font in zip(words, fonts, strict=True)]
        total = sum(widths) + gap * (len(words) - 1)
        if total <= width - 120 * full or scale < 0.2 * full:  # down to a fifth, for a word that's long
            break
        scale *= 0.9
    x, y = (width - total) / 2, height * at
    for index, (word, font, length) in enumerate(zip(words, fonts, widths, strict=True)):
        shade.text((x + 4 * scale, y + 5 * scale), word, font=font, anchor="ls", fill=(0, 0, 0, 180))
        pen.text(
            (x, y), word, font=font, anchor="ls", fill=YELLOW if index == said else "white",
            stroke_width=max(1, round(2 * scale)), stroke_fill=(60, 40, 0, 120),
        )  # fmt: skip
        x += length + gap
    return Image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(5 * scale)), image)


def load_font(cache: Path, size: int = 88) -> ImageFont.FreeTypeFont:
    """Montserrat ExtraBold, downloaded once into `cache`."""
    font = ImageFont.truetype(str(download(FONT_URL, cache / "Montserrat.ttf")), size)
    font.set_variation_by_axes([800])
    return font


def wrap(pen: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, width: float) -> list[str]:
    """`text` in lines no wider than `width`, but for a word that's wider by itself."""
    lines: list[str] = []
    for word in text.split():
        if lines and pen.textlength(f"{lines[-1]} {word}", font=font) <= width:
            lines[-1] = f"{lines[-1]} {word}"
        else:
            lines.append(word)
    return lines


def draw(text: str, font: ImageFont.FreeTypeFont, size: tuple[int, int] = SIZE, at: float = CENTER_Y) -> Image.Image:
    """One caption: white with a black outline, wrapped to the frame, on a transparent frame, its middle `at` (a
    fraction of the height) down it."""
    width, height = size
    image = Image.new("RGBA", size)
    pen = ImageDraw.Draw(image)
    lines = wrap(pen, text, font, width - 160)
    pen.multiline_text(
        (width / 2, height * at),
        "\n".join(lines),
        font=font,
        anchor="mm",
        align="center",
        spacing=14,
        fill="white",
        stroke_width=9,
        stroke_fill="black",
    )
    return image


def render(
    captions: list[Caption],
    workdir: Path,
    font: ImageFont.FreeTypeFont,
    size: tuple[int, int] = SIZE,
    place: float = CENTER_Y,
    cache: Path | None = None,
) -> Path:
    """Draws each caption and returns an ffconcat list that shows each one for its time.

    Read it with `-f concat -i <list>`; gaps between captions show a blank frame. A highlight caption (one with
    `words`) is drawn in the highlight style's fonts, kept in `cache`.
    """
    workdir.mkdir(parents=True, exist_ok=True)
    blank = workdir / "blank.png"
    Image.new("RGBA", size).save(blank)
    entries = ["ffconcat version 1.0"]
    at = 0.0
    for index, caption in enumerate(captions):
        if caption.start > at + 0.001:
            entries += [f"file {blank.name}", f"duration {caption.start - at:.3f}"]
        image = workdir / f"{index:03d}.png"
        if caption.words and cache is not None:
            draw_highlighted(caption.words, caption.said, cache, size, place).save(image)
        else:
            draw(caption.text, font, size, place).save(image)
        entries += [f"file {image.name}", f"duration {caption.end - caption.start:.3f}"]
        at = caption.end
    entries.append(f"file {blank.name}")  # the last entry's duration is ignored
    listing = workdir / "captions.ffconcat"
    listing.write_text("\n".join(entries) + "\n")
    return listing
