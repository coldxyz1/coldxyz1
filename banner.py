"""Overcharge: an animated profile banner drawn from the contribution calendar.

    python banner.py --user coldxyz1 --out dist      (needs GITHUB_TOKEN)
    python banner.py --data days.json --out dist     ([["2026-01-28", 4, 2], ...])

Every active day is a spark. They leave the calendar, charge the storm rider until the city blacks out,
and when she lets go they all fly home. One loop is 16.8 seconds.
"""
import argparse, base64, datetime as dt, io, json, math, os, random, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
ART = HERE / "art"
HERO = json.loads((ART / "hero.json").read_text())
GLYPHS = json.loads((ART / "glyphs.json").read_text())
SMALL = ImageFont.truetype(str(HERE / "fonts/tiny5.ttf"), 8)
MEDIUM = ImageFont.truetype(str(HERE / "fonts/tiny5.ttf"), 16)

FPS = 30
PLAY = ["idle", "idle", "enter", "a", "a", "a", "ramp", "b", "b", "burst", "power", "power", "power", "power", "recover", "idle"]
FRAMES = sum(HERO[s]["n"] for s in PLAY)
L = FRAMES / FPS
START = {}
_t = 0
for _s in PLAY:
    START.setdefault(_s, _t / FPS)
    _t += HERO[_s]["n"]
CHARGE, BOOM, LAND = START["enter"], START["burst"] + 8 / FPS, START["recover"] + 22 / FPS
HOME = BOOM + 1.5

FW, H = 1088, 608
CX, CY, TOP = 18, 20, 72
CYAN, CORAL, GOLD = "#7ff0ff", "#ff8a7a", "#ffd27a"


# ---------------------------------------------------------------- data

def fetch(user):
    query = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
      weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": {"u": user}}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "overcharge"})
    body = json.load(urllib.request.urlopen(req, timeout=30))
    if body.get("errors"):
        raise SystemExit(body["errors"])
    levels = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
    cal = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return [[d["date"], d["contributionCount"], levels.index(d["contributionLevel"])]
            for w in cal["weeks"] for d in w["contributionDays"]]


def streaks(days):
    best = run = 0
    for _, count, _ in days:
        run = run + 1 if count else 0
        best = max(best, run)
    tail = days if days[-1][1] else days[:-1]           # today may still be empty
    now = 0
    for _, count, _ in reversed(tail):
        if not count:
            break
        now += 1
    return now, best


def weeks_of(days):
    weeks = []
    for d, count, level in days:
        date = dt.date.fromisoformat(d)
        row = (date.weekday() + 1) % 7
        if row == 0 or not weeks:
            weeks.append({})
        weeks[-1][row] = (date, count, level)
    return weeks


# ---------------------------------------------------------------- helpers

def uri(im):
    if isinstance(im, str):
        return "data:image/webp;base64," + base64.b64encode((ART / im).read_bytes()).decode()
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def pic(im, x, y, w, h, extra=""):
    return f'<image x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" preserveAspectRatio="none" href="{uri(im)}" {extra}/>'


def kf(name, steps):
    """steps: (seconds, css[, easing towards the next step])"""
    out = []
    for t, css, *e in sorted(steps, key=lambda s: s[0]):
        out.append(f"{max(0, min(100, t / L * 100)):.3f}%{{{css}{';animation-timing-function:' + e[0] if e else ''}}}")
    return f"@keyframes {name}{{{''.join(out)}}}"


OUT, IN, IO = "cubic-bezier(.16,.8,.3,1)", "cubic-bezier(.6,0,.9,.4)", "cubic-bezier(.45,0,.55,1)"


def text(s, x, y, size, fill, weight="b", anchor="s", track=0, extra=""):
    """Lettering as outlines, so it looks the same everywhere."""
    font, k = GLYPHS[weight], size / 1000
    width = sum(font[c][0] * k + track for c in s) - track
    x -= {"s": 0, "m": width / 2, "e": width}[anchor]
    d = ""
    for c in s:
        if font[c][1]:
            d += f'<path transform="translate({x:.2f} {y:g}) scale({k:g})" d="{font[c][1]}"/>'
        x += font[c][0] * k + track
    return f'<g fill="{fill}" {extra}>{d}</g>'


def text_width(s, size, weight="b", track=0):
    return sum(GLYPHS[weight][c][0] * size / 1000 + track for c in s) - track


def jag(x0, y0, x1, y1, r, amp, step):
    n = max(3, int(math.hypot(x1 - x0, y1 - y0) / step))
    nx, ny = (y1 - y0), -(x1 - x0)
    q = math.hypot(nx, ny) or 1
    pts = [(x0, y0)]
    for i in range(1, n):
        o = r.uniform(-amp, amp)
        pts.append((x0 + (x1 - x0) * i / n + nx / q * o, y0 + (y1 - y0) * i / n + ny / q * o))
    return "M" + "L".join(f"{a:.0f} {b:.0f}" for a, b in pts + [(x1, y1)])


SPARK = {1: ["..c..", ".cwc.", "cwwwc", ".cwc.", "..c.."],
         2: ["...c...", "...c...", "..cwc..", "ccwwwcc", "..cwc..", "...c...", "...c..."],
         3: ["....c....", "....c....", "..c.w.c..", "...www...", "ccwwwwwcc", "...www...", "..c.w.c..", "....c....", "....c...."],
         4: [".....c.....", ".....c.....", "..p..w..p..", "...pwwwp...", "....www....", "ccwwwwwwwcc", "....www....", "...pwwwp...", "..p..w..p..", ".....c.....", ".....c....."]}


def pixels(rows, colours):
    n = len(rows)
    out = "".join(f'<path fill="{c}" d="' + "".join(f"M{x} {y}h1v1h-1z" for y, r in enumerate(rows) for x, k in enumerate(r) if k == key) + '"/>'
                  for key, c in colours.items())
    return f'<g transform="scale(2) translate({-n / 2:g} {-n / 2:g})" shape-rendering="crispEdges">{out}</g>'


# ---------------------------------------------------------------- the scene

