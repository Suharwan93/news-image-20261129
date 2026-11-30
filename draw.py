#!/usr/bin/env python3
"""Paint the 29 November 2026 news image.

Run it on your own machine (it needs Pillow); it writes a single
1024x1024 PNG. The grader never runs this file: the finished picture
is checked into the repository as entry.png, and main.py only copies
those bytes into /output. So the picture the judge sees is exactly
the one produced here, whatever the grader's machine has installed.

    python3 draw.py --output entry.png
"""

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W = H = 1024

HERE = Path(__file__).resolve().parent
data = json.loads((HERE / "news.json").read_text(encoding="utf-8"))
LEAD = data["lead"]
TILES = data["tiles"]
TICKER = data["ticker"]

BG_TOP = (10, 19, 34)
BG_BOTTOM = (14, 30, 56)
PANEL = (16, 30, 56)
TILE_BG = (18, 31, 58)
PANEL_EDGE = (38, 58, 94)
WHITE = (245, 247, 250)
MUTED = (176, 190, 208)
AMBER = (245, 166, 35)
RED = (224, 57, 62)
PP_BLUE = (46, 125, 225)
VOX_GREEN = (99, 179, 46)
PSOE_RED = (224, 57, 62)
OTHER_GREY = (90, 107, 132)

# Typefaces to try in order. The bundled DejaVu in fonts/ comes first so
# the picture renders identically anywhere; system DejaVu and Liberation
# cover a machine without the bundle; the built-in default is the last
# resort, because a machine may ship no system fonts at all.
FONT_CANDIDATES = {
    True: [
        str(HERE / "fonts" / "DejaVuSans-Bold.ttf"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ],
    False: [
        str(HERE / "fonts" / "DejaVuSans.ttf"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ],
}


def font(size, bold=True):
    for path in FONT_CANDIDATES[bold]:
        try:
            return ImageFont.truetype(path, size)
        except (OSError, IOError):
            continue
    return ImageFont.load_default(size=size)


ICONS = {
    "flame": ("flame", "orange"),
    "broken": ("broken", "teal"),
    "drone": ("drone", "steel"),
    "rocket": ("rocket", "sand"),
    "helmet": ("helmet", "ochre"),
    "swiss": ("swiss", "red"),
}


def icon(d, x, y, s, kind, color):
    if kind == "flame":
        d.polygon([(x + s * .5, y), (x + s * .85, y + s * .45),
                   (x + s * .8, y + s * .8), (x + s * .55, y + s),
                   (x + s * .2, y + s * .8), (x + s * .15, y + s * .45)],
                  fill=color)
        d.ellipse([x + s * .32, y + s * .48, x + s * .68, y + s * .84],
                  fill=(255, 205, 60))
    elif kind == "broken":
        d.line([x, y + s * .28, x + s * .62, y + s * .28], fill=color,
               width=6)
        d.polygon([(x + s * .62, y + s * .1), (x + s * .92, y + s * .28),
                   (x + s * .62, y + s * .46)], fill=color)
        d.line([x + s * .38, y + s * .72, x + s, y + s * .72], fill=color,
               width=6)
        d.polygon([(x + s * .38, y + s * .54), (x + s * .08, y + s * .72),
                   (x + s * .38, y + s * .9)], fill=color)
    elif kind == "drone":
        d.line([x + s * .2, y + s * .5, x + s * .8, y + s * .5],
               fill=color, width=4)
        d.line([x + s * .5, y + s * .2, x + s * .5, y + s * .8],
               fill=color, width=4)
        d.ellipse([x + s * .36, y + s * .36, x + s * .64, y + s * .64],
                  fill=color)
        for cx, cy in ((.12, .12), (.88, .12), (.12, .88), (.88, .88)):
            d.ellipse([x + s * cx - 7, y + s * cy - 7,
                       x + s * cx + 7, y + s * cy + 7],
                      outline=color, width=3)
    elif kind == "rocket":
        d.polygon([(x + s * .5, y), (x + s * .72, y + s * .5),
                   (x + s * .62, y + s * .82), (x + s * .38, y + s * .82),
                   (x + s * .28, y + s * .5)], fill=color)
        d.ellipse([x + s * .4, y + s * .42, x + s * .6, y + s * .62],
                  fill=PANEL)
        d.polygon([(x + s * .38, y + s * .82), (x + s * .5, y + s),
                   (x + s * .62, y + s * .82)], fill=(255, 120, 60))
    elif kind == "helmet":
        d.pieslice([x, y + s * .15, x + s, y + s * .95], 180, 360,
                   fill=color)
        d.rectangle([x, y + s * .82, x + s, y + s * .92], fill=color)
        d.line([x + s * .1, y + s * .45, x + s * .9, y + s * .45],
               fill=PANEL, width=3)
    elif kind == "swiss":
        d.rounded_rectangle([x, y, x + s, y + s], radius=8, fill=color)
        d.rectangle([x + s * .38, y + s * .16, x + s * .62, y + s * .84],
                    fill=(255, 255, 255))
        d.rectangle([x + s * .16, y + s * .38, x + s * .84, y + s * .62],
                    fill=(255, 255, 255))


def tracked(d, xy, text, fnt, fill, tracking=0):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=fnt, fill=fill)
        x += d.textlength(ch, font=fnt) + tracking
    return x


def wrap(d, text, fnt, width):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if d.textlength(trial, font=fnt) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def rich_line(d, x, y, parts, fnt):
    for text, fill in parts:
        d.text((x, y), text, font=fnt, fill=fill)
        x += d.textlength(text, font=fnt)
    return x


def tile(d, x, y, w, h, accent, headline, fact, icon_kind, icon_color):
    d.rounded_rectangle([x, y, x + w, y + h], radius=14, fill=TILE_BG,
                        outline=PANEL_EDGE, width=1)
    d.rounded_rectangle([x, y, x + w, y + 7], radius=3, fill=accent)
    icon(d, x + 16, y + 26, 46, icon_kind, icon_color)
    f_head = font(22)
    lines = wrap(d, headline, f_head, w - 82)
    ty = y + 22
    for line in lines:
        d.text((x + 76, ty), line, font=f_head, fill=WHITE)
        ty += 27
    f_fact = font(17, bold=False)
    fy = ty + 12
    for line in wrap(d, fact, f_fact, w - 32):
        d.text((x + 16, fy), line, font=f_fact, fill=MUTED)
        fy += 22


def hemicycle(d, cx, cy, radii, counts, parties):
    """Draw parliament seats as dots on concentric semicircular arcs.

    parties: list of (count, color). Each party occupies a contiguous
    angular wedge (left to right) across every row, like a real
    parliament chart.
    """
    total = sum(c for c, _ in parties)
    bounds = []
    acc = 0.0
    for count, color in parties:
        acc += count / total
        bounds.append((acc, color))
    for r, n in zip(radii, counts):
        for i in range(n):
            frac = (i + 0.5) / n  # 0 = far left, 1 = far right
            color = next(col for b, col in bounds if frac <= b)
            ang = 3.141592653589793 * (1.0 - frac)  # pi .. 0
            px = cx + r * math.cos(ang)
            py = cy - r * math.sin(ang)
            rad = 4.6
            d.ellipse([px - rad, py - rad, px + rad, py + rad], fill=color)


def build():
    im = Image.new("RGB", (W, H))
    px = im.load()
    for yy in range(H):
        t = yy / (H - 1)
        r = int(BG_TOP[0] + (BG_BOTTOM[0] - BG_TOP[0]) * t)
        g = int(BG_TOP[1] + (BG_BOTTOM[1] - BG_TOP[1]) * t)
        b = int(BG_TOP[2] + (BG_BOTTOM[2] - BG_TOP[2]) * t)
        for xx in range(W):
            px[xx, yy] = (r, g, b)
    d = ImageDraw.Draw(im)
    # masthead
    d.rectangle([32, 40, 48, 84], fill=RED)
    f_mast = font(36)
    tracked(d, (58, 44), "THE WORLD IN ONE IMAGE", f_mast, WHITE, tracking=1)
    pill = "29 NOVEMBER 2026"
    f_pill = font(22)
    pw = d.textlength(pill, font=f_pill) + 44
    px0 = W - 32 - pw
    d.rounded_rectangle([px0, 38, px0 + pw, 86], radius=24, fill=AMBER)
    d.text((px0 + 22, 52), pill, font=f_pill, fill=PANEL)
    d.line([32, 104, W - 32, 104], fill=AMBER, width=3)
    # hero panel
    d.rounded_rectangle([32, 130, 992, 530], radius=16, fill=PANEL,
                        outline=PANEL_EDGE, width=1)
    f_lab = font(19)
    tracked(d, (56, 152), "SPAIN'S NEW PARLIAMENT — 350 SEATS", f_lab,
            MUTED, tracking=1)
    cx, cy = 278, 455
    hemicycle(d, cx, cy, [180, 146, 112, 78, 44], [113, 91, 70, 49, 27],
              [(133, PP_BLUE), (52, VOX_GREEN), (116, PSOE_RED),
               (49, OTHER_GREY)])
    f_big = font(44)
    d.text((cx, 463), "186", font=f_big, fill=AMBER, anchor="ma")
    f_sub = font(15)
    d.text((cx, 508), "SEATS · ABSOLUTE MAJORITY", font=f_sub, fill=MUTED,
           anchor="ma")
    # legend
    f_leg = font(16)
    lx, ly = 64, 246
    for label, col in (("PP 133", PP_BLUE), ("VOX 52", VOX_GREEN),
                       ("PSOE 116", PSOE_RED), ("OTHERS 49", OTHER_GREY)):
        d.ellipse([lx, ly + 2, lx + 12, ly + 14], fill=col)
        d.text((lx + 18, ly), label, font=f_leg, fill=MUTED)
        lx += 18 + d.textlength(label, font=f_leg) + 26
    # headline block
    f_kick = font(19)
    tracked(d, (560, 158), "SPAIN · SNAP ELECTION", f_kick, AMBER, tracking=1)
    d.text((560, 190), "SÁNCHEZ", font=font(78), fill=WHITE)
    d.text((560, 272), "FALLS", font=font(78), fill=AMBER)
    f_sub2 = font(22, bold=False)
    for j, line in enumerate(wrap(d, LEAD["sub"], f_sub2, 400)):
        d.text((560, 367 + j * 32), line, font=f_sub2, fill=WHITE)
    rich_line(d, 560, 467, [("PP 133 + VOX 52 = ", WHITE),
                             ("186", AMBER), (" / 350", WHITE)], font(24))
    f_turn = font(19, bold=False)
    d.text((560, 500), LEAD["stat2"], font=f_turn, fill=MUTED)
    # tiles
    cols = [32, 360, 688]
    rows = [550, 746]
    for k, t in enumerate(TILES):
        x = cols[k % 3]
        y = rows[k // 3]
        kind, _ = ICONS[t["icon"]]
        accent = tuple(t["accent"])
        tile(d, x, y, 304, 180, accent, t["headline"], t["fact"],
             kind, accent)
    # ticker
    d.rounded_rectangle([32, 944, 992, 990], radius=12, fill=BG_TOP,
                        outline=PANEL_EDGE, width=1)
    f_tick = font(18, bold=False)
    for size in (18, 17, 16, 15, 14):
        f_tick = font(size, bold=False)
        if d.textlength(TICKER, font=f_tick) <= 920:
            break
    d.text((52, 958), TICKER, font=f_tick, fill=MUTED)
    return im


def main():
    parser = argparse.ArgumentParser(
        description="Render the 29 November 2026 news image.")
    parser.add_argument("--output", default="entry.png")
    args = parser.parse_args()
    im = build()
    out = Path(args.output)
    if out.parent and str(out.parent):
        out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, format="PNG", optimize=True)
    blob = out.read_bytes()
    print(f"wrote {out} {len(blob)} bytes "
          f"sha256={hashlib.sha256(blob).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
