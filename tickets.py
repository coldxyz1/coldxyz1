"""Build the three self-contained project cards. Run python tickets.py after editing."""

import json
import random
from html import escape
from pathlib import Path

from tokyo import anim, disk, fade, gradient, group, line, path, pixel, pos, rect

ROOT = Path(__file__).parent
GLYPHS = json.loads((ROOT / "art/glyphs.json").read_text())["m"]
PROJECTS = {
    "nightjar": (
        "Nightjar",
        ("Lightweight music player", "for Windows, built in Rust."),
        "#ff99e1",
        "#f648b1",
    ),
    "dusty": ("Dusty", ("Find large games and files", "you rarely use."), "#ffcf77", "#ff7351"),
    "pulse": (
        "Pulse",
        ("Launch apps, search files", "and view clipboard history."),
        "#69faff",
        "#01addc",
    ),
}

CSS = """
@keyframes pulse{0%,100%{opacity:.42}50%{opacity:1}}
@keyframes shine{0%,62%,100%{opacity:0;transform:scale(.3)}79%{opacity:1;transform:scale(1.12)}}
@keyframes beam{0%,100%{opacity:.24}50%{opacity:.74}}
@keyframes twirl{to{transform:rotate(360deg)}}
@keyframes lift{0%,100%{transform:translateY(1px)}50%{transform:translateY(-2px)}}
@keyframes note{0%{opacity:0;transform:translate(0,0) rotate(0)}19%{opacity:1}55%{transform:translate(-5px,-10px) rotate(-8deg)}100%{opacity:0;transform:translate(4px,-23px) rotate(8deg)}}
@keyframes bar{0%,100%{transform:scaleY(.28)}21%{transform:scaleY(.85)}42%{transform:scaleY(.42)}65%{transform:scaleY(1)}85%{transform:scaleY(.6)}}
@keyframes file{0%,10%,100%{transform:translate(0,11px) rotate(0)}38%{transform:translate(1px,-7px) rotate(7deg)}60%{transform:translate(0,-4px) rotate(3deg)}82%{transform:translate(0,11px) rotate(0)}}
@keyframes flap{0%,10%,84%,100%{transform:scaleY(1)}40%,56%{transform:scaleY(.78)}}
@keyframes scan{0%,100%{transform:translate(-8px,2px)}37%{transform:translate(7px,-5px)}67%{transform:translate(5px,3px)}}
@keyframes typing{0%,100%{transform:scaleX(.25)}55%,72%{transform:scaleX(1)}}
@keyframes meteor{0%,73%{transform:translate(0,0);opacity:0}78%{opacity:.92}93%,100%{transform:translate(-75px,25px);opacity:0}}
@keyframes train{0%,10%{transform:translateX(300px)}86%,100%{transform:translateX(-210px)}}
@keyframes glimmer{0%,100%{opacity:.35}43%{opacity:1}}
@media(prefers-reduced-motion:reduce){*{animation:none!important}.transient{display:none}}
"""


def text(label, x, y, px, color):
    paths = []
    for char in label:
        advance, shape = GLYPHS[char]
        if shape:
            paths.append(pos(round(x, 3), y, path(shape, color), px / 1000))
        x += advance * px / 1000
    return "".join(paths)


def loop(s, name, duration, offset=0):
    return anim(s, name, duration, offset, "ease-in-out")


def transient(s):
    return group(s, 'class="transient"')


def sparkle(x, y, color, period, lag, size=1):
    star = path("M-1 -5H1V-2H2V-1H5V1H2V2H1V5H-1V2H-2V1H-5V-1H-2V-2H-1Z", color)
    return pos(x, y, loop(star, "shine", period, lag), size)


