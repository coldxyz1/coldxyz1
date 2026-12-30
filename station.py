"""Draws the profile README: a seaside station at dusk where every lantern in the sky is a day with commits.

    python station.py --user coldxyz1 --out dist        (needs GITHUB_TOKEN)
    python station.py --data days.json --out dist       ([["2026-01-28", 4, 2], ...])
"""
import argparse, base64, datetime as dt, io, json, os, random, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
SMALL = ImageFont.truetype(str(HERE / "fonts/tiny5.ttf"), 8)
MEDIUM = ImageFont.truetype(str(HERE / "fonts/tiny5.ttf"), 16)
NAME = ImageFont.truetype(str(HERE / "fonts/jersey15.ttf"), 30)

H = 270
CX, CY = 8, 10            # one day in the sky
TOP = 29                  # y of the Sunday row
RAIL = 160                # y the wheels stand on
LOOP = 18                 # seconds between trains
SPEED = 105               # art pixels per second
PAPER, INK, CORAL = "#ebe4f0", "#1d1f4b", "#e4575a"


# ---------------------------------------------------------------- data

def fetch(user):
    query = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
      weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": {"u": user}}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "station"})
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
    tail = days if days[-1][1] else days[:-1]     # today may still be empty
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


# ---------------------------------------------------------------- drawing

def rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def canvas(w, h):
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    return im, d


def png(im, scale=3):
    im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def image(im, x, y, extra="", scale=3):
    return f'<image x="{x}" y="{y}" width="{im.width}" height="{im.height}" href="{png(im, scale)}" {extra}/>'


LANTERNS = {
    1: [".oo.", "oyyo", "oyyo", "oyyo", ".rr."],
    2: [".ooo.", "oyyyo", "oyyyo", "oywyo", ".rrr."],
    3: [".oooo.", "oyyyyo", "oyyyyo", "oywwyo", "oywwyo", ".rrrr."],
    4: [".ooooo.", "oyyyyyo", "oyywyyo", "oywwwyo", "oywwwyo", ".oywyo.", "..rrr.."],
}
FLAME = {1: dict(o="#c9714f", y="#f0a765", w="#ffd98f", r="#7c3a4a"),
         2: dict(o="#e58450", y="#ffb865", w="#fff0b8", r="#8d3f49"),
         3: dict(o="#f4934f", y="#ffc873", w="#fff6cf", r="#9c4448"),
         4: dict(o="#ffa552", y="#ffd984", w="#fffbe6", r="#ab4a48")}


def lantern(level):
    rows = LANTERNS[level]
    w = len(rows[0])
    out = []
    for key, colour in FLAME[level].items():
        d = "".join(f"M{x} {y}h1v1h-1z" for y, row in enumerate(rows) for x, c in enumerate(row) if c == key)
        if d:
            out.append(f'<path fill="{colour}" d="{d}"/>')
    r = 3 + level * 2.2
    return (f'<g id="l{level}"><circle r="{r:.1f}" fill="url(#g)"/>'
            f'<g transform="translate({-w / 2:g} {-len(rows) / 2:g})" shape-rendering="crispEdges">{"".join(out)}</g></g>')


