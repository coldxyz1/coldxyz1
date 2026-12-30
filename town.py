"""Draws the profile README: a snowy town where every window is one day of the year.

    python town.py --user coldxyz1 --out dist        (needs GITHUB_TOKEN)
    python town.py --data days.json --out dist       ([["2026-01-28", 4, 2], ...])
"""
import argparse, base64, datetime as dt, io, json, math, os, random, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
SMALL = ImageFont.truetype(str(HERE / "fonts/tiny5.ttf"), 8)
MEDIUM = ImageFont.truetype(str(HERE / "fonts/tiny5.ttf"), 16)
LARGE = ImageFont.truetype(str(HERE / "fonts/tiny5.ttf"), 24)

H = 252            # canvas height in art pixels
FLOORS = 108       # y of the top (Sunday) windows
PITCH_X, PITCH_Y = 7, 9
SHOP = FLOORS + 7 * PITCH_Y - 1
STREET = SHOP + 17

SKY = ["#0a0f2c", "#0d1538", "#121e4a", "#182a5e", "#1f3a73", "#2a4d88", "#3a659c"]
SNOW, SNOW_MID, SNOW_DIM, SNOW_DARK = "#dce9ff", "#a9c0ee", "#6f8bcb", "#46609f"
WALLS = [("#6b2f42", "#833d50"), ("#24525c", "#30666f"), ("#7a5236", "#8f6545"),
         ("#443466", "#56447c"), ("#355047", "#456357"), ("#70405f", "#875274"),
         ("#34497a", "#435b90")]
GLASS = "#121a3c"
LIT = {1: ("#b9793a", "#d9984a"), 2: ("#f0a944", "#ffc766"),
       3: ("#ffc65a", "#ffe19a"), 4: ("#ffe08a", "#fff7d6")}


# ---------------------------------------------------------------- data

def fetch(user):
    query = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
      weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": {"u": user}}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "town"})
    body = json.load(urllib.request.urlopen(req, timeout=30))
    if body.get("errors"):
        raise SystemExit(body["errors"])
    levels = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
    cal = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return [[d["date"], d["contributionCount"], levels.index(d["contributionLevel"])]
            for w in cal["weeks"] for d in w["contributionDays"]]


def load(path):
    """Sparse list of active days; the gaps are filled up to the last date."""
    raw = json.loads(Path(path).read_text())
    known = {d: (c, l) for d, c, l in raw["days"]}
    day, end, out = dt.date.fromisoformat(raw["from"]), dt.date.fromisoformat(raw["to"]), []
    while day <= end:
        out.append([day.isoformat(), *known.get(day.isoformat(), (0, 0))])
        day += dt.timedelta(1)
    return out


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


def group(days):
    """Weeks (Sunday first), then runs of weeks per month. One month = one house."""
    weeks, houses = [], []
    for d, count, level in days:
        date = dt.date.fromisoformat(d)
        row = (date.weekday() + 1) % 7
        if row == 0 or not weeks:
            weeks.append({})
        weeks[-1][row] = (date, count, level)
    for w in weeks:
        last = w[max(w)][0]
        key = (last.year, last.month)
        if houses and houses[-1]["key"] == key:
            houses[-1]["weeks"].append(w)
        else:
            houses.append({"key": key, "name": last.strftime("%b"), "weeks": [w]})
    if len(houses[0]["weeks"]) < 2:
        houses[1]["weeks"] = houses.pop(0)["weeks"] + houses[0]["weeks"] if len(houses) > 1 else houses[0]["weeks"]
    if len(houses) > 1 and len(houses[-1]["weeks"]) < 2:       # a month that has just begun
        houses[-2]["weeks"] += houses.pop()["weeks"]
    return houses


# ---------------------------------------------------------------- painting

def rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))


BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def ridge(width, rnd, base, amp, step):
    """Jagged skyline with sharp summits. Returns heights and the summit list."""
    pts, x = [], -step
    while x < width + step * 2:
        pts.append((x, base - rnd.uniform(.35, 1) * amp))
        x += rnd.uniform(.35, .6) * step
        pts.append((x, base - rnd.uniform(0, .3) * amp))
        x += rnd.uniform(.35, .6) * step
    ys = []
    for px in range(width):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            if x0 <= px < x1:
                ys.append(y0 + (y1 - y0) * (px - x0) / (x1 - x0) + rnd.choice((-1, 0, 0, 1)))
                break
    return ys, pts[::2]