def skyline(index, accent, hot):
    """Multiple depths of apartments, rooftop lights and cables under a shared sky."""
    rng = random.Random(101 + index)
    a = rect(0, 0, 276, 150, "url(#sky)")
    a += fade(rect(0, 0, 276, 94, "url(#haze)"), 0.64)
    for _ in range(52):
        x, y = rng.randint(6, 270), rng.randint(4, 44)
        a += fade(rect(x, y, 1, 1, "#ffecff"), rng.choice([0.35, 0.61, 0.8]))
    for j in range(7):
        a += sparkle(
            rng.randint(10, 265),
            rng.randint(7, 38),
            "#fff4ff",
            rng.choice([3, 4, 6]),
            -j * 0.85,
            0.35 if j % 2 else 0.55,
        )
    a += pos(
        151,
        6,
        transient(
            anim(
                line("M0 0L15 -5", "#b4faff", 0.9) + disk(0, 0, 1.3, "white"),
                "meteor",
                12,
                -3 * index,
            )
        ),
    )
    for layer, color in enumerate(["#552a96", "#281653", "#100d32"]):
        x = -4
        while x < 276:
            w = rng.randint(7, 15) + layer * 5
            top = rng.randint(29, 51) + layer * 8
            if layer == 1 and x < 21:
                top -= 10
            a += rect(x, top, w, 96 - top, color)
            a += rect(x, top, w, 1, rng.choice(["#c969fc", "#7177fc", hot]), 'opacity=".75"')
            a += rect(x, top + 1, 2, 94 - top, "#13092a", 'opacity=".32"')
            if rng.random() < 0.57:
                a += rect(x + 3, top - 3, w // 3, 3, color)
            if rng.random() < 0.24:
                a += rect(x + 4, top - 9, 1, 9, color) + loop(
                    rect(x + 4, top - 10, 1.5, 1.5, "#ff91ac"), "pulse", 2, -x % 3 - 3
                )
            for y in range(top + 4, min(top + 24, 78), 4 + layer):
                for i in range(x + 3, x + w - 2, 4 + layer):
                    if rng.random() < 0.58:
                        lamp = rng.choice([accent, hot, "#ba9aff", "#8374ff", "#ffd0b6", "#81d6fe"])
                        panes = rect(i, y, 2 + layer, 1 + layer, lamp)
                        if rng.random() < 0.08:
                            panes = loop(panes, "beam", rng.choice([3, 4, 6]), -i % 5 - 5)
                        a += fade(panes, [0.58, 0.95, 0.8][layer])
            x += w
    a += rect(0, 0, 276, 150, "url(#shade)")
    return a


def nightjar():
    # A two-reel tape. The center spokes rotate independently of the shell.
    c = path("M5 0H74V3H78V50H75V54H3V51H0V4H5Z", "#100825")
    c += path("M5 2H73V4H76V49H73V51H5V49H2V5H5Z", "#8a398e")
    c += rect(3, 4, 71, 41, "#ff76bf") + rect(4, 3, 69, 2, "#ffd5fc") + rect(2, 7, 2, 35, "#ffc4fa")
    c += rect(7, 8, 64, 31, "#41205e") + rect(8, 9, 62, 27, "#ffd8ed")
    c += rect(8, 17, 62, 17, "#ff568b") + rect(8, 20, 62, 10, "#ffac72")
    c += rect(12, 12, 24, 2, "#7c376b") + rect(39, 12, 9, 2, "#be5790")
    c += path("M57 16l3 -6h3l-3 6ZM62 16l3 -6h3l-3 6Z", "#e6599a")
    c += (
        rect(18, 18, 42, 15, "#250f3c")
        + rect(32, 22, 14, 7, "#6b426e")
        + rect(34, 23, 10, 3, "#c894ab")
    )
    for x in (22, 56):
        c += disk(x, 25.5, 8.5, "#2c163f") + disk(x, 25.5, 6.6, "#ffe5f8")
        reel = disk(0, 0, 4.7, "#3e2755")
        for r in range(0, 360, 60):
            reel += group(rect(-1.3, -5, 2.6, 2.2, "#fff2eb"), f'transform="rotate({r})"')
        c += pos(x, 25.5, anim(reel, "twirl", 4))
    c += path("M14 51L19 40H59L64 51Z", "#622865") + path("M17 49L20 42H58L61 49Z", "#e162a4")
    for x in (21, 52):
        c += rect(x, 45, 5, 4, "#321a47")
    for x in (5, 70):
        for y in (5, 42):
            c += rect(x, y, 2, 2, "#482150")
    c = group(c, 'transform="rotate(-8 39 27)"')
    for x, y, d in ((-8, 20, 0), (75, 15, -1.7)):
        note = path("M0 0V-9L7 -11V-3H4V-1H9V-13L-2 -10V-3H-5V1H0Z", "#ffd1f7")
        c += pos(x, y, transient(loop(note, "note", 3.6, d)), 0.84)
    return c + sparkle(68, 1, "white", 4, -1)


def dusty():
    # Files rise out of the folder, pause and settle behind the front flap.
    folder = path("M1 4H5V1H30L39 9H71V12H75V53H2Z", "#21102d")
    folder += path("M4 5H7V3H29L37 11H70V14H73V49H4Z", "#e46940")
    folder += rect(6, 4, 23, 2, "#ffe4a8") + rect(6, 12, 64, 4, "#ffa54d")
    sheets = ""
    for x, rot, tint in [(8, -10, "#ffb1d1"), (19, 3, "#b39aff"), (33, 8, "#fff6d6")]:
        page = path("M0 0H23L30 7V33H0Z", tint, 'stroke="#442454" stroke-width="1.8"')
        page += path("M22 0V8H30Z", "#fa986b")
        for i, k in enumerate([16, 21, 13]):
            page += rect(5, 9 + i * 5, k, 2, "#a36395")
        sheets += pos(x, -3, group(page, f'transform="rotate({rot} 15 15)"'))
    folder += pos(38, 25, loop(pos(-38, -25, sheets), "file", 6))
    flap = path("M2 -35H76L72 -2H69V1H4V-2H2L-2 -31Z", "#341431")
    flap += path("M3 -33H74L70 -3H67V-1H5L0 -31Z", "#fe9b41")
    flap += path("M3 -33H74L72 -19H2L0 -31Z", "#ffcb5c") + rect(3, -33, 70, 3, "#fff0a8")
    flap += path("M9 -29H14L16 -7H12Z", "#ffeaa3")
    # A pixel gamepad on the folder.
    pad = path("M-13 6L-11 -4H-8V-6H-3V-4H3V-6H9V-4H11L13 6H8L5 3H-5L-9 6Z", "#572746")
    pad += (
        rect(-10, -1, 6, 2, "#fff3c9")
        + rect(-8, -3, 2, 6, "#fff3c9")
        + rect(5, 0, 2, 2, "#ff8abc")
        + rect(8, -2, 2, 2, "#79eeff")
    )
    flap += pos(39, -16, pad, 1.08)
    folder += pos(0, 52, loop(flap, "flap", 6))
    for j, (x, y) in enumerate([(3, 7), (71, 9), (83, 27), (-5, 31), (61, 48)]):
        folder += sparkle(x, y, "#fff3bf", 3, -0.56 * j, 1.05)
    return group(folder, 'transform="rotate(5 37 26)"')


def pulse():
    # Retro monitor, live search prompt and a magnifier scanning its results.
    a = path("M3 0H63V3H67V47H64V50H4V47H0V3H3Z", "#110e30")
    a += (
        rect(2, 3, 63, 42, "#5176b6") + rect(4, 2, 57, 42, "#a1f2ff") + rect(6, 2, 52, 2, "#ecffff")
    )
    a += rect(7, 6, 50, 31, "#29527a") + rect(9, 8, 47, 27, "#0c153a")
    a += rect(12, 11, 40, 9, "#285280") + rect(14, 13, 2, 4, "#a4fbff")
    a += pos(18, 14, loop(rect(0, 0, 27, 2, "#69faff"), "typing", 4))
    for x, w, y in [(14, 20, 23), (14, 32, 27), (14, 13, 31)]:
        a += rect(x, y, 3, 2, "#ff80d4") + rect(x + 5, y, w, 2, "#468fc0")
    a += rect(8, 40, 17, 2, "#4e86a4") + loop(rect(51, 39, 4, 3, "#22c891"), "pulse", 2)
    a += (
        path("M25 47H43V51H50V56H17V51H25Z", "#19153b")
        + rect(27, 47, 14, 5, "#669bc6")
        + rect(19, 52, 29, 2, "#cbfaff")
    )
    glass = (
        line("M9 10L21 23", "#140e34", 10)
        + line("M9 10L21 23", "#28c2d5", 6)
        + line("M11 10L22 21", "#a0fdfd", 2)
    )
    glass += (
        disk(0, 0, 16, "#111234")
        + disk(0, 0, 14, "#41f2f5")
        + disk(0, 0, 11, "#12609b")
        + disk(0, 0, 9, "#132b5c")
    )
    glass += line("M-8 -3L-4 -7H1", "#ebffff", 2.5) + rect(2, 5, 4, 2, "#7eeaff")
    a += pos(52, 29, loop(glass, "scan", 6))
    return group(a, 'transform="rotate(-4 34 27)"') + sparkle(64, 2, "#cfffff", 3, -2)


def scene(index, accent, hot):
    a = skyline(index, accent, hot)
    if index == 0:
        a += disk(67, 23, 20, "url(#bloom)", 0.46) + path(
            "M68 10A12 12 0 1 0 81 26A11 11 0 0 1 68 10", "#fff0e6"
        )
        a += sparkle(76, 15, "#fffdee", 3, 0, 0.8)

    if index == 1:
        # Tokyo Tower with its observation decks and aircraft warning light.
        a += disk(77, 32, 28, "url(#bloom)", 0.59)
        a += path("M59 60L69 46 75 29 76 16H78L80 29 85 46 95 60H88L77 43 65 60Z", "#fa5b72")
        a += line("M61 58L70 45 77 19 84 45 94 58M77 21V8M70 45H85M73 33H81", "#ffe599", 1.35)
        a += (
            rect(68, 39, 18, 4, "#ffe091")
            + rect(71, 40, 13, 1.5, "#ff496f")
            + rect(73, 24, 8, 2, "#ffedab")
        )
        a += loop(disk(77, 8, 2, "#ff7177") + disk(77, 8, 6, "url(#bloom)"), "pulse", 2)
    if index == 2:
        a += rect(0, 51, 276, 4, "#120b32") + rect(0, 51, 276, 1, "#da9fff")
        for x in range(15, 276, 54):
            a += path(f"M{x} 54h18l-7 6v7h-5v-7Z", "#181038")
        cars = ""
        for i in range(5):
            car = (
                rect(0, 0, 40, 10, "#29214f")
                + rect(1, 1, 39, 1, "#c7ffff")
                + rect(1, 8, 39, 1, "#ea6aac")
            )
            for j in range(6):
                car += rect(2 + j * 6, 3, 4, 3, "#9bfeff" if j % 2 else "#ffe6d9")
            cars += pos(i * 41, 0, car)
        a += pos(0, 40, transient(anim(cars + disk(0, 6, 9, "url(#bloom)"), "train", 8, -2)))
    pole = 14 if index != 1 else 30
    a += rect(pole, 19, 3, 40, "#151135") + rect(pole - 6, 23, 16, 2, "#151135")
    a += line(f"M-3 19L{pole} 25Q65 43 128 -3M-5 23L{pole} 27Q58 47 142 -3", "#171339", 1.1)
    a += rect(0, 0, 276, 150, "url(#legible)")
    return a


def equalizer(x, y, accent):
    return "".join(
        pos(x + i * 5, y, loop(rect(0, -13, 3, 13, accent), "bar", [1.2, 1.5, 2][i % 3], -i * 0.23))
        for i in range(8)
    )


def card(slug, index, width):
    name, description, accent, hot = PROJECTS[slug]
    boundary = "M10 1H266L275 10V140L266 149H10L1 140V10Z"
    defs = gradient(
        "sky",
        [
            (0, "#090927", 1),
            (0.12, "#201458", 1),
            (0.35, "#70259d", 1),
            (0.62, "#15112e", 1),
            (1, "#0e0c25", 1),
        ],
    )
    defs += gradient("haze", [(0, hot, 0), (0.58, hot, 0.64), (1, hot, 0)])
    defs += gradient(
        "shade", [(0, "#100d2b", 0), (0.34, "#100d2b", 0), (0.5, "#100d2b", 1), (1, "#0c0b21", 1)]
    )
    defs += gradient(
        "legible",
        [(0, "#100d2b", 0), (0.32, "#100d2b", 0), (0.45, "#100d2b", 1), (1, "#0c0b21", 1)],
    )
    defs += gradient("bloom", [(0, accent, 0.95), (1, hot, 0)], True)
    wide = width == 696
    if wide:
        boundary = "M10 1H396L405 10V96L396 105H10L1 96V10Z"
        defs += gradient(
            "scrim", [(0, "#100d2b", 1), (0.5, "#100d2b", 1), (0.655, "#100d2b", 0)]
        ).replace('x2="0" y2="1"', 'x2="1" y2="0"')
    defs += '<clipPath id="frame">' + path(boundary, "white") + "</clipPath>"
    backdrop = scene(index, accent, hot)
    art = (nightjar, dusty, pulse)[index]()
    arrow = path("M0 10L8 2H2V0H12V10H10V4L2 12Z", accent)
    if wide:
        city = pos(181, 0, backdrop)
        a = rect(0, 0, 406, 106, "#100d2b") + city + rect(0, 0, 406, 106, "url(#scrim)")
        a += disk(335, 51, 60, "url(#bloom)", 0.67) + pos(
            293, 25, loop(art, "lift", 4, -index), 1.08
        )
        a += pixel(name.upper(), 18, 17, 2.6, accent, weight=0.14)
        if index == 0:
            a += equalizer(154, 35, accent)
        for i, words in enumerate(description):
            a += text(words, 18, 62 + 21 * i, 14.4, "#f1ebff")
        a += pos(379, 81, arrow)
    else:
        a = backdrop
        a += disk(222, 47, 51, "url(#bloom)", 0.69)
        a += pos(178 if index != 2 else 184, 25, loop(art, "lift", 4, -index))
        a += pixel(name.upper(), 16, 67, 2.4, accent, weight=0.15)
        if index == 0:
            a += equalizer(137, 83, accent)
        for i, words in enumerate(description):
            a += text(words, 16, 108 + 19 * i, 14.4 if width == 216 else 13.4, "#f1ebff")
        a += pos(245, 116, arrow, 1.15)
    a += path(boundary, "none", f'stroke="{accent}" stroke-width="1.5" opacity=".58"')
    a += line(
        "M1 22V10L10 1H39M367 105H396L405 96V78"
        if wide
        else "M1 22V10L10 1H39M237 149H266L275 140V122",
        accent,
        2,
    )
    w, h = (406, 106) if wide else (276, 150)
    caption = escape(name + ". " + " ".join(description))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{round(width * h / w, 2)}" viewBox="0 0 {w} {h}" role="img">'
        f"<title>{caption}</title><defs>{defs}</defs><style>{CSS}</style>"
        + group(a, 'clip-path="url(#frame)"')
        + "</svg>\n"
    )


if __name__ == "__main__":
    out = ROOT / "tickets"
    out.mkdir(exist_ok=True)
    # Intrinsic widths pair with the README picture sources so rows wrap as a set.
    for index, slug in enumerate(PROJECTS):
        for suffix, width in [("", 276), ("-compact", 216), ("-wide", 696)]:
            (out / f"{slug}{suffix}.svg").write_text(card(slug, index, width), encoding="utf-8")