def train(cars=4):
    """Local train, seen from the side, heading right."""
    cw, h = 48, 20
    im, d = canvas(cars * cw + 12, h)
    for i in range(cars):
        x0, x1 = i * cw, i * cw + cw - 3
        last = i == cars - 1
        d.rectangle((x0, 4, x1, 16), fill="#d8cbdc")
        d.line((x0 + 1, 3, x1 - 1, 3), fill="#8d7fa3")
        d.line((x0 + 1, 4, x1 - 1, 4), fill="#f6d9cf")
        d.rectangle((x0, 13, x1, 14), fill=CORAL)
        d.line((x0, 16, x1, 16), fill="#8b7a9b")
        d.rectangle((x0 + 2, 17, x1 - 2, 17), fill="#2b2347")
        for wx in (x0 + 5, x0 + 10, x1 - 11, x1 - 6):
            d.rectangle((wx, 18, wx + 2, 19), fill="#1b1738")
        if not last:
            d.rectangle((x1 + 1, 6, x1 + 2, 15), fill="#2b2347")
        for a, b in ((3, 8), (17, 22), (24, 29), (38, 42)):                # windows
            d.rectangle((x0 + a, 6, x0 + b, 10), fill="#ffdc8c")
            d.line((x0 + a, 6, x0 + b, 6), fill="#fff3c9")
        for a in (11, 32):                                                 # doors
            d.rectangle((x0 + a, 5, x0 + a + 3, 15), fill="#b9a9c4")
            d.rectangle((x0 + a + 1, 6, x0 + a + 2, 10), fill="#ffdc8c")
        for a in ((5, 26) if i % 2 else (19, 40)):                         # passengers
            d.rectangle((x0 + a, 8, x0 + a + 1, 10), fill="#5b3a55")
        if i % 2:                                                          # pantograph
            d.line([(x0 + 20, 2), (x0 + 23, 0), (x0 + 26, 2)], fill="#5a4c78")
            d.line((x0 + 20, 0, x0 + 26, 0), fill="#5a4c78")
        else:
            d.rectangle((x0 + 15, 2, x0 + 28, 2), fill="#75688f")
    e = cars * cw - 3                                                      # nose
    d.line((e, 3, e, 4), fill=(0, 0, 0, 0))
    d.rectangle((e - 3, 6, e, 10), fill="#27305f")
    d.line((e - 2, 6, e, 6), fill="#8fa3d8")
    d.point((e, 12), fill="#fffbe0")
    d.point((0, 12), fill="#ff5a4d")
    return im


def sign(user, now, best, w):
    """Station nameplate on two posts: this stop is the name, its neighbours are the streaks."""
    h = 60
    im, d = canvas(w, 88)
    for px in (12, w - 15):
        d.rectangle((px, h - 2, px + 2, 85), fill="#4a4568")
        d.line((px, h - 2, px, 85), fill="#8a7fa6")
        d.line((px - 1, 86, px + 3, 86), fill="#2b2745")
    d.rounded_rectangle((0, 0, w - 1, h - 1), 2, fill="#4a4568")
    d.rounded_rectangle((1, 1, w - 2, h - 2), 1, fill=PAPER)
    d.line((2, h - 2, w - 3, h - 2), fill="#b7a9c6")
    d.line((w - 2, 2, w - 2, h - 3), fill="#ffd9a8")
    mid = w // 2
    d.text((mid, 26), user, font=NAME, fill=INK, anchor="ms")
    d.rectangle((1, 34, w - 2, 39), fill=CORAL)
    d.rectangle((mid - 4, 32, mid + 4, 41), fill=PAPER)
    d.rectangle((mid - 3, 33, mid + 3, 40), fill=INK)
    d.rectangle((mid - 1, 35, mid + 1, 38), fill="#ffc873")
    d.text((6, 54), str(now), font=MEDIUM, fill=INK, anchor="ls")
    d.text((8 + MEDIUM.getlength(str(now)), 54), "day streak", font=SMALL, fill="#4b4874", anchor="ls")
    right = "day record"
    d.text((w - 6, 54), right, font=SMALL, fill="#4b4874", anchor="rs")
    d.text((w - 8 - SMALL.getlength(right), 54), str(best), font=MEDIUM, fill=INK, anchor="rs")
    return im


def frames():
    """The breeze picks up when the train goes by. Returns CSS keyframes for the sprite strip."""
    calm = [(0, 0), (1.4, 8), (1.8, 7), (2.2, 8), (2.6, 0), (3.4, 9), (3.6, 0)]
    gust = [(4.6, 1), (4.8, 2), (5.0, 3), (5.2, 2), (5.4, 3), (5.6, 4), (5.9, 3), (6.1, 2), (6.3, 3),
            (6.5, 2), (6.7, 5), (6.9, 2), (7.1, 5), (7.3, 6), (7.6, 7), (7.9, 8), (8.2, 0)]
    rest = [(10, 8), (10.4, 7), (10.8, 8), (11.2, 0), (12.6, 9), (12.75, 0), (12.9, 9), (13.05, 0),
            (14.4, 8), (14.8, 1), (15.2, 8), (15.6, 0)]
    out = [f"{t / LOOP * 100:.2f}%{{transform:translateX({-128 * f}px)}}" for t, f in calm + gust + rest]
    return "".join(out) + "100%{transform:translateX(0)}"