def mountains(px, width, rnd, base, amp, step, lit, shade, rock, floor):
    ys, tops = ridge(width, rnd, base, amp, step)
    wob = [rnd.uniform(-2, 2) for _ in range(H)]
    for x in range(width):
        sx, sy = min(tops, key=lambda p: abs(p[0] - x))
        for y in range(max(0, round(ys[x])), floor):
            depth = y - sy
            edge = sx + math.sin(depth * .35) * 3 + wob[y] + depth * .18
            left = x < edge
            c = lit if left else shade
            snowline = 13 + 5 * math.sin(x * .55) + 4 * math.sin(x * .21 + 2)
            if depth > snowline:
                c = rock if (left or BAYER[y % 4][x % 4] < 11) else mix(rock, "#0a0f2c", .3)
                if left and depth < snowline + 9 and BAYER[y % 4][x % 4] < 5:
                    c = lit
            px[x, y] = rgb(c)


def pine(d, x, y, h, dark, snow=SNOW_MID):
    """Pine standing on (x, y)."""
    d.line((x, y - 2, x, y), fill="#1a1530")
    for i in range(h):
        half = (i % 5) * .7 + i * .24
        yy = y - 2 - h + i
        d.line((x - half, yy, x + half, yy), fill=dark)
        if i % 5 == 4:
            d.line((x - half, yy, x - half * .2, yy), fill=snow)
    d.point((x, y - 3 - h), fill=SNOW)


def text(d, x, y, s, font, fill, anchor="la"):
    d.text((x, y), s, font=font, fill=fill, anchor=anchor)


