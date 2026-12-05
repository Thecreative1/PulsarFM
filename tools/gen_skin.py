"""PulsarFM's own Winamp skin, drawn in code: writes skins/pulsarfm.wsz, the player's default skin.

Run: python tools/gen_skin.py   (needs Pillow). Never edit the .wsz by hand: change this file and run it again.

- Every bitmap is drawn here, with the site's palette (:root in index.html) and our own 4x5 pixel font.
  Nothing is copied from another skin.
- Sprite positions follow Webamp 2.3.1's skin map (the same as classic Winamp 2). Learned building it:
  the window buttons (options/minimize/shade/close) are part of the title bar images, their sprites only
  hold the pressed look; the time's colon lives in main.bmp; gen.bmp's title letters are read at y=88/96,
  each letter running until a pixel of the colour found at x=0 of that row.
- --sheet also writes a contact sheet of every bitmap to proto/skin/sheet.png (git-ignored), to look at the art.
"""
import io, sys, zipfile
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "skins/pulsarfm.wsz"

# ── palette (the site's :root) ──
BG = (7, 7, 20)          # window body
PANEL = (3, 3, 10)       # LCD / inset panels
EDGE = (40, 36, 80)      # quiet frame lines
CYAN = (0, 255, 204)
CYAN_D = (0, 120, 100)
CYAN_DD = (0, 48, 42)
PINK = (255, 45, 155)
PINK_D = (120, 20, 75)
PURPLE = (192, 68, 255)
PURPLE_D = (70, 30, 110)
GREEN = (57, 255, 20)
GREEN_DD = (14, 50, 10)
WHITE = (230, 250, 255)
GOLD = (255, 217, 59)

# ── 4x5 pixel font (cell 5x6 in text.bmp) ──
F = {
 "A": ".##.|#..#|####|#..#|#..#", "B": "###.|#..#|###.|#..#|###.", "C": ".###|#...|#...|#...|.###", "D": "###.|#..#|#..#|#..#|###.",
 "E": "####|#...|###.|#...|####", "F": "####|#...|###.|#...|#...", "G": ".###|#...|#.##|#..#|.###", "H": "#..#|#..#|####|#..#|#..#",
 "I": "###.|.#..|.#..|.#..|###.", "J": "...#|...#|...#|#..#|.##.", "K": "#..#|#.#.|##..|#.#.|#..#", "L": "#...|#...|#...|#...|####",
 "M": "#..#|####|####|#..#|#..#", "N": "#..#|##.#|#.##|#..#|#..#", "O": ".##.|#..#|#..#|#..#|.##.", "P": "###.|#..#|###.|#...|#...",
 "Q": ".##.|#..#|#..#|#.#.|.#.#", "R": "###.|#..#|###.|#.#.|#..#", "S": ".###|#...|.##.|...#|###.", "T": "###.|.#..|.#..|.#..|.#..",
 "U": "#..#|#..#|#..#|#..#|.##.", "V": "#..#|#..#|#..#|.##.|.#..", "W": "#..#|#..#|####|####|#..#", "X": "#..#|.##.|.##.|#..#|#..#",
 "Y": "#.#.|#.#.|.#..|.#..|.#..", "Z": "####|..#.|.#..|#...|####",
 "0": ".##.|#.##|##.#|#..#|.##.", "1": ".#..|##..|.#..|.#..|###.", "2": "###.|...#|.##.|#...|####", "3": "###.|...#|.##.|...#|###.",
 "4": "#..#|#..#|####|...#|...#", "5": "####|#...|###.|...#|###.", "6": ".##.|#...|###.|#..#|.##.", "7": "####|...#|..#.|.#..|.#..",
 "8": ".##.|#..#|.##.|#..#|.##.", "9": ".##.|#..#|.###|...#|.##.",
 '"': "#.#.|#.#.|....|....|....", "@": ".##.|#.##|#.##|#...|.###", " ": "....|....|....|....|....", "…": "....|....|....|....|#.#.",
 ".": "....|....|....|....|.#..", ":": "....|.#..|....|.#..|....", "(": "..#.|.#..|.#..|.#..|..#.", ")": ".#..|..#.|..#.|..#.|.#..",
 "-": "....|....|###.|....|....", "'": ".#..|.#..|....|....|....", "!": ".#..|.#..|.#..|....|.#..", "_": "....|....|....|....|####",
 "+": "....|.#..|###.|.#..|....", "\\": "#...|#...|.#..|..#.|..#.", "/": "..#.|..#.|.#..|#...|#...", "[": ".##.|.#..|.#..|.#..|.##.",
 "]": ".##.|..#.|..#.|..#.|.##.", "^": ".#..|#.#.|....|....|....", "&": ".#..|#.#.|.#..|#.#.|.#.#", "%": "#..#|..#.|.#..|#...|#..#",
 ",": "....|....|....|.#..|#...", "=": "....|###.|....|###.|....", "$": ".###|##..|.##.|..##|###.", "#": ".#.#|####|.#.#|####|.#.#",
 "Å": ".##.|.##.|#..#|####|#..#", "Ö": "#..#|.##.|#..#|#..#|.##.", "Ä": "#..#|.##.|#..#|####|#..#", "?": "###.|...#|.##.|....|.#..",
 "*": "....|#.#.|.#..|#.#.|....",
}
POS = {**{c: (0, i) for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ")}, '"': (0, 26), "@": (0, 27), " ": (0, 30),
       **{c: (1, i) for i, c in enumerate("0123456789")}, "…": (1, 10), ".": (1, 11), ":": (1, 12), "(": (1, 13), ")": (1, 14),
       "-": (1, 15), "'": (1, 16), "!": (1, 17), "_": (1, 18), "+": (1, 19), "\\": (1, 20), "/": (1, 21), "[": (1, 22), "]": (1, 23),
       "^": (1, 24), "&": (1, 25), "%": (1, 26), ",": (1, 27), "=": (1, 28), "$": (1, 29), "#": (1, 30),
       "Å": (2, 0), "Ö": (2, 1), "Ä": (2, 2), "?": (2, 3), "*": (2, 4)}


def new(w, h, fill=BG):
    return Image.new("RGB", (w, h), fill)


def glyph(d, x, y, ch, color, scale=1):
    rows = F.get(ch.upper(), F[" "]).split("|")
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c == "#":
                d.rectangle([x + i * scale, y + j * scale, x + i * scale + scale - 1, y + j * scale + scale - 1], fill=color)


def text(d, x, y, s, color, scale=1, gap=1):
    for ch in s:
        glyph(d, x, y, ch, color, scale)
        x += (4 + gap) * scale
    return x


def text_w(s, scale=1, gap=1):
    return len(s) * (4 + gap) * scale - gap * scale


def frame(d, box, color, fill=None):
    d.rectangle(box, outline=color, fill=fill)


def neon_box(d, box, color=CYAN, glow=CYAN_DD, fill=PANEL):
    x0, y0, x1, y1 = box
    d.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 1], outline=glow)
    d.rectangle(box, outline=color, fill=fill)


