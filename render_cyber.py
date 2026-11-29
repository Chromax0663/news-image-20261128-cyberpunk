#!/usr/bin/env python3
"""Offline renderer for make.fun news-image-20261128 — CYBERPUNK variant v3.

A deliberate break from the champion's broadsheet school (warm paper, navy
top bar, serif title, red subhead) and from our own v3-v3.6 copies of it:
dark HUD / instrument-panel front page. Same 36 verified stories, same
card picks / WHY lines / stat cells / region counts as the winner variant
(all copied from ../stories.json, asserted verbatim below); only the
presentation changes.

Palette: near-black blue #0A0E1A background, bright white text, cyan
#00E5FF / magenta #FF2E88 / green #39FF88 as the three tag colours
(CONFIRMED=green, OFFICIAL=cyan, REPORTED=magenta). Mono HUD type for
labels and numbers, proportional sans for headlines/body (readability on
dark ground). Cards are dark panels with 1px neon borders and chamfered
corners; illustrations are flat tech line-art drawn here in PIL (circuits,
orbits, waveforms, bars, server stacks) — no hand-drawn scenes, no SVG.

Deterministic: no network, no time, no randomness; same input -> same bytes.
Usage: python3 render_cyber.py [out_path]  (default: assets/entry.png)
"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W = H = 1024
MX = 24

BG = (10, 14, 26)            # near-black blue
PANEL = (13, 21, 38)         # card / panel fill
PANEL2 = (16, 27, 48)        # illustration-band fill
GRID = (16, 26, 46)          # background grid
WHITE = (235, 244, 255)
DIM = (158, 176, 199)        # dim body text on dark
FAINT = (110, 128, 155)      # captions / footer
CYAN = (0, 229, 255)
MAGENTA = (255, 46, 136)
GREEN = (57, 255, 136)
RED = (255, 64, 92)          # alerts only (DATE CHECK border)
AMBER = (255, 196, 0)
VIOLET = (185, 103, 255)
ORANGE = (255, 159, 28)
YELLOW = (255, 225, 77)
BORDER = (30, 58, 95)        # default panel border
TAG = {"CONFIRMED": GREEN, "OFFICIAL": CYAN, "REPORTED": MAGENTA}
REGION_COLORS = {
    "South Asia": ORANGE, "East Asia": MAGENTA, "SE Asia": (46, 230, 168),
    "Europe": CYAN, "Middle East": AMBER, "North America": GREEN,
    "Latin America": VIOLET, "Oceania": YELLOW, "Global": (143, 163, 184),
}
DARK = (10, 14, 26)          # text on bright chips

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
MB = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
MR = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def trunc(draw, text, fnt, max_w):
    if draw.textlength(text, font=fnt) <= max_w:
        return text
    ell = "\u2026"
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if draw.textlength(text[:mid] + ell, font=fnt) <= max_w:
            lo = mid
        else:
            hi = mid - 1
    return text[:lo] + ell


def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def wrap_max(draw, text, fnt, max_w, max_lines):
    lines = wrap(draw, text, fnt, max_w)
    if len(lines) <= max_lines:
        return lines
    out = lines[:max_lines]
    out[-1] = trunc(draw, out[-1], fnt, max_w)
    if not out[-1].endswith("\u2026"):
        out[-1] = trunc(draw, out[-1][:-1], fnt, max_w)
        if not out[-1].endswith("\u2026"):
            out[-1] = out[-1] + "\u2026"
    return out


def cut_panel(d, x0, y0, x1, y1, fill, outline, cut=8, width=1):
    """Rectangle with the top-right corner chamfered (HUD cut corner)."""
    pts = [(x0, y0), (x1 - cut, y0), (x1, y0 + cut), (x1, y1), (x0, y1)]
    d.polygon(pts, fill=fill)
    d.line(pts + [pts[0]], fill=outline, width=width)


def bracket(d, x0, y0, x1, y1, color, ln=7, width=2):
    """Corner brackets (HUD frame) around a rect."""
    for (cx, cy, dx, dy) in ((x0, y0, 1, 1), (x1, y0, -1, 1),
                             (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.line([cx, cy, cx + dx * ln, cy], fill=color, width=width)
        d.line([cx, cy, cx, cy + dy * ln], fill=color, width=width)


# ---------------------------------------------------------------- icons ---
# Tech line-art, drawn in PIL inside the illustration band (x0,y0,w,h).
# v2: every icon is BIG, SOLID and fills the band edge to edge. v1's thin
# line-art read as empty black space, so shapes here are filled colour
# blocks sized from the band height (never from the width alone, or they
# spill out of the 34/46px band). All geometry is deterministic.
def _star(d, cx, cy, r1, r2, n, fill):
    pts = []
    for k in range(2 * n):
        a = math.pi * k / n - math.pi / 2
        r = r1 if k % 2 == 0 else r2
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(pts, fill=fill)


def icon_blast(d, x, y, w, h):
    # v3: winner has TWO school blocks (lit windows), ground line + cracks,
    # smoke puffs, embers, TWO lightning bolts, shockwave ring. Neon version:
    # amber/orange cloud core, magenta smoke, white bolts, cyan smoke puffs.
    # ground line + cracks
    d.line([x + 2, y + h - 4, x + w - 2, y + h - 4], fill=(60, 70, 95), width=1)
    d.line([(x + w * 0.30, y + h - 4), (x + w * 0.34, y + h - 8), (x + w * 0.38, y + h - 4)],
           fill=(60, 70, 95), width=1)
    d.line([(x + w * 0.68, y + h - 4), (x + w * 0.72, y + h - 9), (x + w * 0.76, y + h - 4)],
           fill=(60, 70, 95), width=1)
    # two school blocks, lit windows (winner: blocks at both ends)
    for sx in (0.03, 0.86):
        bx = x + w * sx
        d.rectangle([bx, y + h - 16, bx + 26, y + h - 4], fill=(13, 21, 38), outline=CYAN, width=1)
        d.polygon([(bx - 2, y + h - 16), (bx + 13, y + h - 24), (bx + 28, y + h - 16)],
                  fill=(13, 21, 38), outline=CYAN)
        for wx in (bx + 5, bx + 14):
            d.rectangle([wx, y + h - 13, wx + 4, y + h - 8], fill=AMBER)
    # smoke puffs (cyan-grey circles, top corners + above core)
    for (fx, fy, fr) in ((0.10, 0.18, 4), (0.92, 0.14, 4), (0.42, 0.10, 3), (0.58, 0.08, 3)):
        d.ellipse([x + w * fx - fr, y + h * fy - fr, x + w * fx + fr, y + h * fy + fr],
                  fill=(90, 110, 140))
    # explosion core: starburst + cloud blobs + bright heart
    cx, cy = x + w * 0.50, y + h * 0.52
    _star(d, cx, cy, h * 0.50, h * 0.22, 8, AMBER)
    _star(d, cx, cy, h * 0.34, h * 0.14, 8, ORANGE)
    for (fx, fy, fr, col) in ((0.36, 0.42, 0.22, ORANGE), (0.64, 0.40, 0.24, MAGENTA),
                              (0.30, 0.70, 0.16, MAGENTA), (0.72, 0.68, 0.15, ORANGE)):
        d.ellipse([x + w * fx - fr * h, y + h * fy - fr * h * 0.7,
                   x + w * fx + fr * h, y + h * fy + fr * h * 0.7], fill=col)
    d.ellipse([cx - 6, cy - 5, cx + 6, cy + 5], fill=WHITE)
    d.ellipse([cx - 3, cy - 2, cx + 3, cy + 2], fill=YELLOW)
    # shockwave ring around the core
    d.arc([cx - 26, cy - 18, cx + 26, cy + 18], 200, 340, fill=CYAN, width=2)
    # TWO lightning bolts, narrow zigzags (winner) — not wide wedges
    bolt = [(x + w * 0.585, y + 1), (x + w * 0.615, y + 1), (x + w * 0.60, y + h * 0.48),
            (x + w * 0.63, y + h * 0.48), (x + w * 0.565, y + h - 1), (x + w * 0.595, y + h - 1),
            (x + w * 0.585, y + h * 0.56), (x + w * 0.555, y + h * 0.56)]
    d.polygon(bolt, fill=WHITE)
    bolt2 = [(x + w * 0.795, y + 4), (x + w * 0.82, y + 4), (x + w * 0.805, y + h * 0.30),
             (x + w * 0.83, y + h * 0.30), (x + w * 0.775, y + h * 0.55), (x + w * 0.80, y + h * 0.55),
             (x + w * 0.79, y + h * 0.34), (x + w * 0.765, y + h * 0.34)]
    d.polygon(bolt2, fill=YELLOW)
    # ember dots falling both sides
    for (fx, fy, col) in ((0.24, 0.72, ORANGE), (0.76, 0.74, AMBER), (0.44, 0.82, MAGENTA),
                          (0.56, 0.84, ORANGE)):
        d.ellipse([x + w * fx - 2, y + h * fy - 2, x + w * fx + 2, y + h * fy + 2], fill=col)


def icon_drone(d, x, y, w, h):
    # v3: winner has dashed flight path, red target rings, ONE big drone
    # (navy body, white camera eye, 4 rotor arms, red beacon) + ground
    # shadow. Neon: keep v2's wave dots, add the path, the big drone and
    # the target rings; dots ride the dashed path.
    # dashed flight path (winner polyline)
    path = [(x + w * t, y + h * (0.62 - 0.30 * math.sin(t * math.pi))) for t in
            (0.04, 0.18, 0.32, 0.46, 0.60, 0.74, 0.88, 0.97)]
    for a, b in zip(path, path[1:]):
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        d.line([a, mx, my], fill=DIM, width=1)
    # wave dots along the path (v2's swarm, thinned to 10)
    for k, (px, py) in enumerate(path):
        r = 3 if k % 3 else 4
        d.ellipse([px - r, py - r, px + r, py + r], fill=MAGENTA if k % 2 else CYAN)
    # red target rings, right (winner)
    tx, ty = x + w * 0.90, y + h * 0.62
    for r, wd in ((11, 2), (7, 1), (4, 1)):
        d.ellipse([tx - r, ty - r, tx + r, ty + r], outline=RED, width=wd)
    d.ellipse([tx - 2, ty - 2, tx + 2, ty + 2], fill=RED)
    # ONE big drone, centre: navy body, white camera eye, 4 rotor arms
    cx, cy = x + w * 0.50, y + h * 0.50
    for (ax, ay, bx, by) in ((-1, -1, -1.6, -1.6), (1, -1, 1.6, -1.6),
                             (-1, 1, -1.6, 1.6), (1, 1, 1.6, 1.6)):
        d.line([cx + ax * 16, cy + ay * 7, cx + bx * 16, cy + by * 7], fill=WHITE, width=2)
    for (rx, ry) in ((-26, -12), (26, -12), (-26, 12), (26, 12)):
        d.line([cx + rx - 7, cy + ry, cx + rx + 7, cy + ry], fill=WHITE, width=2)
    d.rectangle([cx - 18, cy - 6, cx + 18, cy + 6], fill=(15, 47, 102), outline=CYAN, width=2)
    d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=WHITE)
    d.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=(15, 47, 102))
    # antenna + red beacon (winner)
    d.line([cx, cy - 6, cx, cy - 12], fill=WHITE, width=2)
    d.ellipse([cx - 2, cy - 15, cx + 2, cy - 11], fill=RED)
    # ground shadow ellipse
    d.ellipse([cx - 24, y + h - 5, cx + 24, y + h - 1], fill=(30, 58, 95))


def icon_sub(d, x, y, w, h):
    # v3: winner has bubbles, periscope + gold beacon, conning tower,
    # 3 portholes, TWO wave polylines, hull highlight. Neon: keep v2's
    # capsule + sonar rings, add all of the above.
    cx, cy = x + w * 0.50, y + h * 0.55
    rx, ry = w * 0.34, h * 0.32
    # bubbles rising (winner)
    for (fx, fy, fr) in ((0.30, 0.22, 3), (0.34, 0.12, 2), (0.66, 0.20, 3), (0.70, 0.10, 2)):
        d.ellipse([x + w * fx - fr, y + h * fy - fr, x + w * fx + fr, y + h * fy + fr],
                  outline=CYAN, width=1)
    # periscope + gold beacon, kept inside the band (v3 first pass put the
    # beacon above the band top, under the OFFICIAL tag)
    d.line([cx - 6, cy - ry - 2, cx - 6, cy - ry - 6], fill=WHITE, width=2)
    d.line([cx - 6, cy - ry - 6, cx + 2, cy - ry - 6], fill=WHITE, width=2)
    d.ellipse([cx, cy - ry - 8, cx + 5, cy - ry - 3], fill=AMBER, outline=WHITE, width=1)
    # hull + conning tower
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(14, 90, 120), outline=CYAN, width=2)
    d.rectangle([cx - rx * 0.35, cy - ry - 6, cx + rx * 0.05, cy - ry + 2],
                fill=(14, 90, 120), outline=CYAN, width=1)
    d.polygon([(cx + rx, cy - ry * 0.5), (cx + rx + 14, cy), (cx + rx, cy + ry * 0.5)],
              fill=(14, 90, 120), outline=CYAN)
    # hull highlight stripe (winner's pale ellipse)
    d.ellipse([cx - rx * 0.65, cy - ry * 0.45, cx + rx * 0.65, cy - ry * 0.05],
              fill=(90, 170, 210))
    # 3 portholes (winner)
    for fx in (-0.45, 0.0, 0.45):
        d.ellipse([cx + rx * fx - 3, cy - 3, cx + rx * fx + 3, cy + 3],
                  fill=(190, 224, 242), outline=WHITE, width=1)
    # sonar rings at the bow (v2)
    for r in (12, 20):
        d.arc([cx + rx + 16 - r, cy - r, cx + rx + 16 + r, cy + r], 300, 60,
              fill=GREEN, width=2)
    # TWO wave polylines (winner)
    pts1 = [(x + w * t, y + h - 4 - (2 if k % 2 else 0)) for k, t in
            enumerate((0.04, 0.16, 0.28, 0.40, 0.52, 0.64, 0.76, 0.88, 0.97))]
    d.line(pts1, fill=CYAN, width=2)
    pts2 = [(x + w * t, y + h - 1 - (1 if k % 2 else 0)) for k, t in
            enumerate((0.08, 0.20, 0.32, 0.44, 0.56, 0.68, 0.80, 0.92))]
    d.line(pts2, fill=(90, 170, 210), width=1)


def icon_tent(d, x, y, w, h):
    # v3: winner has rain strokes, ground line, guy ropes + pegs, grass
    # tufts, tent seam + gold finial, door flap, and a red-cross badge
    # (white disc + red cross + red ring). Neon: big tent, same kit.
    cx = x + w * 0.50
    # rain strokes (winner, both sides)
    for k in range(8):
        rx = x + 6 + k * (w - 12) / 7
        d.line([rx, y + 2, rx - 3, y + 9], fill=CYAN, width=2)
    # ground line + grass tufts (winner)
    d.line([x + 4, y + h - 2, x + w - 4, y + h - 2], fill=GRID, width=1)
    for (fx, ) in ((0.16,), (0.84,)):
        gx = x + w * fx
        d.line([(gx, y + h - 2), (gx - 3, y + h - 8), (gx, y + h - 2)], fill=GREEN, width=1)
        d.line([(gx, y + h - 2), (gx + 3, y + h - 8), (gx, y + h - 2)], fill=GREEN, width=1)
    # guy ropes + pegs (winner)
    d.line([cx - w * 0.20, y + h - 8, cx - w * 0.28, y + h - 2], fill=AMBER, width=1)
    d.line([cx + w * 0.20, y + h - 8, cx + w * 0.28, y + h - 2], fill=AMBER, width=1)
    d.ellipse([cx - w * 0.28 - 2, y + h - 4, cx - w * 0.28 + 2, y + h], fill=AMBER)
    d.ellipse([cx + w * 0.28 - 2, y + h - 4, cx + w * 0.28 + 2, y + h], fill=AMBER)
    # big tent + seam + gold finial (winner)
    d.polygon([(cx - w * 0.26, y + h - 2), (cx, y + 2), (cx + w * 0.26, y + h - 2)],
              fill=(10, 70, 58), outline=CYAN, width=2)
    d.line([cx, y + 2, cx, y + h - 2], fill=CYAN, width=2)
    d.ellipse([cx - 3, y, cx + 3, y + 5], fill=AMBER)
    # door flap (winner: pale triangle at the foot)
    d.polygon([(cx - 8, y + h - 2), (cx, y + h - 12), (cx + 8, y + h - 2)],
              fill=(16, 27, 48), outline=CYAN, width=1)
    # red cross ON the door flap (centre, bottom of the band): a disc badge
    # anywhere in the top-right would sit under the REPORTED tag chip drawn
    # on top afterwards (chip covers x > w-60, y < 21 on narrow cards).
    d.rectangle([cx - 4, y + h - 10, cx + 4, y + h - 4], fill=WHITE, outline=RED, width=1)
    d.rectangle([cx - 1, y + h - 9, cx + 1, y + h - 5], fill=RED)
    d.rectangle([cx - 3, y + h - 8, cx + 3, y + h - 6], fill=RED)
    # medical box on the ground, left, bigger than v3 first pass
    mx = x + w * 0.12
    d.rectangle([mx - 10, y + h - 12, mx + 10, y + h - 2], fill=WHITE, outline=RED, width=1)
    d.rectangle([mx - 2, y + h - 11, mx + 2, y + h - 3], fill=RED)
    d.rectangle([mx - 7, y + h - 8, mx + 7, y + h - 6], fill=RED)


def icon_ballot(d, x, y, w, h):
    # v3: v2's blue/green duel, with the v3.8 likeness ported to neon.
    # CHIANG (left, blue): side-parted short black hair with a part line,
    # thick straight brows, alert eyes, straight nose, clean mouth,
    # slimmer/longer face; blue suit + light-blue tie.
    # SHEN (right, green): BIG black-framed glasses (his most recognisable
    # feature), rounder/wider face, short hair, wide forehead; green suit
    # + light-green tie. (Black bear-paw mark REMOVED per user: Chiang has
    # no matching personal mark, so a paw on Shen's side only would
    # unbalance the duel — both sides stay clean.)
    # only, no titles, no result.
    cx = x + w / 2
    d.rectangle([x, y, cx - 2, y + h], fill=(15, 47, 102))
    d.rectangle([cx + 2, y, x + w, y + h], fill=(8, 61, 36))
    d.line([cx - 1, y, cx - 1, y + h], fill=AMBER, width=3)
    # ballot paper rising between the two heads
    d.rectangle([cx - 8, y + 6, cx + 8, y + h - 14], fill=WHITE)
    d.line([cx - 5, y + h - 26, cx - 1, y + h - 21], fill=RED, width=2)
    d.line([cx - 1, y + h - 21, cx + 6, y + h - 30], fill=RED, width=2)
    # --- CHIANG ---
    hx = x + w * 0.26
    r = h * 0.27
    hy = y + h * 0.33
    d.polygon([(hx - w * 0.15, y + h), (hx - 20, y + h * 0.62),
               (hx + 20, y + h * 0.62), (hx + w * 0.15, y + h)], fill=(20, 47, 77))
    d.polygon([(hx - 5, y + h * 0.62), (hx + 5, y + h * 0.62),
               (hx, y + h * 0.78)], fill=WHITE)
    d.polygon([(hx - 3, y + h * 0.64), (hx + 3, y + h * 0.64),
               (hx, y + h * 0.76)], fill=(127, 179, 224))
    # slimmer, longer face
    d.ellipse([hx - r * 0.9, hy - r * 1.05, hx + r * 0.9, hy + r * 1.05], fill=(235, 196, 156))
    # side-parted short hair: swept cap + diagonal part line
    d.pieslice([hx - r * 0.9, hy - r * 1.05, hx + r * 0.9, hy + r * 1.05], 180, 360,
               fill=(17, 17, 17))
    d.line([hx + 1, hy - r, hx + 5, hy - r * 0.45], fill=(235, 196, 156), width=1)
    # thick straight brows
    d.line([hx - 8, hy - 4, hx - 3, hy - 4], fill=(17, 17, 17), width=2)
    d.line([hx + 3, hy - 4, hx + 8, hy - 4], fill=(17, 17, 17), width=2)
    # alert eyes, straight nose, clean mouth
    d.ellipse([hx - 6, hy - 1, hx - 4, hy + 1], fill=(17, 17, 17))
    d.ellipse([hx + 4, hy - 1, hx + 6, hy + 1], fill=(17, 17, 17))
    d.line([hx, hy, hx, hy + 4], fill=(138, 90, 59), width=1)
    d.line([hx - 3, hy + 7, hx + 3, hy + 7], fill=(138, 90, 59), width=1)
    d.text((hx, y + h - 9), "CHIANG WAN-AN", font=font(MB, 8), fill=WHITE, anchor="ma")
    # --- SHEN ---
    hx = x + w * 0.74
    d.polygon([(hx - w * 0.15, y + h), (hx - 20, y + h * 0.62),
               (hx + 20, y + h * 0.62), (hx + w * 0.15, y + h)], fill=(10, 92, 44))
    d.polygon([(hx - 5, y + h * 0.62), (hx + 5, y + h * 0.62),
               (hx, y + h * 0.78)], fill=WHITE)
    d.polygon([(hx - 3, y + h * 0.64), (hx + 3, y + h * 0.64),
               (hx, y + h * 0.76)], fill=(126, 212, 145))
    # rounder, wider face; short hair, wide forehead
    d.ellipse([hx - r * 1.02, hy - r, hx + r * 1.02, hy + r], fill=(235, 196, 156))
    d.pieslice([hx - r * 1.02, hy - r, hx + r * 1.02, hy + r], 180, 360, fill=(17, 17, 17))
    # BIG black-framed glasses
    d.rectangle([hx - 11, hy - 4, hx - 2, hy + 3], outline=(17, 17, 17), width=2)
    d.rectangle([hx + 2, hy - 4, hx + 11, hy + 3], outline=(17, 17, 17), width=2)
    d.line([hx - 2, hy - 1, hx + 2, hy - 1], fill=(17, 17, 17), width=2)
    d.line([hx - 11, hy - 1, hx - 13, hy - 2], fill=(17, 17, 17), width=1)
    d.line([hx + 11, hy - 1, hx + 13, hy - 2], fill=(17, 17, 17), width=1)
    d.ellipse([hx - 8, hy - 1, hx - 6, hy + 1], fill=(17, 17, 17))
    d.ellipse([hx + 6, hy - 1, hx + 8, hy + 1], fill=(17, 17, 17))
    d.line([hx - 3, hy + 7, hx + 3, hy + 7], fill=(138, 90, 59), width=1)
    d.text((hx, y + h - 9), "SHEN PO-YANG", font=font(MB, 8), fill=WHITE, anchor="ma")
    # No bear-paw mark: the user confirmed Chiang has no personal mark to
    # match Shen's black bear (Black Bear Academy), so a paw on one side
    # only would unbalance the duel — both sides stay clean, just the two
    # heads, the blue/green split and the red ballot box.
    # big ballot box straddling the divider at the foot
    d.rectangle([cx - 24, y + h - 16, cx + 24, y + h - 2], fill=RED, outline=AMBER, width=2)
    d.rectangle([cx - 14, y + h - 16, cx + 14, y + h - 13], fill=AMBER)
    d.line([cx - 8, y + h - 9, cx - 2, y + h - 4], fill=WHITE, width=2)
    d.line([cx - 2, y + h - 4, cx + 8, y + h - 13], fill=WHITE, width=2)


def icon_chart(d, x, y, w, h):
    # v3: winner has 3 dashed gridlines, axis + ticks, 3 bars with
    # highlight top caps, red trend polyline + arrowhead + node dots,
    # green "$". Neon: same kit, bars green/cyan/magenta.
    bx, by = x + 8, y + h - 4
    for gy in (0.30, 0.55, 0.80):
        yy = y + h * gy
        for sx in range(0, w - 20, 8):
            d.line([x + 8 + sx, yy, x + 8 + sx + 4, yy], fill=(60, 70, 95), width=1)
    d.line([bx, by, bx + w - 14, by], fill=DIM, width=2)
    d.line([bx, by, bx, y + 4], fill=DIM, width=2)
    for gy in (0.30, 0.55, 0.80):
        d.line([bx, y + h * gy, bx + 4, y + h * gy], fill=DIM, width=2)
    for (fx, fh, col, hi) in ((0.14, 0.35, GREEN, (168, 213, 162)),
                              (0.38, 0.50, CYAN, (127, 179, 224)),
                              (0.60, 0.65, MAGENTA, (255, 120, 180))):
        bw = 20
        px = x + w * fx
        d.rectangle([px, by - h * fh, px + bw, by], fill=col)
        d.rectangle([px, by - h * fh, px + bw, by - h * fh + 3], fill=hi)
        d.rectangle([px, by - h * fh, px + bw, by], outline=WHITE, width=1)
    # trend polyline + arrowhead + node dots, ending clear of the OFFICIAL
    # tag chip (chip covers x > w-60, y < 21 on narrow cards)
    pts = [(x + w * 0.12, by - h * 0.30), (x + w * 0.36, by - h * 0.45),
           (x + w * 0.58, by - h * 0.58), (x + w * 0.66, by - h * 0.62)]
    d.line(pts, fill=RED, width=3)
    d.polygon([(x + w * 0.66, by - h * 0.62 - 5), (x + w * 0.66 + 7, by - h * 0.62),
               (x + w * 0.66, by - h * 0.62 + 5)], fill=RED)
    for (px, py) in pts:
        d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=RED, outline=WHITE, width=1)
    d.text((x + w - 12, y + h - 9), "$", font=font(MB, 11), fill=GREEN, anchor="ra")


def icon_bag(d, x, y, w, h):
    # v3: winner (Warhol homage) has WHITE bags, gold top strip + handle,
    # red label band with the day's numbers, confetti dots, bag shadows.
    # Neon: white bags with cyan outline on dark, magenta labels, gold tops.
    labels = ["$13.1bn", "+11.1%", "$13.1bn", "RECORD"]
    for i in range(4):
        bx = x + 8 + i * (w - 16) // 4
        bw = (w - 16) // 4 - 6
        d.ellipse([bx - 2, y + h - 4, bx + bw + 2, y + h - 1], fill=(30, 58, 95))
        d.polygon([(bx, y + 10), (bx + bw, y + 10), (bx + bw - 3, y + h - 2),
                   (bx + 3, y + h - 2)], fill=WHITE, outline=CYAN, width=1)
        d.rectangle([bx, y + 10, bx + bw, y + 16], fill=AMBER)
        d.arc([bx + bw * 0.25, y + 2, bx + bw * 0.75, y + 14], 180, 360, fill=MAGENTA, width=3)
        d.rectangle([bx + 2, y + h / 2 + 1, bx + bw - 2, y + h / 2 + 12], fill=MAGENTA)
        d.text((bx + bw / 2, y + h / 2 + 6), labels[i], font=font(MB, 8), fill=WHITE, anchor="mm")
        d.line([bx + 4, y + h - 5, bx + bw - 4, y + h - 5], fill=(200, 210, 225), width=1)
    for (fx, col) in ((0.24, MAGENTA), (0.49, AMBER), (0.74, CYAN), (0.97, MAGENTA)):
        d.ellipse([x + w * fx - 2, y + h * 0.72 - 2, x + w * fx + 2, y + h * 0.72 + 2], fill=col)


def icon_parliament(d, x, y, w, h):
    # v3: winner has sun + cloud, gold pediment, 4 white columns with
    # fluting lines, dark door, 2 steps, gold dots. Neon: cyan columns,
    # gold pediment, same kit on dark.
    cx = x + w * 0.5
    # sun + cloud (winner)
    d.ellipse([x + w * 0.86 - 6, y + 2, x + w * 0.86 + 6, y + 14], fill=AMBER)
    for (fx, fy) in ((0.10, 0.22), (0.16, 0.30)):
        d.ellipse([x + w * fx - 10, y + h * fy - 4, x + w * fx + 10, y + h * fy + 4],
                  fill=(200, 220, 240))
    # pediment + columns + door + steps (winner)
    d.polygon([(cx - w * 0.26, y + 13), (cx, y + 1), (cx + w * 0.26, y + 13)],
              fill=(200, 126, 0), outline=AMBER, width=1)
    for i in range(4):
        px = cx - w * 0.20 + i * w * 0.135
        d.rectangle([px - 6, y + 15, px + 6, y + h - 9], fill=CYAN, outline=WHITE, width=1)
        d.line([px, y + 16, px, y + h - 10], fill=(0, 140, 180), width=1)
    d.rectangle([cx - 5, y + h - 14, cx + 5, y + h - 9], fill=(10, 14, 26), outline=AMBER, width=1)
    d.rectangle([x + 10, y + h - 8, x + w - 10, y + h - 5], fill=CYAN)
    d.rectangle([x + 4, y + h - 4, x + w - 4, y + h - 1], fill=(0, 140, 180))
    # gold dots / stars above the pediment (winner)
    for (fx, fy) in ((0.38, 0.10), (0.50, 0.06), (0.62, 0.10)):
        d.ellipse([x + w * fx - 2, y + h * fy - 2, x + w * fx + 2, y + h * fy + 2], fill=AMBER)


def icon_euro(d, x, y, w, h):
    # v3: winner (Babel homage) has 5 tiers with arched windows kept off
    # the centred labels, tier labels EUR 556bn / EUR 210.4bn, side coin
    # stacks with EUR, 2 worker dots, ground line. Neon: same kit, gold
    # tiers with neon outlines.
    cx = x + w * 0.5
    d.line([x + 6, y + h - 2, x + w - 6, y + h - 2], fill=AMBER, width=1)
    widths = [96, 80, 64, 46, 28]
    cols = [GREEN, CYAN, AMBER, MAGENTA, YELLOW]
    for i, (wd, col) in enumerate(zip(widths, cols)):
        yy = y + h - 3 - (i + 1) * 6
        d.rectangle([cx - wd / 2, yy, cx + wd / 2, yy + 5], fill=col, outline=WHITE, width=1)
        d.rectangle([cx - wd / 2, yy, cx + wd / 2, yy + 1], fill=WHITE)
    # arched windows at tier edges only, computed from each tier's own
    # half-width (v3 first pass used fixed fractions that landed on the
    # centred labels)
    for i, wd in enumerate(widths[:3]):
        yy = y + h - 3 - (i + 1) * 6
        for sgn in (-1, 1):
            ax = cx + sgn * (wd / 2 - 7)
            d.pieslice([ax - 3, yy + 1, ax + 3, yy + 7], 180, 360, fill=(10, 14, 26))
            d.rectangle([ax - 3, yy + 4, ax + 3, yy + 7], fill=(10, 14, 26))
    # tier labels BESIDE the tower (a 6px tier cannot hold 7-8pt text
    # inside it; v3 first pass centred them on the tiers and the arches
    # cut through them)
    d.text((cx - widths[0] / 2 - 4, y + h - 7), "\u20ac556bn", font=font(MB, 8),
           fill=AMBER, anchor="rm")
    d.text((cx + widths[4] / 2 + 4, y + h - 3 - 5 * 6 + 3), "\u20ac210.4bn",
           font=font(MB, 7), fill=AMBER, anchor="lm")
    # side coin stacks with EUR (winner)
    for sx in (0.10, 0.90):
        ccx = x + w * sx
        d.ellipse([ccx - 6, y + h - 12, ccx + 6, y + h], fill=AMBER, outline=WHITE, width=1)
        d.text((ccx, y + h - 6), "\u20ac", font=font(MB, 8), fill=(10, 14, 26), anchor="mm")
    # two tiny workers at the tower base (winner)
    for fx in (0.20, 0.80):
        d.ellipse([x + w * fx - 2, y + h - 4, x + w * fx + 2, y + h], fill=WHITE)


def icon_heli(d, x, y, w, h):
    # v3: winner has sun + rays, cloud, TWO snow-capped mountains, ground
    # shadow, rotor + rotor blur, body + light-blue window, skids,
    # rescue hook + red dot, tail highlight. Neon: same kit, cyan body.
    cx, cy = x + w * 0.42, y + h * 0.42
    # sun + rays + cloud, moved down-left clear of the REPORTED tag
    sx, sy = x + w * 0.80, y + h * 0.34
    d.ellipse([sx - 6, sy - 6, sx + 6, sy + 6], fill=AMBER)
    for (dx, dy) in ((-8, -8), (0, -11), (8, -8), (-11, 0), (11, 0)):
        d.line([sx + dx * 0.6, sy + dy * 0.6, sx + dx, sy + dy], fill=AMBER, width=1)
    d.ellipse([x + w * 0.72 - 9, y + h * 0.18 - 3, x + w * 0.72 + 9, y + h * 0.18 + 3],
              fill=(200, 220, 240))
    # two snow-capped mountains (winner)
    for (mx, mh, col) in ((0.10, 14, (120, 130, 160)), (0.30, 22, (90, 100, 140))):
        px = x + w * mx
        d.polygon([(px - 18, y + h - 2), (px, y + h - 2 - mh), (px + 18, y + h - 2)], fill=col)
        d.polygon([(px - 5, y + h - 2 - mh + 6), (px, y + h - 2 - mh),
                   (px + 5, y + h - 2 - mh + 6)], fill=WHITE)
    # ground shadow (winner)
    d.ellipse([cx - 30, y + h - 5, cx + 30, y + h - 1], fill=(30, 58, 95))
    # rotor mast + rotor + thin blur lines (v3 first pass drew a wide
    # filled blur ellipse, which made the body read as a UFO saucer)
    d.line([cx, cy - 8, cx, cy - 13], fill=WHITE, width=2)
    d.line([cx - 52, cy - 13, cx + 52, cy - 13], fill=WHITE, width=3)
    d.line([cx - 40, cy - 16, cx + 40, cy - 16], fill=(200, 220, 240), width=1)
    # body + cabin bulge + window + tail + skids + rescue hook (winner).
    # v3 fix: body slightly narrower/taller than the v2 saucer, plus a
    # tail rotor and thicker skids so it reads as a helicopter, not a disc.
    d.ellipse([cx - 40, cy - 9, cx + 30, cy + 9], fill=(14, 90, 120), outline=CYAN, width=2)
    d.ellipse([cx - 32, cy + 2, cx - 6, cy + 13], fill=(14, 90, 120), outline=CYAN, width=1)
    d.ellipse([cx - 28, cy - 5, cx - 12, cy + 5], fill=(190, 224, 242))
    d.polygon([(cx + 30, cy - 4), (cx + 60, cy - 8), (cx + 60, cy + 2), (cx + 30, cy + 4)],
              fill=(14, 90, 120), outline=CYAN)
    d.polygon([(cx + 60, cy - 12), (cx + 60, cy + 6), (cx + 68, cy - 3)], fill=CYAN)
    d.line([cx + 66, cy - 8, cx + 66, cy + 2], fill=WHITE, width=2)
    d.line([cx + 61, cy - 3, cx + 71, cy - 3], fill=WHITE, width=2)
    d.line([cx - 20, cy + 8, cx - 14, cy + 14], fill=CYAN, width=3)
    d.line([cx + 14, cy + 8, cx + 20, cy + 14], fill=CYAN, width=3)
    d.line([cx - 22, cy + 14, cx + 22, cy + 14], fill=CYAN, width=2)
    d.line([cx + 10, cy + 8, cx + 10, cy + 16], fill=WHITE, width=1)
    d.ellipse([cx + 8, cy + 16, cx + 12, cy + 20], fill=RED)
    # tail highlight (winner)
    d.line([cx + 38, cy - 2, cx + 58, cy - 5], fill=WHITE, width=1)


def icon_satellite(d, x, y, w, h):
    # v3: winner (Starry Night homage) has 3 concentric orbit arcs + a
    # spiral curl, 4-point sparkle stars, satellite dots denser toward
    # the centre, "1m" inside the dome, launch tower + rocket + flame,
    # ground data-centre blocks with gold windows. Neon: same kit, neon
    # arcs (blue/gold/white) on dark.
    cx, cy = x + w * 0.55, y + h * 0.80
    # taller domes (v3 first pass used ry 10/14/18, which read as flat
    # rainbow bands, not a Starry Night swirl). cy is low enough that
    # even the outer dome's apex stays inside the band.
    for rx, ry, col, wd in ((40, 15, CYAN, 3), (60, 22, AMBER, 3), (80, 26, WHITE, 2)):
        d.arc([cx - rx, cy - ry, cx + rx, cy + ry], 180, 360, fill=col, width=wd)
    # spiral curl: a small arc segment at the dome apex, clear of "1m"
    # (v3 first pass drew a near-full circle that swallowed the text)
    d.arc([cx + 12, cy - 26, cx + 32, cy - 6], 180, 330, fill=AMBER, width=3)
    # 4-point sparkle stars (winner)
    for (fx, fy, col) in ((0.14, 0.20, AMBER), (0.28, 0.12, WHITE), (0.88, 0.18, AMBER)):
        sx, sy = x + w * fx, y + h * fy
        _star(d, sx, sy, 5, 2, 4, col)
    # satellite dots along the orbits, denser toward the centre (winner)
    for k in range(13):
        t = k / 12.0
        px = cx - 88 + 176 * t
        py = cy - 16 * math.sin(t * math.pi) - 2
        d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=MAGENTA if k % 2 else CYAN)
    d.ellipse([cx - 2, cy - 20, cx + 2, cy - 16], fill=WHITE)
    d.text((cx, cy - 10), "1m", font=font(MB, 13), fill=WHITE, anchor="mm")
    # launch tower + rocket + flame (winner, left, clear of the badge)
    d.rectangle([x + 30, y + 12, x + 36, y + h - 2], fill=(13, 21, 38), outline=CYAN, width=1)
    d.line([x + 30, y + 20, x + 36, y + 20], fill=CYAN, width=1)
    d.line([x + 30, y + 28, x + 36, y + 28], fill=CYAN, width=1)
    d.polygon([(x + 40, y + 16), (x + 46, y + 16), (x + 43, y + 10)], fill=RED)
    d.rectangle([x + 40, y + 16, x + 46, y + 30], fill=WHITE, outline=CYAN, width=1)
    d.polygon([(x + 40, y + 30), (x + 46, y + 30), (x + 43, y + h - 2)], fill=AMBER)
    # ground data-centre blocks with gold windows (winner, bottom right)
    for (fx, fw, fh) in ((0.78, 18, 6), (0.86, 16, 8), (0.93, 14, 5)):
        bx = x + w * fx
        d.rectangle([bx, y + h - fh - 2, bx + fw, y + h - 2], fill=(13, 21, 38), outline=DIM, width=1)
        d.ellipse([bx + 3, y + h - fh + 1, bx + 5, y + h - fh + 3], fill=AMBER)



ICONS = {"blast": icon_blast, "drone": icon_drone, "sub": icon_sub,
         "tent": icon_tent, "ballot": icon_ballot, "chart": icon_chart,
         "bag": icon_bag, "parliament": icon_parliament, "euro": icon_euro,
         "heli": icon_heli, "satellite": icon_satellite}


# ----------------------------------------------------------------- map ----
SITES = {  # (lon, lat) of each numbered card's place; US trio spread
    1: (69.5, 34.5), 2: (32.0, 49.0), 6: (40.0, 65.0), 7: (34.5, 31.5),
    13: (121.0, 23.5), 16: (-108.0, 48.0), 17: (-82.0, 31.0),
    19: (145.0, -37.5), 20: (10.5, 51.0), 22: (-75.5, -10.0),
    30: (-96.0, 39.0),
}
GEOJSON = os.path.expanduser(
    "~/workspace/LNG_research_data/raw/lng_t3/code_extracted/code/dataset/other/"
    "world-administrative-boundaries.geojson")
MAP_W, MAP_H = 292, 115
LON0, LON1, LAT0, LAT1 = -180.0, 180.0, 84.0, -58.0


def _lonlat_to_xy(lon, lat):
    return ((lon - LON0) / (LON1 - LON0) * MAP_W,
            (LAT0 - lat) / (LAT0 - LAT1) * MAP_H)


def _point_in_ring(lon, lat, ring):
    inside, n, j = False, len(ring), len(ring) - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if (yi > lat) != (yj > lat):
            if lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
                inside = not inside
        j = i
    return inside


def land_dots():
    """4-degree grid tested point-in-polygon against the local GeoJSON
    (same source and grid as the winner variant's make_map_svg.py)."""
    with open(GEOJSON, encoding="utf-8") as f:
        data = json.load(f)
    rings = []
    for feat in data["features"]:
        geom = feat["geometry"]
        polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
        for poly in polys:
            for ri, ring in enumerate(poly):
                xs = [p[0] for p in ring]
                ys = [p[1] for p in ring]
                rings.append(((min(xs), min(ys), max(xs), max(ys)), ring, ri > 0))
    buckets = {}
    for idx, (bbox, ring, hole) in enumerate(rings):
        for bx in range(int((bbox[0] + 180) // 30), int((bbox[2] + 180) // 30) + 1):
            for by in range(int((90 - bbox[3]) // 30), int((90 - bbox[1]) // 30) + 1):
                buckets.setdefault((bx, by), []).append(idx)
    land = []
    for k in range(90):
        lon = -180 + 4 * k
        for m in range(36):
            lat = 84 - 4 * m
            for idx in buckets.get((int((lon + 180) // 30), int((90 - lat) // 30)), []):
                (x0, y0, x1, y1), ring, hole = rings[idx]
                if hole or not (x0 <= lon <= x1 and y0 <= lat <= y1):
                    continue
                if _point_in_ring(lon, lat, ring):
                    land.append((lon, lat))
                    break
    return land


# ---------------------------------------------------------------- main ----
def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "assets", "entry.png")
    with open(os.path.join(HERE, "stories_cyber.json"), encoding="utf-8") as f:
        data = json.load(f)
    with open(os.path.join(HERE, "..", "stories.json"), encoding="utf-8") as f:
        orig = json.load(f)
    stories = {s["n"]: s for s in data["stories"]}
    # Verbatim guard: the 36 stories, leads, timeline, sources, legend and
    # date-check exclusions are identical to ../stories.json.
    assert data["stories"] == orig["stories"]
    assert data["leads"] == orig["leads"] and data["timeline"] == orig["timeline"]
    assert data["date_check_excluded"] == orig["date_check_excluded"]
    assert data["sources"] == orig["sources"] and data["legend"] == orig["legend"]
    win = data["cyber"]
    assert sorted(win["cards"] + win["briefs"]) == list(range(1, 37))
    assert sum(len(v) for v in win["regions"].values()) == 36

    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    issues = []

    # ---- background HUD grid ----
    for gx in range(0, W + 1, 32):
        d.line([gx, 0, gx, H], fill=GRID, width=1)
    for gy in range(0, H + 1, 32):
        d.line([0, gy, W, gy], fill=GRID, width=1)

    f_title = font(MB, 34)
    f_sub = font(MB, 13)
    f_hud = font(MB, 11)
    f_hud_sm = font(MB, 9)
    f_stat_big = font(MB, 19)
    f_stat_cap = font(FR, 9)
    f_sec = font(MB, 11)
    f_small = font(FR, 10)
    f_tiny = font(FR, 9)
    f_why = font(FB, 9)
    f_tag = font(MB, 8)
    f_num = font(MB, 9)

    # ---- top HUD strip ----
    d.rectangle([MX, 14, 1000, 40], outline=CYAN, width=1)
    d.rectangle([MX, 14, MX + 4, 40], fill=CYAN)
    d.text((MX + 12, 21), "SYS.NEWS // WORLD FEED", font=f_hud, fill=CYAN)
    d.text((990, 21), "28 NOV 2026  \u00b7  36 STORIES  \u00b7  LIVE", font=f_hud,
           fill=MAGENTA, anchor="ra")
    d.text((MX, 48), "SATURDAY 28 NOVEMBER 2026", font=f_title, fill=WHITE)
    d.rectangle([MX, 86, MX + 210, 89], fill=CYAN)
    d.rectangle([MX + 214, 86, MX + 224, 89], fill=MAGENTA)
    sub = "KUNAR BLAST KILLS 7  \u00b7  TAIWAN VOTES  \u00b7  BLACK FRIDAY HITS A RECORD $13.1BN"
    d.text((MX, 94), sub, font=f_sub, fill=MAGENTA)

    # ---- 6 stat cells: instrument readouts ----
    sy, sh = 116, 58
    cw = (976 - 5 * 8) // 6
    stat_cols = [CYAN, MAGENTA, CYAN, GREEN, MAGENTA, GREEN]
    stat_glyphs = ["bag", "pct", "chart", "drop", "drone", "euro"]
    for i, st in enumerate(win["stats"]):
        x = MX + i * (cw + 8)
        col = stat_cols[i]
        cut_panel(d, x, sy, x + cw, sy + sh, PANEL, BORDER, cut=8)
        d.line([x, sy, x + cw - 8, sy], fill=col, width=2)
        d.text((x + 8, sy + 7), st["big"], font=f_stat_big, fill=col)
        # tiny glyph, top-right (drawn, not an icon file)
        gx, gy = x + cw - 26, sy + 6
        if stat_glyphs[i] == "bag":
            d.rectangle([gx, gy + 6, gx + 16, gy + 18], outline=col, width=1)
            d.arc([gx + 4, gy, gx + 12, gy + 10], 180, 360, fill=col, width=1)
        elif stat_glyphs[i] == "pct":
            d.ellipse([gx, gy, gx + 6, gy + 6], outline=col, width=1)
            d.ellipse([gx + 10, gy + 12, gx + 16, gy + 18], outline=col, width=1)
            d.line([gx + 16, gy, gx, gy + 18], fill=col, width=1)
        elif stat_glyphs[i] == "chart":
            for j, bh in enumerate((6, 11, 16)):
                d.rectangle([gx + j * 6, gy + 18 - bh, gx + j * 6 + 4, gy + 18], fill=col)
        elif stat_glyphs[i] == "drop":
            d.polygon([(gx + 8, gy), (gx + 15, gy + 11), (gx + 8, gy + 18), (gx + 1, gy + 11)],
                      outline=col)
        elif stat_glyphs[i] == "drone":
            d.line([gx, gy + 9, gx + 16, gy + 9], fill=col, width=1)
            d.line([gx + 8, gy, gx + 8, gy + 18], fill=col, width=1)
            d.ellipse([gx + 5, gy + 6, gx + 11, gy + 12], outline=col)
        else:
            d.text((gx + 8, gy + 9), "\u20ac", font=font(MB, 13), fill=col, anchor="mm")
        lines = wrap(d, st["cap"], f_stat_cap, cw - 12)
        for j, ln in enumerate(lines[:2]):
            d.text((x + 8, sy + 32 + j * 12), ln, font=f_stat_cap, fill=DIM)
        if len(lines) > 2:
            issues.append(f"stat {i} caption wraps to {len(lines)} lines")

    # ---- region energy bars ----
    ry = 184
    d.text((MX, ry), "REGIONS \u2014 36 STORIES", font=f_sec, fill=CYAN)
    d.text((1000, ry), "9 REGIONS \u2014 NO AFRICA STORY TODAY", font=f_hud_sm,
           fill=FAINT, anchor="ra")
    total = 36
    bx = MX
    bar_y, bar_h = 202, 12
    order = ["Europe", "North America", "Middle East", "Latin America",
             "East Asia", "Global", "South Asia", "SE Asia", "Oceania"]
    for reg in order:
        cnt = len(win["regions"][reg])
        seg = int(round(976 * cnt / total))
        col = REGION_COLORS[reg]
        d.rectangle([bx, bar_y, bx + seg - 2, bar_y + bar_h], fill=col)
        d.rectangle([bx, bar_y, bx + seg - 2, bar_y + bar_h], outline=BG, width=1)
        bx += seg
    lx, ly = MX, 220
    for reg in order:
        cnt = len(win["regions"][reg])
        col = REGION_COLORS[reg]
        label = f"{reg} {cnt}"
        d.rectangle([lx, ly + 2, lx + 7, ly + 9], fill=col)
        d.text((lx + 11, ly), label, font=font(MB, 9), fill=WHITE)
        lx += 11 + d.textlength(label, font=font(MB, 9)) + 14

    # ---- timeline axis ----
    tl = trunc(d, data["timeline"], f_small, 976)
    d.text((MX, 240), tl, font=f_small, fill=DIM)
    if tl != data["timeline"]:
        issues.append("timeline truncated")
    d.line([MX, 258, 1000, 258], fill=BORDER, width=1)
    for tx in range(MX, 1001, 122):
        d.line([tx, 254, tx, 262], fill=CYAN, width=1)

    # ---- cards 3 + 4 + 4 (same picks/geometry as the winner variant) ----
    rows = [(win["cards"][0:3], 266, 154, [318, 319, 319], 10, 46, 15, 11, 10),
            (win["cards"][3:7], 428, 132, [238, 238, 238, 238], 8, 34, 13, 10, 8),
            (win["cards"][7:11], 568, 132, [238, 238, 238, 238], 8, 34, 13, 10, 8)]
    for nums, top, ch, widths, gap, ih, tsize, bsize, wsize in rows:
        x = MX
        for n, wdt in zip(nums, widths):
            s = stories[n]
            region = win["card_regions"][str(n)]
            accent = REGION_COLORS[region]
            # panel first (its fill would otherwise cover the band),
            # then the illustration band with tech line-art on top
            cut_panel(d, x, top, x + wdt, top + ch, PANEL, BORDER, cut=8)
            d.line([x, top, x + wdt - 8, top], fill=accent, width=2)
            d.rectangle([x + 1, top + 1, x + wdt - 1, top + ih], fill=PANEL2)
            for gx in range(x, x + wdt + 1, 16):
                d.line([gx, top, gx, top + ih], fill=(18, 30, 52), width=1)
            ICONS[win["icons"][str(n)]](d, x, top, wdt, ih)
            d.line([x, top + ih, x + wdt, top + ih], fill=BORDER, width=1)
            # number badge + tag chip
            d.ellipse([x + 6, top + 5, x + 24, top + 23], outline=CYAN, width=2)
            d.text((x + 15, top + 8), f"{n:02d}", font=f_num, fill=CYAN, anchor="ma")
            tag = s["tag"]
            tw = d.textlength(tag, font=f_tag) + 10
            d.rectangle([x + wdt - tw - 6, top + 5, x + wdt - 6, top + 21], fill=TAG[tag])
            d.text((x + wdt - 6 - tw / 2, top + 8), tag, font=f_tag,
                   fill=DARK, anchor="ma")
            # kicker / title / body / WHY
            pad = 8
            cx = x + pad
            cw2 = wdt - 2 * pad
            y = top + ih + 5
            d.text((cx, y), win["kickers"][str(n)], font=font(MB, 8), fill=accent)
            y += 12
            f_t = font(FB, tsize)
            title_lines = wrap_max(d, s["headline"], f_t, cw2, 2)
            for ln in title_lines:
                d.text((cx, y), ln, font=f_t, fill=WHITE)
                y += tsize + 2
            if any("\u2026" in ln for ln in title_lines):
                issues.append(f"card {n} title truncated")
            body = s["detail"].rsplit(" \u00b7 ", 1)[0]
            f_b = font(FR, bsize)
            body_lines = wrap_max(d, body, f_b, cw2, 2)
            for ln in body_lines:
                d.text((cx, y), ln, font=f_b, fill=DIM)
                y += bsize + 2
            if any("\u2026" in ln for ln in body_lines):
                issues.append(f"card {n} body truncated")
            f_w = font(FB, wsize)
            why_lines = wrap_max(d, win["why"][str(n)], f_w, cw2, 2)
            for ln in why_lines:
                d.text((cx, y), ln, font=f_w, fill=WHITE)
                y += wsize + 2
            if any("\u2026" in ln for ln in why_lines):
                issues.append(f"card {n} WHY truncated")
            if y > top + ch - 2:
                issues.append(f"card {n} overflows by {y - (top + ch)}px")
            x += wdt + gap

    # ---- bottom header ----
    d.text((MX, 708), "WORLD AT A GLANCE \u2014 25 MORE STORIES", font=f_sec, fill=CYAN)
    d.text((1000, 708), "DOTS 1\u201311 = THE NUMBERED CARDS ABOVE \u00b7 US DOTS OFFSET",
           font=f_hud_sm, fill=FAINT, anchor="ra")
    d.line([MX, 724, 1000, 724], fill=BORDER, width=1)

    # ---- holo dot map (left): same GeoJSON 4-degree grid, cyan dots ----
    map_x, map_y, map_w, map_h = MX, 732, 300, 170
    cut_panel(d, map_x, map_y, map_x + map_w, map_y + map_h, PANEL, BORDER, cut=8)
    d.text((map_x + 8, map_y + 6), "WHERE THE 11 CARDS HAPPEN", font=font(MB, 8), fill=CYAN)
    d.text((map_x + 8, map_y + 18), "HOLO MAP \u2014 NOT TO SCALE", font=font(FR, 8), fill=FAINT)
    # radar rings behind the dots
    rcx, rcy = map_x + 152, map_y + 106
    for r in (28, 56, 84):
        d.ellipse([rcx - r, rcy - r * 0.42, rcx + r, rcy + r * 0.42],
                  outline=(22, 40, 63), width=1)
    land = land_dots()
    for lon, lat in land:
        px, py = _lonlat_to_xy(lon, lat)
        d.ellipse([map_x + 4 + px - 1, map_y + 40 + py - 1,
                   map_x + 4 + px + 1, map_y + 40 + py + 1], fill=(0, 160, 190))
    # Taiwan is a sub-grid island dot: add it explicitly (same as winner)
    tx, ty = _lonlat_to_xy(121.0, 23.5)
    d.ellipse([map_x + 4 + tx - 1, map_y + 40 + ty - 1,
               map_x + 4 + tx + 1, map_y + 40 + ty + 1], fill=(0, 160, 190))
    for n, (lon, lat) in sorted(SITES.items()):
        px, py = _lonlat_to_xy(lon, lat)
        cx, cy = map_x + 4 + px, map_y + 40 + py
        col = TAG[stories[n]["tag"]]
        d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=col)
        d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], outline=col, width=1)
        d.text((cx, cy - 4), str(n), font=font(MB, 7), fill=DARK, anchor="ma")

    # ---- 25 briefs (right), 2 columns ----
    f_br = font(FR, 9)
    f_brb = font(FB, 9)
    cols = [win["briefs"][:13], win["briefs"][13:]]
    col_x = [336, 668]
    col_w = [324, 332]
    for ci, (nums, bx0, bw2) in enumerate(zip(cols, col_x, col_w)):
        for ri, n in enumerate(nums):
            s = stories[n]
            y = 734 + ri * 14
            x = bx0
            num = f"{n:02d} "
            d.text((x, y), num, font=f_brb, fill=MAGENTA)
            x += d.textlength(num, font=f_brb)
            place = win["brief_places"][str(n)] + ": "
            d.text((x, y), place, font=f_brb, fill=WHITE)
            x += d.textlength(place, font=f_brb)
            head = trunc(d, s["headline"], f_br, bw2 - (x - bx0) - 78)
            d.text((x, y), head, font=f_br, fill=DIM)
            x += d.textlength(head, font=f_br)
            d.text((x + 4, y), f"({s['tag']})", font=f_br, fill=TAG[s["tag"]])
            if x + 4 + d.textlength(f"({s['tag']})", font=f_br) > bx0 + bw2:
                issues.append(f"brief {n} overflows column {ci}")

    # ---- HOW SURE + DATE CHECK (HUD panels) ----
    byy, bh2 = 914, 72
    cut_panel(d, MX, byy, 494, byy + bh2, PANEL, CYAN, cut=8)
    d.text((MX + 10, byy + 6), "HOW SURE ARE WE?", font=font(MB, 11), fill=CYAN)
    leg_y = byy + 26
    lx = MX + 10
    for tag in ("CONFIRMED", "OFFICIAL", "REPORTED"):
        d.ellipse([lx, leg_y + 3, lx + 7, leg_y + 10], fill=TAG[tag])
        d.text((lx + 11, leg_y), tag, font=font(MB, 9), fill=WHITE)
        lx += 11 + d.textlength(tag, font=font(MB, 9)) + 16
    d.text((MX + 10, byy + 46),
           "No number is invented. Kunar: AP 7/97 used (ministry 10/110 differs) \u2014 conservative figure kept.",
           font=f_tiny, fill=FAINT)
    cut_panel(d, 506, byy, 1000, byy + bh2, PANEL, RED, cut=8, width=2)
    d.text((516, byy + 6), "DATE CHECK \u2014 EXCLUDED: NOT 28 NOVEMBER",
           font=font(MB, 11), fill=RED)
    d.text((516, byy + 26),
           "\u2715  COP31 22 Nov  \u00b7  \u2715  Myanmar school strike 26 Nov  \u00b7  \u2715  Kenya cult verdict 27 Nov  \u00b7  \u2715  Nvidia 23 Nov",
           font=f_tiny, fill=WHITE)
    d.text((516, byy + 44),
           "Also dated, not hidden: US markets = Fri 27 Nov session  \u00b7  MSF strike = late Fri, reported Sat.",
           font=f_tiny, fill=FAINT)

    # ---- footer ----
    d.line([MX, 998, 1000, 998], fill=BORDER, width=1)
    d.text((MX, 1004),
           "Sources (28 Nov 2026): AP \u00b7 Reuters \u00b7 AFP \u00b7 BBC \u00b7 The Hindu \u00b7 Adobe \u00b7 BEA \u00b7 Bundestag \u00b7 MSF \u00b7 UN. make.fun news-image-20261128  \u00b7  $100, 50 places  \u00b7  NOT SUBMITTED \u2014 local package only. Variant CYBERPUNK v3.",
           font=font(FR, 9), fill=FAINT)

    if issues:
        print("ISSUES:", *issues, sep="\n  - ")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    img.save(out, format="PNG", optimize=True)
    print(out, img.size, "land dots:", len(land))


if __name__ == "__main__":
    main()
