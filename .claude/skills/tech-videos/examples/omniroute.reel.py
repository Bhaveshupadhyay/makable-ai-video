# The scenes of this Reel, drawn with build.py's functions. W(block, n) is when word n of a block is spoken.
# 1 hook: typing, then the limit banner
s, e = 0, W("I", 8)
ty, j = typed(
    "a1l",
    [
        "<u>// claude &gt; build my website</u>",
        "<r>import</r> { useState } <r>from</r> <g>'react'</g>",
        "<r>export default function</r> <p>App</p>() {",
        "&nbsp;&nbsp;<r>const</r> [site, setSite] = useState()",
        "&nbsp;&nbsp;<r>return</r> &lt;<p>Homepage</p> /&gt;",
    ],
    0.15,
    W("I", 6),
)
h, jj = card(
    "a1",
    404,
    440,
    "Claude Code",
    "claude",
    "Pro plan",
    f'<div class="code">{ty}</div><div class="err" id="a1-err"><i>!</i>Usage limit reached</div>',
    -0.2,
    0,
    j
    + f'tl.fromTo("#a1-err",{{y:140,opacity:0}},{{y:0,opacity:1,duration:.25,ease:"back.out(1.6)"}},{W("I", 6):.3f});tl.fromTo("#ttl2-hl",{{scaleX:0}},{{scaleX:1,duration:.3,ease:"power2.out"}},{W("I", 2):.3f});',
)
jj = jj.replace('"#a1",{opacity:0,scale:.7}', '"#a1",{opacity:1,scale:.86}').replace(
    '"#a1-cur",{opacity:0', '"#a1-cur",{opacity:1'
)
scene(
    "s1",
    "split",
    s,
    e,
    f'<div class="ttl"><div class="cl">Claude Code</div><div class="t2"><span id="ttl2-hl"></span><span class="tx">Ab <g2>Nahi</g2> Rukega</span></div></div>{h}{face("intro", s, e, 0)}',
    jj,
)
snd("typing-1", 0.1, -22)
snd("tech-ui-error", W("I", 6), -15)
# 2 zero -> running again
s, e = W("I", 8), W("I", 14)
n = W("I", 12)
h, jj = card(
    "a2",
    230,
    1050,
    "Claude Code",
    "claude",
    "auto-switch",
    """<div class="code dim"><div class="ln"><r>export default function</r> <p>App</p>() {</div><div class="ln">&nbsp;&nbsp;<r>const</r> [site, setSite] = useState()</div></div>
<div class="err st" id="a2-err"><i>!</i>Usage limit reached<s id="a2-st"></s></div><div class="lab" style="top:520px" id="a2-l1">tokens left</div><div class="lab" style="top:520px;color:#4c9bff" id="a2-l2">free model ON</div><div class="bar" style="top:570px"><b id="a2-bar"></b></div>
<div class="big red" id="a2-0">0</div><div class="big blue" id="a2-1">चालू</div><div class="wpill" id="a2-p" style="left:264px;top:890px">→ next free model</div>""".replace(
        "चालू", "ON"
    ),
    s,
    1,
    f'tl.to("#a2-l1",{{opacity:0,duration:.1}},{n:.3f});tl.fromTo("#a2-l2",{{opacity:0}},{{opacity:1,duration:.1}},{n:.3f});tl.fromTo("#a2-bar",{{scaleX:.02,backgroundColor:"#d9302c"}},{{scaleX:1,backgroundColor:"#1f7cf2",duration:.4,ease:"power3.out"}},{n:.3f});tl.fromTo("#a2-st",{{scaleX:0}},{{scaleX:1,duration:.22}},{n:.3f});tl.fromTo("#a2-0",{{opacity:1,scale:1}},{{opacity:0,scale:.4,duration:.16}},{n:.3f});{pop("#a2-1", n + 0.1)}{pop("#a2-p", n + 0.35)}',
)
scene("s2", "dark", s, e, h, jj)
snd("tech-ui-confirm", n, -17)
# 3 the GitHub tool
s, e = W("I", 14), W("I", 22)
g = W("I", 15)
h, jj = card(
    "a3",
    250,
    560,
    "GitHub",
    "gh",
    "open source",
    '<div class="row" id="a3-r"><img src="assets/omniroute.png"><div><b>OmniRoute</b><small>cheaper-inference / OmniRoute</small></div></div><div class="chips"><span id="a3-c1">★ 96.9k stars</span><span id="a3-c2" class="bl">₹0 · free tool</span></div>',
    s,
    0,
    f'tl.fromTo("#a3-r",{{x:-60,opacity:0}},{{x:0,opacity:1,duration:.3,ease:"power3.out"}},{g:.3f});{pop("#a3-c1", W("I", 16))}{pop("#a3-c2", W("I", 18))}',
)
scene("s3", "split", s, e, h + face("intro", s, e, s), jj)
snd("pop-1", g, -15)
snd("pop-1", W("I", 18), -15)
# 4 the switch
s, e = W("I", 22), V["L1"][0]
m = [("claude", "Claude"), ("gemini", "Gemini"), ("groq", "Groq"), ("cohere", "Cohere"), ("nvidia", "NVIDIA")]
rows = "".join(
    f'<div class="prow" id="a4-{i}"><span class="ic2"><img src="assets/providers/{a}.svg"></span><b>{b}</b><em id="a4-{i}t">{"active" if i == 0 else "free"}</em></div>'
    for i, (a, b) in enumerate(m)
)
h, jj = card(
    "a4",
    230,
    1050,
    "OmniRoute",
    "omni",
    "fallback",
    f'<div class="rows">{rows}<div id="a4-sel"></div><div class="rtag" id="a4-lim">limit khatam</div></div>',
    s,
    1,
    f'{pop("#a4-lim", W("I", 24))}tl.to("#a4-0",{{opacity:.38,duration:.2}},{W("I", 24):.3f});tl.fromTo("#a4-sel",{{y:0,borderColor:"#d9302c"}},{{y:168,borderColor:"#1f7cf2",duration:.3,ease:"back.out(1.5)"}},{W("I", 27):.3f});tl.to("#a4-1t",{{backgroundColor:"#1f7cf2",color:"#fff",duration:.15}},{W("I", 27) + 0.2:.3f});',
)
scene("s4", "dark", s, e, h, jj)
snd("tech-ui-error", W("I", 24), -18)
snd("click-1", W("I", 27), -12)
# 5 the real GitHub page
s, e = V["L1"][0], W("L1", 6)
nm = W("L1", 3)
h, jj = card(
    "b1",
    230,
    1050,
    "cheaper-inference/OmniRoute",
    "gh",
    "★ 96.9k",
    '<div class="shot"><img id="b1-img" src="assets/github.png"></div><div class="ntag" id="b1-n"><img src="assets/omniroute.png">OmniRoute</div>',
    s,
    0,
    f'tl.fromTo("#b1-img",{{y:0,scale:1.0}},{{y:-150,scale:1.12,duration:{e - s:.2f},ease:"power1.inOut"}},{s:.3f});{pop("#b1-n", nm)}',
)
scene("s5", "light", s, e, h, jj)
snd("pop-1", nm, -13)
# 6 78 free
s, e = W("L1", 6), V["L2"][0]
P = [
    "gemini",
    "groq",
    "cloudflare",
    "openrouter",
    "cohere",
    "sambanova",
    "nvidia",
    "pollinations",
    "zhipu",
    "tencent",
    "baidu",
    "morph",
]
c = W("L1", 8)
grid = "".join(f'<span class="lg" id="b2-{i}"><img src="assets/providers/{p}.svg"></span>' for i, p in enumerate(P))
h, jj = card(
    "b2",
    230,
    1050,
    "OmniRoute",
    "omni",
    "1 endpoint",
    f'<div class="cnt"><span id="b2-n">0</span></div><div class="cntl">companies with free access</div><div class="grid" id="b2-g">{grid}</div>',
    s,
    1,
    f'var o={{v:0}};tl.fromTo(o,{{v:0}},{{v:78,duration:.8,ease:"power2.out",onUpdate:function(){{document.getElementById("b2-n").textContent=Math.round(o.v)}}}},{s:.3f});'
    + "".join(
        f'tl.fromTo("#b2-{i}",{{opacity:0,scale:.4}},{{opacity:1,scale:1,duration:.22,ease:"back.out(2)"}},{s + 0.25 + i * 0.07:.3f});'
        for i in range(len(P))
    )
    + f'tl.to("#b2-g",{{scale:.94,duration:.18,yoyo:true,repeat:1}},{W("L1", 14):.3f});',
)
scene("s6", "dark", s, e, h, jj)
snd("tick-1", s + 0.25, -16)
snd("tick-1", s + 0.5, -16)
snd("tick-1", s + 0.75, -16)
snd("ding-1", W("L1", 14), -19)
# 7 one runs out, the next starts
s, e = V["L2"][0], V["L3"][0]
k = W("L2", 3)
d = W("L2", 6)
h, jj = card(
    "c1",
    230,
    1050,
    "OmniRoute",
    "omni",
    "automatic",
    """<div class="meter" style="top:170px"><span class="ic2"><img src="assets/providers/gemini.svg"></span><b>Gemini</b><em id="c1-a">free</em><div class="bar"><b id="c1-ba"></b></div></div>
<div class="meter" style="top:470px" id="c1-m2"><span class="ic2"><img src="assets/providers/groq.svg"></span><b>Groq</b><em id="c1-b">waiting</em><em id="c1-on" style="background:#1f7cf2;color:#fff">ON</em><div class="bar"><b id="c1-bb"></b></div></div>
<div class="rtag" id="c1-r" style="top:185px;right:60px">limit khatam</div><div class="wpill" id="c1-p" style="left:270px;top:820px">↻ fully automatic</div>""",
    s,
    0,
    f'tl.fromTo("#c1-ba",{{scaleX:.8,backgroundColor:"#1f7cf2"}},{{scaleX:.02,backgroundColor:"#d9302c",duration:{max(0.3, k - s - 0.1):.2f},ease:"power1.in"}},{s + 0.15:.3f});{pop("#c1-r", k)}tl.set("#c1-a",{{opacity:0}},{k:.3f});tl.fromTo("#c1-m2",{{opacity:.35}},{{opacity:1,duration:.2}},{d:.3f});tl.fromTo("#c1-bb",{{scaleX:.02}},{{scaleX:1,duration:.45,ease:"power3.out"}},{d:.3f});tl.set("#c1-b",{{opacity:0}},{d:.3f});{pop("#c1-on", d)}{pop("#c1-p", W("L2", 5))}',
)
scene("s7", "light", s, e, h, jj)
snd("tech-ui-error", k, -18)
snd("tech-ui-confirm", d, -25)
# 8 shorter prompt
s, e = V["L3"][0], V["L4"][0]
q = W("L3", 6)
z = W("L3", 8)
wl = [92, 78, 96, 64, 88, 70]
h, jj = card(
    "d1",
    230,
    1050,
    "Prompt",
    "omni",
    "compression",
    '<div class="para">'
    + "".join(f'<i id="d1-{i}" style="width:{w}%"></i>' for i, w in enumerate(wl))
    + '</div><div class="lab" style="top:560px">normal</div><div class="bar" style="top:610px"><b style="background:#7a828d"></b></div><div class="lab" style="top:690px">OmniRoute ke saath</div><div class="bar" style="top:740px"><b id="d1-b"></b></div><div class="bpill" id="d1-p">tokens saved</div>',
    s,
    1,
    "".join(
        f'tl.to("#d1-{i}",{{scaleX:{0.55 if i % 2 == 0 else 0},opacity:{1 if i % 2 == 0 else 0},duration:.35,ease:"power3.inOut"}},{q + i * 0.03:.3f});'
        for i in range(6)
    )
    + f'tl.fromTo("#d1-b",{{scaleX:1}},{{scaleX:.42,duration:.6,ease:"power3.inOut"}},{q:.3f});{pop("#d1-p", z)}',
)
scene("s8", "dark", s, e, h, jj)
snd("tech-ui-confirm", z, -18)
# 9 three steps
s, e = V["L4"][0], V["V"][0]
a, b, c = W("L4", 3), W("L4", 5), W("L4", 11)


