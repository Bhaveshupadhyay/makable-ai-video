# The scenes of Reel 02. Every page is a real capture (captures/). W(block, n) is when word n of a block is spoken.
def shots(pre, items):
    """Hard cuts between pages in one window. items: (picture, start, end, y from, y to, scale); y in window pixels."""
    h = j = ""
    for i, (src, a, b, y0, y1, z) in enumerate(items):
        k = f"{pre}-i{i}"
        h += f'<img id="{k}" class="{"on" if i == 0 else ""}" src="assets/{src}.jpg">'
        if i:
            j += f'tl.set("#{k}",{{opacity:1}},{a:.3f});'
            snd("tick-1", a, -26)
        if i < len(items) - 1:
            j += f'tl.set("#{k}",{{opacity:0}},{b:.3f});'
        j += f'tl.fromTo("#{k}",{{y:{y0},scale:{z}}},{{y:{y1},scale:{z},duration:{b - a:.3f},ease:"none"}},{a:.3f});'
    return h, j


def labels(pre, items):
    """Source labels in the window's corner: (text, start, end)."""
    h = j = ""
    for i, (text, a, b) in enumerate(items):
        k = f"{pre}-s{i}"
        h += f'<div class="src {"on" if i == 0 else ""}" id="{k}">{text}</div>'
        if i:
            j += f'tl.set("#{k}",{{opacity:1}},{a:.3f});'
        if i < len(items) - 1:
            j += f'tl.set("#{k}",{{opacity:0}},{b:.3f});'
    return h, j


def window(id, body):
    """The plain window above the head in a split scene."""
    return f'<div class="card site" id="{id}" style="left:40px;top:376px;width:1000px;height:445px">{H}{body}</div>'


def big(title, pill, icon="gh"):
    """The look of the large card that fills a scene without the head."""
    return Look(240, 1100, title, icon, pill, "", 60, 960)


def ring(id, box, at):
    """A red ring round box (x, y, width, height), appearing at a time."""
    x, y, w, h = box
    return (
        f'<div class="ring" id="{id}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"></div>',
        f'tl.fromTo("#{id}",{{opacity:0,scale:1.25}},{{opacity:1,scale:1,duration:.22,ease:"power3.out"}},{at:.3f});',
    )


