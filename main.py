#!/usr/bin/env python3
"""Today's News in One Image - Sunday 6 December 2026.

Renders a single newspaper-style front page (PNG, 1024x1024) summing up
the world news of Sunday 6 December 2026. Standard library only, no
network at runtime: every story is baked into this file. Output is fully
deterministic (fixed palette, fixed layout, no time or randomness).

Stories on the page (lead first, then cards, then briefs):
  - Pakistan mine attack, Balochistan (BBC)
  - US F-16 down near the Strait of Hormuz (Wall Street Journal)
  - Trump names Mike Waltz press secretary (Associated Press)
  - Fujian tunnel truck fire (South China Morning Post)
  - Papua unrest (Indonesian National Police)
  - FIA Rallycross World Cup opens in Jakarta (FIA)
  - Gambia votes (France 24)
"""

import os
import struct
import zlib

# ---------------------------------------------------------------- canvas

W, H = 1024, 1024

PAPER = (247, 242, 231)
INK = (26, 26, 26)
RED = (163, 30, 34)
BLUE = (31, 68, 120)
GREY = (110, 105, 95)
LIGHT = (232, 226, 212)
SKY = (176, 208, 226)
SEA = (46, 110, 140)
SAND = (214, 186, 140)
GREEN = (74, 120, 66)
ORANGE = (214, 110, 40)
GOLD = (198, 158, 52)

PIX = bytearray(W * H * 3)


def fill(rgb):
    PIX[:] = bytes(rgb) * (W * H)


def rect(x, y, w, h, rgb):
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(rgb) * (x1 - x0)
    for yy in range(y0, y1):
        o = (yy * W + x0) * 3
        PIX[o:o + len(row)] = row


def hline(x, y, w, rgb, t=1):
    rect(x, y, w, t, rgb)


def vline(x, y, h, rgb, t=1):
    rect(x, y, t, h, rgb)


def circle(cx, cy, r, rgb):
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            dx, dy = xx - cx, yy - cy
            if dx * dx + dy * dy <= r * r and 0 <= xx < W and 0 <= yy < H:
                o = (yy * W + xx) * 3
                PIX[o:o + 3] = bytes(rgb)


def triangle(p1, p2, p3, rgb):
    (x1, y1), (x2, y2), (x3, y3) = p1, p2, p3
    minx, maxx = min(x1, x2, x3), max(x1, x2, x3)
    miny, maxy = min(y1, y2, y3), max(y1, y2, y3)
    d = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3)
    if d == 0:
        return
    for yy in range(miny, maxy + 1):
        for xx in range(minx, maxx + 1):
            a = ((y2 - y3) * (xx - x3) + (x3 - x2) * (yy - y3)) / d
            b = ((y3 - y1) * (xx - x3) + (x1 - x3) * (yy - y3)) / d
            c = 1 - a - b
            if a >= 0 and b >= 0 and c >= 0 and 0 <= xx < W and 0 <= yy < H:
                o = (yy * W + xx) * 3
                PIX[o:o + 3] = bytes(rgb)


# ---------------------------------------------------------------- bitmap font
# 5x7 glyphs, each row a 5-bit value (bit 4 = leftmost pixel).

