"""Call of the Night. Render alongside the old banner from the same GitHub data."""

import base64
import datetime as dt
import math
import random
import re
from math import cos, sin
from pathlib import Path

ART = Path(__file__).parent / "art" / "tokyo"

glyphs = "A 0e11111f111111\nB 1e11111e11111e\nC 0f10101010100f\nD 1e11111111111e\nE 1f10101e10101f\nF 1f10101e101010\nG 0f10101711110f\nH 1111111f111111\nI 1f04040404041f\nJ 0702020212120c\nK 11121418141211\nL 1010101010101f\nM 111b1515111111\nN 11191513111111\nO 0e11111111110e\nP 1e11111e101010\nQ 0e11111115120d\nR 1e11111e141211\nS 0f10100e01011e\nT 1f040404040404\nU 1111111111110e\nV 11111111110a04\nW 1111111515150a\nX 11110a040a1111\nY 11110a04040404\nZ 1f01020408101f\n0 0e11131519110e\n1 040c040404040e\n2 1e01010e10101f\n3 1e01010e01011e\n4 02060a121f0202\n5 1f10101e01011e\n6 0e10101e11110e\n7 1f010204080808\n8 0e11110e11110e\n9 0e11110f01010e\n- 0000001f000000\n+ 0004041f040400\n/ 01010204081010\n[ 0e08080808080e\n] 0e02020202020e"
font = {k: bytes.fromhex(v) for k, v in (line.split() for line in glyphs.splitlines())}


def group(s, attrs=""):
    return f"<g {attrs}>{s}</g>"


def pos(x, y, s, scale=1):
    return group(s, f'transform="translate({x} {y}) scale({scale})"')


def path(d, c, attr=""):
    return f'<path fill="{c}" d="{d}" {attr}/>'