def roof(d, kind, x0, x1, base, rnd, wall):
    """Gable and snow cap over a house. Returns the highest y."""
    mid, w = (x0 + x1) // 2, x1 - x0
    dark = mix(wall, "#0a0f2c", .35)
    if kind == "steep":
        h = max(9, w // 2 + 4)
        rows = [(i / h) * w / 2 for i in range(h + 1)]
    elif kind == "stepped":
        n = 4
        h = n * 5
        rows = [max(2, math.ceil((i // 5 + 1) / n * w / 2)) for i in range(h)]
    elif kind == "bell":
        h = w // 2 + 3
        rows = [(1 - math.cos((i / h) * math.pi)) / 2 * w / 2 + 1 for i in range(h + 1)]
    else:                                             # mansard
        h = 13
        rows = [w / 2 - 6 + min(6, i * .55) for i in range(h)]
    top = base - len(rows)
    prev = 0
    for i, half in enumerate(rows):
        y = top + i
        half = min(half, w / 2)
        d.line((mid - half, y, mid + half, y), fill=wall if kind != "mansard" else dark)
        cap = 2 if i > 1 else 9
        if kind == "stepped" and i % 5 < 2:
            d.line((mid - half, y, mid - prev, y), fill=SNOW if i % 5 == 0 else SNOW_MID)
            d.line((mid + prev, y, mid + half, y), fill=SNOW_MID if i % 5 == 0 else SNOW_DIM)
            if i < 2:
                d.line((mid - half, y, mid + half, y), fill=SNOW)
        elif kind in ("steep", "bell"):
            d.line((mid - half - 1, y, mid - max(0, half - cap), y), fill=SNOW)
            d.line((mid + max(0, half - cap), y, mid + half + 1, y), fill=SNOW_DIM if i > 2 else SNOW_MID)
        elif kind == "mansard" and i < 4:
            d.line((mid - half, y, mid + half, y), fill=(SNOW, SNOW, SNOW_MID, SNOW_DIM)[i])
        if kind == "stepped" and i % 5 == 4:
            prev = half
    if kind == "mansard":                             # two dormers
        for dx in ((-w // 4, w // 4) if w > 24 else (0,)):
            cx = mid + dx
            d.rectangle((cx - 3, base - 8, cx + 3, base - 1), fill=wall)
            d.line((cx - 4, base - 9, cx + 4, base - 9), fill=SNOW)
            d.rectangle((cx - 1, base - 6, cx + 1, base - 3), fill=GLASS)
    elif w > 14:                                      # attic window
        y = base - 7
        d.rectangle((mid - 1, y, mid + 1, y + 3), fill=GLASS)
        d.line((mid - 2, y + 4, mid + 2, y + 4), fill=SNOW_DIM)
    return top


def street_y(x, width):
    """Crest of the foreground run the sled rides on."""
    t = x / width
    return STREET + 9 + 17 * t + 2.2 * math.sin(t * 9 + .4)


def paint(days, title, mobile):
    houses = group(days)
    if mobile:
        houses = houses[-6:]
    cols = sum(len(h["weeks"]) for h in houses)
    town = cols * PITCH_X + 4 * len(houses)
    width = town + (26 if mobile else 44)
    rnd = random.Random(11)
    im = Image.new("RGB", (width, H))
    px, d = im.load(), ImageDraw.Draw(im)
    d.fontmode = "1"

    # sky
    for y in range(H):
        t = min(y / 104, .999) * (len(SKY) - 1)
        for x in range(width):
            i = int(t) + (t % 1 > (BAYER[y % 4][x % 4] + .5) / 16)
            px[x, y] = rgb(SKY[min(i, len(SKY) - 1)])
    for _ in range(width // 7):
        x, y = rnd.randrange(width), rnd.randrange(62)
        px[x, y] = rgb(rnd.choice(("#5a77b8", "#8fb0ea", "#dce9ff")))

    # mountains, then the hill that carries the name
    mountains(px, width, rnd, 84, 46, 78, "#7f9bd6", "#3f5b9b", "#2b4380", FLOORS)
    mountains(px, width, rnd, 100, 34, 54, "#a5bdec", "#3a5493", "#22366d", FLOORS)
    mid = width / 2
    for x in range(width):
        top = 72 + ((x - mid) / width) ** 2 * 95 + math.sin(x * .13) * 1.3
        for y in range(round(top), STREET):
            k = (y - top) / 30 + BAYER[y % 4][x % 4] / 40
            px[x, y] = rgb(SNOW_MID if k < .12 else "#5f7cc0" if k < .4 else "#42609f" if k < .8 else "#2c447f" if k < 1.7 else "#22376d")
    span = LARGE.getlength(title)
    for x in range(4, width, 6):
        if abs(x - mid) > span / 2 + 8:
            top = 72 + ((x - mid) / width) ** 2 * 95
            pine(d, x + rnd.randint(-2, 2), round(top) + rnd.randint(3, 14), rnd.randint(9, 16), "#17294f", "#6f8bcb")

    # the name, standing on the hill like a hillside sign
    tx, ty = round(mid - span / 2), 50
    for i in range(tx + 4, round(tx + span), 9):
        d.line((i, ty + 18, i, ty + 27), fill="#26396f")
    sign = Image.new("L", im.size)
    sd = ImageDraw.Draw(sign)
    sd.fontmode = "1"
    sd.text((tx, ty), title, font=LARGE, fill=255)
    im.paste(rgb("#1b2c60"), (1, 1), sign.crop((0, 0, width - 1, H - 1)))
    im.paste(rgb("#1b2c60"), (2, 1), sign.crop((0, 0, width - 2, H - 1)))
    im.paste(rgb("#bfe9ff"), (0, 0), sign)

    # houses
    lit, smoke, doors, walls = [], [], [], []
    x = (width - town) // 2
    kinds = ["steep", "stepped", "bell", "mansard", "steep", "bell", "stepped"]
    for h in houses:
        n = len(h["weeks"])
        x0, x1 = x, x + n * PITCH_X + 3
        k = h["key"][1] - 1
        wall, trim = (mix(c, "#0f1640", .2) for c in WALLS[k % len(WALLS)])
        alive = any(c for w in h["weeks"] for _, c, _ in w.values())
        kind = kinds[(k * 3 + 1) % len(kinds)]
        base = FLOORS - 4
        # chimney goes behind the gable
        cx = x1 - 8
        d.rectangle((cx, base - 15, cx + 4, base), fill="#3b2440")
        d.line((cx - 1, base - 16, cx + 5, base - 16), fill=SNOW)
        d.line((cx - 1, base - 15, cx + 5, base - 15), fill=SNOW_MID)
        if alive:
            smoke.append((cx + 2, base - 18))
        roof(d, kind, x0, x1, base, rnd, wall)
        d.rectangle((x0, base, x1, STREET), fill=wall)
        d.line((x0, base, x0, STREET), fill=trim)
        d.line((x1, base, x1, STREET), fill=mix(wall, "#0a0f2c", .55))
        d.line((x0, base, x1, base), fill=SNOW_MID)
        d.line((x0, base + 1, x1, base + 1), fill=mix(wall, "#0a0f2c", .35))
        for yy in range(base + 2, SHOP):              # walls sink into the dark towards the street
            for xx in range(x0, x1 + 1):
                if (yy - base) / 105 > (BAYER[yy % 4][xx % 4] + .5) / 16:
                    px[xx, yy] = rgb(mix(wall, "#0a0f2c", .3))
        for c, week in enumerate(h["weeks"]):
            wx = x0 + 2 + c * PITCH_X + 1
            for r in range(7):
                wy = FLOORS + r * PITCH_Y
                if r not in week:
                    continue
                d.rectangle((wx - 1, wy - 1, wx + 4, wy + 5), fill=trim)
                d.rectangle((wx, wy, wx + 3, wy + 4), fill=GLASS)
                d.point((wx, wy), fill="#2a3a70")
                d.line((wx - 1, wy + 6, wx + 4, wy + 6), fill=SNOW_MID)
                date, count, level = week[r]
                if count:
                    lit.append((wx, wy, max(1, level), date))
        # shop floor with the month on its sign
        d.rectangle((x0, SHOP, x1, STREET), fill=mix(wall, "#0a0f2c", .4))
        d.rectangle((x0, SHOP, x1, SHOP + 7), fill="#16224c")
        d.line((x0, SHOP - 1, x1, SHOP - 1), fill=SNOW)
        d.point((x0, SHOP), fill=SNOW), d.point((x1, SHOP), fill=SNOW)
        text(d, (x0 + x1) // 2 + 1, SHOP + 6, h["name"], SMALL, "#ffd98c" if alive else "#8fa9df", "ms")
        dx = (x0 + x1) // 2
        d.rectangle((dx - 2, SHOP + 10, dx + 2, STREET), fill="#2a1a2c")
        for sx in range(x0 + 3, dx - 7, 8):
            d.rectangle((sx, SHOP + 10, sx + 5, SHOP + 14), fill="#ffbe5c" if alive else GLASS)
        for sx in range(x1 - 8, dx + 5, -8):
            d.rectangle((sx, SHOP + 10, sx + 5, SHOP + 14), fill="#ffbe5c" if alive else GLASS)
        if alive:
            doors.append(((x0 + x1) / 2, x1 - x0))
        x = x1 + 1
        walls.append(x1)

    # street and foreground
    for x in range(width):
        crest = street_y(x, width)
        for y in range(STREET - 1, H):
            if y < crest:
                t = (y - STREET + 1) / max(1, crest - STREET)
                c = "#8ea9e0" if t + BAYER[y % 4][x % 4] / 40 < .3 else "#6c88c9" if t + BAYER[y % 4][x % 4] / 40 < .8 else "#4e6aae"
            else:
                k = (y - crest) + BAYER[y % 4][x % 4] / 5
                c = SNOW if k < 2.2 else "#c3d5f8" if k < 6 else SNOW_MID if k < 14 else "#8aa5dd" if k < 24 else "#7590cd"
            px[x, y] = rgb(c)
    for cx, w in doors:                               # light spilling out of the shops
        for y in range(STREET, STREET + 7):
            for x in range(int(cx - w * .4 - (y - STREET)), int(cx + w * .4 + (y - STREET))):
                if 0 <= x < width and y < street_y(x, width) - 1 and BAYER[y % 4][x % 4] < 11 - (y - STREET) * 1.5:
                    px[x, y] = rgb("#f3c98a")
    for x in range(width):                            # tracks of earlier rides
        for off, c in ((3, "#a9c0ee"), (6, "#94aee4")):
            if (x * 7 + off) % 23 > 2:
                px[x, round(street_y(x, width) + off)] = rgb(c)
    lamps = [min(walls, key=lambda w: abs(w - width * f)) for f in ((.33, .67) if mobile else (.2, .4, .6, .8))]
    for lx in lamps:
        ly = round(street_y(lx, width)) - 1
        top = SHOP + 14
        d.line((lx, top, lx, ly), fill="#141d45")
        d.line((lx - 1, ly, lx + 1, ly), fill="#141d45")
        d.rectangle((lx - 2, top - 4, lx + 2, top + 1), fill="#141d45")
        d.rectangle((lx - 1, top - 3, lx + 1, top), fill="#fff0bd")
        d.line((lx - 2, top - 5, lx + 2, top - 5), fill=SNOW)
    sx = round(width * .07)                           # snowman
    sy = round(street_y(sx, width)) + 5
    d.ellipse((sx - 5, sy - 8, sx + 5, sy + 1), fill="#eef5ff")
    d.ellipse((sx - 3, sy - 14, sx + 3, sy - 8), fill="#eef5ff")
    d.line((sx - 4, sy + 1, sx + 5, sy + 1), fill="#8aa5dd")
    d.line((sx + 4, sy - 6, sx + 5, sy - 3), fill="#a9c0ee")
    d.line((sx - 3, sy - 8, sx + 3, sy - 8), fill="#d9443f")
    d.line((sx + 3, sy - 7, sx + 3, sy - 5), fill="#d9443f")
    d.point([(sx - 1, sy - 12), (sx + 1, sy - 12), (sx, sy - 5), (sx, sy - 3)], fill="#1b2650")
    d.line((sx + 1, sy - 11, sx + 3, sy - 11), fill="#ff9d3c")
    d.rectangle((sx - 2, sy - 18, sx + 2, sy - 15), fill="#1b2650")
    d.line((sx - 4, sy - 14, sx + 4, sy - 14), fill="#1b2650")
    edge = (width - town) // 2
    for x, y, h in ((edge // 2 - 6, STREET + 5, 40), (edge - 4, STREET + 8, 26),
                    (width - edge // 2 + 6, STREET + 8, 44), (width - edge + 5, STREET + 14, 28)):
        pine(d, x, y, h, "#142748", SNOW_MID)

    # the numbers, on enamel street plates stuck in the snow
    total = sum(c for _, c, _ in days)
    now, best = streaks(days)
    one = lambda n, a, b: a if n == 1 else b
    plates = [(str(total), one(total, "contribution", "contributions") + ("" if mobile else " in the last year")),
              (str(now), "day streak"),
              (str(best), "day record" if mobile else "day longest streak")]
    sizes = [round(MEDIUM.getlength(a) + SMALL.getlength(b)) + 13 for a, b in plates]
    gap = (width - sum(sizes)) / (len(plates) + 1)
    x = gap
    for (a, b), w in zip(plates, sizes):
        x0, y0 = round(x), H - 27
        for post in (x0 + 5, x0 + w - 6):
            d.rectangle((post, y0 + 15, post + 1, y0 + 23), fill="#2a3565")
            d.line((post - 2, y0 + 24, post + 3, y0 + 24), fill=SNOW)
        d.rectangle((x0, y0, x0 + w, y0 + 16), fill="#eef5ff")
        d.rectangle((x0 + 1, y0 + 1, x0 + w - 1, y0 + 15), fill="#1b3a8f")
        for cx in (x0, x0 + w):
            for cy in (y0, y0 + 16):
                d.point((cx, cy), fill="#8aa5dd")
        d.line((x0 + 2, y0 - 1, x0 + w - 2, y0 - 1), fill="#ffffff")
        d.line((x0 + 5, y0 - 2, x0 + w - 9, y0 - 2), fill="#ffffff")
        text(d, x0 + 5, y0 + 13, a, MEDIUM, "#ffffff", "ls")
        text(d, x0 + 7 + MEDIUM.getlength(a), y0 + 13, b, SMALL, "#c9dcff", "ls")
        x += w + gap

    # caption in the sky
    lines = ["Every window is a day.", "The lit ones are days I wrote code."]
    for i, s in enumerate(lines):
        text(d, 8, 7 + i * 9, s, SMALL, "#dce9ff" if i == 0 else "#9db7ea")
    return im, dict(width=width, lit=lit, smoke=smoke, sign=sign, lamps=[(x, SHOP + 12.5) for x in lamps], today=days[-1][0], total=total, now=now, best=best)


# ---------------------------------------------------------------- svg

def png(im, scale=1):
    if scale > 1:
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


SLED = ["......................",
        "..s...................",
        ".sss.sskk.............",
        "..sssskkkk............",
        "bbbjjjkffk............",
        "bbjjjjjff.jj..........",
        ".jjjjjjjjjjj..r.......",
        "rrrrrrrrrrrrrr........",
        "..g...g...g..r........",
        "gggggggggggggg........"]
SLED_COL = dict(s="#ff5d5d", k="#2b2f63", f="#f2c19b", j="#2fb7c9", b="#1f2650", r="#d9443f", g="#d5dcf2")


def sprite():
    im = Image.new("RGBA", (22, 10))
    for y, row in enumerate(SLED):
        for x, c in enumerate(row):
            if c != ".":
                im.putpixel((x, y), rgb(SLED_COL[c]) + (255,))
    return im


def aurora(width, seed):
    """Vertical curtain rays, dithered, on a transparent layer."""
    rnd = random.Random(seed)
    im = Image.new("RGBA", (width, 74))
    a, b, c = (rnd.uniform(0, 6) for _ in range(3))
    hues = [rgb("#4fe3c1"), rgb("#58b7ff"), rgb("#8d7bff")]
    for x in range(width):
        foot = 42 + 12 * math.sin(x / width * 5 + a) + 5 * math.sin(x * .045 + b)
        tall = 26 + 12 * math.sin(x * .06 + c) + rnd.uniform(-4, 4)
        power = .5 + .5 * math.sin(x * .021 + b)
        for y in range(74):
            up = foot - y
            if -2 < up < tall:
                k = (1 - max(up, 0) / tall) * power
                if k * 16 > BAYER[y % 4][x % 4] + 1:
                    hue = hues[min(2, int(up / tall * 3))] if up > 0 else hues[0]
                    im.putpixel((x, y), hue + (int(60 + 110 * k),))
    return im


def svg(days, title, mobile=False):
    base, m = paint(days, title, mobile)
    W, rnd, out = m["width"], random.Random(5), []
    add = out.append
    S = 2 if mobile else 3
    label = (f"A pixel-art town on a snowy night. Every house is a month and every window is a day; "
             f"the lit windows are days {title} wrote code. {m['total']} contributions in the last year, "
             f"current streak {m['now']}, longest streak {m['best']}.")
    add(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" '
        f'width="{W * 2}" height="{H * 2}" role="img" aria-label="{label}"><title>{label}</title>')

    # The sled follows the crest: one keyframe every few percent of the ride.
    ride = []
    for i in range(0, 41):
        x = -26 + (W + 52) * i / 40
        slope = math.degrees(math.atan2(street_y(x + 12, W) - street_y(x, W), 12))
        ride.append(f"{i * 1.25:.2f}%{{transform:translate({x:.1f}px,{street_y(x + 7, W) - 9:.1f}px) rotate({slope:.1f}deg)}}")
    ride.append(f"100%{{transform:translate({W + 26}px,{street_y(W, W) - 9:.1f}px)}}")
    add("<style>"
        "image{image-rendering:pixelated}"
        "@keyframes on{0%{opacity:0}40%{opacity:1}55%{opacity:.35}100%{opacity:1}}"
        "@keyframes glow{0%,100%{opacity:.55}50%{opacity:1}}"
        "@keyframes sky{0%,100%{opacity:.25;transform:translateX(-7px)}50%{opacity:1;transform:translateX(7px)}}"
        "@keyframes neon{0%,91%,94%,97%,100%{opacity:1}92.5%,95.5%{opacity:.25}}"
        f"@keyframes fall{{to{{transform:translate(-14px,{H}px)}}}}"
        "@keyframes puff{0%{opacity:0;transform:translate(0,3px) scale(.6)}20%{opacity:.75}100%{opacity:0;transform:translate(9px,-24px) scale(1.7)}}"
        "@keyframes flap{50%{transform:translateY(-1px)}}"
        "@keyframes spray{0%{opacity:.95;transform:none}100%{opacity:0;transform:translate(-11px,-6px)}}"
        f"@keyframes ride{{{''.join(ride)}}}"
        ".w{animation:on .7s steps(5) backwards}.h{animation:glow 4s ease-in-out infinite}"
        ".a{animation:sky 15s ease-in-out infinite}.n{animation:neon 9s linear infinite}"
        ".f{animation:fall linear infinite}.p{animation:puff 5s linear infinite;transform-box:fill-box;transform-origin:center}"
        ".r{animation:ride 13s linear 2s infinite backwards}.s{animation:spray .6s linear infinite}"
        ".b{animation:flap .28s steps(2) infinite}"
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}.r,.p,.s{display:none}}"
        "</style>")
    add('<defs><radialGradient id="g"><stop offset="0" stop-color="#ffc861" stop-opacity=".62"/>'
        '<stop offset=".45" stop-color="#ff9d3c" stop-opacity=".2"/><stop offset="1" stop-color="#ff9d3c" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="i"><stop offset="0" stop-color="#6fd0ff" stop-opacity=".42"/><stop offset="1" stop-color="#6fd0ff" stop-opacity="0"/></radialGradient>'
        f'<clipPath id="c"><rect width="{W}" height="{H}" rx="5"/></clipPath></defs><g clip-path="url(#c)">')

    add(f'<image width="{W}" height="{H}" href="{png(base, S)}"/>')
    for i, seed in enumerate((3, 8)):
        add(f'<image class="a" style="animation-delay:{-i * 7.5}s" width="{W + 20}" height="74" x="-10" y="0" href="{png(aurora(W + 20, seed))}"/>')

    # name sign: glow behind, flickering light on the letters
    box = m["sign"].getbbox()
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    add(f'<ellipse class="h" cx="{cx}" cy="{cy}" rx="{(box[2] - box[0]) * .68}" ry="30" fill="url(#i)"/>')
    letters = Image.new("RGBA", (box[2] - box[0], box[3] - box[1]))
    letters.paste((239, 251, 255, 255), (0, 0), m["sign"].crop(box))
    add(f'<image class="n" x="{box[0]}" y="{box[1]}" width="{letters.width}" height="{letters.height}" href="{png(letters, 3)}"/>')

    for i, (x, y) in enumerate(m["smoke"]):
        for j in range(3):
            add(f'<rect class="p" style="animation-delay:{-j * 1.67 - i * .6:.2f}s" x="{x - 1}" y="{y}" width="3" height="3" fill="#b9caf0"/>')

    for x, y in m["lamps"]:
        add(f'<circle class="h" style="animation-delay:{-x % 4}s" cx="{x + .5}" cy="{y:.1f}" r="17" fill="url(#g)"/>')

    # windows switch on from January to today
    n = max(1, len(m["lit"]))
    for i, (x, y, level, date) in enumerate(sorted(m["lit"], key=lambda w: w[3])):
        a, b = LIT[level]
        add(f'<g class="w" style="animation-delay:{.4 + 2.6 * i / n:.2f}s">')
        if level > 1:
            r = 5 + level * 2.2
            add(f'<circle class="h" style="animation-delay:{-rnd.uniform(0, 4):.1f}s" cx="{x + 2}" cy="{y + 2.5}" r="{r:.1f}" fill="url(#g)"/>')
        add(f'<path fill="{a}" d="M{x} {y}h4v5h-4z"/><path fill="{b}" d="M{x} {y}h4v2h-4z"/>')
        if level == 4:                                # someone is up late
            add(f'<path fill="#5a2f2a" d="M{x + 1} {y + 2}h2v1h1v2h-4v-2h1z"/>')
        add("</g>")

    # sled
    add('<g class="r">')
    for j in range(5):
        add(f'<rect class="s" style="animation-delay:{-j * .12:.2f}s" x="{-1 - j % 2}" y="{8 - j % 3}" width="{1 + j % 2}" height="{1 + j % 2}" fill="#fff"/>')
    add(f'<image class="b" width="22" height="10" href="{png(sprite(), 4)}"/></g>')

    # snow, three depths; each layer is drawn twice so the loop has no seam
    for count, size, secs, op in ((26, 1, 17, .55), (18, 1, 11, .8), (9, 2, 7.5, .9)):
        count = count * W // 450 + 3
        flakes = [(rnd.randrange(W + 14), rnd.randrange(H)) for _ in range(count)]
        d = "".join(f"M{x} {y + o}h{size}v{size}h-{size}z" for x, y in flakes for o in (0,))
        up = "".join(f"M{x + 14} {y - H}h{size}v{size}h-{size}z" for x, y in flakes)
        add(f'<path class="f" style="animation-duration:{secs}s" fill="#fff" opacity="{op}" d="{d}{up}"/>')
    add("</g></svg>")
    return "".join(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default="coldxyz1")
    ap.add_argument("--data")
    ap.add_argument("--out", default="dist")
    args = ap.parse_args()
    days = load(args.data) if args.data else fetch(args.user)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "town.svg").write_text(svg(days, args.user))
    (out / "town-mobile.svg").write_text(svg(days, args.user, mobile=True))