def step(n, t, code, at):
    return (
        f'<div class="stp" id="e1-{n}" style="top:{120 + (n - 1) * 300}px"><span>{n}</span><div><b>{t}</b><code id="e1-{n}c">{code}</code></div><i id="e1-{n}k">✓</i></div>',
        f'tl.fromTo("#e1-{n}",{{opacity:0,x:-70}},{{opacity:1,x:0,duration:.3,ease:"power3.out"}},{at:.3f});tl.fromTo("#e1-{n}c",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:.5,ease:"steps(24)"}},{at + 0.1:.3f});{pop(f"#e1-{n}k", at + 0.65)}',
    )


S = [
    step(1, "Install karo", "npm install -g omniroute", a),
    step(2, "Free keys add karo", "localhost:20128", b),
    step(3, "Claude Code connect karo", "omniroute configure claude", c),
]
h, jj = card("e1", 230, 1050, "Terminal", "omni", "3 steps", "".join(x[0] for x in S), s, 0, "".join(x[1] for x in S))
scene("s9", "light", s, e, h, jj)
[snd("pop-1", x, -14) for x in (a, b, c)]
# 10 the truth, full frame, then beside a card
s, e = V["V"][0], W("V", 5)
scene(
    "s10",
    "full",
    s,
    e,
    f'@@<video id="vf" class="clip" muted playsinline src="assets/verdict.mp4" data-start="{s:.3f}" data-duration="{e - s:.3f}" data-track-index="2"></video>@@<div class="shade"></div><div class="truth" id="tr"><em>Ek</em> <b>SACH</b></div>',
    f'tl.fromTo("#vf",{{scale:1.03}},{{scale:1.1,duration:{e - s:.2f}}},{s:.3f});{pop("#tr", W("V", 2))}',
)
snd("impact-1", W("V", 2), -20)
s, e = W("V", 5), W("V", 14)
h, jj = card(
    "f1",
    250,
    560,
    "Sach",
    "claude",
    "no jhooth",
    '<div class="two" style="top:130px"><span class="ic2"><img src="assets/providers/claude.svg"></span><b>Original Claude</b><em class="no" id="f1-a">✕ nahi</em></div><div class="two" style="top:320px" id="f1-r"><span class="ic2"><img src="assets/omniroute.png"></span><b>Doosre free models</b><em class="ok" id="f1-b">✓</em></div>',
    s,
    0,
    f'{pop("#f1-a", W("V", 8))}tl.fromTo("#f1-r",{{opacity:0,x:-60}},{{opacity:1,x:0,duration:.3,ease:"power3.out"}},{W("V", 10):.3f});{pop("#f1-b", W("V", 12))}',
)
scene("s11", "split", s, e, h + face("verdict", s, e, s - V["V"][0]), jj)
snd("tech-ui-error", W("V", 8), -18)
snd("pop-1", W("V", 12), -14)
s, e = W("V", 14), V["L5"][0]
h, jj = card(
    "g1",
    250,
    560,
    "Kaunsa task, kisse?",
    "omni",
    "tip",
    '<div class="two" style="top:130px" id="g1-1"><b>Small tasks</b><em class="ok">Free models</em></div><div class="two" style="top:320px" id="g1-2"><b>Difficult tasks</b><em class="cla">Claude</em></div>',
    s,
    0,
    f'tl.fromTo("#g1-1",{{opacity:0,x:-60}},{{opacity:1,x:0,duration:.3,ease:"power3.out"}},{W("V", 15):.3f});tl.fromTo("#g1-2",{{opacity:0,x:-60}},{{opacity:1,x:0,duration:.3,ease:"power3.out"}},{W("V", 20):.3f});',
)
scene("s12", "split", s, e, h + face("verdict", s, e, s - V["V"][0]), jj)
snd("pop-1", W("V", 15), -14)
snd("pop-1", W("V", 20), -14)
# 13-15 the ending
guide(
    "L5",
    2,
    6,
    "Claude Code<br>+ OmniRoute",
    ["npm install -g omniroute", "omniroute", "omniroute configure claude"],
    ["Install", "Free keys", "Claude Code"],
    "omni",
)
comment("L6", 3, 8, 10, "tool", "shipwithbhavesh")
follow("L7", 6, "@shipwithbhavesh", "Helping you build smarter with AI<br>AI tools • Programming • Workflows")
