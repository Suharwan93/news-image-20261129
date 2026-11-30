#!/usr/bin/env python3
"""The World in One Image: 29 November 2026.

Draws a single 1024x1024 poster summing up 29 November 2026's world news.
Bold infographic style: a parliament hemicycle hero for Spain's snap
election, six story tiles with drawn icons, and a ticker of lighter news.

Deterministic: fixed data, fixed geometry, no randomness, no timestamps,
no network. Two runs produce byte-identical PNGs.

Run:  python3 main.py
Output: $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png)
"""
import hashlib
import json
import math
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
HERE = Path(__file__).resolve().parent

# ---------------------------------------------------------------- palette
BG_TOP = (10, 19, 34)
BG_BOT = (14, 30, 56)
PANEL = (16, 30, 56)
PANEL_EDGE = (38, 58, 94)
TILE = (18, 31, 58)
TILE_EDGE = (34, 52, 90)
WHITE = (245, 247, 250)
MUTED = (159, 176, 201)
FAINT = (120, 138, 165)
AMBER = (245, 166, 35)
RED = (224, 57, 62)
PP_BLUE = (46, 125, 225)
VOX_GREEN = (99, 179, 46)
PSOE_RED = (224, 57, 62)
OTHER_GREY = (90, 107, 132)
ORANGE = (245, 130, 32)
TEAL = (46, 196, 182)
STEEL = (127, 179, 232)
SAND = (232, 196, 104)
OCHRE = (217, 142, 74)

# Typefaces to try in order. DejaVu ships on most Linux boxes; Liberation
# covers the rest; the built-in default is the last resort, because the
# grading image may not ship system fonts at all.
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


def wrap(draw, text, fnt, max_w):
    """Greedy word wrap returning a list of lines fitting max_w."""
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def tracked(draw, xy, text, fnt, fill, tracking=2):
    """Draw text with letter tracking; returns width used."""
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += draw.textlength(ch, font=fnt) + tracking
    return x


def rich_line(draw, x, y, parts):
    """Draw [(text, fill, font), ...] left to right on one baseline."""
    for text, fill, fnt in parts:
        draw.text((x, y), text, font=fnt, fill=fill)
        x += draw.textlength(text, font=fnt)
    return x


def gradient(im):
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(BG_TOP[i] + (BG_BOT[i] - BG_TOP[i]) * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)


# ---------------------------------------------------------------- icons
def icon_flame(d, x, y, s):
    # layered flame: outer orange, inner yellow
    outer = [(x + 0.50 * s, y + 0.02 * s), (x + 0.86 * s, y + 0.42 * s),
             (x + 0.92 * s, y + 0.66 * s), (x + 0.78 * s, y + 0.94 * s),
             (x + 0.50 * s, y + 1.00 * s), (x + 0.22 * s, y + 0.94 * s),
             (x + 0.08 * s, y + 0.66 * s), (x + 0.14 * s, y + 0.42 * s)]
    d.polygon(outer, fill=ORANGE)
    inner = [(x + 0.50 * s, y + 0.30 * s), (x + 0.74 * s, y + 0.58 * s),
             (x + 0.70 * s, y + 0.84 * s), (x + 0.50 * s, y + 0.90 * s),
             (x + 0.30 * s, y + 0.84 * s), (x + 0.26 * s, y + 0.58 * s)]
    d.polygon(inner, fill=(255, 205, 60))


def icon_broken(d, x, y, s):
    # two arrows pulling apart = talks collapse
    d.line([(x + 0.10 * s, y + 0.30 * s), (x + 0.42 * s, y + 0.30 * s)],
           fill=TEAL, width=max(3, int(0.09 * s)))
    d.polygon([(x + 0.42 * s, y + 0.16 * s), (x + 0.42 * s, y + 0.44 * s),
               (x + 0.18 * s, y + 0.30 * s)], fill=TEAL)
    d.line([(x + 0.58 * s, y + 0.70 * s), (x + 0.90 * s, y + 0.70 * s)],
           fill=TEAL, width=max(3, int(0.09 * s)))
    d.polygon([(x + 0.58 * s, y + 0.56 * s), (x + 0.58 * s, y + 0.84 * s),
               (x + 0.82 * s, y + 0.70 * s)], fill=TEAL)
    d.line([(x + 0.50 * s, y + 0.12 * s), (x + 0.50 * s, y + 0.88 * s)],
           fill=(245, 247, 250), width=max(2, int(0.05 * s)))