def heart(d, x, y, color, s=1):
    shape = [".##.##.", "#######", "#######", ".#####.", "..###..", "...#..."]
    for j, row in enumerate(shape):
        for i, c in enumerate(row):
            if c == "#":
                d.rectangle([x + i * s, y + j * s, x + i * s + s - 1, y + j * s + s - 1], fill=color)


def grad(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ── main.bmp 275x116 ──
def main_bmp():
    im = new(275, 116); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 274, 115], outline=PURPLE_D)
    d.rectangle([1, 14, 273, 114], outline=EDGE)
    # LCD: time + visualizer (clutter bar sits at x10)
    neon_box(d, [20, 22, 104, 63])
    # scanlines on the LCD
    for y in range(24, 63, 2):
        d.line([21, y, 103, y], fill=(6, 6, 18))
    for cy in (30, 35):                       # the colon between minutes and seconds
        d.rectangle([72, cy, 73, cy + 1], fill=GREEN)
    # song title
    neon_box(d, [109, 23, 266, 35])
    # kbps / khz windows + labels
    neon_box(d, [109, 41, 127, 50], CYAN_D); neon_box(d, [154, 41, 167, 50], CYAN_D)
    text(d, 130, 43, "KBPS", CYAN_D); text(d, 170, 43, "KHZ", CYAN_D)
    # volume / balance captions
    # position bar groove
    d.rectangle([15, 71, 264, 82], outline=EDGE)
    # thin neon rule between display and transport
    for x in range(8, 267):
        d.point((x, 85), fill=grad(CYAN_D, PINK_D, (x - 8) / 259))
    # logo slot (the "about" hotspot 253,91 13x15)
    heart(d, 254, 95, PINK)
    text(d, 186, 108, "PULSAR FM", PURPLE_D)
    return im


