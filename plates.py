"""Draws the project links as enamel street plates into plates/. Edit PROJECTS and run it again."""
from pathlib import Path
from PIL import Image, ImageDraw
from town import MEDIUM, SMALL, png

PROJECTS = [
    ("pulse", "Pulse", ["Windows launcher, clipboard", "history and file search"]),
    ("orarend", "orarend_tervezo", ["Timetable planner for", "SZE engineering students"]),
    ("emelt", "emelt_matek", ["Practice site for the advanced", "maths school-leaving exam"]),
]
W, H = 140, 46

out = Path(__file__).parent / "plates"
out.mkdir(exist_ok=True)
for slug, name, lines in PROJECTS:
    im = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    d.rectangle((1, 4, W - 2, H - 2), fill="#eef5ff")
    d.rectangle((2, 5, W - 3, H - 3), fill="#1b3a8f")
    d.rectangle((2, H - 5, W - 3, H - 3), fill="#17327d")
    for x in (1, W - 2):
        for y in (4, H - 2):
            im.putpixel((x, y), (0, 0, 0, 0))
    for x in (5, W - 6):                              # screws
        d.point([(x, 8), (x, H - 7)], fill="#9db7ea")
    d.line((3, 3, W - 4, 3), fill="#ffffff")          # snow on the top edge
    d.line((8, 2, W - 22, 2), fill="#ffffff")
    d.line((20, 1, W // 2, 1), fill="#dce9ff")
    for x, n in ((14, 2), (15, 1), (W - 30, 2), (W - 29, 3), (W - 28, 1)):
        d.line((x, 4, x, 4 + n), fill="#ffffff")
    d.text((10, 20), name, font=MEDIUM, fill="#ffffff", anchor="ls")
    for i, line in enumerate(lines):
        d.text((10, 31 + i * 9), line, font=SMALL, fill="#c9dcff", anchor="ls")
    alt = f"{name}: {' '.join(lines)}"
    (out / f"{slug}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W * 2}" height="{H * 2}" role="img" aria-label="{alt}">'
        f'<title>{alt}</title><image width="{W}" height="{H}" style="image-rendering:pixelated" href="{png(im, 4)}"/></svg>')
