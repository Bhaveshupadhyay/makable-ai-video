"""Builds a tech Reel: the voice track with its sounds, and edit/index.html, timed to the spoken words.
  ~/.venvs/media/bin/python build.py PROJECT
PROJECT/reel.json holds the blocks (clips and cloned lines, in order); PROJECT/reel.py draws the scenes with the
functions below; PROJECT/extra.css is optional. See ../references/building.md."""

import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf

R = Path(sys.argv[1]).resolve()
SR = 48000
SKILL = Path(__file__).resolve().parent.parent
REEL = json.loads((R / "reel.json").read_text())


def load(p, start=0, dur=None):
    a = (
        ["ffmpeg", "-v", "error", "-ss", str(start)]
        + (["-t", str(dur)] if dur else [])
        + ["-i", str(p), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    )
    return np.frombuffer(subprocess.run(a, capture_output=True, check=True).stdout, np.float32).copy()


def speech_level(x):
    f = x[: len(x) // 2400 * 2400].reshape(-1, 2400)
    r = np.sqrt((f**2).mean(1) + 1e-12)
    return r[r > r.max() * 0.15].mean()


def trim(x):
    f = np.abs(x[: len(x) // 480 * 480]).reshape(-1, 480).max(1)
    k = np.where(f > 0.02)[0]
    a = max(0, k[0] - 3) * 480
    b = min(len(f), k[-1] + 8) * 480
    return x[a:b], a / SR


# ---- voice: V[block] = (start, trimmed off its front, length)
GAP = 0.16
V = {}
clips = []
t = 0.0


def add(name, x, off=0.0):
    global t
    n = int(0.012 * SR)
    x[:n] *= np.linspace(0, 1, n)
    x[-n:] *= np.linspace(1, 0, n)
    clips.append((t, x * (0.13 / speech_level(x))))
    V[name] = (t, off, len(x) / SR)
    t += len(x) / SR


WORDS = {}
CAPS = {}


def read_block(b):
    """Adds one block of reel.json to the voice track, with the pause after it."""
    global t
    if not b.get("times"):
        sys.exit(f"{b['id']} has no word times: run hear.sh, then pick.py")
    if b.get("clip"):
        add(b["id"], load(R / b["clip"], 0, b.get("end")))
        t += 0.06
    else:
        add(b["id"], *trim(load(R / b["take"])))
        t += GAP
    WORDS[b["id"]] = b["times"]
    CAPS[b["id"]] = b["caption"]


for block in REEL["blocks"]:
    read_block(block)
END = round(t + 0.75, 2)


def W(b, i):
    """When word i (from 0) of block b is spoken."""
    return round(max(V[b][0], V[b][0] + WORDS[b][i] - V[b][1]), 3)


SC = []
caps = []
capjs = []  # SC: (id, kind, start, end, html, js)


def ends(b):
    return V[b][0] + V[b][2]


def kind_at(x):
    for s in SC:
        if s[2] - 0.01 <= x < s[3] - 0.01:
            return s[1]
    return SC[-1][1]


H = '<i class="h" style="left:-9px;top:-9px"></i><i class="h" style="right:-9px;top:-9px"></i><i class="h" style="left:-9px;bottom:-9px"></i><i class="h" style="right:-9px;bottom:-9px"></i><b class="m" style="left:calc(50% - 17px);top:-8px"></b><b class="m" style="left:calc(50% - 17px);bottom:-8px"></b><b class="m v" style="left:-8px;top:calc(50% - 17px)"></b><b class="m v" style="right:-8px;top:calc(50% - 17px)"></b>'
CUR = '<svg class="cur" id="{id}-cur" viewBox="0 0 24 24"><path d="M4 2l15 11-7 1.2L8.3 21z" fill="{f}" stroke="{s}" stroke-width="1.6"/></svg>'
ICON = {
    "claude": '<span class="ic"><img src="assets/providers/claude.svg"></span>',
    "omni": '<span class="ic"><img src="assets/omniroute.png"></span>',
    "gh": '<span class="ic"><svg viewBox="0 0 16 16"><path fill="#0b0f14" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82a7.6 7.6 0 014 0c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0016 8c0-4.42-3.58-8-8-8z"/></svg></span>',
    "": "",
}


def icon_html(i):  # a name above, or a picture in edit/assets such as "providers/gemini.svg"
    return ICON.get(i, f'<span class="ic"><img src="assets/{i}"></span>')


@dataclass
class Look:
    """A card's place and header. icon: a name in ICON, or a picture in edit/assets such as "providers/gemini.svg"."""

    y: int
    h: int
    title: str = ""
    icon: str = ""
    pill: str = ""
    cls: str = ""
    x: int = 96
    w: int = 888


def card(id, t0, look, body):
    """The window with blue handles and a cursor, opening at t0: (html, js). Add the card's own animation to the js."""
    x, y, w, h = look.x, look.y, look.w, look.h
    html = (
        f'<div class="card {look.cls}" id="{id}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px">{H}<div class="hd">{icon_html(look.icon)}<span>{look.title}</span><em id="{id}-pill">{look.pill}</em></div>{body}</div>'
        + CUR.format(id=id, f="#000", s="#fff")
    )
    j = f"""tl.fromTo("#{id}",{{opacity:0,scale:.7}},{{opacity:1,scale:1,duration:.34,ease:"power3.out"}},{t0:.3f});
tl.fromTo("#{id}-cur",{{opacity:0,x:{x + w * 0.7:.0f},y:{y + h * 0.7:.0f}}},{{opacity:1,x:{x + w - 6},y:{y + h - 6},duration:.34,ease:"power3.out"}},{t0:.3f});
tl.to("#{id}-cur",{{x:{x + w + 12},y:{y + h * 0.52:.0f},duration:.9,ease:"power2.inOut",overwrite:"auto"}},{t0 + 0.45:.3f});"""
    return html, j


def typed(id, lines, t0, t1):
    n = sum(len(re.sub("<[^>]+>", "", ln)) for ln in lines)
    out = []
    k = 0
    dt = (t1 - t0) / max(n, 1)
    js = []
    for i, ln in enumerate(lines):
        m = len(re.sub("<[^>]+>", "", ln))
        out.append(f'<div class="ln"><span id="{id}{i}">{ln}</span></div>')
        js.append(
            f'tl.fromTo("#{id}{i}",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:{max(0.05, m * dt):.3f},ease:"steps({max(m, 1)})"}},{t0 + k * dt:.3f});'
        )
        k += m
    return "".join(out), "\n".join(js)


def pop(sel, at, extra=""):
    return f'tl.fromTo("{sel}",{{opacity:0,scale:.6{extra}}},{{opacity:1,scale:1,duration:.28,ease:"back.out(2.2)"}},{at:.3f});'


def face(clip, s, e, off):
    return f'<div class="box"></div>@@<div class="pop"><video id="v{int(s * 100)}" class="clip" muted playsinline src="assets/{clip}-pop.webm" data-start="{s:.3f}" data-duration="{e - s:.3f}" data-media-start="{off:.3f}" data-track-index="2"></video></div>@@<div class="boxh">{H}</div>'


SFX = []


def snd(name, at, db=-14):
    SFX.append((name, at, db))


def after(b):
    """When the next block starts, or the end of the Reel."""
    o = sorted(v[0] for v in V.values() if v[0] > V[b][0] + 0.01)
    return o[0] if o else END


def scene(id, kind, span, art):
    """span: (start, end) in seconds; art: (html, js), as card() gives them."""
    SC.append((id, kind, round(span[0], 3), round(span[1], 3), *art))
    snd(["whoosh-1", "whoosh-2", "whoosh-3"][len(SC) % 3], max(0, span[0] - 0.12), -19)


# ---- the ending every Reel shares: guide, comment a word for the DM, follow
def guide(b, words, page, icon=""):
    """words: the two that the page and the FREE tag land on; page: its title, commands and steps."""
    doc, free = words
    title, commands, steps = page
    s, e = V[b][0], after(b)
    g = W(b, doc)
    h, jj = card(
        "h1",
        s,
        Look(230, 1050, "Setup guide", icon, "free"),
        '<div class="code sm">'
        + "".join(f'<div class="ln">$ {c}</div>' for c in commands)
        + '</div><div class="doc" id="h1-d"><small>STEP BY STEP</small><h3>'
        + title
        + '</h3><p style="width:92%"></p><p style="width:78%"></p>'
        + "".join(f'<h4>{i + 1} · {x}</h4><p style="width:{88 - i * 9}%"></p>' for i, x in enumerate(steps))
        + '</div><div class="bpill" id="h1-p" style="left:60px;top:880px">FREE</div>',
    )
    jj += f'tl.fromTo("#h1-d",{{opacity:0,y:300,rotation:14}},{{opacity:1,y:0,rotation:4,duration:.45,ease:"back.out(1.3)"}},{g:.3f});{pop("#h1-p", W(b, free))}'
    scene("s13", "light", (s, e), (h, jj))
    snd("cc0-paper-flip", g, -15)
    snd("pop-1", W(b, free), -13)


def comment(b, words, text, handle):
    """The ask: `text` is typed as a comment, and the guide arrives in the viewer's DM from `handle`.
    words: the three that the comment, the DM and the guide in it land on."""
    word, dm, share = words
    s, e = V[b][0], after(b)
    k = W(b, word)
    d = W(b, dm)
    g = W(b, share)
    h, jj = card(
        "k1",
        s,
        Look(230, 1050, "Comments", "", "comment karo"),
        f"""<div class="cmt" style="top:120px"><img src="assets/me.jpg"><div><b>{handle}</b><p>Guide chahiye? Comment karo</p></div></div>
<div class="cin" id="k1-in"><span id="k1-w">{text}</span><em id="k1-po">Post</em></div>
<div class="dm" id="k1-dm" style="top:560px;height:430px"><img src="assets/me.jpg"><b>{handle}</b><small id="k1-new">new message</small><div id="k1-b" class="got">Setup guide</div></div>""",
    )
    jj += f'tl.fromTo("#k1-w",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:.3,ease:"steps({len(text)})"}},{k:.3f});tl.to("#k1-cur",{{x:880,y:635,duration:.35,ease:"power2.inOut",overwrite:"auto"}},{k + 0.05:.3f});tl.to("#k1-in",{{borderColor:"#1f7cf2",duration:.1}},{k:.3f});tl.to("#k1-po",{{scale:.88,duration:.08,yoyo:true,repeat:1}},{k + 0.45:.3f});tl.fromTo("#k1-dm",{{opacity:0,y:120}},{{opacity:1,y:0,duration:.3,ease:"power3.out"}},{d - 0.15:.3f});{pop("#k1-b", g)}'
    scene("s14", "dark", (s, e), (h, jj))
    snd("click-1", k + 0.45, -10)
    snd("send-swoosh", d - 0.1, -16)
    snd("pop-1", g, -14)


def follow(b, tap, name, line):
    s, e = V[b][0], after(b)
    f = W(b, tap)
    h, jj = card(
        "m1",
        s,
        Look(270, 860, "", "", "", cls="lt"),
        '<div class="pf"><img src="assets/me.jpg"><b>'
        + name
        + "</b><small>"
        + line
        + '</small><span id="m1-f">Follow</span><span id="m1-g">Following ✓</span></div>',
    )
    jj += f'tl.to("#m1-cur",{{x:770,y:930,duration:.5,ease:"power2.inOut",overwrite:"auto"}},{f - 0.55:.3f});tl.to("#m1-f",{{scale:.92,duration:.08,yoyo:true,repeat:1}},{f:.3f});tl.fromTo("#m1-g",{{opacity:0}},{{opacity:1,duration:.05}},{f + 0.16:.3f});'
    scene("s15", "light", (s, e), (h, jj))
    snd("click-1", f, -8)
    snd("ding-1", f + 0.16, -17)


exec(compile((R / "reel.py").read_text(), str(R / "reel.py"), "exec"), globals())


def check_scenes():
    backward = [x[0] for x in SC if x[3] <= x[2]]
    if backward:
        sys.exit(f"Scenes must end after they start: {backward}")
    ends_at = [("the start", 0)] + [(x[0], x[3]) for x in SC]
    starts = [x[2] for x in SC] + [END]
    gaps = [
        (f"after {id}", round(st - e, 2)) for (id, e), st in zip(ends_at, starts, strict=True) if abs(st - e) > 0.02
    ]
    if gaps:
        sys.exit(f"Scenes must follow each other from 0 to {END} with no gap: {gaps}")


# ---- captions
MARKS = {"*": "b", "_": "s"}  # *blue*, _blue italic serif_; a mark can run over several words


def styled(group):
    """The words of one caption group with their class: [(word, class)]."""
    out, hold = [], ""
    for w in group.split():
        closes = re.search(r"[*_]\W*$", w[1:])  # punctuation can follow the closing mark: *free*,
        out.append((re.sub(r"^[*_]+|[*_]+(?=\W*$)", "", w), MARKS.get(w[0]) or hold))
        if closes:
            hold = ""
        elif w[0] in MARKS:
            hold = MARKS[w[0]]
    return out


def caption_groups(b, text):
    """Block b's captions as [[(word, class, index in the block)]], also split where the scene's kind changes under one."""
    groups, i = [], 0
    for g in text.split("/"):
        kind = None
        for w, c in styled(g):
            if i < len(WORDS[b]) and kind_at(W(b, i)) != kind:
                kind = kind_at(W(b, i))
                groups.append([])
            groups[-1].append((w, c, i))
            i += 1
    if i != len(WORDS[b]):
        sys.exit(f"{b}: the caption has {i} words but there are {len(WORDS[b])} word times. Fix it with pick.py.")
    return groups


def add_caption(b, ws, end):
    """Shows the words ws of block b until `end`, each one lighting up as it is spoken."""
    st = W(b, ws[0][2])
    id = f"c{len(caps)}"
    caps.append(
        f'<div class="cap clip on-{kind_at(st)}" id="{id}" data-start="{st:.3f}" data-duration="{end - st:.3f}" data-track-index="5"><div>'
        + " ".join(f'<span class="{c}" id="{id}w{k}">{w}</span>' for k, (w, c, _) in enumerate(ws))
        + "</div></div>"
    )
    for k, (_w, _c, ix) in enumerate(ws[1:], 1):
        capjs.append(f'tl.fromTo("#{id}w{k}",{{opacity:.32}},{{opacity:1,duration:.07}},{W(b, ix):.3f});')


def add_captions(b, text):
    groups = caption_groups(b, text)
    ends_at = [W(b, g[0][2]) for g in groups[1:]] + [after(b)]
    for ws, end in zip(groups, ends_at, strict=True):
        add_caption(b, ws, end)


check_scenes()
for name, text in CAPS.items():
    add_captions(name, text)
EXTRA = R / "extra.css"
CSS = (SKILL / "assets/style.css").read_text() + (EXTRA.read_text() if EXTRA.exists() else "")


BACK = {"dark": '<img class="blur" src="assets/blur.jpg">', "full": ""}


def lay(sc):
    i, k, s, e, h, _ = sc
    bg = BACK.get(k, '<div class="arc"></div>')
    t = f'data-start="{s}" data-duration="{e - s:.3f}"'
    p = (bg + h).split("@@")
    out = f'<div class="scene clip {k}" id="{i}" {t} data-track-index="1">{p[0]}</div>\n'
    if len(p) == 3:
        out += p[1] + f'\n<div class="scene clip" id="{i}-top" {t} data-track-index="3">{p[2]}</div>\n'
    return out


body = "".join(lay(x) for x in SC)
js = "\n".join(x[5] for x in SC) + "\n" + "\n".join(capjs)
(
    R / "edit/index.html"
).write_text(f'''<!doctype html><html lang="hi-Latn"><head><meta charset="utf-8"><title>{REEL["title"]}</title><script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script><style>{CSS}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{END}" data-width="1080" data-height="1920">
{body}{"".join(caps)}
<audio id="mix" src="assets/mix.wav" data-start="0" data-duration="{END}" data-track-index="9" data-volume="1"></audio></div>
<script>window.__timelines=window.__timelines||{{}};const tl=gsap.timeline({{paused:true}});
{js}
window.__timelines["main"]=tl;</script></body></html>''')
# ---- the mix
N = int(END * SR)


def mixed(parts):
    """One track of the Reel's length from [(start, samples)]."""
    out = np.zeros(N, np.float32)
    for at, x in parts:
        i = int(at * SR)
        x = x[: N - i]
        out[i : i + len(x)] += x
    return out


def effect(name, db):
    x = load(SOUNDS[name])
    x = x / np.abs(x).max() * 10 ** (db / 20)
    return x[: int(1.5 * SR)] if name == "typing-1" else x


def music():  # off unless reel.json names a file: the owner asked for no music (2026-12-27)
    if not REEL.get("music"):
        return 0
    bed = mixed([(0, load(Path(REEL["music"]).expanduser(), 0, END + 1) * 10 ** (-24 / 20))])
    bed[-int(0.6 * SR) :] *= np.linspace(1, 0, int(0.6 * SR))
    return bed


SOUNDS = {p.stem: p for p in (Path.home() / ".claude/skills/ghost-editor").rglob("*.wav")}
mix = mixed(clips) + mixed([(at, effect(n, db)) for n, at, db in SFX]) + music()
sf.write(R / "raw.wav", np.stack([mix] * 2, 1), SR, subtype="FLOAT")  # floats, so peaks above 0 dB reach loudnorm whole
subprocess.run(
    [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-i",
        str(R / "raw.wav"),
        "-af",
        "loudnorm=I=-14:TP=-1.5:LRA=11",
        "-ar",
        "48000",
        R / "edit/assets/mix.wav",
    ],
    check=True,
)
print("length", END, {k: [round(x, 2) for x in v] for k, v in V.items()})
(R / "scenes.json").write_text(json.dumps([[x[0], x[2], x[3]] for x in SC]))