FONT = {
    'A': (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    'B': (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    'C': (0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E),
    'D': (0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E),
    'E': (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    'F': (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    'G': (0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F),
    'H': (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    'I': (0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    'J': (0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C),
    'K': (0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    'L': (0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    'M': (0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    'N': (0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11),
    'O': (0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    'P': (0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    'Q': (0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    'R': (0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    'S': (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    'T': (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    'U': (0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    'V': (0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    'W': (0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11),
    'X': (0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11),
    'Y': (0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04),
    'Z': (0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    'a': (0x00, 0x00, 0x0E, 0x01, 0x0F, 0x11, 0x0F),
    'b': (0x10, 0x10, 0x1E, 0x11, 0x11, 0x11, 0x1E),
    'c': (0x00, 0x00, 0x0E, 0x10, 0x10, 0x10, 0x0E),
    'd': (0x01, 0x01, 0x0F, 0x11, 0x11, 0x11, 0x0F),
    'e': (0x00, 0x00, 0x0E, 0x11, 0x1F, 0x10, 0x0E),
    'f': (0x06, 0x08, 0x08, 0x1E, 0x08, 0x08, 0x08),
    'g': (0x00, 0x0F, 0x11, 0x11, 0x0F, 0x01, 0x0E),
    'h': (0x10, 0x10, 0x1E, 0x11, 0x11, 0x11, 0x11),
    'i': (0x04, 0x00, 0x0C, 0x04, 0x04, 0x04, 0x0E),
    'j': (0x02, 0x00, 0x06, 0x02, 0x02, 0x12, 0x0C),
    'k': (0x10, 0x10, 0x12, 0x14, 0x18, 0x14, 0x12),
    'l': (0x0C, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    'm': (0x00, 0x00, 0x1A, 0x15, 0x15, 0x15, 0x15),
    'n': (0x00, 0x00, 0x1E, 0x11, 0x11, 0x11, 0x11),
    'o': (0x00, 0x00, 0x0E, 0x11, 0x11, 0x11, 0x0E),
    'p': (0x00, 0x00, 0x1E, 0x11, 0x11, 0x1E, 0x10),
    'q': (0x00, 0x00, 0x0F, 0x11, 0x11, 0x0F, 0x01),
    'r': (0x00, 0x00, 0x16, 0x19, 0x10, 0x10, 0x10),
    's': (0x00, 0x00, 0x0F, 0x10, 0x0E, 0x01, 0x1E),
    't': (0x08, 0x08, 0x1E, 0x08, 0x08, 0x09, 0x06),
    'u': (0x00, 0x00, 0x11, 0x11, 0x11, 0x13, 0x0D),
    'v': (0x00, 0x00, 0x11, 0x11, 0x11, 0x0A, 0x04),
    'w': (0x00, 0x00, 0x11, 0x11, 0x15, 0x15, 0x0A),
    'x': (0x00, 0x00, 0x11, 0x0A, 0x04, 0x0A, 0x11),
    'y': (0x00, 0x00, 0x11, 0x11, 0x0F, 0x01, 0x0E),
    'z': (0x00, 0x00, 0x1F, 0x02, 0x04, 0x08, 0x1F),
    '0': (0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E),
    '1': (0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    '2': (0x0E, 0x11, 0x01, 0x02, 0x04, 0x08, 0x1F),
    '3': (0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E),
    '4': (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    '5': (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    '6': (0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    '7': (0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08),
    '8': (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    '9': (0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C),
    ' ': (0, 0, 0, 0, 0, 0, 0),
    '.': (0, 0, 0, 0, 0, 0x0C, 0x0C),
    ',': (0, 0, 0, 0, 0x0C, 0x04, 0x08),
    '-': (0, 0, 0, 0x0E, 0, 0, 0),
    "'": (0x04, 0x04, 0x08, 0, 0, 0, 0),
    '!': (0x04, 0x04, 0x04, 0x04, 0x04, 0, 0x04),
    '?': (0x0E, 0x11, 0x01, 0x02, 0x04, 0, 0x04),
    '(': (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ')': (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    '/': (0x01, 0x01, 0x02, 0x04, 0x08, 0x10, 0x10),
    '%': (0x19, 0x19, 0x02, 0x04, 0x08, 0x13, 0x13),
    '&': (0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
    '$': (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    '+': (0, 0x04, 0x04, 0x1F, 0x04, 0x04, 0),
    '=': (0, 0, 0x1F, 0, 0x1F, 0, 0),
    '"': (0x0A, 0x0A, 0x0A, 0, 0, 0, 0),
    ';': (0, 0x0C, 0x0C, 0, 0x0C, 0x04, 0x08),
    ':': (0, 0x0C, 0x0C, 0, 0x0C, 0x0C, 0),
    '*': (0, 0x04, 0x15, 0x0E, 0x15, 0x04, 0),
}

CHAR_W = 6  # 5 px glyph + 1 px gap


def text_w(s, scale):
    return len(s) * CHAR_W * scale - scale


def draw_text(x, y, s, scale, rgb):
    cx = x
    for ch in s:
        g = FONT.get(ch)
        if g is None:
            cx += CHAR_W * scale
            continue
        for r in range(7):
            row = g[r]
            for c in range(5):
                if row & (1 << (4 - c)):
                    rect(cx + c * scale, y + r * scale, scale, scale, rgb)
        cx += CHAR_W * scale
    return cx


def wrap(s, width, scale):
    """Greedy word wrap; returns list of lines fitting `width` px."""
    lines, cur = [], ""
    for word in s.split(" "):
        trial = word if not cur else cur + " " + word
        if text_w(trial, scale) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_para(x, y, s, width, scale, rgb, leading=None):
    lh = leading if leading is not None else 7 * scale + 4
    for line in wrap(s, width, scale):
        draw_text(x, y, line, scale, rgb)
        y += lh
    return y


def draw_centered(y, s, scale, rgb):
    draw_text((W - text_w(s, scale)) // 2, y, s, scale, rgb)


# ---------------------------------------------------------------- scenes

def scene_mine(x, y, w, h):
    """Balochistan mountains and a mine entrance."""
    rect(x, y, w, h, SKY)
    circle(x + w - 34, y + 26, 18, GOLD)
    triangle((x, y + h), (x + w // 3, y + h // 3), (x + 2 * w // 3, y + h),
             (122, 96, 70))
    triangle((x + w // 3, y + h), (x + 2 * w // 3, y + 12), (x + w, y + h),
             (96, 74, 52))
    rect(x, y + h - 46, w, 46, (88, 68, 48))
    # mine entrance arch
    rect(x + w // 2 - 34, y + h - 66, 68, 66, (40, 30, 22))
    triangle((x + w // 2 - 40, y + h - 66), (x + w // 2, y + h - 92),
             (x + w // 2 + 40, y + h - 66), (40, 30, 22))
    # truck
    rect(x + 22, y + h - 34, 52, 20, ORANGE)
    rect(x + 58, y + h - 44, 22, 30, ORANGE)
    circle(x + 34, y + h - 12, 7, INK)
    circle(x + 62, y + h - 12, 7, INK)


def scene_jet(x, y, w, h):
    """F-16 over the sea, rescue boat below."""
    rect(x, y, w, h, SKY)
    circle(x + 30, y + 24, 16, GOLD)
    rect(x, y + h - 52, w, 52, SEA)
    for i in range(4):
        rect(x + 8 + i * 34, y + h - 44 + (i % 2) * 8, 26, 4, (140, 190, 215))
    # jet silhouette
    triangle((x + 18, y + 34), (x + 118, y + 22), (x + 118, y + 40), INK)
    triangle((x + 96, y + 22), (x + 128, y + 8), (x + 128, y + 24), INK)
    triangle((x + 96, y + 40), (x + 124, y + 56), (x + 124, y + 40), INK)
    rect(x + 116, y + 26, 26, 10, INK)
    # rescue boat
    rect(x + w // 2 - 8, y + h - 34, 66, 12, (200, 60, 40))
    triangle((x + w // 2 - 8, y + h - 34), (x + w // 2 - 8, y + h - 50),
             (x + w // 2 + 8, y + h - 34), (200, 60, 40))


def scene_whitehouse(x, y, w, h):
    """White House facade with flag."""
    rect(x, y, w, h, SKY)
    rect(x, y + h - 26, w, 26, GREEN)
    # main block
    rect(x + 30, y + 30, w - 60, h - 56, (240, 238, 230))
    # pediment roof
    triangle((x + 30, y + 30), (x + w // 2, y + 10), (x + w - 30, y + 30),
             (226, 222, 212))
    # columns
    for i in range(5):
        rect(x + 44 + i * ((w - 100) // 4), y + 38, 10, h - 64,
             (208, 204, 194))
    # door
    rect(x + w // 2 - 8, y + h - 44, 16, 18, INK)
    # flag pole + flag
    vline(x + w - 24, y + 6, 34, INK, 3)
    rect(x + w - 24, y + 6, 20, 12, RED)
    rect(x + w - 24, y + 18, 20, 4, (240, 240, 240))


def scene_tunnel(x, y, w, h):
    """Tunnel mouth with truck and flames."""
    rect(x, y, w, h, (60, 58, 54))
    # tunnel mouth: dark rectangle with a semicircular arch on top
    r = h // 2 - 4
    cx = x + w // 2
    rect(cx - r, y + 26, 2 * r, h - 26, (30, 28, 26))
    circle(cx, y + 26, r, (30, 28, 26))
    # flames in front of the mouth
    triangle((cx - 34, y + h - 22), (cx - 12, y + h - 58),
             (cx + 8, y + h - 22), ORANGE)
    triangle((cx - 4, y + h - 22), (cx + 16, y + h - 48),
             (cx + 36, y + h - 22), GOLD)
    # truck
    rect(x + 14, y + h - 26, 42, 16, (150, 150, 148))
    circle(x + 26, y + h - 8, 5, INK)
    circle(x + 46, y + h - 8, 5, INK)


def scene_papua(x, y, w, h):
    """Highland valley with houses and morning sun."""
    rect(x, y, w, h, SKY)
    circle(x + 28, y + 24, 16, GOLD)
    triangle((x, y + h), (x + w // 3, y + 18), (x + 2 * w // 3, y + h), GREEN)
    triangle((x + w // 3, y + h), (x + 3 * w // 4, y + 30), (x + w, y + h),
             (58, 98, 52))
    rect(x, y + h - 34, w, 34, (96, 128, 70))
    for i, hx in enumerate((x + 22, x + w // 2 - 14, x + w - 66)):
        rect(hx, y + h - 58, 44, 24, (150, 96, 60) if i % 2 else (120, 70, 52))
        triangle((hx - 4, y + h - 58), (hx + 22, y + h - 76),
                 (hx + 48, y + h - 58), RED if i % 2 else INK)


def scene_rally(x, y, w, h):
    """Rallycross circuit: gravel bend and two cars."""
    rect(x, y, w, h, SKY)
    rect(x, y + h - 58, w, 58, (120, 108, 84))
    rect(x, y + h - 58, w, 10, (60, 58, 54))
    rect(x, y + h - 20, w, 8, (60, 58, 54))
    # car 1 (red)
    rect(x + 30, y + h - 48, 52, 16, RED)
    rect(x + 42, y + h - 58, 26, 12, RED)
    circle(x + 42, y + h - 30, 7, INK)
    circle(x + 68, y + h - 30, 7, INK)
    # car 2 (blue)
    rect(x + w - 108, y + h - 44, 52, 16, BLUE)
    rect(x + w - 96, y + h - 54, 26, 12, BLUE)
    circle(x + w - 96, y + h - 26, 7, INK)
    circle(x + w - 70, y + h - 26, 7, INK)
    # chequered flag
    vline(x + w - 22, y + 10, 40, INK, 3)
    for r in range(2):
        for c in range(2):
            rect(x + w - 22 + c * 8, y + 10 + r * 8, 8, 8,
                 INK if (r + c) % 2 == 0 else (240, 240, 240))


# ---------------------------------------------------------------- stories

LEAD = {
    "kicker": "LEAD STORY  -  BALOCHISTAN, PAKISTAN",
    "headline": "GUNMEN SEIZE MINE CAMP, TAKE FOREIGN HOSTAGES",
    "body": ("Separatist militants stormed a mining camp in Pakistan's "
             "Balochistan province, killing five people, wounding 14 and "
             "taking about 30 hostages, including two Australians, "
             "officials said. Security forces surrounded the site."),
    "source": "Source: BBC News, 6 December 2026",
}

CARDS = [
    {
        "kicker": "GULF  -  STRAIT OF HORMUZ",
        "headline": "US F-16 DOWN IN THE GULF; PILOT RESCUED",
        "body": ("A US Air Force F-16 went down near the Strait of Hormuz "
                 "and its pilot was picked up by an unmanned US boat, "
                 "American officials said. The pilot is in good "
                 "condition."),
        "source": "Source: Wall Street Journal, 6 December 2026",
        "scene": scene_jet,
    },
    {
        "kicker": "WASHINGTON",
        "headline": "TRUMP NAMES WALTZ PRESS SECRETARY",
        "body": ("President Donald Trump named UN ambassador Mike Waltz as "
                 "the next White House press secretary, starting on "
                 "1 January 2027. Waltz drew notice for adding a "
                 "journalist to a Signal chat."),
        "source": "Source: Associated Press, 6 December 2026",
        "scene": scene_whitehouse,
    },
    {
        "kicker": "FUJIAN, CHINA",
        "headline": "TRUCK FIRE IN TUNNEL KILLS 26",
        "body": ("A fire that began on a semi-trailer truck inside the "
                 "Jikeng tunnel in Fujian province killed 26 people "
                 "trapped in the blaze, Chinese state media reported."),
        "source": "Source: South China Morning Post, 6 December 2026",
        "scene": scene_tunnel,
    },
    {
        "kicker": "PAPUA, INDONESIA",
        "headline": "PAPUA UNREST: 62 DEAD, 11,000 FLEE HOMES",
        "body": ("The death toll from days of unrest in Indonesia's Papua "
                 "region rose to 62, police said, with 69 hurt and more "
                 "than 11,000 people displaced. Wamena was worst hit."),
        "source": "Source: Indonesian National Police, 6 December 2026",
        "scene": scene_papua,
    },
]

BRIEFS = [
    ("SPORT  -  JAKARTA", "Rallycross World Cup opens in Jakarta",
     "First FIA Rallycross World Cup at Ancol, 5-6 Dec: 28 drivers, "
     "12 nations. (FIA, 6 Dec 2026)"),
    ("AFRICA  -  BANJUL", "Gambia votes as Barrow seeks third term",
     "Gambians vote for president; Adama Barrow seeks a third term. "
     "(France 24, 6 Dec 2026)"),
]


# ---------------------------------------------------------------- page

def draw_card(x, y, w, h, card):
    rect(x, y, w, h, (255, 255, 255))
    vline(x, y, h, RED, 4)
    draw_text(x + 16, y + 12, card["kicker"], 1, RED)
    yy = draw_para(x + 16, y + 30, card["headline"], w - 32, 2, INK, 19)
    scene_h = 76
    card["scene"](x + 16, yy + 4, w - 32, scene_h)
    draw_para(x + 16, yy + 4 + scene_h + 8,
              card["body"], w - 32, 1, INK, 14)
    draw_text(x + 16, y + h - 20, card["source"], 1, GREY)


def build():
    fill(PAPER)
    MX = 36
    # ---- masthead
    draw_centered(30, "THE SUNDAY GLOBE", 6, INK)
    hline(MX, 108, W - 2 * MX, INK, 3)
    draw_centered(120, "WORLD NEWS IN ONE PAGE  -  SUNDAY 6 DECEMBER 2026",
                  2, RED)
    hline(MX, 148, W - 2 * MX, INK, 1)

    # ---- lead story
    ly = 164
    rect(MX, ly, W - 2 * MX, 250, (255, 255, 255))
    vline(MX, ly, 250, RED, 5)
    draw_text(MX + 18, ly + 14, LEAD["kicker"], 1, RED)
    yy = draw_para(MX + 18, ly + 34, LEAD["headline"], 560, 3, INK, 32)
    yy = draw_para(MX + 18, yy + 8, LEAD["body"], 560, 2, INK, 22)
    draw_text(MX + 18, ly + 250 - 24, LEAD["source"], 1, GREY)
    scene_mine(MX + 600, ly + 14, W - 2 * MX - 618, 222)

    # ---- grid of four cards
    gy, gh, gap = 426, 228, 12
    cw = (W - 2 * MX - gap) // 2
    for i, card in enumerate(CARDS):
        cx = MX + (i % 2) * (cw + gap)
        cy = gy + (i // 2) * (gh + gap)
        draw_card(cx, cy, cw, gh, card)

    # ---- briefs strip
    by = gy + 2 * gh + gap + 8
    rect(MX, by, W - 2 * MX, 72, LIGHT)
    hline(MX, by, W - 2 * MX, INK, 2)
    draw_text(MX + 14, by + 9, "IN BRIEF", 1, RED)
    yy = by + 27
    for kicker, head, body in BRIEFS:
        draw_text(MX + 14, yy, kicker + "  -  " + head + ": ", 1, INK)
        tw = text_w(kicker + "  -  " + head + ": ", 1)
        draw_para(MX + 14 + tw, yy, body, W - 2 * MX - 28 - tw, 1, INK, 15)
        yy += 21

    # ---- footer
    hline(MX, 986, W - 2 * MX, INK, 1)
    draw_centered(992, "THE SUNDAY GLOBE  -  ALL STORIES REPORTED 6 DECEMBER 2026",
                  1, GREY)


# ---------------------------------------------------------------- png

def write_png(path):
    raw = bytearray()
    for yy in range(H):
        raw.append(0)
        raw.extend(PIX[yy * W * 3:(yy + 1) * W * 3])
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        c = struct.pack(">I", len(data)) + typ + data
        return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    out = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out, exist_ok=True)
    build()
    write_png(os.path.join(out, "entry.png"))


if __name__ == "__main__":
    main()
