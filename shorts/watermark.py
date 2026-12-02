"""The Instagram copy of a video: the same video with your Instagram handle drifting slowly over it, faintly (its
opacity breathes between 0.12 and 0.23): from the bottom centre to the top right, the bottom left, the top centre,
the bottom right and the top left, on a smooth curve (a Lissajous figure) that eases at every turn. Only for Instagram: YouTube
gets final.mp4 as it is. Needs ffmpeg and Pillow.
"""

import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

from .captions import load_font
from .compose import FONT_CACHE

ACROSS = 54.0  # seconds to drift from the middle to the right, the left and back: one side to side and back
UPDOWN = 36.0  # seconds to drift from the bottom to the top and back
OPACITY = (0.12, 0.23)  # how see-through it is, at its faintest and at its strongest
MARGIN = 0.06  # how far from the edges it turns, as a share of the frame's width and height


def label(handle: str, out: Path, size: int = 54) -> Path:
    """`handle` in white with a soft dark edge, on a transparent PNG."""
    font = load_font(FONT_CACHE, size)
    pen = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    left, top, right, bottom = pen.textbbox((0, 0), handle, font=font, stroke_width=3)
    image = Image.new("RGBA", (right - left + 8, bottom - top + 8), (0, 0, 0, 0))
    ImageDraw.Draw(image).text(
        (4 - left, 4 - top), handle, font=font, fill="white", stroke_width=3, stroke_fill=(0, 0, 0, 160)
    )
    image.save(out)
    return out


def watermark(video: Path, handle: str, out: Path) -> Path:
    """`video` with `handle` drifting over it, written to `out`. The sound is copied as it is."""
    handle = handle if handle.startswith("@") else f"@{handle}"
    low, high = OPACITY
    middle, swing = (low + high) / 2, (high - low) / 2
    with tempfile.TemporaryDirectory() as work:
        png = label(handle, Path(work) / "handle.png")
        # the bottom centre at t=0; sines, so it slows into every turn
        x = f"W*{MARGIN}+(W*(1-2*{MARGIN})-w)*(1+sin(2*PI*t/{ACROSS}))/2"
        y = f"H*{MARGIN}+(H*(1-2*{MARGIN})-h)*(1+cos(2*PI*t/{UPDOWN}))/2"
        fade = f"alpha(X,Y)*({middle}+{swing}*sin(2*PI*T/{UPDOWN}))"
        graph = (
            f"[1:v]format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='{fade}'[mark];"
            f"[0:v][mark]overlay=x='{x}':y='{y}':shortest=1:format=auto[v]"
        )
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-loop", "1", "-i", str(png),
             "-filter_complex", graph, "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-crf", "18",
             "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(out)],
            check=True,
        )  # fmt: skip
    return out