# ── titlebar.bmp 344x87 ──
def titlebar_bar(d, x, y, active, label="PULSAR FM", buttons=((6, "options"), (244, "min"), (254, "shade"), (264, "close"))):
    w = 275
    base = (14, 10, 34) if active else (10, 10, 22)
    d.rectangle([x, y, x + w - 1, y + 13], fill=base)
    line = CYAN if active else CYAN_DD
    # grooves left and right of the title
    tw = text_w(label)
    cx = x + (w - tw) // 2
    for gy in (y + 4, y + 6, y + 8):
        d.line([x + 22, gy, cx - 8, gy], fill=line if gy == y + 6 else grad(base, line, .45))
        d.line([cx + tw + 7, gy, x + w - 34, gy], fill=line if gy == y + 6 else grad(base, line, .45))
    text(d, cx, y + 4, label, WHITE if active else (110, 110, 140))
    d.line([x, y + 13, x + w - 1, y + 13], fill=PURPLE_D if active else EDGE)
    # the window buttons are part of the bar; the sprites only hold their pressed look
    for bx, kind in buttons:
        tb_button(d, x + bx, y + 3, kind, dim=not active)


def tb_button(d, x, y, kind, pressed=False, dim=False):
    d.rectangle([x, y, x + 8, y + 8], fill=PINK_D if pressed else (20, 16, 44), outline=PINK if pressed else (EDGE if dim else PURPLE))
    c = (110, 110, 140) if dim else WHITE
    if kind == "close":
        d.line([x + 2, y + 2, x + 6, y + 6], fill=c); d.line([x + 6, y + 2, x + 2, y + 6], fill=c)
    elif kind == "min":
        d.line([x + 2, y + 6, x + 6, y + 6], fill=c)
    elif kind == "shade":
        d.line([x + 2, y + 3, x + 6, y + 3], fill=c); d.line([x + 2, y + 5, x + 6, y + 5], fill=c)
    elif kind == "unshade":
        d.rectangle([x + 2, y + 2, x + 6, y + 6], outline=c)
    elif kind == "options":
        d.line([x + 2, y + 3, x + 6, y + 3], fill=c); d.line([x + 3, y + 5, x + 5, y + 5], fill=c)


def titlebar_bmp():
    im = new(344, 87); d = ImageDraw.Draw(im)
    titlebar_bar(d, 27, 0, True); titlebar_bar(d, 27, 15, False)
    titlebar_bar(d, 27, 57, True); titlebar_bar(d, 27, 72, False)
    # shade mode backgrounds
    for y, act in ((29, True), (42, False)):
        d.rectangle([27, y, 301, y + 13], fill=(14, 10, 34) if act else (10, 10, 22))
        text(d, 27 + 19, y + 4, "PULSAR FM", WHITE if act else (110, 110, 140))   # clear of the options button at x6
        for bx, kind in ((6, "options"), (244, "min"), (254, "unshade"), (264, "close")):
            tb_button(d, 27 + bx, y + 3, kind, dim=not act)
        d.line([27, y + 13, 301, y + 13], fill=PURPLE_D)
    for (x, y, k, p) in [(0, 0, "options", 0), (0, 9, "options", 1), (9, 0, "min", 0), (9, 9, "min", 1),
                         (0, 18, "shade", 0), (9, 18, "shade", 1), (18, 0, "close", 0), (18, 9, "close", 1),
                         (0, 27, "unshade", 0), (9, 27, "unshade", 1)]:
        tb_button(d, x, y, k, p)
    # shade position bar
    d.rectangle([0, 36, 16, 42], fill=PANEL, outline=EDGE)
    for x in (17, 20, 23):
        d.rectangle([x, 36, x + 2, 42], fill=CYAN)
    # clutter bar (O A I D V), normal and disabled
    for x, col in ((304, PURPLE), (312, EDGE)):
        d.rectangle([x, 0, x + 7, 42], fill=(12, 10, 28), outline=col)
        for i, (ch, yy) in enumerate(zip("OAIDV", (3, 11, 18, 25, 33))):
            glyph(d, x + 2, yy + 1, ch, col if x == 304 else (60, 60, 80))
    # clutter selected states
    for (x, y, h, ch) in [(304, 47, 8, "O"), (312, 55, 7, "A"), (320, 62, 7, "I"), (328, 69, 8, "D"), (336, 77, 7, "V")]:
        d.rectangle([x, y, x + 7, y + h - 1], fill=PINK_D)
        glyph(d, x + 2, y + 1, ch, WHITE)
    return im