def icon_drone(d, x, y, s):
    cx, cy = x + 0.50 * s, y + 0.50 * s
    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        rx, ry = cx + dx * 0.34 * s, cy + dy * 0.34 * s
        d.line([(cx, cy), (rx, ry)], fill=STEEL, width=max(3, int(0.08 * s)))
        d.ellipse([rx - 0.13 * s, ry - 0.13 * s, rx + 0.13 * s, ry + 0.13 * s],
                  outline=STEEL, width=max(2, int(0.06 * s)))
    d.rounded_rectangle([cx - 0.20 * s, cy - 0.13 * s, cx + 0.20 * s, cy + 0.13 * s],
                        radius=int(0.06 * s), fill=STEEL)
    d.ellipse([cx - 0.05 * s, cy - 0.05 * s, cx + 0.05 * s, cy + 0.05 * s],
              fill=(16, 30, 56))


def icon_rocket(d, x, y, s):
    cx = x + 0.50 * s
    d.polygon([(cx, y + 0.04 * s), (cx - 0.16 * s, y + 0.30 * s),
               (cx + 0.16 * s, y + 0.30 * s)], fill=SAND)
    d.rounded_rectangle([cx - 0.16 * s, y + 0.28 * s, cx + 0.16 * s, y + 0.72 * s],
                        radius=int(0.07 * s), fill=SAND)
    d.polygon([(cx - 0.16 * s, y + 0.60 * s), (cx - 0.32 * s, y + 0.84 * s),
               (cx - 0.16 * s, y + 0.78 * s)], fill=SAND)
    d.polygon([(cx + 0.16 * s, y + 0.60 * s), (cx + 0.32 * s, y + 0.84 * s),
               (cx + 0.16 * s, y + 0.78 * s)], fill=SAND)
    d.ellipse([cx - 0.07 * s, y + 0.38 * s, cx + 0.07 * s, y + 0.52 * s],
              fill=(16, 30, 56))
    d.polygon([(cx - 0.10 * s, y + 0.74 * s), (cx + 0.10 * s, y + 0.74 * s),
               (cx, y + 0.98 * s)], fill=ORANGE)


def icon_helmet(d, x, y, s):
    d.pieslice([x + 0.12 * s, y + 0.10 * s, x + 0.88 * s, y + 0.86 * s],
               start=180, end=360, fill=OCHRE)
    d.rounded_rectangle([x + 0.04 * s, y + 0.60 * s, x + 0.96 * s, y + 0.72 * s],
                        radius=int(0.04 * s), fill=OCHRE)
    d.ellipse([x + 0.42 * s, y + 0.30 * s, x + 0.58 * s, y + 0.46 * s],
              fill=(255, 220, 120))


def icon_swiss(d, x, y, s):
    d.rounded_rectangle([x, y, x + s, y + s], radius=int(0.12 * s), fill=RED)
    d.rectangle([x + 0.42 * s, y + 0.16 * s, x + 0.58 * s, y + 0.84 * s],
                fill=WHITE)
    d.rectangle([x + 0.16 * s, y + 0.42 * s, x + 0.84 * s, y + 0.58 * s],
                fill=WHITE)


ICONS = {"flame": icon_flame, "broken": icon_broken, "drone": icon_drone,
         "rocket": icon_rocket, "helmet": icon_helmet, "swiss": icon_swiss}


# ---------------------------------------------------------------- hemicycle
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