def svg(days, user, mobile=False):
    total = sum(c for _, c, _ in days)
    now, best = streaks(days)
    W, off = (240, 240) if mobile else (480, 0)          # the phone version is the right half of the scene
    weeks = weeks_of(days)[-25:] if mobile else weeks_of(days)[-53:]
    left = 8 if mobile else 14
    rnd = random.Random(4)
    girl_x = 104 if mobile else 316
    girl_y = 135
    sw = 118 if mobile else 148
    sign_x, sign_y = (5, 158) if mobile else (62, 158)

    # everything that does not move goes into one picture
    base = Image.open(HERE / "art/dusk.png").convert("RGBA").crop((off, 0, off + W, H))
    layer, d = canvas(W, H)
    for x, week in enumerate(weeks):
        for row, (date, count, _) in week.items():
            if not count:
                px, py = left + x * CX + 3, TOP + row * CY + 4
                d.point((px, py), fill=(190, 178, 240, 120))
    seen = None
    for x, week in enumerate(weeks):
        first = week[min(week)][0]
        if first.month != seen and x < len(weeks) - 2:
            if seen is not None or first.day <= 14:
                d.text((left + x * CX + 1, 25), first.strftime("%b"), font=SMALL, fill="#aeb4ee", anchor="ls")
            seen = first.month
    head = f"{total} contribution{'' if total == 1 else 's'} in the last year"
    d.text((left + 1, 12), head, font=SMALL, fill="#ffffff", anchor="ls")
    note = "Each lantern is a day I wrote code"
    if not mobile:
        d.text((left + CX * 53 - 2, 12), note, font=SMALL, fill="#ffcf96", anchor="rs")
    base.alpha_composite(layer)
    ground, d = canvas(W, H)
    d.ellipse((girl_x + 10, 251, girl_x + 118, 263), fill=(22, 16, 44, 110))
    d.ellipse((sign_x + 4, 240, sign_x + sw - 4, 247), fill=(22, 16, 44, 90))
    base.alpha_composite(ground)

    unit = lambda n: "day" if n == 1 else "days"
    label = (f"Pixel-art anime scene: a girl with headphones and a black cat wait at a seaside station at dusk. "
             f"Every lantern in the sky is a day {user} wrote code. {total} contributions in the last year, "
             f"current streak {now} {unit(now)}, best streak {best} {unit(best)}.")
    out = []
    add = out.append
    tr = train(3 if mobile else 4)
    trip = (W + tr.width + 40) / SPEED
    start = 5.1 - (girl_x + 30 + 20) / SPEED                # nose passes the bench when the gust begins
    a, b = start / LOOP * 100, (start + trip) / LOOP * 100
    run = W + tr.width + 40
    add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W * 2}" height="{H * 2}" '
        f'role="img" aria-label="{label}"><title>{label}</title><style>'
        f"@keyframes train{{0%,{a:.2f}%{{transform:none}}{b:.2f}%,100%{{transform:translateX({run}px)}}}}"
        f"@keyframes girl{{{frames()}}}"
        "@keyframes rise{0%{opacity:0;transform:translate(-6px,70px)}25%{opacity:1}100%{opacity:1;transform:none}}"
        "@keyframes bob{0%,100%{transform:translateY(-.7px)}50%{transform:translateY(.9px)}}"
        "@keyframes tw{0%,100%{opacity:.15}50%{opacity:1}}"
        "@keyframes gl{0%,100%{opacity:0}40%,60%{opacity:.85}}"
        "@keyframes lamp{0%,100%{opacity:.85}48%{opacity:1}50%{opacity:.6}52%{opacity:1}}"
        "@keyframes star{0%,62%{opacity:0;transform:none}62.5%{opacity:1}66%,100%{opacity:0;transform:translate(-90px,34px)}}"
        "@keyframes moth{0%{transform:translate(0,0)}25%{transform:translate(7px,4px)}50%{transform:translate(2px,8px)}75%{transform:translate(-6px,3px)}100%{transform:translate(0,0)}}"
        f".t{{animation:train {LOOP}s linear infinite}}.y{{animation:girl {LOOP}s step-end infinite}}"
        ".r{animation:rise 3.2s cubic-bezier(.2,.7,.3,1) backwards}.b{animation:bob 5s ease-in-out infinite}"
        ".w{animation:tw 4s ease-in-out infinite}.g{animation:gl 3.4s steps(4) infinite}"
        f".k{{animation:lamp 7s linear infinite}}.s{{animation:star {LOOP}s linear infinite}}.m{{animation:moth 2.6s linear infinite}}"
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}.g,.s{display:none}}"
        "</style><defs>"
        '<radialGradient id="g"><stop offset="0" stop-color="#ffc06a" stop-opacity=".6"/>'
        '<stop offset=".45" stop-color="#ff9a5c" stop-opacity=".2"/><stop offset="1" stop-color="#ff8a5c" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="q" x1="1" x2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient>'
        f'{"".join(lantern(i) for i in LANTERNS)}<clipPath id="c"><rect width="{W}" height="{H}" rx="5"/></clipPath></defs><g clip-path="url(#c)">')
    add(image(base, 0, 0))

    for _ in range(W // 16):                                # stars
        x, y = rnd.randrange(4, W - 4), rnd.randrange(3, 100)
        add(f'<rect class="w" style="animation-delay:{-rnd.uniform(0, 4):.1f}s" x="{x}" y="{y}" width="1" height="1" fill="#dfe3ff"/>')
    add(f'<path class="s" d="M{W * .72:.0f} 32l16 -6" stroke="url(#q)" stroke-width="1"/>')

    for _ in range(W // 9):                                 # light on the water
        warm = rnd.random() < .6
        x = round(rnd.gauss(204, 34)) - off if warm else rnd.randrange(W)
        y, n = rnd.choice([rnd.randrange(143, 157), rnd.randrange(184, 217)]), rnd.choice((2, 3, 4, 6))
        add(f'<rect class="g" style="animation-delay:{-rnd.uniform(0, 3.4):.1f}s" x="{x}" y="{y}" width="{n}" height="1" fill="{"#ffb09a" if warm else "#7f8fe0"}"/>')

    # train and its reflection
    add('<g class="t">')
    add(image(tr, -tr.width - 20, RAIL - 20))
    glow = []
    for i in range(tr.width // 48):
        for a0 in (3, 17, 24, 38):
            for y in range(184, 212, 3):
                n = 6 - (y - 184) // 7
                glow.append(f"M{-tr.width - 20 + i * 48 + a0 + (y * 7) % 3} {y}h{n}v1h-{n}z")
    add(f'<path d="{"".join(glow)}" fill="#ffd48a" opacity=".38"/></g>')

    lit = [(date, x, row, level) for x, w in enumerate(weeks) for row, (date, count, level) in w.items() if count]
    lit.sort()
    for i, (date, x, row, level) in enumerate(lit):         # lanterns go up in the order the days happened
        wait = .3 + 3.5 * i / max(1, len(lit))
        add(f'<g transform="translate({left + x * CX + 3.5} {TOP + row * CY + 4.5})"><g class="r" style="animation-delay:{wait:.2f}s">'
            f'<use class="b" style="animation-delay:{-rnd.uniform(0, 5):.1f}s" href="#l{max(1, level)}"/></g></g>')

    lx, ly = 455 - off, 75                                  # platform lamp
    add(f'<circle class="k" cx="{lx}" cy="{ly}" r="30" fill="url(#g)"/>')
    for i in range(2):
        add(f'<rect class="m" style="animation-delay:{-i * 1.1}s;animation-duration:{2.3 + i * .9}s" x="{lx - 3 + i * 5}" y="{ly - 1 + i * 3}" width="1" height="1" fill="#fff3cf"/>')

    add(image(sign(user, now, best, sw), sign_x, sign_y))
    strip = Image.open(HERE / "art/girl.png").convert("RGBA")
    add(f'<svg x="{girl_x}" y="{girl_y}" width="128" height="128" viewBox="0 0 128 128">{image(strip, 0, 0, 'class="y"')}</svg>')
    add("</g></svg>")
    return "".join(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default="coldxyz1")
    ap.add_argument("--data")
    ap.add_argument("--out", default="dist")
    args = ap.parse_args()
    days = json.loads(Path(args.data).read_text()) if args.data else fetch(args.user)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "station.svg").write_text(svg(days, args.user))
    (out / "station-mobile.svg").write_text(svg(days, args.user, mobile=True))