# ── cbuttons.bmp 136x36 ──
def cbuttons_bmp():
    im = new(136, 36); d = ImageDraw.Draw(im)
    specs = [(0, 23, "prev"), (23, 23, "play"), (46, 23, "pause"), (69, 23, "stop"), (92, 22, "next")]
    for x, w, k in specs:
        for y, pressed in ((0, False), (18, True)):
            h = 18
            d.rectangle([x, y, x + w - 1, y + h - 1], fill=(28, 10, 34) if pressed else (12, 12, 30), outline=PINK if pressed else CYAN_D)
            d.line([x + 1, y + 1, x + w - 2, y + 1], fill=(30, 30, 60) if not pressed else PINK_D)
            c = PINK if pressed else CYAN
            cx, cy = x + w // 2, y + 9
            if k == "play":
                d.polygon([(cx - 3, cy - 4), (cx - 3, cy + 4), (cx + 4, cy)], fill=c)
            elif k == "pause":
                d.rectangle([cx - 4, cy - 4, cx - 2, cy + 4], fill=c); d.rectangle([cx + 1, cy - 4, cx + 3, cy + 4], fill=c)
            elif k == "stop":
                d.rectangle([cx - 4, cy - 4, cx + 3, cy + 3], fill=c)
            elif k == "prev":
                d.rectangle([cx - 5, cy - 4, cx - 4, cy + 4], fill=c); d.polygon([(cx + 3, cy - 4), (cx + 3, cy + 4), (cx - 3, cy)], fill=c)
            elif k == "next":
                d.polygon([(cx - 4, cy - 4), (cx - 4, cy + 4), (cx + 2, cy)], fill=c); d.rectangle([cx + 3, cy - 4, cx + 4, cy + 4], fill=c)
    for y, pressed in ((0, False), (16, True)):
        x, w = 114, 22
        d.rectangle([x, y, x + w - 1, y + 15], fill=(28, 10, 34) if pressed else (12, 12, 30), outline=PINK if pressed else PURPLE)
        c = PINK if pressed else PURPLE
        cx = x + 11
        d.polygon([(cx - 5, y + 9), (cx + 5, y + 9), (cx, y + 3)], fill=c); d.rectangle([cx - 5, y + 11, cx + 5, y + 12], fill=c)
    return im


# ── numbers.bmp 99x13: LCD seven-segment digits, unlit segments as faint ghosts ──
SEG = {"a": [(2, 0, 6, 1)], "b": [(7, 1, 8, 5)], "c": [(7, 7, 8, 11)], "d": [(2, 11, 6, 12)],
       "e": [(0, 7, 1, 11)], "f": [(0, 1, 1, 5)], "g": [(2, 6, 6, 6)]}
DIGITS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}


def numbers_bmp():
    im = new(99, 13, PANEL); d = ImageDraw.Draw(im)
    for n in range(11):
        on = DIGITS.get(str(n), "")
        for s, rects in SEG.items():
            for (x0, y0, x1, y1) in rects:
                d.rectangle([n * 9 + x0, y0, n * 9 + x1, y1], fill=GREEN if s in on else GREEN_DD)
    return im


def playpaus_bmp():
    im = new(42, 9, PANEL); d = ImageDraw.Draw(im)
    d.polygon([(2, 1), (2, 7), (7, 4)], fill=GREEN)                       # playing
    d.rectangle([10, 1, 11, 7], fill=GOLD); d.rectangle([14, 1, 15, 7], fill=GOLD)   # paused
    d.rectangle([20, 2, 24, 6], fill=PINK)                                # stopped
    d.rectangle([36, 0, 38, 8], fill=PINK_D)                              # not working
    d.rectangle([39, 0, 41, 8], fill=GREEN)                               # working
    return im


def monoster_bmp():
    im = new(58, 24, BG); d = ImageDraw.Draw(im)
    for y, act in ((0, True), (12, False)):
        text(d, 0, y + 3, "STEREO", CYAN if act else CYAN_DD)
        text(d, 31, y + 3, "MONO", PINK if act else PINK_D)
    return im


def posbar_bmp():
    im = new(307, 10, BG); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 247, 9], fill=PANEL, outline=EDGE)
    for x in range(2, 246, 6):
        d.point((x, 4), fill=CYAN_DD); d.point((x, 5), fill=CYAN_DD)
    for x0, c, glow in ((248, CYAN, CYAN_D), (278, PINK, PINK_D)):
        d.rectangle([x0, 0, x0 + 28, 9], fill=glow, outline=c)
        d.rectangle([x0 + 11, 2, x0 + 17, 7], fill=WHITE)
    return im