# ---------------------------------------------------------------- build
def build():
    stories = json.loads((HERE / "news.json").read_text())
    lead = stories["lead"]
    tiles = stories["tiles"]
    ticker = stories["ticker"]

    im = Image.new("RGB", (W, H))
    gradient(im)
    d = ImageDraw.Draw(im)

    # ---- masthead
    d.rectangle([32, 42, 46, 84], fill=RED)
    f_mast = font(36)
    tracked(d, (58, 44), "THE WORLD IN ONE IMAGE", f_mast, WHITE, tracking=1)
    # date pill
    pill = "29 NOVEMBER 2026"
    f_pill = font(24)
    pw = d.textlength(pill, font=f_pill) + 36
    d.rounded_rectangle([W - 32 - pw, 36, W - 32, 88], radius=26, fill=AMBER)
    d.text((W - 32 - pw / 2, 50), pill, font=f_pill, fill=(16, 30, 56),
           anchor="ma")
    d.line([(32, 108), (W - 32, 108)], fill=AMBER, width=3)

    # ---- hero panel
    d.rounded_rectangle([32, 130, W - 32, 530], radius=18, fill=PANEL,
                        outline=PANEL_EDGE, width=2)
    # hemicycle (left)
    f_lab = font(19)
    tracked(d, (64, 152), "SPAIN'S NEW PARLIAMENT — 350 SEATS", f_lab, MUTED,
            tracking=1)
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
        lx += d.textlength(label, font=f_leg) + 42

    # headline block (right)
    hx = 560
    f_kick = font(20)
    tracked(d, (hx, 158), "SPAIN · SNAP ELECTION", f_kick, AMBER, tracking=2)
    f_head = font(78)
    d.text((hx, 190), "SÁNCHEZ", font=f_head, fill=WHITE)
    d.text((hx, 272), "FALLS", font=f_head, fill=AMBER)
    f_sub2 = font(26, bold=False)
    d.text((hx, 366), "After 8 years in power,", font=f_sub2, fill=WHITE)
    d.text((hx, 398), "voters turn right.", font=f_sub2, fill=WHITE)
    d.line([(hx, 448), (W - 64, 448)], fill=PANEL_EDGE, width=2)
    f_stat = font(26)
    rich_line(d, hx, 466, [("PP 133 + VOX 52 = ", WHITE, f_stat),
                            ("186", AMBER, f_stat),
                            (" / 350", WHITE, f_stat)])
    f_stat2 = font(22, bold=False)
    d.text((hx, 500), "Turnout ~80% — highest in 40+ years",
           font=f_stat2, fill=MUTED)

    # ---- story tiles: 2 rows x 3 cols
    cols_x = [32, 360, 688]
    rows_y = [550, 746]
    tw, th = 304, 180
    for i, t in enumerate(tiles):
        x = cols_x[i % 3]
        y = rows_y[i // 3]
        d.rounded_rectangle([x, y, x + tw, y + th], radius=14, fill=TILE,
                            outline=TILE_EDGE, width=2)
        accent = tuple(t["accent"])
        d.rounded_rectangle([x, y, x + tw, y + 6], radius=3, fill=accent)
        ICONS[t["icon"]](d, x + 18, y + 22, 46)
        f_h = font(22)
        lines = wrap(d, t["headline"], f_h, tw - 18 - 46 - 14 - 18)
        ly2 = y + 22
        for ln in lines[:2]:
            d.text((x + 82, ly2), ln, font=f_h, fill=WHITE)
            ly2 += 26
        f_f = font(17, bold=False)
        flines = wrap(d, t["fact"], f_f, tw - 36)
        fy = y + 88
        for ln in flines[:3]:
            d.text((x + 18, fy), ln, font=f_f, fill=MUTED)
            fy += 22

    # ---- ticker
    d.rounded_rectangle([32, 944, W - 32, 990], radius=12, fill=(10, 19, 34),
                        outline=PANEL_EDGE, width=1)
    f_tick = font(18, bold=False)
    for size in (18, 17, 16, 15, 14):
        f_tick = font(size, bold=False)
        if d.textlength(ticker, font=f_tick) <= 920:
            break
    d.text((52, 958), ticker, font=f_tick, fill=MUTED)

    return im


def main():
    candidates = []
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir:
        candidates.append(Path(env_dir))
    candidates.append(Path("/output"))
    candidates.append(HERE / "output")
    out_dir = None
    for cand in candidates:
        try:
            cand.mkdir(parents=True, exist_ok=True)
            probe = cand / ".probe"
            probe.write_text("ok")
            probe.unlink()
            out_dir = cand
            break
        except OSError:
            continue
    if out_dir is None:
        print("error: no writable output directory", file=sys.stderr)
        raise SystemExit(1)
    im = build()
    path = out_dir / "entry.png"
    im.save(path, format="PNG", optimize=True)
    data = path.read_bytes()
    print(f"wrote {path} {len(data)} bytes "
          f"sha256={hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