def rect(x, y, w, h, c, attrs=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" {attrs}/>'


def pixel(s, x, y, size, c="#fff", align="start", gap=1, weight=0):
    d = ""
    for i, k in enumerate(s):
        for j, row in enumerate(font.get(k, [])):
            for run in re.finditer("1+", f"{row:05b}"):
                w = run.end() - run.start() + weight
                d += f"M{i * (5 + gap) + run.start()} {j}h{w}v1h-{w}z"
    width = ((5 + gap) * len(s) - gap) * size
    if align == "mid":
        x -= width / 2
    if align == "end":
        x -= width
    return pos(round(x, 2), y, path(d, c), size)


def use(id, x=0, y=0, size=1):
    return pos(x, y, f'<use xlink:href="#{id}"/>', size)


def gradient(id, colors, rad=False):
    a = "radialGradient" if rad else "linearGradient"
    attrs = "" if rad else ' x2="0" y2="1"'
    s = f'<{a} id="{id}"{attrs}>'
    for f, c, o in colors:
        s += f'<stop offset="{f}" stop-color="{c}" stop-opacity="{o}"/>'
    return s + f"</{a}>"


def glow(x, y, r, name="light", a=1):
    return f'<circle cx="{x}" cy="{y}" r="{r}" opacity="{a}" fill="url(#{name})"/>'


def anim(body, name, dur=16, delay=0, ease="linear"):
    return group(body, f'style="animation:{name} {dur}s {ease} {delay}s infinite both"')


def css(name, frames):
    styles.append("@keyframes " + name + "{" + frames + "}")


def sprite(rows, colors):
    out = ""
    for ch, c in enumerate(colors):
        d = ""
        for y, row in enumerate(rows.strip().split()):
            for run in re.finditer(str(ch), row):
                d += f"M{run.start()} {y}h{run.end() - run.start()}v1H{run.start()}z"
        out += path(d, c)
    return out


def icon(name):
    if name == "fire":
        return sprite(
            "\n.......1......\n......122.....\n......1221....\n...1..12221...\n...21122321...\n..122223321.1.\n..12223332212.\n.122333333221.\n.123334333321.\n.123344433321.\n.123444443321.\n..2344544432..\n...34455443...\n....344443....\n......33......",
            ["", "#fa3a55", "#ff7633", "#ffbc39", "#fff38a", "#fff"],
        )
    if name == "crown":
        return sprite(
            "\n........4........\n.......434.......\n..4.....3.....4..\n.434...343...434.\n..32..34443..23..\n..3323443443233..\n..3433325233343..\n...34332523343...\n...33333233333...\n...22222222222...\n...43344334333...\n....111111111....",
            ["", "#a7542d", "#e28b2e", "#ffd05a", "#fff6bd", "#ff6056"],
        )
    if name == "moon":
        return sprite(
            "\n.....11111.....\n...122133......\n..12213........\n.12213.........\n.12213......4..\n122213.....454.\n1222213...44544\n1222213....454.\n12222213....4..\n.122222113.....\n.122222222111.1\n..122222222221.\n...1222222221..\n.....111111....\n",
            ["", "#b275ff", "#f4e3ff", "#7043db", "#4be7ff", "#fff"],
        )


def line(d, c, w=1, o=1):
    return path(d, "none", f'stroke="{c}" stroke-width="{w}" opacity="{o}" stroke-linecap="round"')


def fade(s, o):
    return group(s, f'opacity="{o}"')


def disk(x, y, r, c, o=1):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" opacity="{o}"/>'


def asset(key, x, y, w, h, ext="webp"):
    d = base64.b64encode((ART / f"{key}.{ext}").read_bytes()).decode()
    return f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none" xlink:href="data:image/{ext};base64,{d}"/>'


def ease(x):
    return 0.5 - 0.5 * math.cos(math.pi * max(0, min(1, x)))


def kf(name, n, fn):
    frames = [fn(i / n) for i in range(n + 1)]
    css(
        name,
        "".join(
            (
                f"{i * 100 / n:.4f}%{{{value}}}"
                for i, value in enumerate(frames)
                if i == 0 or i == n or (not frames[i - 1] == value == frames[i + 1])
            )
        ),
    )


def tr(x, y, q=1, r=0, a=1):
    return f"transform:translate({x:.2f}px,{y:.2f}px) rotate({r:.2f}deg) scale({q:.3f});opacity:{a:.3f}"


def ambient(s, kind, t, d=0):
    return anim(s, kind, t, d, "ease-in-out")


def define():
    css("breathe", "0%,100%{opacity:.42}50%{opacity:1}")
    css("glint", "0%,63%,100%{opacity:0;transform:scale(.3)}81%{opacity:.98;transform:scale(1.05)}")
    css("bob", "0%,100%{transform:translateY(-2px)}50%{transform:translateY(2px)}")
    css("stars", "0%,100%{opacity:.22}47%{opacity:.82}")
    css("wing", "0%,100%{transform:scaleY(1)}50%{transform:scaleY(-.74)}")
    css("glide", "0%,100%{transform:translate(0,0)}50%{transform:translate(21px,-5px)}")
    css("up", "0%,100%{transform:translateY(-1px)}50%{transform:translateY(1px)}")
    css("twirl", "to{transform:rotate(360deg)}")
    css(
        "wind",
        "0%,100%{transform:translate(-3px,1px);opacity:.2}50%{transform:translate(10px,-2px);opacity:.86}",
    )
    for id, col in [
        ("light", hot),
        ("violet", "#af4bff"),
        ("rose", "#ff4ec9"),
        ("aqua", "#40dfff"),
        ("sun", "#ffae43"),
        ("white", "#fffde8"),
    ]:
        defs.append(gradient(id, [(0, col, 0.98), (0.23, col, 0.58), (0.6, col, 0.16), (1, col, 0)], True))
    star = path("M-1 -8H1V-3H2V-1H7V1H2V3H1V8H-1V3H-2V1H-7V-1H-2V-3H-1Z", "#fffbe1")
    defs.append('<g id="glowstar">' + glow(0, 0, 14, "white", 0.52) + star + "</g>")
    shades = [
        ("#fff", "#83ddff", "#478afa"),
        ("#cfffff", "#30fff7", "#07b1d1"),
        ("#fff6ff", "#d298ff", "#874af8"),
        ("#fff1fa", "#ff80d9", "#e8328b"),
    ]
    for i, (l, m, b) in enumerate(shades):
        shape = (
            path("M0 -8L2 -3 7 0 2 3 0 8 -2 3 -7 0 -2 -3Z", b)
            + path("M0 -7L2 -2 7 0 2 2 0 7 -2 2 -7 0 -2 -2Z", m)
            + path("M0 -4L2 0 0 4 -2 0Z", l)
        )
        defs.append(
            f'<g id="mark{i}">'
            + glow(0, 0, 13, ["aqua", "aqua", "violet", "rose"][i], 0.44)
            + shape
            + "</g>"
        )


def sky():
    s = rect(0, 0, 1088, 232, "url(#fade)")
    for i in range(81):
        x = rng.randint(5, 1080)
        y = rng.randint(4, 225)
        s += pos(
            x,
            y,
            ambient(
                rect(0, 0, 2, 2, "#d7dcff") if i % 12 else use("glowstar", 0, 0, 0.42),
                "stars",
                16 / rng.randint(2, 7),
                -rng.randint(0, 12),
            ),
        )
    return s


def calendar_art(mobile):
    s = ""
    s += pos(25, 11, icon("moon"), 2.55 if not mobile else 3.2)
    s += pixel(username.upper(), 84 if mobile else 77, 16, 5.1 if mobile else 3.65, "#fffdf4", weight=0.14)
    s += pixel(
        "CALL OF THE NIGHT",
        1052 if mobile else 277,
        23 if mobile else 21,
        3 if mobile else 2.03,
        hot,
        "end" if mobile else "start",
        gap=1.35,
    )
    if not mobile:
        for i, k in enumerate(["1", "2-3", "4-7", "8+"]):
            x = 745 + 82 * i
            s += use("mark" + str(i), x, 29, 1.15) + pixel(k, x + 16, 22, 1.9, "#fbedff")
    for i, k in enumerate("SMTWTFS"):
        if i % 2:
            s += pixel(k, 29, 75 + i * 15 + (12 if mobile else 0), 1.6, muted)
    active = []
    offset = (dt.date.fromisoformat(min(DAYS)).weekday() + 1) % 7
    d = ""
    for i, (key, v) in enumerate(DAYS.items()):
        col, row = divmod(i + offset, 7)
        x = 68 + col * 18.5
        y = (93 if mobile else 81) + row * 15
        date = dt.date.fromisoformat(key)
        if date.day == 1 and col < 52:
            s += pixel(
                date.strftime("%b").upper(), x - 6, 64 if mobile else 52, 1.95 if mobile else 1.7, muted
            )
        d += f"M{x - 1} {y - 3}h2v2h2v2h-2v2h-2v-2h-2v-2h2Z"
        if v:
            level = sum(v >= k for k in (2, 4, 8))
            active.append((x, y, level))
            s += use("mark" + str(level), x, y, 0.95)
            s += pos(
                x - 2,
                y - 2,
                ambient(use("glowstar", 0, 0, 0.56), "glint", 16 / rng.randint(3, 5), -rng.uniform(0, 12)),
            )
    return (fade(path(d, muted), 0.4) + s, active)


def dashboard(mobile):
    s = rect(0, 544, 1088, 100, ink) + rect(0, 544, 1088, 2, hot, 'opacity=".45"')
    for i, (sym, v, title) in enumerate(
        zip(
            ["fire", "moon", "crown"],
            stats,
            ["STREAK" if mobile else "DAY STREAK", "CONTRIBUTIONS", "BEST" if mobile else "BEST STREAK"],
        )
    ):
        x = 12 + 358 * i
        c = ["#ff995e", hot, "#ffdb68"][i]
        face = path(
            "M9 0H337L346 9V65L337 74H9L0 65V9Z",
            panel,
            f'stroke="{c}" stroke-opacity=".44" stroke-width="1.5"',
        ) + line("M0 22V9L9 0H33M312 74H337L346 65V52", c, 2)
        face += glow(41, 36, 39, ["sun", "violet", "sun"][i], 0.44)
        face += pos(
            20 if i != 2 else 16, 15 if i != 2 else 18, ambient(icon(sym), "bob", 16 / (4 + i), -i), 3
        )
        face += pixel(str(v), 82, 10, 4.35, c, weight=0.2)
        face += pixel(title, 83, 49, 2.1 if not mobile else 2.84, "#e3e5ff", gap=1.35)
        for j in range(3):
            face += pos(300 + j * 10, 13, fade(path("M0 9L5 0H10L5 9Z", c), 0.46 + 0.24 * j))
        s += pos(x, 557, face)
    return s


sprites = {
    "kitten": {"w": 112, "h": 96, "n": 128, "len": 8, "rows": 1},
    "kou": {"w": 144, "h": 208, "n": 144, "len": 8, "rows": 2},
    "nazuna": {"w": 176, "h": 208, "n": 288, "len": 16, "rows": 4},
}


def film(key, x, y, size=1):
    """Advance the sprite sheet by a whole cell at a time in each axis."""
    meta = sprites[key]
    w, h, n, dur, rows = [meta[k] for k in ("w", "h", "n", "len", "rows")]
    cols = n // rows
    clip = "mask" + key
    defs.append(f'<clipPath id="{clip}">' + rect(0, 0, w, h, "white") + "</clipPath>")
    frame = asset(key, 0, 0, w * cols, h * rows)
    if n > 1:
        css("x" + key, "to{transform:translateX(-" + str(w * cols) + "px)}")
        frame = anim(frame, "x" + key, dur / rows, 0, f"steps({cols},end)")
        if rows > 1:
            css("y" + key, "to{transform:translateY(-" + str(h * rows) + "px)}")
            frame = anim(frame, "y" + key, dur, 0, f"steps({rows},end)")
    # Rasterize one cell before scaling the banner. Firefox otherwise snaps the
    # translated sheet to device pixels and shifts even stationary body parts.
    tile = "frame-" + key
    strip = "strip-" + key
    defs.append(group(frame, f'id="{strip}"'))
    defs.append(
        f'<pattern id="{tile}" patternUnits="userSpaceOnUse" width="{w}" height="{h}">'
        f'<use xlink:href="#{strip}"/></pattern>'
    )
    direct = group(f'<use xlink:href="#{strip}"/>', f'class="direct" clip-path="url(#{clip})"')
    cell = rect(0, 0, w, h, f"url(#{tile})", 'class="cell"')
    return pos(x, y, direct + cell, size)


def ellipse(x, y, rx, ry, c, o):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{c}" opacity="{o}"/>'


def mot(s):
    return group(s, 'class="moving"')


def smooth(u):
    return u * u * (3 - 2 * u)


def lightflight(active):
    # Limit the moving stars, keeping the full calendar visible.
    s = ""
    for j, (x, y, lv) in enumerate(active[-28:]):
        end = 6 + j * 0.188
        start = end - 4.1
        xx, yy = (140, 311)

        def step(u, start=start, end=end, x=x, y=y, xx=xx, yy=yy, j=j):
            p = 16 * u
            v = clamp((p - start) / (end - start))
            z = smooth(v)
            b = sin(v * math.pi)
            sx = x + (xx - x) * z + b * 29 * cos(j * 2.15)
            sy = y + (yy - y) * z + b * (45 * sin(j) - 17 + 65)
            return tr(sx, sy, 0.43 + 0.72 * b, 45 * v, b**0.55)

        kf("lightpath" + str(j), 112, step)
        s += anim(
            glow(0, 0, 16, "aqua" if lv <= 1 else "rose") + use("glowstar", 0, 0, 0.92),
            "lightpath" + str(j),
        )
    return mot(s)


def clamp(t):
    return max(0, min(1, t))


def train():
    # Keep only the vending machine, recycling bin and utility pole in front.
    # The five cars span 573 px. Both lights clear the edges before reset.
    openings = "M0 316H44V456H0Z M196 316H1013V456H248V408H244V399H239V390H196Z M1030 316H1088V456H1030Z"
    defs.append('<clipPath id="viaduct">' + path(openings, "white") + "</clipPath>")
    d = ""
    for x in range(20, 1130, 148):
        pier = rect(-13, 421, 26, 52, "#120d36") + rect(-11, 424, 17, 48, "#31205a")
        pier += rect(-11, 431, 3, 41, "#684a99") + rect(5, 429, 3, 44, "#201241")
        pier += path("M-42 418H42L13 442H-13Z", "#140c32")
        pier += path("M-38 420H36L9 438H-11Z", "#38215e")
        pier += path("M-37 420H-26L-8 438H-12Z", "#7052a8")
        pier += rect(-42, 418, 84, 6, "#110e2d") + rect(-39, 423, 71, 2, "#59327f")
        pier += rect(-13, 442, 26, 2, "#180d36") + rect(-11, 444, 17, 1, "#734187")
        d += pos(x, 0, pier)
    d += rect(0, 403, 1088, 18, "#100d2b") + rect(0, 407, 1088, 11, "#302055")
    for x in range(-10, 1088, 24):
        d += path(f"M{x} 407l10 10h5l10 -10h-5l-8 7 -7 -7Z", "#181038")
        d += rect(x, 408, 2, 9, "#694584") + rect(x, 407, 2, 2, "#b171ca")
    d += rect(0, 404, 1088, 2, "#9256ce") + rect(0, 418, 1088, 1, "#b6428d")
    for x in range(94, 1088, 148):
        d += (
            rect(x - 6, 420, 12, 3, "#211235")
            + rect(x - 4, 422, 8, 2, "#ffb485")
            + glow(x, 424, 14, "rose", 0.33)
        )
    body = glow(0, -8, 43, "white", 0.7) + glow(4, -9, 58, "aqua", 0.72)
    for i in range(5):
        c = (
            rect(0, -25, 113, 24, "#1d1449")
            + rect(1, -23, 111, 19, "#7e60b0")
            + rect(2, -23, 109, 2, "#f1bcfd")
            + rect(1, -9, 111, 3, "#ec59b4")
        )
        for k in (3, 30, 58, 86):
            c += (
                rect(k, -21, 10, 16, "#3f2a74")
                + rect(k + 1, -19, 3, 7, "#f2baee")
                + rect(k + 6, -19, 3, 7, "#f0c1e9")
            )
            c += rect(k + 12, -20, 13, 9, "#43226d") + rect(
                k + 13, -19, 11, 7, rng.choice(["#fbe7f2", "#fff6c3", "#acf8ff"])
            )
            if k != 3:
                c += rect(k + 16, -15, 3, 4, "#aa77ad")
        body += pos(i * 115, 0, c)
    body += rect(0, -11, 4, 4, "white") + glow(572, -7, 14, "rose") + rect(569, -10, 4, 4, "#ff577d")
    css("express", "0%,12.5%{transform:translateX(1160px)}72.5%,100%{transform:translateX(-640px)}")
    d += pos(0, 404, mot(anim(body, "express", 16)))
    d += rect(0, 398, 1088, 2, "#311e51")
    for x in range(16, 1088, 18):
        d += rect(x, 398, 2, 8, "#2b1a55")
    return group(d, 'clip-path="url(#viaduct)"')


def cat():
    return ellipse(0, -1, 36, 5, "#0c0629", 0.65) + film("kitten", -72, -90)


def rooftop(active):
    # Animate opacity only at the fixed tower beacon.
    a = ambient(glow(427, 264, 95, "rose", 0.33), "breathe", 8)
    a += ambient(glow(427, 169, 10, "rose", 0.74) + disk(427, 169, 1.5, "#fff5ed"), "breathe", 4)
    a += glow(136, 335, 132, "aqua", 0.22)
    css("vend", "0%,42%,69%,100%{opacity:.09}49%,61%{opacity:.55}")
    a += anim(glow(133, 327, 99, "aqua") + glow(132, 367, 65, "white", 0.45), "vend")
    for i in range(22):
        x = rng.randint(244, 985)
        y = rng.randint(300, 373)
        a += pos(
            x,
            y,
            ambient(
                glow(0, 0, 10, "rose" if i % 2 else "aqua", 0.73) + rect(-1, -1, 3, 2, "#fff9de"),
                "glint",
                16 / rng.randint(3, 7),
                -rng.uniform(0, 8),
            ),
        )
    for i in range(3):
        a += pos(109, 297 + i * 28, ambient(glow(0, 0, 13, "white", 0.62), "glide", 16 / 5, -i))
    css(
        "shoot",
        "0%{opacity:0;transform:translate(0,0)}2%{opacity:1}10%,100%{opacity:0;transform:translate(-408px,126px)}",
    )
    streak = use("glowstar", 0, 0, 0.62)
    for i in range(24):
        streak += rect(3 * i, -0.93 * i, 4, 1.3, "#bcf9ff", f'opacity="{(24 - i) / 24}"')
    for x, y, delay in [(953, 140, -0.36), (711, 138, -10.65), (557, 165, -5.7)]:
        a += pos(x, y, mot(anim(streak, "shoot", 16, delay)))
    a += train() + lightflight(active) + pos(348, 476, cat())
    a += ellipse(644, 474, 154, 6, "#160d35", 0.67)
    a += film("kou", 496, 346, 1)

    def floating(t):
        k = ease((t - 0.532) / 0.156) - ease((t - 0.784) / 0.167)
        return tr((41 + 10 * sin(26 * t)) * k, (-136 + 8 * sin(33 * t)) * k, 1, (8 + 4 * sin(20 * t)) * k)

    kf("floatgirl", 144, floating)
    a += pos(715, 472, anim(film("nazuna", -85, -126, 1), "floatgirl"))
    for j in range(min(13, len(active))):
        x, y, _ = active[-1 - j]

        def tohome(t, x=x, y=y, j=j):
            r = clamp((t - 0.52 - 0.012 * j) / 0.27)
            f = smooth(r)
            b = sin(r * math.pi)
            return tr(
                143 + (x - 143) * f + 17 * sin(12 * r) * b,
                309 + (y - 309) * f + (46 + 15 * cos(j)) * b * sin(7 * r + j * 0.15),
                0.32 + 0.56 * b,
                0,
                b * 0.87,
            )

        kf("home" + str(j), 124, tohome)
        a += mot(anim(use("glowstar"), "home" + str(j)))
    batWing = path("M0 0L-3 -5 -8 -9 -16 -10 -12 -6 -11 -1 -7 -2 -5 1Z", "#180e38")
    for i in range(5):
        bat = ambient(
            batWing + group(batWing, 'transform="scale(-1 1)"'), "wing", 16 / (38 + i), -i / 7
        ) + ellipse(0, 0, 2.4, 4, "#180b33", 1)

        def arc(t, i=i):
            p = clamp((t - 0.05 * i) / 0.69)
            return tr(
                1140 - 1200 * p,
                245 + 41 * sin(11 * p + i * 0.3) - 15 * i + 14 * sin(23 * p),
                0.69 - 0.046 * i,
                11 * cos(31 * p),
                min(1, p * 15, (1 - p) * 9),
            )

        kf("bat" + str(i), 115, arc)
        a += mot(anim(bat, "bat" + str(i)))
    return a


def svg(days, user, streaks, mobile=False):
    """Build a self-contained, 16-second profile loop from the last 365 days."""
    global styles, defs, hot, ink, panel, muted, rng, DAYS, stats, username
    days = days[-365:]
    DAYS = {d: c for d, c, _ in days}
    username = user
    current, best = streaks(days)
    stats = (current, sum(DAYS.values()), best)
    styles, defs = ([], [])
    rng = random.Random(8551)
    hot, ink, panel, muted = ("#80f4ff", "#090822", "#19133a", "#c1abff")
    define()
    defs.append(gradient("fade", [(0, ink, 0.96), (0.62, ink, 0.65), (0.83, ink, 0.37), (1, ink, 0)]))
    cal, active = calendar_art(mobile)
    stage = asset("city", 0, 0, 1088, 544) + sky() + cal
    stage += rooftop(active)
    stage += dashboard(mobile)
    style = (
        "".join(styles)
        + ".cell{display:none}@supports (-moz-appearance:none){.direct{display:none}.cell{display:inline}}"
        + "@media(prefers-reduced-motion:reduce){*{animation:none!important}.moving{display:none}}"
    )
    title = (
        "Call of the Night · Tokyo"
        + f" | {username} · {stats[1]} contributions in 365 days through {max(DAYS)}. Current streak {stats[0]} days. Best {stats[2]} days."
    )
    s = f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" role="img" width="1088" height="644" viewBox="0 0 1088 644"><title>{title}</title><style>{style}</style><defs>{"".join(defs)}</defs>{stage}</svg>"""
    return s