DEMO = "Demos: UI UX Pro Max"
# 1 hook: apple.com is there and moving from frame one; then the repo's own demos; Antigravity on its own word
s, e = 0, W("I", 15)
c1, c2, ag, c3, c4 = W("I", 4), W("I", 6), W("I", 8), W("I", 11), W("I", 13)
ih, ij = shots(
    "a",
    [
        ("apple", 0, c1, -70, -560, 1),
        ("d-real-estate", c1, c2, -30, -90, 1),
        ("d-travel-tourism", c2, ag, 0, -60, 1),
        ("ag", ag, c3, -40, -420, 1),
        ("d-nft-web3", c3, c4, -20, -80, 1),
        ("d-restaurant-food", c4, e, -20, -80, 1),
    ],
)
lh, lj = labels("a", [("apple.com", 0, c1), (DEMO, c1, ag), ("antigravity.google", ag, c3), (DEMO, c3, e)])
scene(
    "s1",
    "split",
    (s, e),
    (
        '<div class="ttl"><div class="cl">Apple Jaisi Website</div><div class="t2"><span id="ttl2-hl"></span><span class="tx"><g2>Free</g2> Mein Banao</span></div></div>'
        + window("a1", f'<div class="vp">{ih}</div>{lh}')
        + face("intro", s, e, 0),
        ij + lj,
    ),
)
# 2 number one: the repo's own site
s, e = W("I", 15), W("I", 21)
ih, ij = shots("b", [("uupm", s, e, 0, -110, 1)])
lh, lj = labels("b", [("uupm.cc", s, e)])
scene(
    "s2",
    "split",
    (s, e),
    (
        '<div class="num"><small>Repo 1 of 5</small>UI UX Pro Max</div>'
        + window("b1", f'<div class="vp">{ih}</div>{lh}')
        + face("intro", s, e, s),
        ij + lj,
    ),
)
snd("pop-1", W("I", 17), -20)
# 3 "all these websites": the wall of demos, then two of them large
s, e = W("I", 21), V["L2"][0]
m1, m2 = W("I", 25), W("I", 28)
h, jj = card("wall1", s - 0.3, big("UI UX Pro Max", "★ 174k"), "@BODY@")
ih, ij = shots(
    "c", [("wall", s, m1, 0, -420, 1), ("d-real-estate", m1, m2, -20, -330, 1), ("d-pet-grooming", m2, e, 0, -160, 1)]
)
lh, lj = labels("c", [(DEMO, s, e)])
scene("s3", "dark", (s, e), (h.replace("@BODY@", f'<div class="vp hdd">{ih}</div>{lh}'), jj + ij + lj))
# 4 Awesome Design MD: the list, the file on "ready-made", then the three brands on their words
s, e = V["L2"][0], V["L3"][0]
r, a, n, t = W("L2", 8), W("L2", 11), W("L2", 12), W("L2", 14)
h, jj = card("d1", s - 0.3, big("Awesome Design MD", "★ 147k"), "@BODY@")
ih, ij = shots(
    "d",
    [
        ("admd-readme", s, r, 0, -330, 1),
        ("admd-apple", r, a, 0, -180, 1),
        ("gd-apple", a, n, -60, -90, 1),
        ("gd-nike", n, t, -60, -90, 1),
        ("gd-tesla", t, e, -60, -130, 1),
    ],
)
lh, lj = labels(
    "d", [("github.com/VoltAgent/awesome-design-md", s, r), ("Apple DESIGN.md", r, a), ("getdesign.md", a, e)]
)
scene("s4", "light", (s, e), (h.replace("@BODY@", f'<div class="vp hdd">{ih}</div>{lh}'), jj + ij + lj))
snd("ding-1", r, -24)
# 5 React Bits: its own preview videos, then the code to copy
s, e = V["L3"][0], V["L4"][0]
g, c = W("L3", 4), W("L3", 8)
h, jj = card("e1", s - 0.3, big("React Bits", "★ 55k"), "@BODY@")
ih, ij = shots("e", [("rb-code", s, e, 0, -40, 1)])
lh, lj = labels("e", [("reactbits.dev", s, e)])
vids = "".join(
    f'<video id="rb{i}" class="clip vid" muted playsinline src="assets/{f}.mp4" data-start="{x:.3f}" data-duration="{y - x:.3f}" data-track-index="2"></video>'
    for i, (f, x, y) in enumerate([("rb-grid", s, g), ("rb-big", g, c)])
)
scene(
    "s5",
    "dark",
    (s, e),
    (
        h.replace("@BODY@", f'<div class="vp hdd" style="background:#0b0f14">{ih}</div>')
        + "@@"
        + vids
        + "@@"
        + f'<div style="position:absolute;left:60px;top:240px;width:960px;height:1100px">{lh}<div class="bpill" id="e1-c" style="right:40px;bottom:30px;font-size:44px;z-index:9">Copied ✓</div></div>',
        jj + ij + lj + pop("#e1-c", W("L3", 10)),
    ),
)
snd("click-1", W("L3", 9), -18)
snd("pop-1", W("L3", 10), -18)
# 6 GSAP Skills: the repo, then GSAP's own scroll page, scrolling
s, e = V["L4"][0], V["L5"][0]
g = W("L4", 4)
h, jj = card("f1", s - 0.3, big("GSAP Skills", "★ 20k"), "@BODY@")
ih, ij = shots("f", [("gsap-gh", s, e, 0, -160, 1)])
scene(
    "s6",
    "light",
    (s, e),
    (
        h.replace("@BODY@", f'<div class="vp hdd">{ih}</div>')
        + f'@@<video id="gs" class="clip vid" muted playsinline src="assets/gsap.mp4" data-start="{g:.3f}" data-duration="{e - g:.3f}" data-track-index="2"></video>@@'
        + '<div style="position:absolute;left:60px;top:240px;width:960px;height:1100px"><div class="src" id="f-l">gsap.com/scroll</div></div>',
        jj + ij + f'tl.set("#f-l",{{opacity:1}},{g:.3f});',
    ),
)
snd("tick-1", g, -24)
# 7 Impeccable: its home page, the mistakes it marks, then its list of them
s, e = V["L5"][0], V["T"][0]
a, b = W("L5", 5), W("L5", 8)
h, jj = card("g1", s - 0.3, big("Impeccable", "★ 132k"), "@BODY@")
ih, ij = shots("g", [("impeccable", s, a, 0, -60, 1), ("imp-zoom", a, b, 0, 0, 1), ("slop", b, e, -150, -620, 1)])
lh, lj = labels("g", [("impeccable.style", s, e)])
scene("s7", "dark", (s, e), (h.replace("@BODY@", f'<div class="vp hdd">{ih}</div>{lh}'), jj + ij + lj))
snd("tech-ui-error", a, -26)
# 8 the honest limit, on Antigravity's own pricing page
s, e = V["T"][0], V["E1"][0]
h, jj = card("h2", s - 0.3, big("Antigravity", "free plan", ""), "@BODY@")
wk = W("T", 5) - 0.1  # the plan's price first, then the page moves down to its weekly quota
ih, ij = shots("h", [("ag-zoom", s, wk, 0, 0, 1), ("ag-zoom", wk, e, -420, -420, 1)])
r1, j1 = ring("h-r1", (82, 268, 240, 96), W("T", 1))
j1 += f'tl.set("#h-r1",{{autoAlpha:0}},{wk:.3f});'
r2, j2 = ring("h-r2", (90, 742, 740, 90), W("T", 5))
lh, lj = labels("h", [("antigravity.google/pricing", s, e)])
scene(
    "s8", "light", (s, e), (h.replace("@BODY@", f'<div class="vp hdd">{ih}{r1}{r2}</div>{lh}'), jj + ij + lj + j1 + j2)
)
snd("pop-1", W("T", 1), -20)
snd("pop-1", W("T", 5), -20)
# 9-10 the ending
comment("E1", (2, 7, 9), "repo", "shipwithbhavesh")
k = SC[-1]
SC[-1] = (
    *k[:4],
    k[4].replace("Guide chahiye? Comment karo", "Paanchon links chahiye?").replace("Setup guide", "5 repo links"),
    k[5],
)
follow("E2", 4, "@shipwithbhavesh", "Helping you build smarter with AI<br>AI tools • Programming • Workflows")
# the ask, on screen from about 10 s to the end
caps.append(
    f'<div class="ask clip" id="ask" data-start="{V["L2"][0]:.3f}" data-duration="{END - V["L2"][0]:.3f}" data-track-index="6"><span>Comment: <b>repo</b></span></div>'
)