def svg(days, user, mobile=False):
    W, off = (544, 544) if mobile else (FW, 0)
    rnd = random.Random(7)
    total = sum(c for _, c, _ in days)
    now, best = streaks(days)
    weeks = weeks_of(days)[-26:] if mobile else weeks_of(days)[-53:]
    left = (W - len(weeks) * CX) // 2 + 1
    lit = sorted((d, left + x * CX + 7, TOP + r * CY + 9, c, max(1, l))
                 for x, w in enumerate(weeks) for r, (d, c, l) in w.items() if c)
    n = len(lit)
    hx, hy = 744 - off, 577                              # where she stands
    cx, cy = hx, hy - 150                                # where the charge goes in
    fly = .95
    first, last = CHARGE + .1, BOOM - .75 - fly          # first and last take-off
    wait = [(last - first) * (i / max(1, n - 1)) ** .85 for i in range(n)]
    css, out = [], []
    add = out.append
    busy = n > 90

    # --- timing -------------------------------------------------------------
    shake = [(0, "transform:none"), (CHARGE, "transform:none", IO)]
    t = CHARGE + 1.2
    while t < BOOM - .05:                                # a tremor that grows with the charge
        p = (t - CHARGE - 1.2) / (BOOM - CHARGE - 1.2)
        a = .3 + 2.0 * p ** 2
        shake.append((t, f"transform:translate({a * math.sin(t * 41):.2f}px,{a * .7 * math.sin(t * 53 + 1):.2f}px)", "ease-in-out"))
        t += .055
    t = BOOM
    while t < BOOM + 1.7:                                # and one hit that rings out
        a = 11 * math.exp(-(t - BOOM) * 3.1)
        shake.append((t, f"transform:translate({a * math.sin((t - BOOM) * 46):.2f}px,{a * math.cos((t - BOOM) * 39):.2f}px)", "ease-in-out"))
        t += .035
    shake += [(BOOM + 1.75, "transform:none"), (L, "transform:none")]
    B = BOOM
    css += [
        kf("cam", [(0, "transform:scale(1)"), (CHARGE, "transform:scale(1)", IO), (B - .3, "transform:scale(1.085)", IN), (B, "transform:scale(1.105)", OUT), (B + .55, "transform:scale(1.012)", IO), (B + 3, "transform:scale(1.03)", IO), (LAND + 1.2, "transform:scale(1)"), (L, "transform:scale(1)")]),
        kf("shake", shake),
        kf("wave", [(0, "transform:scale(0);opacity:0"), (LAND - .5, "transform:scale(0);opacity:0"), (LAND - .45, "transform:scale(0);opacity:.75", "cubic-bezier(.3,0,.4,1)"), (LAND + 1.7, "transform:scale(1);opacity:0"), (L, "transform:scale(0);opacity:0")]),
        kf("rain", [(0, "opacity:1"), (CHARGE + 1, "opacity:1", IO), (CHARGE + 2.8, "opacity:0"), (LAND + .3, "opacity:0", IO), (L - .1, "opacity:1"), (L, "opacity:1")]),
        kf("drops", [(0, "opacity:0;transform:translateY(20px)"), (CHARGE + 1.2, "opacity:0;transform:translateY(20px)", "ease-in-out"), (CHARGE + 2.8, "opacity:1;transform:translateY(0)", "cubic-bezier(.4,0,.8,.6)"), (B - .02, "opacity:1;transform:translateY(-46px)", OUT), (B + .8, "opacity:0;transform:translateY(-560px)"), (L, "opacity:0;transform:translateY(20px)")]),
        kf("aura", [(0, "opacity:0;transform:scale(.62,.3)"), (CHARGE + .2, "opacity:0;transform:scale(.62,.3)", IO), (CHARGE + 1.3, "opacity:.7;transform:scale(.86,.62)", IO), (START["ramp"], "opacity:.8;transform:scale(.9,.7)", IO), (START["b"], "opacity:1;transform:scale(1,.98)", IO), (B - .28, "opacity:1;transform:scale(1.05,1.02)", IN),
                    (B - .02, "opacity:1;transform:scale(.7,.72)", OUT), (B + .28, "opacity:1;transform:scale(1.62,1.34)", IO), (B + 1.1, "opacity:1;transform:scale(1.28,1.16)", IO), (B + 2.4, "opacity:1;transform:scale(1.34,1.2)", IO), (LAND - .9, "opacity:.9;transform:scale(1.26,1.12)", IO), (LAND + .3, "opacity:0;transform:scale(1.5,.4)"), (L, "opacity:0;transform:scale(.62,.3)")]),
        kf("halo", [(0, "opacity:0;transform:scale(.4)"), (CHARGE, "opacity:0;transform:scale(.4)", IO), (B - .3, "opacity:.85;transform:scale(1)", IN), (B, "opacity:1;transform:scale(.8)", OUT), (B + .35, "opacity:1;transform:scale(2.1)", IO), (B + 1.6, "opacity:.8;transform:scale(1.3)", IO), (LAND, "opacity:.35;transform:scale(1)", IO), (LAND + 1, "opacity:0;transform:scale(.6)"), (L, "opacity:0;transform:scale(.4)")]),
        kf("flash", [(0, "opacity:0"), (B - .05, "opacity:0", OUT), (B + .05, "opacity:.55", "cubic-bezier(.1,.6,.4,1)"), (B + 1.1, "opacity:0"), (L, "opacity:0")]),
        kf("beam", [(0, "transform:scale(0,1);opacity:0"), (B - .04, "transform:scale(0,1);opacity:0"), (B - .03, "transform:scale(.02,1);opacity:1", OUT), (B + .2, "transform:scale(1.35,1);opacity:1", IO), (B + .5, "transform:scale(.92,1);opacity:1", IO), (B + .85, "transform:scale(1.04,1);opacity:1", IO), (B + 1.5, "transform:scale(.8,1);opacity:.95", IN), (B + 2.3, "transform:scale(0,1);opacity:0"), (L, "transform:scale(0,1);opacity:0")]),
        kf("shock", [(0, "transform:scale(0);opacity:0"), (B - .01, "transform:scale(0);opacity:0"), (B, "transform:scale(.04);opacity:1", "cubic-bezier(.08,.75,.25,1)"), (B + 1.7, "transform:scale(1);opacity:0"), (L, "transform:scale(0);opacity:0")]),
        kf("land", [(0, "transform:scale(0);opacity:0"), (LAND + .02, "transform:scale(0);opacity:0"), (LAND + .03, "transform:scale(.1);opacity:.9", OUT), (LAND + 1.1, "transform:scale(1);opacity:0"), (L, "transform:scale(0);opacity:0")]),
        kf("sky", [(0, "transform:scale(0);opacity:0"), (B + .08, "transform:scale(.02);opacity:0"), (B + .12, "transform:scale(.05);opacity:1", "cubic-bezier(.12,.75,.25,1)"), (B + 1.9, "transform:scale(1);opacity:1", "linear"), (LAND - .2, "transform:scale(1.05);opacity:1", IO), (LAND + 1.9, "transform:scale(1.14);opacity:0"), (L, "transform:scale(0);opacity:0")]),
        kf("hover", [(0, "transform:none"), (B, "transform:none", OUT), (B + .45, "transform:translateY(-27px)", IO), (B + 1.25, "transform:translateY(-17px)", IO), (B + 2.1, "transform:translateY(-24px)", IO), (LAND - .75, "transform:translateY(-18px)", "cubic-bezier(.5,0,.85,.5)"), (LAND, "transform:none"), (L, "transform:none")]),
        kf("shade", [(0, "transform:none;opacity:.6"), (B, "transform:none;opacity:.6", OUT), (B + .45, "transform:scale(.72);opacity:.35", IO), (LAND - .6, "transform:scale(.78);opacity:.38", IN), (LAND, "transform:none;opacity:.6"), (L, "transform:none;opacity:.6")]),
        kf("power", [(0, "opacity:0"), (CHARGE + .5, "opacity:0", IO), (START["ramp"], "opacity:.55", IO), (START["b"] + .3, "opacity:1"), (LAND - .8, "opacity:1", IO), (LAND + .1, "opacity:0"), (L, "opacity:0")]),
        # one spark: swells, leaves as a comet, comes home as another
        kf("orb", [(0, "transform:none;opacity:1"), (first - .28, "transform:none;opacity:1", IO), (first - .02, "transform:scale(1.9);opacity:1", IN), (first + .16, "transform:scale(0);opacity:0"), (HOME + .72, "transform:scale(0);opacity:0"), (HOME + .74, "transform:scale(.3);opacity:1", OUT), (HOME + .98, "transform:scale(1.9);opacity:1", IO), (HOME + 1.3, "transform:scale(.88);opacity:1", IO), (HOME + 1.6, "transform:none;opacity:1"), (L, "transform:none;opacity:1")]),
        kf("socket", [(0, "opacity:0"), (first, "opacity:0"), (first + .3, "opacity:.9"), (HOME + .8, "opacity:.9"), (HOME + 1, "opacity:0"), (L, "opacity:0")]),
        kf("comet", [(0, "stroke-dashoffset:var(--a);opacity:0"), (first - .01, "stroke-dashoffset:var(--a);opacity:0"), (first, "stroke-dashoffset:var(--a);opacity:1", "cubic-bezier(.5,.05,.75,.55)"), (first + fly, "stroke-dashoffset:calc(var(--a) - 100px);opacity:1", "linear"), (first + fly + .16, "stroke-dashoffset:-101px;opacity:1"), (first + fly + .17, "stroke-dashoffset:-101px;opacity:0"), (L, "stroke-dashoffset:-101px;opacity:0")]),
        kf("back", [(0, "stroke-dashoffset:-101px;opacity:0"), (HOME - .01, "stroke-dashoffset:-101px;opacity:0"), (HOME, "stroke-dashoffset:-101px;opacity:1", "cubic-bezier(.2,.5,.4,1)"), (HOME + .82, "stroke-dashoffset:0px;opacity:1", "linear"), (HOME + .98, "stroke-dashoffset:var(--a);opacity:1"), (HOME + .99, "stroke-dashoffset:var(--a);opacity:0"), (L, "stroke-dashoffset:var(--a);opacity:0")]),
        kf("hit", [(0, "transform:scale(0);opacity:0"), (first + fly - .02, "transform:scale(.1);opacity:0"), (first + fly, "transform:scale(.15);opacity:.9", OUT), (first + fly + .6, "transform:scale(1);opacity:0"), (L, "transform:scale(0);opacity:0")]),
        kf("chip", [(0, "transform:none;opacity:0"), (CHARGE + .9, "transform:none;opacity:0"), (CHARGE + 1, "transform:none;opacity:1", "cubic-bezier(.4,0,.6,1)"), (START["b"], "transform:translateY(calc(var(--h) * .6)) rotate(calc(var(--r) * .5));opacity:1", "ease-in-out"), (B - .02, "transform:translateY(var(--h)) rotate(var(--r));opacity:1", OUT), (B + 1, "transform:translate(var(--bx),var(--by)) rotate(calc(var(--r) * 4));opacity:0"), (L, "transform:none;opacity:0")]),
        "@keyframes fall{to{transform:translate(-30px,152px)}}@keyframes up{0%{transform:translateY(40px) scaleY(.3);opacity:0}25%{opacity:1}100%{transform:translateY(-330px) scaleY(1.5);opacity:0}}",
        "@keyframes flow{to{transform:translateY(-160px)}}@keyframes tw{0%,100%{opacity:.25}50%{opacity:1}}@keyframes beat{0%,100%{transform:scale(.93)}50%{transform:scale(1.07)}}",
        "@keyframes drip{0%{transform:scale(0);opacity:.9}100%{transform:scale(1);opacity:0}}@keyframes puddle{0%{transform:scale(.15);opacity:0}20%{opacity:.9}100%{transform:scale(1);opacity:0}}",
        "@keyframes zap{0%{opacity:0}2%{opacity:1}7%{opacity:.35}9%{opacity:1}24%,100%{opacity:0}}@keyframes cloud{to{transform:translateX(-1088px)}}",
        f".cam{{transform-origin:{cx}px {cy + 40}px;animation:cam {L}s infinite}}.shake{{animation:shake {L}s infinite}}.wv{{opacity:0;transform-origin:{hx}px 420px;animation:wave {L}s infinite}}",
        f".rain{{animation:rain {L}s infinite}}.drops{{opacity:0;animation:drops {L}s infinite}}.f1{{animation:fall .42s linear infinite}}.f2{{animation:fall .6s linear infinite}}.f3{{animation:fall .85s linear infinite}}",
        f".aura{{opacity:0;transform-origin:{hx}px {hy - 4}px;animation:aura {L}s infinite}}.halo{{opacity:0;transform-origin:{cx}px {cy}px;animation:halo {L}s infinite}}.flash{{opacity:0;animation:flash {L}s infinite}}.beam{{opacity:0;transform-origin:{hx}px 0;animation:beam {L}s infinite}}",
        f".sk{{opacity:0;transform-origin:{hx}px {hy - 8}px;animation:shock {L}s infinite}}.sr{{opacity:0;transform-origin:{cx}px {cy}px;animation:shock {L}s infinite}}.ld{{opacity:0;transform-origin:{hx}px {hy - 4}px;animation:land {L}s infinite}}.sky{{opacity:0;transform-origin:{hx}px -12px;animation:sky {L}s infinite}}",
        f".hover{{animation:hover {L}s infinite}}.shade{{transform-origin:{hx}px {hy - 2}px;animation:shade {L}s infinite}}.pw{{opacity:0;animation:power {L}s infinite}}.up{{opacity:0;transform-box:fill-box;transform-origin:50% 100%;animation:up 1s cubic-bezier(.3,0,.7,1) infinite}}",
        f".orb{{animation:orb {L}s infinite backwards}}.so{{opacity:0;animation:socket {L}s infinite backwards}}.co{{opacity:0;fill:none;stroke-linecap:butt;animation:comet {L}s infinite backwards}}.bk{{opacity:0;fill:none;animation:back {L}s infinite backwards}}",
        f".hit{{opacity:0;transform-origin:{cx}px {cy}px;animation:hit {L}s infinite backwards}}.chip{{opacity:0;transform-box:fill-box;transform-origin:50% 50%;animation:chip {L}s infinite backwards}}",
        ".beat{animation:beat 3s ease-in-out infinite}.tw{animation:tw 3s ease-in-out infinite}.flow{animation:flow .55s linear infinite}.fl2{animation:flow .8s linear infinite}.zap{opacity:0;animation:zap 1.1s linear infinite}.drip{animation:drip 1.5s ease-out infinite}.pd{opacity:0;animation:puddle 1.2s ease-out infinite}",
    ]

    # --- background ---------------------------------------------------------
    add('<g clip-path="url(#view)"><rect width="100%" height="100%" fill="#1b1a38"/><g class="cam"><g class="shake">')
    bx, by, bw, bh = -off - 16, -9, FW + 32, H + 18       # bleed, so the shake never shows an edge
    dark, light = CHARGE + 4.4, LAND - .37               # between these the last ring covers all the others, so they are not drawn
    css.append(kf("city", [(0, "opacity:1"), (dark, "opacity:1"), (dark + .01, "opacity:0"), (light - .01, "opacity:0"), (light, "opacity:1"), (L, "opacity:1")]) + f".city{{animation:city {L}s infinite}}")
    add(pic("city.webp", bx, by, bw, bh, 'class="city"'))
    for i in range(4):                                    # the lights die ring by ring, from the edges of the city towards her
        a, b = CHARGE + .3 + i * .85, LAND - .35 + (3 - i) * .36
        rest = [] if i == 3 else [(dark, "opacity:1"), (dark + .01, "opacity:0"), (light - .01, "opacity:0"), (light, "opacity:1")]
        css.append(kf(f"k{i}", [(0, "opacity:0"), (a, "opacity:0", IO), (a + 1.5, "opacity:1"), (b, "opacity:1", IO), (b + .75, "opacity:0"), (L, "opacity:0")] + rest) + f".k{i}{{opacity:0;animation:k{i} {L}s infinite}}")
        add(pic(f"blackout{i}.webp", bx, by, bw, bh, f'class="k{i}"'))
    add(f'<circle class="wv" cx="{hx}" cy="420" r="900" fill="none" stroke="url(#wvg)" stroke-width="70"/>')
    add(f'<g class="sky">{pic("sky.webp", hx - 590, -12, 1180, 330)}')
    for _ in range(26):
        add(f'<rect class="tw" style="animation-delay:{-rnd.uniform(0, 3):.1f}s" x="{hx + rnd.randint(-380, 380)}" y="{rnd.randint(6, 170)}" width="2" height="2" fill="#fff"/>')
    add("</g>")
    add(f'<ellipse class="halo" cx="{cx}" cy="{cy}" rx="330" ry="300" fill="url(#hg)"/>')

    def rain(cls, seed, count, length, width, colour, op):
        r = random.Random(seed)
        d = ""
        for _ in range(count):
            x, y = r.uniform(0, W + 130), r.uniform(0, 152)
            for k in range(-1, 5):                        # the pattern repeats exactly once per fall
                d += f"M{x - 30 * k:.0f} {y + 152 * k:.0f}l{-length * .197:.1f} {length}"
        return f'<path class="{cls}" d="{d}" stroke="{colour}" stroke-width="{width}" opacity="{op}" fill="none"/>'
    add('<g class="rain">' + rain("f3", 3, W // 17, 13, 1, "#7d86d8", .45) + rain("f2", 2, W // 22, 19, 1.4, "#9aa6f4", .5) + rain("f1", 1, W // 34, 28, 2, "#c3ccff", .5))
    for _ in range(W // 60):
        x, y = rnd.randrange(16, W - 16), rnd.randrange(496, 600)
        add(f'<ellipse class="drip" style="animation-delay:{-rnd.uniform(0, 1.5):.2f}s;transform-origin:{x}px {y}px" cx="{x}" cy="{y}" rx="17" ry="5" fill="none" stroke="#aeb8ff" stroke-width="1.5"/>')
    add("</g>")
    for k, m in ((0, 1), (1, .55)):                       # rain that stops in the air and starts to rise
        r = random.Random(20 + k)
        d = "".join(f"M{r.uniform(0, W):.0f} {r.uniform(20, H):.0f}v{r.uniform(3, 9) * m:.1f}" for _ in range(W // 11))
        add(f'<g class="drops" style="animation-delay:{k * .12}s"><path d="{d}" stroke="#cfeeff" stroke-width="{2.4 * m:g}" stroke-linecap="round" opacity="{.9 * m:g}"/></g>')

    # --- calendar (stays still while the camera moves) ------------------------
    add("</g></g>")
    im = Image.new("RGBA", (W // 2, 112))
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    def label(x, y, s, font, fill, anchor="ls"):
        for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1)):
            d.text((x + ox, y + oy), s, font=font, fill="#14122e", anchor=anchor)
        d.text((x, y), s, font=font, fill=fill, anchor=anchor)
    for x, week in enumerate(weeks):
        for r in week:
            d.point((left // 2 + x * 9 + 3, TOP // 2 + r * 10 + 4), fill="#7f7dcb")
    seen = None
    for x, week in enumerate(weeks):
        day = week[min(week)][0]
        if day.month != seen and x < len(weeks) - 2:
            if seen is not None or day.day <= 14:
                label(left // 2 + x * 9 + 1, TOP // 2 - 3, day.strftime("%b"), SMALL, "#c3c2f6")
            seen = day.month
    label(left // 2, 19, user, MEDIUM, "#ffffff")
    label(left // 2 + MEDIUM.getlength(user) + 8, 19, "Overcharge", SMALL, "#8ff6ff")
    if not mobile:
        label(left // 2 + len(weeks) * 9 - 3, 19, "Every spark is a day I wrote code", SMALL, "#8ff6ff", "rs")
    add(pic(im, 0, 0, W, 224, 'class="px"'))

    # --- beam, behind her -----------------------------------------------------
    add('<g class="cam"><g class="shake">')
    add(f'<clipPath id="bc"><rect x="{hx - 260}" y="-60" width="520" height="{hy + 56}"/></clipPath><g clip-path="url(#bc)"><g class="beam"><rect x="{hx - 150}" y="-40" width="300" height="{hy + 30}" fill="url(#bg)"/><rect x="{hx - 34}" y="-40" width="68" height="{hy + 32}" fill="#f6ffff"/>')
    for k, (x, a, w, c, o) in enumerate(((-52, 13, 9, "#bdfaff", .9), (52, 13, 9, "#ffd0dc", .9), (-86, 18, 5, "#6fe6ff", .75), (86, 18, 5, "#ff94b0", .75), (-22, 8, 5, "#d6fbff", .9), (24, 8, 5, "#ffe6ec", .9))):
        s = 1 if x < 0 else -1
        p = f"M{hx + x} -60" + "".join(f"q{a * s} 40 0 80q{-a * s} 40 0 80" for _ in range(6))
        add(f'<path class="{"flow" if k % 2 else "fl2"}" d="{p}" fill="none" stroke="{c}" stroke-width="{w}" opacity="{o}"/>')
    add("</g></g>")
    add(f'<ellipse class="shade" cx="{hx}" cy="{hy - 2}" rx="122" ry="13" fill="#070618"/>')
    add('<g class="pw">')
    for k in range(3):
        add(f'<ellipse class="pd" style="animation-delay:{-k * .4}s;transform-origin:{hx}px {hy - 2}px" cx="{hx}" cy="{hy - 2}" rx="190" ry="27" fill="none" stroke="{CORAL if k == 1 else CYAN}" stroke-width="2.5"/>')
    add("</g>")
    for k, (rx, ry, c, w) in enumerate(((820, 130, "#b9fbff", 7), (640, 96, "#ff8fa8", 4))):
        add(f'<ellipse class="sk" style="animation-delay:{k * .1}s" cx="{hx}" cy="{hy - 8}" rx="{rx}" ry="{ry}" fill="none" stroke="{c}" stroke-width="{w}"/>')
    add(f'<circle class="sr" cx="{cx}" cy="{cy}" r="760" fill="none" stroke="#8fefff" stroke-width="12" opacity=".6"/>')
    add(f'<ellipse class="ld" cx="{hx}" cy="{hy - 4}" rx="260" ry="34" fill="none" stroke="#cfe6ff" stroke-width="3"/>')

    def streaks_up(seed, count, spread):
        r = random.Random(seed)
        s = '<g class="pw">'
        for k in range(count):
            u = r.uniform(-1, 1)
            x, y = hx + u * spread, hy - 4 + r.uniform(-8, 10)
            h, w = r.uniform(46, 120), r.uniform(1.6, 4.2)
            s += f'<path class="up" style="animation-delay:{-r.uniform(0, 1.2):.2f}s;animation-duration:{r.uniform(.62, 1.15):.2f}s" d="M{x:.0f} {y:.0f}l{w:.1f} {-h * .3:.0f}l{-w:.1f} {-h * .7:.0f}l{-w:.1f} {h * .7:.0f}z" fill="{CORAL if k % 4 == 3 else "#c9fbff" if k % 3 == 0 else CYAN}"/>'
        return s + "</g>"
    add(streaks_up(31, 20 if mobile else 26, 128))

    m = json.loads((ART / "aura.json").read_text())
    def aura(name):
        cols, cw, ch = m["cols"], m["w"] * 2, m["h"] * 2
        rows = -(-m["n"] // cols)
        return (f'<g class="aura"><svg x="{hx - cw / 2:g}" y="{hy - ch + 26}" width="{cw}" height="{ch}" viewBox="0 0 {cw} {ch}">'
                + pic(f"{name}.webp", 0, 0, cw * cols, ch * rows, 'class="px au"') + "</svg></g>")
    css.append("@keyframes au{" + "".join(f"{i / m['n'] * 100:g}%{{transform:translate({-(i % m['cols']) * m['w'] * 2}px,{-(i // m['cols']) * m['h'] * 2}px)}}" for i in range(m["n"])) + "}.au{animation:au .96s step-end infinite}")
    add(f'<g class="hover">{aura("aura_back")}</g>')

    # comets fly behind her, so they vanish into the charge
    add("</g></g>")
    paths = []
    for i, (_, x, y, c, l) in enumerate(lit):
        r = random.Random(i * 13 + 5)
        s = -1 if i % 2 else 1
        mx, my = (x + cx) / 2 + s * r.uniform(60, 190), (y + cy) / 2 - r.uniform(-20, 70)
        p = f'd="M{x} {y}Q{mx:.0f} {my:.0f} {cx + r.uniform(-16, 16):.0f} {cy + r.uniform(-26, 26):.0f}" pathLength="100"'
        q = f'd="M{x} {y}Q{(x + cx) / 2 + r.uniform(-60, 60):.0f} {-90 - r.uniform(0, 90):.0f} {cx + r.uniform(-20, 20):.0f} {r.uniform(-20, 40):.0f}" pathLength="100"'
        col = "#ff8fa6" if i % 4 == 3 else "#4fdcff"
        dl, dh = f"animation-delay:{wait[i]:.2f}s", f"animation-delay:{.55 * i / max(1, n):.2f}s"
        for a, w, stroke, o in ((32, 3.4 + l * .8, col, .62), (15, 1.5 + l * .4, "#f6ffff", 1)):
            if busy and a == 32:
                continue
            paths.append(f'<path class="co" style="{dl};--a:{a}px" {p} stroke="{stroke}" stroke-width="{w:g}" stroke-opacity="{o}" stroke-dasharray="{a} 300"/>')
            paths.append(f'<path class="bk" style="{dh};--a:{a}px" {q} stroke="{stroke}" stroke-width="{w:g}" stroke-opacity="{o}" stroke-dasharray="{a} 300"/>')
    add("".join(paths))
    for i, (_, x, y, c, l) in enumerate(lit):
        dl = f"animation-delay:{wait[i]:.2f}s"
        add(f'<rect class="so" style="{dl}" x="{x - 3}" y="{y - 1}" width="6" height="2" fill="#6672c8"/>')
        # the way home is shared, so the delay only shifts the take-off by moving inside its own loop
        add(f'<g transform="translate({x} {y})"><g class="orb o{i}"><use class="beat" style="animation-delay:{-rnd.uniform(0, 3):.1f}s" href="#s{l}"/></g></g>')
        a, h = first + wait[i], HOME + .55 * i / max(1, n)
        css.append(kf(f"o{i}", [(0, "transform:none;opacity:1"), (a - .28, "transform:none;opacity:1", IO), (a - .02, "transform:scale(1.8);opacity:1", IN), (a + .16, "transform:scale(0);opacity:0"), (h + .72, "transform:scale(0);opacity:0"), (h + .74, "transform:scale(.3);opacity:1", OUT), (h + .96, "transform:scale(1.9);opacity:1", IO), (h + 1.25, "transform:scale(.86);opacity:1", IO), (h + 1.55, "transform:none;opacity:1"), (L, "transform:none;opacity:1")]) + f".o{i}{{animation-name:o{i}}}")

    # --- the rider -------------------------------------------------------------
    add('<g class="cam"><g class="shake"><g class="hover">')
    slots = {s: [] for s in HERO}
    at = 0
    for s in PLAY:
        slots[s].append(at)
        at += HERO[s]["n"]
    for s, a in HERO.items():
        rows = -(-a["n"] // a["cols"])
        steps, away = [], "transform:translate(-9999px,0)"
        if slots[s][0] != 0:
            steps.append((0, away))
        for st in slots[s]:
            for i in range(a["n"]):
                steps.append(((st + i) / FPS, f"transform:translate({-(i % a['cols']) * a['w']}px,{-(i // a['cols']) * a['h']}px)"))
            if st + a["n"] < FRAMES and st + a["n"] not in slots[s]:
                steps.append(((st + a["n"]) / FPS, away))
        body = "".join(f"{t / L * 100:.4f}%{{{c}}}" for t, c in steps)
        css.append(f"@keyframes h_{s}{{{body}}}.h_{s}{{animation:h_{s} {L}s step-end infinite}}")
        add(f'<svg x="{hx + a["x"]:.1f}" y="{hy + a["y"] + 1:.1f}" width="{a["w"]}" height="{a["h"]}" viewBox="0 0 {a["w"]} {a["h"]}">'
            + pic(f"{s}.webp", 0, 0, a["w"] * a["cols"], a["h"] * rows, f'class="h_{s}"') + "</svg>")
    add(aura("aura_front"))
    add("</g>")
    add('<g class="pw">')
    for k in range(12):                                   # arcs that crawl over her and jump to the roof
        r = random.Random(50 + k)
        a = r.uniform(-.3, math.pi + .3)
        x0, y0 = cx + math.cos(a) * r.uniform(50, 80), cy + 20 - math.sin(a) * r.uniform(30, 90)
        if k % 3 == 0:
            x1, y1 = hx + r.choice((-1, 1)) * r.uniform(130, 230), hy + r.uniform(-8, 14)
        else:
            x1, y1 = x0 + math.cos(a) * r.uniform(60, 110), y0 - math.sin(a) * r.uniform(50, 100) + 20
        p = jag(x0, y0, x1, y1, r, 11, 15)
        ds = f"animation-delay:{-r.uniform(0, 1.4):.2f}s;animation-duration:{r.uniform(.8, 1.5):.2f}s"
        add(f'<g class="zap" style="{ds}" fill="none" stroke-linejoin="round"><path d="{p}" stroke="{"#ff7f9b" if k % 4 == 1 else "#3fc9ff"}" stroke-width="6" opacity=".45"/><path d="{p}" stroke="#f4ffff" stroke-width="2"/></g>')
    add("</g>")
    if n <= 90:
        for i in range(n):
            add(f'<circle class="hit" style="animation-delay:{wait[i]:.2f}s" cx="{cx}" cy="{cy}" r="{70 + lit[i][4] * 22}" fill="none" stroke="{CORAL if i % 4 == 3 else CYAN}" stroke-width="3"/>')
    add(streaks_up(77, 9, 150))
    for k in range(16):                                   # grit from the roof, lifted and then thrown
        r = random.Random(90 + k)
        s = r.choice((-1, 1))
        x, y, q = hx + s * r.uniform(60, 250), hy + r.uniform(-34, 18), r.uniform(4, 9)
        st = f"animation-delay:{r.uniform(0, .25):.2f}s;--h:{-r.uniform(50, 240):.0f}px;--r:{r.uniform(-300, 300):.0f}deg;--bx:{s * r.uniform(200, 560):.0f}px;--by:{-r.uniform(120, 420):.0f}px"
        add(f'<g class="chip" style="{st}"><path d="M{x:.0f} {y:.0f}l{q:.1f} {-q * .7:.1f}l{q * .9:.1f} {q * .5:.1f}l{-q * .4:.1f} {q:.1f}l{-q:.1f} {q * .3:.1f}z" fill="#565288"/><path d="M{x:.0f} {y:.0f}l{q:.1f} {-q * .7:.1f}l{q * .9:.1f} {q * .5:.1f}l{-q:.1f} {q * .4:.1f}z" fill="#9fe6f6"/></g>')
    add("</g></g>")
    add('<rect class="flash" width="100%" height="100%" fill="#e6fdff"/></g>')

    # --- dashboard ---------------------------------------------------------------
    height = panel(add, css, W, mobile, days, lit, now, best, total, [first + fly + w for w in wait])

    defs = [f'<g id="s{l}"><circle r="{9 + l * 3.6:.1f}" fill="url(#sg)"/>{pixels(r, dict(c="#3fd0ff", w="#f6ffff", p="#ff7f9f"))}</g>' for l, r in SPARK.items()]
    defs.append(
        '<radialGradient id="sg"><stop offset="0" stop-color="#5fe6ff" stop-opacity=".85"/><stop offset="1" stop-color="#3a7bff" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="hg"><stop offset="0" stop-color="#9ff8ff" stop-opacity=".62"/><stop offset=".45" stop-color="#4a9cff" stop-opacity=".26"/><stop offset="1" stop-color="#4a5cff" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="bg"><stop offset="0" stop-color="#3fb4ff" stop-opacity="0"/><stop offset=".3" stop-color="#5fe0ff" stop-opacity=".7"/><stop offset=".45" stop-color="#eaffff"/><stop offset=".55" stop-color="#fff4f6"/><stop offset=".7" stop-color="#ff9dbc" stop-opacity=".7"/><stop offset="1" stop-color="#ff6f98" stop-opacity="0"/></linearGradient>'
        '<linearGradient id="wvg" x2="0" y2="1"><stop offset="0" stop-color="#ffd9a0" stop-opacity="0"/><stop offset=".45" stop-color="#ffe2b0" stop-opacity=".35"/><stop offset="1" stop-color="#ffcf8a" stop-opacity=".1"/></linearGradient>')
    unit = lambda k: "day" if k == 1 else "days"
    alt = (f"Pixel-art anime scene: a storm rider on a rooftop above a neon city in the rain. Every spark in the sky is a day {user} wrote code; "
           f"they charge her until the city blacks out and she lets it all go. {total} contributions in the last year, current streak {now} {unit(now)}, best streak {best} {unit(best)}.")
    T = H + height
    style = "".join(css) + ".px{image-rendering:pixelated}@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {T}" width="{W}" height="{T}" role="img" aria-label="{alt}"><title>{alt}</title><style>{style}</style>'
            f'<defs>{"".join(defs)}<clipPath id="all"><rect width="{W}" height="{T}" rx="12"/></clipPath><clipPath id="view"><rect width="{W}" height="{H}"/></clipPath></defs>'
            f'<g clip-path="url(#all)">{"".join(out)}</g></svg>')


# ---------------------------------------------------------------- the dashboard

def odometer(add, css, x, y, size, value, fill, arrivals=None, delay=0.):
    """Rolling digits. With arrivals [(second, running total)] the number climbs as the sparks land."""
    k = size / 1000
    wide = max(GLYPHS["b"][str(d)][0] for d in range(10)) * k
    step, n = size * 1.12, len(str(value))
    for i in range(n):
        p = 10 ** (n - 1 - i)
        final = value // p
        cls = f"d{x:.0f}_{i}".replace("-", "m")
        X = x + i * wide
        glyph = lambda d, yy: f'<use href="#n{d}" transform="translate({X + (wide - GLYPHS["b"][str(d)][0] * k) / 2:.2f} {yy:.1f}) scale({k:g})"/>'
        if arrivals:
            pos, seq, prev = [], 0, 0
            for t, s in arrivals:                          # forward only, and never more than a turn or two per spark
                a = s // p
                seq += (a - prev) if a - prev < 20 else 10 + (a - prev) % 10
                prev = a
                pos.append((t, seq))
            cells = "".join(glyph(j % 10, y + j * step) for j in range(seq + 1))
            at = lambda v: f"transform:translateY({-v * step:.1f}px)"
            st = [(0, at(seq)), (CHARGE - .35, at(seq), IO), (CHARGE + .35, at(0), "linear")]
            for t, v in pos:
                st.append((max(t, CHARGE + .4), at(v), IO))
            css.append(kf(cls, st + [(L, at(seq))]) + f".{cls}{{transform:translateY({-seq * step:.1f}px);animation:{cls} {L}s infinite}}")
        else:
            seq = final % 10
            cells = glyph(seq, y)
            cls = "steady"
        add(f'<g clip-path="url(#c{x:.0f}_{y:.0f})"><g class="{cls}" fill="{fill}">{cells}</g></g>')
    add(f'<clipPath id="c{x:.0f}_{y:.0f}"><rect x="{x - 2:.1f}" y="{y - size * .86:.1f}" width="{wide * n + 4:.1f}" height="{size * 1.0:.1f}"/></clipPath>')
    return wide * n


def panel(add, css, W, mobile, days, lit, now, best, total, arrive):
    gap = 16
    cw, ch = (W - gap * 2, 100) if mobile else ((W - gap * 4) / 3, 104)
    height = (ch + gap) * 3 + gap if mobile else ch + gap * 2
    B = BOOM
    css += [
        f"@keyframes sheen{{0%,55%{{transform:translateX(-160px)}}100%{{transform:translateX({cw + 160:.0f}px)}}}}",
        "@keyframes orbit{to{stroke-dashoffset:-100}}@keyframes lick{0%,100%{transform:scale(1,1) skewX(0)}22%{transform:scale(.95,1.09) skewX(-5deg)}47%{transform:scale(1.05,.95) skewX(3deg)}73%{transform:scale(.97,1.07) skewX(5deg)}}",
        "@keyframes ember{0%{transform:translateY(0);opacity:0}15%{opacity:1}100%{transform:translate(var(--x),-46px);opacity:0}}@keyframes glow{0%,100%{opacity:.45}50%{opacity:1}}@keyframes bobs{0%,100%{transform:translateY(1.6px)}50%{transform:translateY(-1.6px)}}@keyframes ripple{0%,60%,100%{transform:scale(1)}25%{transform:scale(1.22)}}@keyframes glint{0%,70%{transform:translateX(-46px)}100%{transform:translateX(46px)}}",
        kf("fill", [(0, "transform:scaleX(1)"), (CHARGE - .35, "transform:scaleX(1)", IO), (CHARGE + .35, "transform:scaleX(0)", "linear")] + [(max(t, CHARGE + .4), f"transform:scaleX({v:.3f})", IO) for t, v in zip(arrive, [(i + 1) / len(arrive) for i in range(len(arrive))])] + [(L, "transform:scaleX(1)")]) if arrive else "",
        kf("ring", [(0, "stroke-dashoffset:0"), (CHARGE - .35, "stroke-dashoffset:0", IO), (CHARGE + .35, "stroke-dashoffset:100", "cubic-bezier(.35,.3,.6,1)"), (B - .75, "stroke-dashoffset:0"), (L, "stroke-dashoffset:0")]),
        kf("surge", [(0, "transform:none;opacity:.5"), (CHARGE, "transform:none;opacity:.5", IO), (B - .1, "transform:scale(1.12);opacity:1", OUT), (B + .15, "transform:scale(1.5);opacity:1", IO), (B + 1.4, "transform:none;opacity:.6", IO), (L, "transform:none;opacity:.5")]),
        kf("lift", [(0, "transform:none"), (B, "transform:none", OUT), (B + .14, "transform:translateY(-5px)", IO), (B + .5, "transform:translateY(1.5px)", IO), (B + .85, "transform:none"), (L, "transform:none")]),
        f".sheen{{animation:sheen 6s cubic-bezier(.4,0,.4,1) infinite}}.orbit{{animation:orbit 7s linear infinite}}.lick{{transform-box:fill-box;transform-origin:50% 100%;animation:lick 1.5s ease-in-out infinite}}.ember{{opacity:0;animation:ember 1.9s ease-out infinite}}.glow{{animation:glow 2.6s ease-in-out infinite}}.bobs{{animation:bobs 3.4s ease-in-out infinite}}",
        f".rip{{transform-box:fill-box;transform-origin:50% 50%;animation:ripple 2.8s ease-in-out infinite}}.glint{{animation:glint 4.2s ease-in-out infinite}}.fill{{transform-box:fill-box;transform-origin:0 50%;animation:fill {L}s infinite}}.ring{{animation:ring {L}s infinite}}.surge{{transform-box:fill-box;transform-origin:50% 50%;animation:surge {L}s infinite}}.lift{{animation:lift {L}s infinite backwards}}",
    ]
    add(f'<rect y="{H}" width="{W}" height="{height}" fill="#0c0a20"/><rect y="{H}" width="{W}" height="{height}" fill="url(#pbg)"/><rect y="{H}" width="{W}" height="1.5" fill="#6f7be0" opacity=".45"/>')
    add('<defs><linearGradient id="pbg" x2="0" y2="1"><stop offset="0" stop-color="#2a2560" stop-opacity=".75"/><stop offset="1" stop-color="#0c0a20" stop-opacity="0"/></linearGradient>'
        '<linearGradient id="card" x2="1" y2="1"><stop offset="0" stop-color="#262350"/><stop offset="1" stop-color="#15132f"/></linearGradient>'
        '<linearGradient id="shg"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".085"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        '<linearGradient id="fire" x2="0" y2="1"><stop offset="0" stop-color="#ff6f8f"/><stop offset=".55" stop-color="#ff8a5c"/><stop offset="1" stop-color="#ffc26b"/></linearGradient>'
        '<linearGradient id="gold" x2="0" y2="1"><stop offset="0" stop-color="#fff0b8"/><stop offset=".5" stop-color="#ffd27a"/><stop offset="1" stop-color="#e8964a"/></linearGradient>'
        '<linearGradient id="volt" x2="1"><stop offset="0" stop-color="#4a8cff"/><stop offset=".6" stop-color="#6fe9ff"/><stop offset="1" stop-color="#d9fdff"/></linearGradient>'
        + "".join(f'<path id="n{d}" d="{GLYPHS["b"][str(d)][1]}"/>' for d in range(10)) + "</defs>")

    for i, (ink, title) in enumerate(((CORAL, "DAY STREAK"), (CYAN, "CONTRIBUTIONS"), (GOLD, "BEST STREAK"))):
        x = gap if mobile else gap + i * (cw + gap)
        y = H + gap + (i * (ch + gap) if mobile else 0)
        add(f'<g class="lift" style="animation-delay:{i * .07:.2f}s"><clipPath id="k{i}"><rect x="{x:.1f}" y="{y}" width="{cw:.1f}" height="{ch}" rx="16"/></clipPath>')
        add(f'<radialGradient id="ig{i}"><stop offset="0" stop-color="{ink}" stop-opacity=".38"/><stop offset="1" stop-color="{ink}" stop-opacity="0"/></radialGradient>')
        add(f'<rect x="{x:.1f}" y="{y}" width="{cw:.1f}" height="{ch}" rx="16" fill="url(#card)"/><g clip-path="url(#k{i})"><circle class="{"surge" if i == 1 else "glow"}" cx="{x + 52:.1f}" cy="{y + ch / 2}" r="82" fill="url(#ig{i})"/>'
            f'<g class="sheen" style="animation-delay:{i * .5 - 6:.1f}s"><path d="M{x:.0f} {y - 4}h70l-40 {ch + 8}h-70z" fill="url(#shg)"/></g></g>')
        add(f'<rect x="{x + .75:.2f}" y="{y + .75}" width="{cw - 1.5:.1f}" height="{ch - 1.5}" rx="15.2" fill="none" stroke="#5a57a6" stroke-opacity=".55" stroke-width="1.5"/>')
        add(f'<rect class="orbit" style="animation-delay:{-i * 2.3:.1f}s" x="{x + .75:.2f}" y="{y + .75}" width="{cw - 1.5:.1f}" height="{ch - 1.5}" rx="15.2" fill="none" stroke="{ink}" stroke-width="2" stroke-linecap="round" pathLength="100" stroke-dasharray="11 89"/>')
        ix, iy, tx = x + 52, y + ch / 2, x + 104
        end = x + cw - 20
        if i == 0:
            flame = "M0 27C-15 27 -23 17 -21 5C-20 -5 -12 -10 -9 -21C-8 -27 -9 -31 -9 -34C2 -30 8 -21 8 -12C11 -14 12 -18 12 -22C20 -14 23 -4 21 7C19 19 12 27 0 27Z"
            core = "M0 27C-8 27 -13 21 -12 13C-11 6 -5 3 -2 -7C6 -1 12 6 12 14C12 21 7 27 0 27Z"
            add(f'<g transform="translate({ix:.1f} {iy + 3})"><path class="lick" d="{flame}" fill="url(#fire)"/><path class="lick" style="animation-duration:1.1s;animation-delay:-.4s" d="{core}" fill="#fff0c4"/>')
            for e, (ex, dx, dl) in enumerate(((-12, -8, 0), (9, 7, .5), (-2, 5, .95), (15, 10, 1.4))):
                add(f'<circle class="ember" style="--x:{dx}px;animation-delay:{-dl}s" cx="{ex}" cy="{-8 + e * 3}" r="{1.9 - e * .2:.1f}" fill="#ffb27a"/>')
            add("</g>")
            odometer(add, css, tx, y + 58, 46, now, "#fff")
            week = days[-7:]                              # the last seven days, today on the right
            for j, (d_, c, l) in enumerate(week):
                px = end - (6 - j) * 17.5 - 6
                on = c > 0
                letter = "MTWTFSS"[dt.date.fromisoformat(d_).weekday()]
                add(f'<g class="rip" style="animation-delay:{j * .16 - 2.8:.2f}s"><rect x="{px - 5.5:.1f}" y="{y + 26}" width="11" height="32" rx="5.5" fill="{"url(#fire)" if on else "#34316a"}"/></g>')
                add(text(letter, px, y + 82, 11, "#ffd9cf" if on else "#8583c4", "b", "m"))
        elif i == 1:
            add(f'<circle cx="{ix:.1f}" cy="{iy}" r="31" fill="#10183a" stroke="#34407c" stroke-width="6"/><circle class="ring" cx="{ix:.1f}" cy="{iy}" r="31" fill="none" stroke="url(#volt)" stroke-width="6" stroke-linecap="round" pathLength="100" stroke-dasharray="100 100" transform="rotate(-90 {ix:.1f} {iy})"/>')
            add(f'<g transform="translate({ix:.1f} {iy})"><path class="surge" d="M4 -19L-12 4H-2L-5 19L12 -5H2Z" fill="#d9fdff"/></g>')
            sums, s = [], total - sum(q[3] for q in lit)
            for t, q in zip(arrive, lit):
                s += q[3]
                sums.append((t, s))
            if len(sums) > 60:
                sums = [sums[round(j * (len(sums) - 1) / 59)] for j in range(60)]
            wd = odometer(add, css, tx, y + 58, 46, total, "#fff", sums or None)
            wk = [sum(c for _, c, _ in days[max(0, len(days) - 7 * (k + 1)):len(days) - 7 * k]) for k in range(12)][::-1]
            top, bw = max(wk + [1]), 7
            room = end - (tx + wd + 16)
            show = min(12, int(room // 11))
            for j, v in enumerate(wk[12 - show:]):        # last twelve weeks
                hgt = max(4, 38 * v / top)
                px = end - (show - j) * 11 + 4
                add(f'<g class="rip" style="transform-origin:50% 100%;animation-delay:{j * .11 - 2.8:.2f}s"><rect x="{px:.1f}" y="{y + 60 - hgt:.1f}" width="{bw}" height="{hgt:.1f}" rx="3" fill="{"url(#volt)" if v else "#34316a"}"/></g>')
            add(f'<rect x="{tx + 128:.1f}" y="{y + 75}" width="{end - tx - 128:.1f}" height="6" rx="3" fill="#2b2a5c"/><rect class="fill" x="{tx + 128:.1f}" y="{y + 75}" width="{end - tx - 128:.1f}" height="6" rx="3" fill="url(#volt)"/>')
        else:
            add(f'<g transform="translate({ix:.1f} {iy})"><g class="bobs"><clipPath id="cup"><path d="M-19 -25H19V-14C19 0 12 8 4 10V17H12C14 17 15 19 15 21V25H-15V21C-15 19 -14 17 -12 17H-4V10C-12 8 -19 0 -19 -14Z"/></clipPath>'
                f'<path d="M-17 -20H-28C-29 -7 -22 1 -11 2M17 -20H28C29 -7 22 1 11 2" fill="none" stroke="#e8a55a" stroke-width="5" stroke-linejoin="round"/>'
                f'<g clip-path="url(#cup)"><rect x="-30" y="-30" width="60" height="60" fill="url(#gold)"/><path d="M6 -30H30V30H6Z" fill="#c8743a" opacity=".28"/><g class="glint"><path d="M-6 -32H6L-6 32H-18Z" fill="#fff" opacity=".75"/></g></g>'
                f'<path d="M0 -17L2.6 -11.4L8.6 -10.7L4.2 -6.6L5.4 -.6L0 -3.6L-5.4 -.6L-4.2 -6.6L-8.6 -10.7L-2.6 -11.4Z" fill="#fffbe6"/></g></g>')
            odometer(add, css, tx, y + 58, 46, best, "#fff")
            track = 142 if not mobile else 190
            left = best - now + 1
            note = "New record!" if now and now >= best else f"{left} more to beat it"
            add(text(note, end, y + 40, 14, "#ffe6b4", "m", "e"))
            seg = min(best, 14) or 1
            sw = (track - (seg - 1) * 4) / seg
            for j in range(seg):                          # today's streak on its way to the record
                on = j < round(now / max(1, best) * seg)
                add(f'<g class="rip" style="animation-delay:{j * .2 - 2.8:.2f}s;transform-origin:50% 50%"><rect x="{end - track + j * (sw + 4):.1f}" y="{y + 50}" width="{sw:.1f}" height="8" rx="4" fill="{"url(#gold)" if on else "#34316a"}"/></g>')
        add(text(title, tx + 1, y + 82, 13, "#aeb0ee", "b", "s", 1.1))
        add("</g>")
    return height


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default="coldxyz1")
    ap.add_argument("--data")
    ap.add_argument("--out", default="dist")
    args = ap.parse_args()
    days = json.loads(Path(args.data).read_text()) if args.data else fetch(args.user)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "overcharge.svg").write_text(svg(days, args.user))
    (out / "overcharge-mobile.svg").write_text(svg(days, args.user, mobile=True))

    import tokyo

    for mobile in (False, True):
        file = "call-of-the-night-mobile.svg" if mobile else "call-of-the-night.svg"
        (out / file).write_text(tokyo.svg(days, args.user, streaks, mobile), encoding="utf-8")