def slider_strip(width, x_off, w, kind):
    """28 backgrounds of 13px, every 15px (volume: fill from the left; balance: from the centre)."""
    im = new(width, 433, BG); d = ImageDraw.Draw(im)
    for i in range(28):
        y = i * 15
        d.rectangle([x_off, y + 2, x_off + w - 1, y + 10], fill=PANEL, outline=EDGE)
        t = i / 27
        if kind == "volume":
            fill_to = x_off + 1 + round((w - 3) * t)
            for x in range(x_off + 1, fill_to + 1):
                d.line([x, y + 3, x, y + 9], fill=grad(GREEN_DD, grad(GREEN, PINK, (x - x_off) / w), .35 + .65 * t))
        else:
            c = x_off + w // 2
            half = round((w // 2 - 2) * t)
            for x in range(c - half, c + half + 1):
                d.line([x, y + 3, x, y + 9], fill=grad(CYAN_DD, PURPLE, .3 + .7 * t))
            d.line([c, y + 3, c, y + 9], fill=CYAN_D)
    for x0, c, f in ((15, CYAN, CYAN_D), (0, PINK, PINK_D)):
        d.rectangle([x0, 422, x0 + 13, 432], fill=f, outline=c)
        d.line([x0 + 6, 424, x0 + 6, 430], fill=WHITE); d.line([x0 + 7, 424, x0 + 7, 430], fill=WHITE)
    return im


def shufrep_bmp():
    im = new(92, 85, BG); d = ImageDraw.Draw(im)
    def btn(x, y, w, h, label, selected, pressed):
        out = PINK if pressed else (CYAN if selected else CYAN_DD)
        d.rectangle([x, y, x + w - 1, y + h - 1], fill=(28, 10, 34) if pressed else (12, 12, 30), outline=out)
        tw = text_w(label)
        text(d, x + (w - tw) // 2, y + (h - 5) // 2, label, (WHITE if selected else (120, 130, 150)) if not pressed else PINK)
        if selected:
            d.rectangle([x + 2, y + h - 3, x + 4, y + h - 3], fill=GREEN)
    for i, (sel, pr) in enumerate([(0, 0), (0, 1), (1, 0), (1, 1)]):
        btn(0, i * 15, 28, 15, "REP", sel, pr)
        btn(28, i * 15, 47, 15, "SHUFFLE", sel, pr)
    for (x, y, label, sel, pr) in [(0, 61, "EQ", 0, 0), (0, 73, "EQ", 1, 0), (46, 61, "EQ", 0, 1), (46, 73, "EQ", 1, 1),
                                   (23, 61, "PL", 0, 0), (23, 73, "PL", 1, 0), (69, 61, "PL", 0, 1), (69, 73, "PL", 1, 1)]:
        btn(x, y, 23, 12, label, sel, pr)
    return im


def text_bmp():
    im = new(155, 18, PANEL); d = ImageDraw.Draw(im)
    for ch, (row, col) in POS.items():
        glyph(d, col * 5, row * 6, ch, CYAN)
    return im


# ── eqmain.bmp 275x315 ──
def eq_title(d, y, active):
    titlebar_bar(d, 0, y, active, "EQUALIZER", ((254, "shade"), (264, "close")))


def eqmain_bmp():
    im = new(275, 315); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 274, 115], outline=PURPLE_D)
    d.rectangle([1, 14, 273, 114], outline=EDGE)
    neon_box(d, [86, 17, 198, 35], CYAN_D)                     # graph window
    # slider wells and labels
    wells = [21] + [78 + 18 * i for i in range(10)]
    for x in wells:
        d.rectangle([x, 38, x + 13, 101], outline=EDGE, fill=PANEL)
    labels = ["60", "170", "310", "600", "1K", "3K", "6K", "12K", "14K", "16K"]
    for i, l in enumerate(labels):
        x = 78 + 18 * i + 7 - text_w(l) // 2
        text(d, x, 105, l, CYAN_D)
    text(d, 15, 105, "PREAMP", PINK_D)
    for y, l in ((40, "+12"), (66, "0"), (94, "-12")):
        text(d, 60 - text_w(l), y, l, CYAN_DD)
    eq_title(d, 134, True); eq_title(d, 149, False)
    # close / close active, shade fallback
    tb_button(d, 0, 116, "close"); tb_button(d, 0, 125, "close", True); tb_button(d, 254, 152, "shade", dim=True)
    # ON / AUTO buttons: normal, selected, depressed, selected+depressed
    for (x, label, sel, pr) in [(10, "ON", 0, 0), (69, "ON", 1, 0), (128, "ON", 0, 1), (187, "ON", 1, 1),
                                (36, "AUTO", 0, 0), (95, "AUTO", 1, 0), (154, "AUTO", 0, 1), (213, "AUTO", 1, 1)]:
        w = 26 if label == "ON" else 32
        d.rectangle([x, 119, x + w - 1, 130], fill=(28, 10, 34) if pr else (12, 12, 30), outline=PINK if pr else (CYAN if sel else CYAN_DD))
        d.rectangle([x + 3, 123, x + 5, 126], fill=GREEN if sel else GREEN_DD)
        text(d, x + 9, 122, label, WHITE if sel else (120, 130, 150))
    # slider background frames: 14 x 2 grid of 14x63, value 0..27
    for n in range(28):
        col, row = n % 14, n // 14
        x, y = 13 + col * 15, 164 + row * 65
        d.rectangle([x, y, x + 13, y + 62], fill=PANEL, outline=EDGE)
        t = n / 27
        level = y + 61 - round(59 * t)
        for yy in range(level, y + 62):
            d.line([x + 5, yy, x + 8, yy], fill=grad(PURPLE, GREEN, (y + 61 - yy) / 60))
        d.line([x + 2, y + 31, x + 11, y + 31], fill=CYAN_DD)
    for (x, y, c, f) in ((0, 164, CYAN, CYAN_D), (0, 176, PINK, PINK_D)):
        d.rectangle([x, y, x + 10, y + 10], fill=f, outline=c)
        d.line([x + 2, y + 5, x + 8, y + 5], fill=WHITE)
    # presets button
    for y, sel in ((164, 0), (176, 1)):
        d.rectangle([224, y, 267, y + 11], fill=(28, 10, 34) if sel else (12, 12, 30), outline=PINK if sel else PURPLE)
        text(d, 228, y + 3, "PRESETS", WHITE)
    # graph background + line colors + preamp line
    d.rectangle([0, 294, 112, 312], fill=PANEL)
    for y in range(294, 313, 2):
        d.line([0, y, 112, y], fill=(8, 8, 22))
    for i in range(19):
        d.point((115, 294 + i), fill=grad(PINK, GREEN, i / 18))
    d.line([0, 314, 112, 314], fill=PURPLE_D)
    return im


def eq_ex_bmp():
    im = new(275, 56); d = ImageDraw.Draw(im)
    for y, act in ((0, True), (15, False)):
        d.rectangle([0, y, 274, y + 13], fill=(14, 10, 34) if act else (10, 10, 22))
        text(d, 6, y + 4, "EQ", WHITE if act else (110, 110, 140))
        tb_button(d, 254, y + 3, "unshade", dim=not act); tb_button(d, 264, y + 3, "close", dim=not act)
        d.line([0, y + 13, 274, y + 13], fill=PURPLE_D)
    for x0 in (1, 4, 7, 11, 14, 17):
        d.rectangle([x0, 30, x0 + 2, 36], fill=CYAN)
    tb_button(d, 1, 38, "unshade"); tb_button(d, 1, 47, "shade", True); tb_button(d, 11, 38, "close"); tb_button(d, 11, 47, "close", True)
    return im


# ── pledit.bmp 280x186 ──
def pl_top(d, x, y, w, active, kind):
    base = (14, 10, 34) if active else (10, 10, 22)
    d.rectangle([x, y, x + w - 1, y + 19], fill=base)
    line = CYAN if active else CYAN_DD
    if kind in ("left", "tile", "right"):
        for gy in (y + 8, y + 10):
            d.line([x, gy, x + w - 1, gy], fill=line if gy == y + 10 else grad(base, line, .45))
    if kind == "title":
        tw = text_w("PLAYLIST")
        text(d, x + (w - tw) // 2, y + 7, "PLAYLIST", WHITE if active else (110, 110, 140))
    if kind == "left":
        d.line([x, y, x, y + 19], fill=PURPLE_D)
    if kind == "right":
        d.line([x + w - 1, y, x + w - 1, y + 19], fill=PURPLE_D)
        tb_button(d, x + 4, y + 3, "shade", dim=not active); tb_button(d, x + 14, y + 3, "close", dim=not active)
    d.line([x, y + 19, x + w - 1, y + 19], fill=EDGE)


def pledit_bmp():
    im = new(280, 186); d = ImageDraw.Draw(im)
    for y, act in ((0, True), (21, False)):
        pl_top(d, 0, y, 25, act, "left"); pl_top(d, 26, y, 100, act, "title")
        pl_top(d, 127, y, 25, act, "tile"); pl_top(d, 153, y, 25, act, "right")
    # side tiles
    d.rectangle([0, 42, 11, 70], fill=BG); d.line([0, 42, 0, 70], fill=PURPLE_D); d.line([11, 42, 11, 70], fill=EDGE)
    d.rectangle([31, 42, 50, 70], fill=BG); d.line([31, 42, 31, 70], fill=EDGE); d.line([50, 42, 50, 70], fill=PURPLE_D)
    d.rectangle([36, 42, 43, 70], fill=PANEL, outline=EDGE)    # scroll groove
    # scroll handle
    for x, c in ((52, CYAN_D), (61, PINK)):
        d.rectangle([x, 53, x + 7, 70], fill=(20, 16, 44), outline=c)
    # small buttons
    tb_button(d, 52, 42, "close", True); tb_button(d, 62, 42, "shade", True); tb_button(d, 150, 42, "unshade", True)
    # shade backgrounds
    for (x, y, w) in ((72, 42, 25), (72, 57, 25), (99, 42, 50), (99, 57, 50)):
        d.rectangle([x, y, x + w - 1, y + 13], fill=(14, 10, 34))
        d.line([x, y + 13, x + w - 1, y + 13], fill=PURPLE_D)
    # bottom pieces
    d.rectangle([179, 0, 203, 37], fill=BG); d.line([179, 0, 203, 0], fill=EDGE); d.line([179, 37, 203, 37], fill=PURPLE_D)
    d.rectangle([205, 0, 279, 37], fill=BG); neon_box(d, [207, 11, 277, 30], CYAN_DD)   # mini visualizer
    # bottom-left corner 125x38 with ADD REM SEL MISC labels
    d.rectangle([0, 72, 124, 109], fill=BG); d.line([0, 72, 124, 72], fill=EDGE)
    d.line([0, 72, 0, 109], fill=PURPLE_D); d.line([0, 109, 124, 109], fill=PURPLE_D)
    for x, l in ((14, "ADD"), (43, "REM"), (72, "SEL"), (101, "MISC")):
        d.rectangle([x, 80, x + 21, 97], fill=(12, 12, 30), outline=CYAN_DD)
        text(d, x + 11 - text_w(l) // 2, 86, l, CYAN)
    # bottom-right corner 150x38: running time, action buttons, mini time, LIST
    d.rectangle([126, 72, 275, 109], fill=BG); d.line([126, 72, 275, 72], fill=EDGE)
    d.line([275, 72, 275, 109], fill=PURPLE_D); d.line([126, 109, 275, 109], fill=PURPLE_D)
    neon_box(d, [131, 81, 192, 90], CYAN_DD)                       # running time
    for i, k in enumerate(["prev", "play", "pause", "stop", "next", "eject"]):
        bx = 129 + i * 8
        d.rectangle([bx, 94, bx + 6, 101], fill=(12, 12, 30), outline=CYAN_DD)
    neon_box(d, [192, 94, 220, 102], CYAN_DD)                      # mini time
    d.rectangle([230, 79, 251, 96], fill=(12, 12, 30), outline=CYAN_DD)
    text(d, 232, 86, "LIST", CYAN)
    for i in range(3):
        d.line([266 + i * 3, 107, 273, 100 + i * 3], fill=CYAN_D)   # resize grip
    # menu sprites 22x18 (normal / selected) + side bars
    menus = {0: ["URL", "DIR", "FILE"], 54: ["ALL", "CROP", "SEL", "MISC"], 104: ["INV", "NONE", "ALL"],
             154: ["SORT", "INFO", "OPTS"], 204: ["NEW", "SAVE", "LOAD"]}
    for x, items in menus.items():
        for i, l in enumerate(items):
            y = 111 + i * 19
            for xx, sel in ((x, False), (x + 23, True)):
                d.rectangle([xx, y, xx + 21, y + 17], fill=PINK_D if sel else (12, 12, 30), outline=PINK if sel else CYAN_D)
                text(d, xx + 11 - text_w(l) // 2, y + 7, l, WHITE if sel else CYAN)
    for x, h in ((48, 54), (100, 72), (150, 54), (200, 54), (250, 54)):
        d.rectangle([x, 111, x + 2, 111 + h - 1], fill=PURPLE)
    return im


# ── gen.bmp 194x109: frame for Milkdrop's window + its title letters ──
def gen_bmp():
    sep = (255, 0, 255)          # separator colour between letters (sampled at x=0 by Webamp)
    im = new(194, 109); d = ImageDraw.Draw(im)
    for y, act in ((0, True), (21, False)):
        base = (14, 10, 34) if act else (10, 10, 22)
        line = CYAN if act else CYAN_DD
        for x, kind in ((0, "tl"), (26, "le"), (52, "fill"), (78, "re"), (104, "lr"), (130, "tr")):
            d.rectangle([x, y, x + 24, y + 19], fill=base)
            if kind in ("fill", "lr", "tl", "tr"):
                for gy in (y + 8, y + 10):
                    d.line([x, gy, x + 24, gy], fill=line if gy == y + 10 else grad(base, line, .45))
            if kind == "tl":
                d.line([x, y, x, y + 19], fill=PURPLE_D)
            if kind == "tr":
                d.line([x + 24, y, x + 24, y + 19], fill=PURPLE_D)
                tb_button(d, x + 14, y + 3, "close", dim=not act)
            d.line([x, y + 19, x + 24, y + 19], fill=EDGE)
    # bottom
    d.rectangle([0, 42, 124, 55], fill=BG); d.line([0, 55, 124, 55], fill=PURPLE_D); d.line([0, 42, 0, 55], fill=PURPLE_D)
    d.rectangle([0, 57, 124, 70], fill=BG); d.line([0, 70, 124, 70], fill=PURPLE_D); d.line([124, 57, 124, 70], fill=PURPLE_D)
    for i in range(3):
        d.line([116 + i * 3, 69, 123, 62 + i * 3], fill=CYAN_D)
    d.rectangle([127, 72, 151, 85], fill=BG); d.line([127, 85, 151, 85], fill=PURPLE_D)
    # sides
    for x, w in ((127, 11), (158, 11)):
        h = 29 if x == 127 else 24
        d.rectangle([x, 42, x + w - 1, 42 + h - 1], fill=BG); d.line([x, 42, x, 42 + h - 1], fill=PURPLE_D)
    for x, w in ((139, 8), (170, 8)):
        h = 29 if x == 139 else 24
        d.rectangle([x, 42, x + w - 1, 42 + h - 1], fill=BG); d.line([x + w - 1, 42, x + w - 1, 42 + h - 1], fill=PURPLE_D)
    tb_button(d, 148, 42, "close", True)
    # letters A-Z at y=88 (selected) and y=96: each letter on its own cell colour, separated by `sep` columns
    for y, col in ((88, WHITE), (96, (110, 110, 140))):
        d.rectangle([0, y, 193, y + 6], fill=sep)
        x = 1
        for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            w = 5
            d.rectangle([x, y, x + w - 1, y + 6], fill=(14, 10, 34) if y == 88 else (10, 10, 22))
            glyph(d, x, y + 1, ch, col)
            x += w + 1
    return im


VISCOLOR = [BG, (40, 40, 70)] + [grad(PINK, GREEN, i / 15) for i in range(16)] + [CYAN, CYAN, (0, 200, 170), (0, 150, 130), (0, 100, 90), WHITE]
PLEDIT_TXT = "[Text]\r\nNormal=#00FFCC\r\nCurrent=#FFFFFF\r\nNormalBG=#030310\r\nSelectedBG=#3A1050\r\nFont=Share Tech Mono\r\n"


def bmp(im):
    b = io.BytesIO(); im.save(b, "BMP"); return b.getvalue()


def main():
    files = {
        "main.bmp": main_bmp(), "titlebar.bmp": titlebar_bmp(), "cbuttons.bmp": cbuttons_bmp(), "numbers.bmp": numbers_bmp(),
        "playpaus.bmp": playpaus_bmp(), "monoster.bmp": monoster_bmp(), "posbar.bmp": posbar_bmp(),
        "volume.bmp": slider_strip(68, 0, 68, "volume"), "balance.bmp": slider_strip(68, 9, 38, "balance"),
        "shufrep.bmp": shufrep_bmp(), "text.bmp": text_bmp(), "eqmain.bmp": eqmain_bmp(), "eq_ex.bmp": eq_ex_bmp(),
        "pledit.bmp": pledit_bmp(), "gen.bmp": gen_bmp(),
    }
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        def put(name, data):  # fixed dates: the same skin gives the same bytes, so git sees no false change
            z.writestr(zipfile.ZipInfo(name, date_time=(2026, 12, 5, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
        for name, im in files.items():
            put(name, bmp(im))
        put("viscolor.txt", "".join(f"{r},{g},{b},\r\n" for r, g, b in VISCOLOR))
        put("pledit.txt", PLEDIT_TXT)
        put("readme.txt", "PulsarFM skin - drawn in code for pulsarfm.eu (tools/gen_skin.py)\r\n")
    if "--sheet" not in sys.argv:
        print("wrote", OUT.relative_to(ROOT))
        return
    # a contact sheet to look at every bitmap
    sheet = Image.new("RGB", (720, 1100), (40, 40, 40)); x = y = 10; rowh = 0
    for name, im in files.items():
        big = im.resize((im.width * 2, im.height * 2), Image.NEAREST) if im.width < 340 and im.height < 120 else im
        if x + big.width > 710: x = 10; y += rowh + 20; rowh = 0
        sheet.paste(big, (x, y)); ImageDraw.Draw(sheet).text((x, y + big.height + 2), name, fill=(255, 255, 255))
        x += big.width + 14; rowh = max(rowh, big.height + 12)
    (ROOT / "proto/skin").mkdir(parents=True, exist_ok=True)
    sheet.save(ROOT / "proto/skin/sheet.png")
    print("wrote", OUT.relative_to(ROOT), "and proto/skin/sheet.png")


if __name__ == "__main__":
    main()
