"""Draws the project links as train tickets into tickets/. Edit PROJECTS and run it again."""
from pathlib import Path
from station import CORAL, INK, MEDIUM, SMALL, canvas, png

PROJECTS = [
    ("nightjar", "Nightjar", ["Light music player for", "Windows, written in Rust"]),
    ("dusty", "Dusty", ["Finds big games and files", "you haven't used in ages"]),
    ("pulse", "Pulse", ["Windows launcher, clipboard", "history and file search"]),
    ("orarend", "orarend_tervezo", ["Timetable planner for", "SZE engineering students"]),
    ("emelt", "emelt_matek", ["Practice site for the advanced", "maths school-leaving exam"]),
]
W, H = 148, 46
PAPERS = [("#f3c7c4", "#eab4b6"), ("#f6d6b4", "#eec49d"), ("#cfc6ee", "#bfb4e4"), ("#bfd6ee", "#abc6e4"), ("#e6c4e2", "#d9b1d6")]

if __name__ == "__main__":
    out = Path(__file__).parent / "tickets"
    out.mkdir(exist_ok=True)
    for (slug, name, lines), (paper, weave) in zip(PROJECTS, PAPERS):
        im, d = canvas(W, H)
        d.rounded_rectangle((0, 1, W - 1, H - 2), 2, fill=paper)
        for y in range(2, H - 2):                         # security pattern
            for x in range(1, W - 1):
                if (x + (y // 3 % 2) * 4) % 8 < 2 and y % 3 != 2:
                    d.point((x, y), fill=weave)
        d.line((2, H - 2, W - 3, H - 2), fill=weave)
        d.rectangle((0, 7, 3, 18), fill=CORAL)
        d.rectangle((W - 13, 0, W - 7, 5), fill=(0, 0, 0, 0))    # the conductor's punch
        d.rectangle((W - 12, 6, W - 8, 6), fill=(0, 0, 0, 0))
        d.text((9, 18), name, font=MEDIUM, fill=INK, anchor="ls")
        for i, line in enumerate(lines):
            d.text((9, 29 + i * 9), line, font=SMALL, fill="#3b3866", anchor="ls")
        alt = f"{name}: {' '.join(lines)}"
        (out / f"{slug}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W * 2}" height="{H * 2}" role="img" aria-label="{alt}">'
            f'<title>{alt}</title><image width="{W}" height="{H}" href="{png(im, 4)}"/></svg>')
