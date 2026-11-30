#!/usr/bin/env python3
"""The character screen's UI kit, after the Town concept: a nine-slice button, a nine-slice portrait frame, six stat icons, the carousel's arrows, page dots and chevrons, and the gold
Hire button (nine-slice). Spirit, movement and action stay the game's own point dots (make_ui.py). In the same steel, gold and moss as the buttons and the panel (make_buttons.py, make_panel.py), palette roles only,
lit from the upper left, one-pixel outline.

A nine-slice here is ONE texture per state with fixed margins, the way Godot's NinePatchRect takes it: the four corners stay put, the four edges and the middle repeat (set the
NinePatchRect's axis stretch to Tile, or Tile Fit), and every edge and the middle are drawn to wrap at 64 (the button's and the panel's own repeat) so they join with no seam. The margins are in ui-kit.json.

    ui9-button-STATE        the existing button (make_buttons.py) as a nine-slice: 144 x 48, margins 40 left and right, 22 top and bottom   default, hover, pressed, disabled
    ui9-hire-STATE          the same button in gold all through, with mushrooms on its caps: 144 x 62, margins 40, 36 (14 of them the mushrooms) and 22
    ui9-portrait            a copper frame round a character's picture at the panel's measurements: 144 x 144, margins 40, edges repeating at 64
    icon-stat-STAT          24 x 24: a 16 x 16 glyph set in a square tinted for the stat: str (a war hammer), dex (a feather), def (a shield), spi (a star), dev (a candle), spd (a lightning bolt)
    ui-carousel-left/right-STATE    36 x 36, the existing square icon button with a chevron,, default, hover, pressed, disabled
    ui-dot-page-on/off      12 x 12 page dots (no 'page 1 of 3' text: the dots say it)
    ui-chevron-left/right-STATE     10 x 16 chevrons, default, hover, disabled

    python3 tools/make_assets.py --png-dir sprites/assets          builds sprites/assets/ui-kit/ (every sheet, ui-kit.json, README.md)
    python3 tools/make_ui_kit.py --preview previews/ui-kit.png       everything, enlarged, with the nine-slices at several sizes
    python3 tools/make_ui_kit.py --mock previews/ui-mock.png         the Town screen of the concept, built from these pieces
"""
import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

FOLDER = 'ui-kit'
CATEGORY = 'UI'
LIGHT = (-0.45, -0.89)
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def rnd(*a):
    n = 0x9e3779b1
    for v in a:
        n = ((n ^ (v & 0xffffffff)) * 0x85ebca6b + 0x27d4eb2f) & 0xffffffff
        n ^= n >> 15
    return (n & 0xffff) / 65536


def rows_of(g):
    return [''.join(r) for r in g]


def outline(g, role='O'):
    h, w = len(g), len(g[0])
    out = [r[:] for r in g]
    for y in range(h):
        for x in range(w):
            if g[y][x] == '.' and any(0 <= x + dx < w and 0 <= y + dy < h and g[y + dy][x + dx] not in '.' + role for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out[y][x] = role
    return out


def round_rect(x, y, x0, y0, x1, y1, r):
    """How far (x, y) is inside the rounded rectangle [x0, x1) x [y0, y1) with corner radius r (below 0: outside), and which way its nearest edge faces."""
    px, py = x + 0.5, y + 0.5
    cx = min(max(px, x0 + r), x1 - r)
    cy = min(max(py, y0 + r), y1 - r)
    if (px - cx) ** 2 + (py - cy) ** 2 > 0 and (abs(px - cx) > 1e-9 and abs(py - cy) > 1e-9):
        d = r - math.hypot(px - cx, py - cy)
        n = ((px - cx), (py - cy))
        m = math.hypot(*n) or 1
        return d, (n[0] / m, n[1] / m)
    cands = [(px - x0, (-1, 0)), (x1 - px, (1, 0)), (py - y0, (0, -1)), (y1 - py, (0, 1))]
    return min(cands)


def facing(n):
    return n[0] * LIGHT[0] + n[1] * LIGHT[1]


def tiled_x(x, W, margin):
    """x as the texture would wrap it: in the middle, its place in the TILE that repeats; in a corner, itself."""
    if margin <= x < W - margin:
        return margin + (x - margin) % TILE
    return x


# --- the nine-slice button: the existing button (make_buttons.py), made to stretch both ways ---------------------------------
# The same art as ui-button: 48 high, a 40 wide cap at each end, a 64 wide middle that wraps, the 14 pixel rounding, the gold brackets, the moss and the 4 row slab. As a nine-slice it
# is one cap, one middle and the other cap (144 x 48), with margins 40 left and right, 22 top and bottom: the 4 rows between are fill, so a taller button repeats them.
import make_buttons as mb  # noqa: E402

TILE = mb.MID                     # 64: the edges and the middle repeat at this, as the button's middle and the panel do
BTN_W = 2 * mb.CAP + mb.MID       # 144
BTN_H = 48
BTN_MARGINS = dict(left=mb.CAP, top=22, right=mb.CAP, bottom=22)
STATE_OF = {'default': 'default', 'hover': 'hovered', 'pressed': 'active'}
GREY = {'m': 'k', 'n': 'k', 'o': 'l', 'k': 'w', 'l': 'k', 'p': 'l', 'q': 'l', 'r': 'p', 't': 'p', 'd': 'l', 'b': 'k', 'a': 'k', 'e': 'w', 'c': 'k', 'z': 's', 'A': 's', 'B': 'D',
        'C': 'l', 's': 'D', 'F': 'k', 'G': 'w', 'E': 'l', 'f': 'w', 'g': 'x', 'h': 'w', 'u': 'w', 'j': 'k', 'i': 'w', 'v': 'l', 'y': 'k'}


def greyed(rows):
    """The disabled look: every role taken down to the dull indigo and teal of the low-contrast buttons, the outline and the empty kept."""
    return [''.join(GREY.get(c, c) for c in r) for r in rows]


def button_texture(state):
    mb.configure('std', 'primary')
    rows = mb.assemble(STATE_OF.get(state, 'default'), BTN_W)
    return greyed(rows) if state == 'disabled' else rows


# --- the gold Hire button: the same button in gold and green, mushrooms on its caps --------------------------------------------------
HIRE_PAD = 14                     # rows above the body for the mushrooms, as the panel has
HIRE_STATES = {                                                              # gold all through: an amber fill lit to yellow at its top, a copper bevel
    'default': dict(label='Default', frame='geab', ramp='dbbaa', face='egwx'),
    'hovered': dict(label='Hovered', frame='eabd', ramp='dddbb', face='egwx'),
    'active': dict(label='Active', frame='geaa', ramp='baaae', face='gwxx'),
}
HIRE_MARGINS = dict(left=mb.CAP, top=HIRE_PAD + 22, right=mb.CAP, bottom=22)


def hire_texture(state):
    """The button's own art in gold all through (an amber fill lit to yellow at its top, a copper bevel, gold brackets), and a cluster of orange mushrooms and leaves
    growing off each cap in the PAD rows above."""
    import make_panel as mp
    mb.configure('std', 'primary')                                           # the standard button's geometry, its colours swapped for the gold ones just for this drawing
    mb.STATES, mb.REMAP = HIRE_STATES, {}
    try:
        body = mb.assemble(STATE_OF.get(state, 'default'), BTN_W)
    finally:
        mb.configure('std', 'primary')                                       # and make_buttons is left as it was (its own tables are never touched)
    W = BTN_W
    g = [['.'] * W for _ in range(HIRE_PAD)] + [list(r) for r in body]
    fill = {}
    for cx, base, cw, ch, sh, kind in ((9, HIRE_PAD + 2, 13, 5, 5, 'pink'), (19, HIRE_PAD + 1, 9, 4, 3, 'teal'), (30, HIRE_PAD + 1, 7, 3, 2, 'pink'),
                                       (W - 10, HIRE_PAD + 2, 13, 5, 6, 'pink'), (W - 21, HIRE_PAD + 1, 9, 4, 3, 'pink'), (W - 30, HIRE_PAD + 1, 7, 3, 2, 'teal')):
        mp.mushroom(fill, cx, base, cw, ch, sh, kind)
    orange = {'j': 'd', 'i': 'b', 'h': 'a', 'w': 'e', 'r': 'b', 'q': 'a', 's': 'e', 'D': 'f', 'o': 't'}       # the panel's pink and teal caps, turned to the concept's orange
    for (x, y), role in fill.items():
        if 0 <= x < W and 0 <= y < len(g):
            g[y][x] = orange.get(role, role)
    for x, y, c in ((3, HIRE_PAD, 'A'), (4, HIRE_PAD - 1, 'z'), (14, HIRE_PAD, 'B'), (24, HIRE_PAD, 'A'), (25, HIRE_PAD - 1, 'z'),
                    (W - 4, HIRE_PAD, 'A'), (W - 5, HIRE_PAD - 1, 'z'), (W - 16, HIRE_PAD, 'B'), (W - 26, HIRE_PAD, 'A'), (W - 25, HIRE_PAD - 1, 'z')):
        g[y][x] = c
    rows = rows_of(outline(g))
    return greyed(rows) if state == 'disabled' else rows


# --- the portrait frame: the panel's measurements (40 corners, 64 edges), a copper frame -------------------------------------------------
PORT_M = 40
PORT_MARGINS = dict(left=PORT_M, top=PORT_M, right=PORT_M, bottom=PORT_M)
WEDGE = 17                        # the gold wedge in each corner, as the panel's


def portrait_texture():
    """A copper frame lit from the upper left round a dark inside, a gold wedge in each corner like the panel's brackets, and vines winding along the edges that wrap every TILE."""
    W = H = 2 * PORT_M + TILE
    copper = 'dbae'
    g = [['.'] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            d, n = round_rect(x, y, 0, 0, W, H, 6)
            if d < 0:
                continue
            k = int(d)
            f = facing(n)
            i = 0 if f > 0.5 else 1 if f > 0 else 2 if f > -0.5 else 3
            if k == 0 or k == 5:
                role = 'O'
            elif k <= 4:
                role = copper[min(3, i + (k >= 3))] if k != 4 else 'g'
            else:
                role = 'x' if (BAYER[y % 4][x % 4] < 14) else 'w'
            ex, ey = min(x, W - 1 - x), min(y, H - 1 - y)
            if 1 <= k <= 4 and ex + ey <= WEDGE:
                t = WEDGE - (ex + ey)
                role = 'O' if t == 0 else 't' if t < 3 else 'd' if t < 7 else 'b'
                if rnd(ex, ey, x < W // 2, y < H // 2) < 0.1:
                    role = 'B'                                               # verdigris on the gold, as the panel's
            g[y][x] = role
    for side in range(4):                                                    # vines along each edge: a wandering stem with leaves, the same every TILE
        for t in range(PORT_M, W - PORT_M):
            u = (t - PORT_M) % TILE
            v = (u + side * 21) % TILE
            wob = round(1.2 * math.sin(2 * math.pi * v / TILE * 2))
            if v % 16 in (3, 4, 5, 6, 7, 9, 10, 11, 12):
                depth = 2 + wob
                x, y = {0: (t, depth), 1: (t, H - 1 - depth), 2: (depth, t), 3: (W - 1 - depth, t)}[side]
                g[y][x] = 'A' if v % 3 else 'B'
                if v % 16 == 7:
                    lx, ly = {0: (t, depth + 2), 1: (t, H - 3 - depth), 2: (depth + 2, t), 3: (W - 3 - depth, t)}[side]
                    g[ly][lx] = 'z'
    return rows_of(g)


# --- the stat icons -----------------------------------------------------------------------------------
IC = 32


def blank(n=IC):
    return [['.'] * n for _ in range(n)]


def poly(pts, x, y):
    c = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c


def fill_poly(g, pts, role_at):
    for y in range(len(g)):
        for x in range(len(g[0])):
            if poly(pts, x + 0.5, y + 0.5):
                g[y][x] = role_at(x, y)


def shade3(ramp, x, y, cx, cy):
    """Three tones by which side of the middle a pixel is on, lit from the upper left."""
    t = (x - cx) * 0.55 + (y - cy) * 0.85
    return ramp[0] if t < -3 else ramp[1] if t < 3 else ramp[2]


def icon_str():
    """A war hammer: a red iron head across the top, a wooden haft, a leather grip."""
    g = blank()
    fill_poly(g, [(6, 5), (26, 5), (26, 14), (6, 14)], lambda x, y: 'E' if y < 7 or x < 8 else 'G' if y > 12 or x > 24 else 'F')
    fill_poly(g, [(4, 7), (6, 7), (6, 12), (4, 12)], lambda x, y: 'p')        # the striking faces, steel
    fill_poly(g, [(26, 7), (28, 7), (28, 12), (26, 12)], lambda x, y: 'l')
    for y in range(14, 29):
        for x in (14, 15, 16, 17):
            g[y][x] = 'a' if x < 16 else 'e'
    for y in (20, 22, 24, 26):
        for x in (14, 15, 16, 17):
            g[y][x] = 'g' if x > 15 else 'f'
    for x in range(9, 24, 3):
        g[9][x] = 'c'                                                        # rivets along the head
    return rows_of(outline(g))


def icon_dex():
    """A feather on the diagonal: two vanes either side of a pale quill, the lit vane lime."""
    g = blank()
    ax, ay, bx, by = 6, 27, 26, 4
    L = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    for y in range(IC):
        for x in range(IC):
            px, py = x + 0.5 - ax, y + 0.5 - ay
            t = px * ux + py * uy
            s = px * -uy + py * ux
            if 4 <= t <= L:
                half = 5.2 * math.sin(math.pi * min(1, (t - 4) / (L - 4)) ** 0.8)
                if abs(s) <= half:
                    notch = int(t) % 5 == 0 and abs(s) > half * 0.4
                    g[y][x] = ('z' if s < 0 else 'A') if not notch else ('A' if s < 0 else 'B')
                    if abs(s) < 0.8:
                        g[y][x] = 't'
            if 0 <= t < 5 and abs(s) < 0.8:
                g[y][x] = 'C'
    return rows_of(outline(g))


def icon_def():
    """A heater shield: steel-blue, a gold rim, a gold boss in the middle."""
    g = blank()
    pts = [(6, 5), (26, 5), (26, 15), (16, 28), (6, 15)]
    fill_poly(g, pts, lambda x, y: shade3('nmk', x, y, 16, 14))
    inner = [(9, 8), (23, 8), (23, 15), (16, 24), (9, 15)]
    for y in range(IC):
        for x in range(IC):
            if g[y][x] != '.' and not poly(inner, x + 0.5, y + 0.5):
                g[y][x] = 'd' if (x < 16 and y < 16) else 'b' if y < 20 else 'a'
    for y in range(12, 17):
        for x in range(14, 19):
            if abs(x - 16) + abs(y - 14) <= 2:
                g[y][x] = 't' if x + y < 30 else 'd'
    return rows_of(outline(g))


def icon_spi():
    """A five-point star of violet light with a bright heart and a glint."""
    g = blank()
    cx, cy = 16, 16
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        r = 13 if k % 2 == 0 else 5.6
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a) + 1))
    fill_poly(g, pts, lambda x, y: shade3('vuw', x, y, cx, cy))
    for y in range(IC):
        for x in range(IC):
            if g[y][x] != '.' and (x - cx) ** 2 + (y - cy - 1) ** 2 <= 9:
                g[y][x] = 'j' if (x - cx) ** 2 + (y - cy - 1) ** 2 > 3 else 't'
    for x, y in ((25, 5), (24, 6), (26, 6), (25, 7), (5, 24)):
        g[y][x] = 't'
    return rows_of(outline(g))


def icon_dev():
    """Devotion: a candle in a gold dish, its flame teal."""
    g = blank()
    for y in range(13, 25):
        for x in range(12, 20):
            g[y][x] = 't' if x < 14 else 'C' if x < 18 else 'b'
    for x, y in ((14, 13), (15, 14), (17, 13), (18, 15)):
        g[y][x] = 'C'                                                        # wax running down
    fill_poly(g, [(6, 24), (26, 24), (23, 28), (9, 28)], lambda x, y: 'd' if y < 26 else 'b' if x < 20 else 'a')
    g[12][15] = 'O'
    g[11][15] = 'O'
    for y in range(1, 12):                                                   # a teardrop of teal flame: round at the foot, drawn to a point at the top
        for x in range(10, 22):
            fx, fy = x + 0.5 - 16, y + 0.5 - 8.2
            r = 3.6 if fy > 0 else 3.6 * (1 + fy / 7.2)
            if fx * fx / max(r, 0.01) ** 2 + (fy / 3.4 if fy > 0 else 0) ** 2 <= 1 and r > 0:
                rr = abs(fx) / max(r, 0.01)
                g[y][x] = 't' if rr < 0.35 and fy > -2.5 else 'r' if rr < 0.7 else ('q' if fx < 0 else 's')
    return rows_of(outline(g))


def icon_spd():
    """A wing swept back: a row of coral coverts along its top, then five long flight feathers fanning down and back from the shoulder, darker as they go."""
    g = blank()
    px, py = 7, 9                                                            # the shoulder
    for k in range(5):
        a = 0.12 + 0.27 * k
        ln, wd = 22 - 2.2 * k, 2.6
        ux, uy = math.cos(a), math.sin(a)
        for y in range(IC):
            for x in range(IC):
                dx, dy = x + 0.5 - px, y + 0.5 - py
                t, n = dx * ux + dy * uy, -dx * uy + dy * ux
                if 0 <= t <= ln and abs(n) <= wd * (1 - (t / ln) ** 4):
                    g[y][x] = ('e', 'e', 'h', 'h', 'u')[k] if n < 0.6 else ('h', 'h', 'u', 'u', 'w')[k]
    for y in range(IC):                                                      # the coverts: a rounded band over the top of the feathers
        for x in range(IC):
            dx, dy = (x + 0.5 - 15) / 11, (y + 0.5 - 10) / 4.2
            if dx * dx + dy * dy <= 1 and y < 13:
                g[y][x] = 'c' if dy < -0.1 else 'e'
    for x in range(8, 24, 3):
        g[8][x] = 't'
    return rows_of(outline(g))


# --- the stat icons, small and set in squares: a 16 x 16 glyph on a 24 x 24 tile, a steel bevel round a fill tinted for the stat -----------------------
GLYPH = 16
TILE_SQ = 24
HAMMER = [
    '................',
    '..OOOOOOOOOOOO..',
    '.OrqqqqqqqqqqlO.',
    '.OrqppppppppplO.',
    '.OlllllllllllkO.',
    '..OOOOOaeOOOOO..',
    '......OaeO......',
    '......OaeO......',
    '......OEFO......',
    '......OaeO......',
    '......OEFO......',
    '......OaeO......',
    '......OEFO......',
    '......OgfO......',
    '......OOOO......',
    '................',
]
FEATHER = [
    '................',
    '...........OOO..',
    '..........OzzAO.',
    '.........OzztAO.',
    '........OzztAAO.',
    '.......OzztAAO..',
    '......OzztAAO...',
    '.....OzztAAO....',
    '....OzztABO.....',
    '...OzztABO......',
    '...OztABO.......',
    '...OtABO........',
    '..OtOOO.........',
    '.OCO............',
    '.OO.............',
    '................',
]
SHIELD = [
    '................',
    '..OOOOOOOOOOOO..',
    '..OddddddddbbO..',
    '..OdnnnnnmmmbO..',
    '..OdnnndmmmmbO..',
    '..OdnndtdmmmbO..',
    '..OdnnndmmmmbO..',
    '..OdnnnnmmmmbO..',
    '...OdnnnmmmbO...',
    '...OdnnmmmmbO...',
    '....OdnmmmbO....',
    '.....OdmmbO.....',
    '......ObbO......',
    '.......OO.......',
    '................',
    '................',
]


def glyph_poly(shapes, extra=None):
    """A 16 x 16 glyph from filled shapes (polygons with a role picker), then `extra` marks, then the outline."""
    g = blank(GLYPH)
    for pts, role_at in shapes:
        fill_poly(g, pts, role_at)
    if extra:
        extra(g)
    return outline(g)


def glyph_star():
    """A four-point star of violet light, lit from the upper left, with a white heart."""
    c = 8.0
    pts = []
    for k in range(8):
        a = -math.pi / 2 + k * math.pi / 4
        r = (7.6, 3.3)[k % 2]
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))

    def core(g):
        for x, y in ((7, 7), (8, 7), (7, 8), (8, 8)):
            g[y][x] = 't'
        for x, y in ((6, 7), (7, 6), (9, 8), (8, 9)):
            g[y][x] = 'j'
    return glyph_poly([(pts, lambda x, y: 'v' if (x - 7.5) + (y - 7.5) < -1.5 else 'u' if (x - 7.5) + (y - 7.5) < 1.5 else 'w')], core)


def glyph_candle():
    def marks(g):
        for y in range(7, 12):
            for x in range(6, 10):
                g[y][x] = 't' if x == 6 else 'C' if x < 9 else 'b'
        g[6][7] = 'O'
        for y in range(1, 6):                                                # the flame: a teardrop
            for x in range(5, 11):
                fx, fy = x + 0.5 - 7.5, y + 0.5 - 4.0
                r = 2.1 if fy > 0 else 2.1 * (1 + fy / 3.2)
                if r > 0 and abs(fx) <= r and (fy <= 0 or fx * fx + fy * fy * 2 <= 4.4):
                    g[y][x] = 't' if abs(fx) < 0.6 and fy > -1 else 'r' if abs(fx) < 1.3 else ('q' if fx < 0 else 's')
    return glyph_poly([([(2, 12), (14, 12), (12, 15), (4, 15)], lambda x, y: 'd' if y < 13 else 'b' if x < 10 else 'a')], marks)


BOLT = [                       # a lightning bolt, for speed: two strokes slanting down to the left with a jog between, yellow lit to cream on its left
    '................',
    '..........dddd..',
    '.........tddb...',
    '........tddb....',
    '.......tddb.....',
    '......tdddddddb.',
    '.....tdddddddb..',
    '........tddb....',
    '.......tddb.....',
    '......tdb.......',
    '.....tdb........',
    '....tdb.........',
    '...tb...........',
    '...b............',
    '................',
    '................',
]


def glyph_bolt():
    return outline([list(r) for r in BOLT])


SQUARE_FILL = {'str': 'G', 'dex': 's', 'def': 'k', 'spi': 'w', 'dev': 'D', 'spd': 'h'}


def stat_square(sid):
    """The tile (a steel bevel lit from the upper left round a fill tinted for the stat, a lit row along its top) with the stat's glyph in the middle."""
    glyph = {'str': [list(r) for r in HAMMER], 'dex': [list(r) for r in FEATHER], 'def': [list(r) for r in SHIELD],
             'spi': glyph_star(), 'dev': glyph_candle(), 'spd': glyph_bolt()}[sid]
    fill = SQUARE_FILL[sid]
    g = [['.'] * TILE_SQ for _ in range(TILE_SQ)]
    for y in range(TILE_SQ):
        for x in range(TILE_SQ):
            d, n = round_rect(x, y, 0, 0, TILE_SQ, TILE_SQ, 3)
            if d < 0:
                continue
            k = int(d)
            f = facing(n)
            g[y][x] = 'O' if k in (0, 3) else ('q' if f > 0.3 else 'p' if f > -0.3 else 'l') if k == 1 else ('p' if f > 0.3 else 'l' if f > -0.3 else 'k') if k == 2 \
                else (p3_lighter(fill) if (n[1] < -0.5 and k == 4) else fill)
    o = (TILE_SQ - GLYPH) // 2
    for y in range(GLYPH):
        for x in range(GLYPH):
            if glyph[y][x] != '.':
                g[o + y][o + x] = glyph[y][x]
    return rows_of(g)


LIGHTER = {'G': 'F', 's': 'q', 'k': 'l', 'w': 'u', 'D': 's', 'h': 'i'}


def p3_lighter(r):
    return LIGHTER.get(r, r)


STATS = [('str', 'Strength (a war hammer on red)', icon_str), ('dex', 'Dexterity (a feather on teal)', icon_dex), ('def', 'Defence (a shield on indigo)', icon_def),
         ('spi', 'Spirit (a star on grape)', icon_spi), ('dev', 'Devotion (a candle on abyss teal)', icon_dev), ('spd', 'Speed (a lightning bolt on magenta)', icon_spd)]


# --- the carousel -------------------------------------------------------------------------------------
def arrow_button(direction, state):
    """The existing square icon button (make_buttons' `icon-sq`, 36 x 36) with a chevron on it."""
    mb.configure('icon', 'primary')
    rows = [list(r) for r in mb.assemble(STATE_OF.get(state, 'default'), 36)]
    mb.configure('std', 'primary')
    glyph = 't' if state in ('default', 'hover') else 'C' if state == 'pressed' else 'l'
    for i in range(7):                                                       # a chevron, 3 pixels thick, in the middle of the face
        for t in range(3):
            x = (13 + i + t) if direction == 'right' else (22 - i - t)
            for y in (8 + i, 22 - i):
                rows[y][x] = glyph
    rows = rows_of(rows)
    return greyed(rows) if state == 'disabled' else rows


DOT = 12


def page_dot(on):
    """A page dot, 12 across: gold when it is this page, a dark hollow in a steel ring when not."""
    g = [['.'] * DOT for _ in range(DOT)]
    c = DOT / 2
    for y in range(DOT):
        for x in range(DOT):
            d = math.hypot(x + 0.5 - c, y + 0.5 - c)
            if d <= 5.9:
                g[y][x] = 'O'
            if d <= 4.8:
                t = (x - c) + (y - c)
                g[y][x] = ('t' if t < -3 else 'd' if t < 1.5 else 'b' if t < 4 else 'a') if on else ('l' if d > 3.6 else 'x')
    if on:
        g[3][4] = 't'
    return rows_of(g)


def chevron(direction, state):
    ramp = {'default': ('z', 'A'), 'hover': ('t', 'z'), 'disabled': ('l', 'k')}[state]
    g = [['.'] * 10 for _ in range(16)]
    for y in range(1, 15):
        k = abs(y - 7.5)
        for t in range(3):
            x = int(2 + k * 0.8) + t
            x = x if direction == 'left' else 9 - x
            g[y][x] = ramp[0] if t == 0 else ramp[1]
    return rows_of(outline(g))


# --- the shop's pieces (see tools/mock_shop.py for the screen) ------------------------------------------------
CARD_M = 16
CARD = {
    'normal': dict(frame='lkw', fill='x', top='w'),
    'hover': dict(frame='rqp', fill='w', top='l'),
    'selected': dict(frame='tdb', fill='w', top='k'),
    'dimmed': dict(frame='kww', fill='O', top='x'),
}


def card_texture(state):
    """An item card: a dark ink fill in a thin bevel (steel, brighter on hover, gold when chosen, dull when dimmed), lit along its top, margins 16, edges repeating every 64."""
    s = CARD[state]
    W, H = 2 * CARD_M + TILE, 2 * CARD_M + 16
    g = [['.'] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            d, n = round_rect(x, y, 0, 0, W, H, 4)
            if d < 0:
                continue
            k = int(d)
            f = facing(n)
            if k == 0 or k == 3:
                g[y][x] = 'O'
            elif k in (1, 2):
                g[y][x] = s['frame'][0 if f > 0.3 else 1 if f > -0.3 else 2] if k == 1 else s['frame'][1 if f > 0.3 else 2]
            else:
                g[y][x] = s['top'] if (n[1] < -0.5 and k == 4) else s['fill']
    if state == 'selected':                                                  # a gold tab on the left edge, so the chosen card reads at a glance
        for y in range(5, H - 5):
            for x in (1, 2):
                g[y][x] = 'd' if x == 1 else 'b'
    return rows_of(g)


def icon_frame():
    g = [['.'] * 40 for _ in range(40)]
    for y in range(40):
        for x in range(40):
            d, n = round_rect(x, y, 0, 0, 40, 40, 4)
            if d < 0:
                continue
            k, f = int(d), facing(n)
            g[y][x] = 'O' if k in (0, 3) else ('q' if f > 0.3 else 'p' if f > -0.3 else 'l') if k == 1 else ('p' if f > 0.3 else 'l' if f > -0.3 else 'k') if k == 2 \
                else ('k' if (n[1] < -0.5 and k == 4) else 'w')
    return rows_of(g)


def sale_ribbon():
    """A red pennant, 34 x 13, notched on its left: the game writes SALE on it."""
    W, H = 34, 13
    g = [['.'] * W for _ in range(H)]
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            notch = abs(y - H // 2) < (5 - x) if x < 5 else False
            if not notch:
                g[y][x] = 'E' if y < 4 else 'F' if y < H - 3 else 'G'
    return rows_of(outline(g))


def chip_texture():
    """A small pill, 14 high, margins 6, for a stat or an ability: a dark fill in a thin steel line."""
    W, H = 12 + 16, 14
    g = [['.'] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            d, n = round_rect(x, y, 0, 0, W, H, 6)
            if d < 0:
                continue
            k = int(d)
            g[y][x] = 'O' if k == 0 else ('p' if n[1] < 0 else 'l') if k == 1 else ('w' if n[1] < -0.5 and k == 2 else 'k')
    return rows_of(g)


def arrow(up):
    """A small arrow for a comparison: up in green (better), down in red (worse), 7 x 6."""
    g = [['.'] * 7 for _ in range(6)]
    for y in range(6):
        half = y if up else 5 - y
        for x in range(3 - min(3, half), 4 + min(3, half)):
            g[y][x] = ('z' if up else 'E') if x < 3 else ('A' if up else 'F')
    return rows_of(g)


def lock():
    g = [list(r) for r in (
        '..OOOOO..',
        '.OpOOOpO.',
        '.Op...pO.',
        '.Op...pO.',
        'OOOOOOOOO',
        'OddddddbO',
        'OdbbObbbO',
        'OdbbObbaO',
        'ObbbbbbaO',
        'OOOOOOOOO',
    )]
    return rows_of(g)


def price_texture(affordable=True):
    """A small gold pill, 18 high, margins 8, for a card's price (red-rimmed when the party cannot afford it)."""
    W, H = 16 + 16, 18
    g = [['.'] * W for _ in range(H)]
    rim = 'tdba' if affordable else 'cEFG'
    for y in range(H):
        for x in range(W):
            d, n = round_rect(x, y, 0, 0, W, H, 7)
            if d < 0:
                continue
            k, f = int(d), facing(n)
            g[y][x] = 'O' if k in (0, 3) else rim[0 if f > 0.3 else 1 if f > -0.3 else 2] if k in (1, 2) else ('x' if affordable else 'O')
    return rows_of(g)


def scrollbar(h, thumb_y, thumb_h):
    """A track `h` tall with a thumb on it (for a preview); the kit ships the two as nine-slices, scroll_track() and scroll_thumb()."""
    g = [list(r) for r in scroll_track(h)]
    for y, r in enumerate(scroll_thumb(thumb_h)):
        for x, c in enumerate(r):
            if c != '.':
                g[thumb_y + y][x + 1] = c
    return rows_of(g)


def scroll_track(h=24):
    g = [['.'] * 8 for _ in range(h)]
    for y in range(h):
        for x in range(8):
            d, n = round_rect(x, y, 0, 0, 8, h, 3)
            if d >= 0:
                g[y][x] = 'O' if int(d) == 0 else 'x'
    return rows_of(g)


def scroll_thumb(h=16):
    g = [['.'] * 6 for _ in range(h)]
    for y in range(h):
        for x in range(6):
            d, n = round_rect(x, y, 0, 0, 6, h, 2)
            if d >= 0:
                g[y][x] = 'O' if int(d) == 0 else ('q' if n[0] < 0 else 'p') if int(d) == 1 else 'p'
    return rows_of(g)


# --- the assets ---------------------------------------------------------------------------------------
STATES = ['default', 'hover', 'pressed', 'disabled']
NINE = {
    'ui9-button': dict(margins=BTN_MARGINS, slab=mb.SLAB),
    'ui9-hire': dict(margins=HIRE_MARGINS, slab=mb.SLAB, above=HIRE_PAD),
    'ui9-portrait': dict(margins=PORT_MARGINS),
}


def pictures():
    """(id, label, rows, extra) for every picture of the kit."""
    out = []
    for st in STATES:
        out.append((f'ui9-button-{st}', f'Nine-slice button, {st}', button_texture(st), {'nine': NINE['ui9-button']}))
    for st in STATES:
        out.append((f'ui9-hire-{st}', f'Nine-slice Hire button (gold), {st}', hire_texture(st), {'nine': NINE['ui9-hire']}))
    out.append(('ui9-portrait', 'Nine-slice portrait frame', portrait_texture(), {'nine': NINE['ui9-portrait']}))
    for sid, label, fn in STATS:
        out.append((f'icon-stat-{sid}', f'Stat: {label}, on its square', stat_square(sid), {}))

    for d in ('left', 'right'):
        for st in STATES:
            out.append((f'ui-carousel-{d}-{st}', f'Carousel arrow {d}, {st}', arrow_button(d, st), {}))
    out.append(('ui-dot-page-on', 'Page dot, this page', page_dot(True), {}))
    out.append(('ui-dot-page-off', 'Page dot, another page', page_dot(False), {}))
    for d in ('left', 'right'):
        for st in ('default', 'hover', 'disabled'):
            out.append((f'ui-chevron-{d}-{st}', f'Chevron {d}, {st}', chevron(d, st), {}))
    # the shop's pieces
    for st in CARD:
        out.append((f'ui9-card-{st}', f'Nine-slice item card, {st}', card_texture(st), {'nine': dict(margins=dict(left=CARD_M, top=CARD_M, right=CARD_M, bottom=CARD_M))}))
    out.append(('ui-icon-frame', 'Item icon frame, 40 x 40 for a 32 x 32 icon', icon_frame(), {}))
    out.append(('ui-sale-ribbon', 'Sale ribbon (the game writes SALE on it)', sale_ribbon(), {}))
    out.append(('ui9-chip', 'Nine-slice chip, for a stat or an ability taught', chip_texture(), {'nine': dict(margins=dict(left=6, top=6, right=6, bottom=6), repeat=16)}))
    out.append(('ui-arrow-up', 'Comparison arrow, better (green)', arrow(True), {}))
    out.append(('ui-arrow-down', 'Comparison arrow, worse (red)', arrow(False), {}))
    out.append(('ui-lock', 'Lock, for an item the hero cannot use', lock(), {}))
    out.append(('ui9-price', 'Nine-slice price tag (gold)', price_texture(True), {'nine': dict(margins=dict(left=8, top=8, right=8, bottom=8), repeat=16)}))
    out.append(('ui9-price-dear', 'Nine-slice price tag, too dear (red rim)', price_texture(False), {'nine': dict(margins=dict(left=8, top=8, right=8, bottom=8), repeat=16)}))
    out.append(('ui9-scroll-track', 'Nine-slice scrollbar track (stretches down)', scroll_track(), {'nine': dict(margins=dict(left=0, top=4, right=0, bottom=4), repeat=16)}))
    out.append(('ui9-scroll-thumb', 'Nine-slice scrollbar thumb (stretches down)', scroll_thumb(), {'nine': dict(margins=dict(left=0, top=4, right=0, bottom=4), repeat=8)}))
    return out


# --- the preview -------------------------------------------------------------------------------------
def _rgb():
    import extract_poses as ep
    return {c: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for c, _, _, _, h in ep.ROLES}


def image(rows, rgb):
    from PIL import Image
    im = Image.new('RGBA', (len(rows[0]), len(rows)), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c != '.':
                im.putpixel((x, y), rgb[c] + (255,))
    return im


def nine_draw(tex, w, h, m):
    """Draw a nine-slice texture at w x h the way a NinePatchRect does with its edges and middle tiled."""
    from PIL import Image
    W, H = tex.size
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    L, T, R, B = m['left'], m['top'], m['right'], m['bottom']
    cw, ch = W - L - R, H - T - B

    def tile(src, dx, dy, dw, dh):
        for yy in range(0, dh, src.height):
            for xx in range(0, dw, src.width):
                piece = src.crop((0, 0, min(src.width, dw - xx), min(src.height, dh - yy)))
                out.alpha_composite(piece, (dx + xx, dy + yy))
    tile(tex.crop((0, 0, L, T)), 0, 0, L, T)
    tile(tex.crop((W - R, 0, W, T)), w - R, 0, R, T)
    tile(tex.crop((0, H - B, L, H)), 0, h - B, L, B)
    tile(tex.crop((W - R, H - B, W, H)), w - R, h - B, R, B)
    tile(tex.crop((L, 0, L + cw, T)), L, 0, w - L - R, T)
    tile(tex.crop((L, H - B, L + cw, H)), L, h - B, w - L - R, B)
    tile(tex.crop((0, T, L, T + ch)), 0, T, L, h - T - B)
    tile(tex.crop((W - R, T, W, T + ch)), w - R, T, R, h - T - B)
    tile(tex.crop((L, T, L + cw, T + ch)), L, T, w - L - R, h - T - B)
    return out


def preview(path, scale=3):
    from PIL import Image, ImageDraw
    rgb = _rgb()
    pics = {pid: image(rows, rgb) for pid, _, rows, _ in pictures()}
    sheet = Image.new('RGBA', (1640, 790), (30, 30, 46, 255))
    d = ImageDraw.Draw(sheet)

    def put(im, x, y, s=scale):
        sheet.alpha_composite(im.resize((im.width * s, im.height * s), Image.NEAREST), (x, y))

    def label(text, x, y):
        d.text((x, y), text, fill=(230, 220, 200, 255))
    label('ui9-button at 144 x 48 and 208 x 48 (2x), every state', 10, 6)
    for i, st in enumerate(STATES):
        tex = pics[f'ui9-button-{st}']
        put(nine_draw(tex, 144, 48, NINE['ui9-button']['margins']), 10, 22 + i * 104, 2)
        put(nine_draw(tex, 208, 48, NINE['ui9-button']['margins']), 310, 22 + i * 104, 2)
    label('ui9-hire at 208 x 62 (2x), every state', 760, 6)
    for i, st in enumerate(STATES):
        put(nine_draw(pics[f'ui9-hire-{st}'], 208, 62, NINE['ui9-hire']['margins']), 760 + (i % 2) * 430, 22 + (i // 2) * 140, 2)
    label('ui9-portrait at 104 x 136 and 144 x 176 (2x)', 760, 310)
    put(nine_draw(pics['ui9-portrait'], 104, 136, NINE['ui9-portrait']['margins']), 760, 326, 2)
    put(nine_draw(pics['ui9-portrait'], 144, 176, NINE['ui9-portrait']['margins']), 990, 326, 2)
    label('stat icons on their squares (3x)', 360, 440)
    for i, (sid, _, _) in enumerate(STATS):
        put(pics[f'icon-stat-{sid}'], 360 + i * 66, 456, 3)
        label(sid.upper(), 360 + i * 66 + 26, 532)

    label('carousel arrows (2x)', 360, 560)
    for i, st in enumerate(STATES):
        put(pics[f'ui-carousel-left-{st}'], 360 + i * 84, 576, 2)
        put(pics[f'ui-carousel-right-{st}'], 360 + i * 84, 656, 2)
    label('page dots and chevrons (3x)', 760, 700)
    for i, on in enumerate(('on', 'off', 'off', 'off')):
        put(pics[f'ui-dot-page-{on}'], 760 + i * 42, 720)
    for i, st in enumerate(('default', 'hover', 'disabled')):
        put(pics[f'ui-chevron-left-{st}'], 960 + i * 80, 720)
        put(pics[f'ui-chevron-right-{st}'], 995 + i * 80, 720)
    sheet.save(path)

# --- the mock-up of the Town screen ----------------------------------------------------------------
def mock(path, scale=2):
    """The Town screen from the concept, built only from this kit and the art already here (the panel, the slot icons, the menu button, the gold icon and the characters' own sprites),
    at 1x (960 x 600) and shown at `scale`. The words are the game's to draw; here they are a plain font, hard-edged, in the palette's cream and gold."""
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    import make_panel as mp
    rgb = _rgb()
    ROOT = Path(__file__).resolve().parent.parent
    A, S = ROOT / 'sprites' / 'assets', ROOT / 'sprites'
    pics = {pid: image(rows, rgb) for pid, _, rows, _ in pictures()}
    W, H = 960, 600
    C = lambda r: rgb[r] + (255,)                                            # noqa: E731
    img = Image.new('RGBA', (W, H), C('O'))
    px = img.load()
    for y in range(H):                                                       # the floor: a dark lattice of scallops, darker towards the edges
        for x in range(W):
            u, v = (x + y * 2) % 32, (x - y * 2) % 32
            edge = max(abs(x - W / 2) / (W / 2), abs(y - H * 0.45) / (H * 0.55))
            arc = (u - 16) ** 2 / 4 + (v - 16) ** 2 / 4                       # a scallop in each cell of the lattice
            if u == 0 or v == 0:
                px[x, y] = C('k') if edge < 0.7 else C('x')
            elif edge < 0.9 and 60 < arc < 70:
                px[x, y] = C('D') if edge < 0.55 else C('x')
            elif edge < 0.5 and BAYER[y % 4][x % 4] < 3 * (1 - edge * 2):
                px[x, y] = C('D')
    d = ImageDraw.Draw(img)
    d.fontmode = '1'
    font = lambda n: ImageFont.load_default(size=n)                          # noqa: E731

    def text(t, x, y, size=14, role='t', anchor='la', stroke=1):
        d.text((x, y), t, font=font(size), fill=C(role), anchor=anchor, stroke_width=stroke, stroke_fill=C('O'))

    def sheet_cell(path_, i=0, cell=None):
        im = Image.open(path_).convert('RGBA')
        cw = cell or im.height
        return im.crop((i * cw, 0, i * cw + cw, im.height))

    def nine(tex, w, h, m):
        return nine_draw(tex, w, h, m)

    def panel(x, y, w, h, seed=1):
        img.alpha_composite(image(mp.assemble(w, h, seed=seed), rgb), (x, y - mp.PAD))

    def big(im, k):
        return im.resize((im.width * k, im.height * k), Image.NEAREST)

    def sprite(base, facing='SE', flip=False):
        im = Image.open(S / base / f'{base}-charging{facing}.png').convert('RGBA').crop((0, 0, 32, 32))
        return ImageOps.mirror(im) if flip else im

    def oval(cx, cy, rx, ry, role, dither=16):
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            for xx in range(int(cx - rx), int(cx + rx) + 1):
                if ((xx + 0.5 - cx) / rx) ** 2 + ((yy + 0.5 - cy) / ry) ** 2 <= 1 and BAYER[yy % 4][xx % 4] < dither:
                    px[xx, yy] = C(role)
    # the header and its tabs
    panel(14, 26, 372, 80, seed=3)
    text('Town', 38, 46, 30, 't')
    text('Battle 1 of 8', 140, 56, 15, 'C')
    text('Gold', 262, 56, 15, 'd')
    text('400', 302, 56, 15, 'c')
    img.alpha_composite(Image.open(A / 'hud-icons' / 'icon-gold.png').convert('RGBA'), (334, 56))
    for i, (label, st) in enumerate((('Tavern', 'pressed'), ('Bazaar', 'default'), ('Party', 'default'))):
        img.alpha_composite(nine(pics[f'ui9-button-{st}'], 120, 48, BTN_MARGINS), (18 + i * 124, 118))
        text(label, 18 + i * 124 + 60, 118 + 22 + (2 if st == 'pressed' else 0), 16, 't' if st != 'pressed' else 'q', 'mm')
    img.alpha_composite(sheet_cell(A / 'menu-buttons' / 'ui-menu-map.png'), (W - 70, 22))
    # the ring of recruits, the chosen one in front
    cx, cy, rx, ry = W // 2, 300, 300, 92
    for k in range(720):
        a = 2 * math.pi * k / 720
        xx, yy = int(cx + rx * math.cos(a)), int(cy + ry * math.sin(a))
        px[xx, yy] = C('l')
    recruits = [(cx, cy - ry, 'ninja', 'SE', False), (cx - 210, cy - 62, 'blood-cultist', 'SE', False), (cx + 210, cy - 62, 'ranger', 'SE', True),
                (cx - 220, cy + 30, 'blossom', 'SE', False), (cx + 220, cy + 30, 'paladin', 'SE', True)]
    for x, y, base, f, flip in sorted(recruits, key=lambda r: r[1]):
        oval(x, y, 16, 5, 'O', 12)
        img.alpha_composite(big(sprite(base, f, flip), 2), (x - 32, y - 54))
    oval(cx, cy + 70, 70, 20, 'k', 9)                                         # the chosen one's spot, lit
    oval(cx, cy + 70, 24, 7, 'O', 12)
    img.alpha_composite(big(sprite('golden-mushroom'), 3), (cx - 48, cy + 70 - 81))
    img.alpha_composite(pics['ui-carousel-left-default'], (40, cy - 18))
    img.alpha_composite(pics['ui-carousel-right-default'], (W - 76, cy - 18))
    # Hire
    hire = nine(pics['ui9-hire-default'], 208, 62, HIRE_MARGINS)
    img.alpha_composite(hire, (W - 230, 352))
    text('HIRE  -  160', W - 230 + 92, 352 + HIRE_PAD + 22, 17, 't', 'mm', 2)
    img.alpha_composite(Image.open(A / 'hud-icons' / 'icon-gold.png').convert('RGBA'), (W - 230 + 150, 352 + HIRE_PAD + 14))
    # the three panels along the bottom
    top, ph = 430, 150
    panel(14, top, 300, ph, seed=5)
    panel(322, top, 420, ph, seed=7)
    panel(750, top, 196, ph, seed=9)
    # the character: portrait, name, class, hp, and the rows of point dots
    img.alpha_composite(nine(pics['ui9-portrait'], 104, 136, PORT_MARGINS), (28, top + 6))
    face = big(sprite('golden-mushroom'), 4).crop((16, 4, 112, 124))                  # the character at 4x, framed from the hat to the knees
    img.alpha_composite(face, (28 + 4, top + 6 + 8))
    text('Jory', 138, top + 16, 17, 't')
    text('Golden Mushroom - Lvl 1', 138, top + 36, 12, 'd')
    text('HP', 138, top + 56, 13, 'C')
    d.rectangle((162, top + 55, 296, top + 69), fill=C('O'))
    d.rectangle((164, top + 57, 294, top + 67), fill=C('F'))
    d.rectangle((164, top + 57, 294, top + 59), fill=C('E'))
    text('75 / 75', 229, top + 62, 11, 't', 'mm')
    # spirit, movement and action: a short label (SPI, MOV, ACT) and the game's own point dots (make_ui.py) at their own size, a row each, stacked and
    # left-aligned under the HP bar, filled for each point left and empty for each spent
    for i, (label, sheet, left, spent) in enumerate((('SPI', 'ui-dot-yellow', 5, 1), ('MOV', 'ui-movement-dot', 5, 0), ('ACT', 'ui-dot-red', 1, 1))):
        y = top + 82 + i * 16
        text(label, 138, y, 11, 't')                                          # a short label, then the dots from one column for all three rows
        full, empty = sheet_cell(A / f'{sheet}.png', 0, 7), sheet_cell(A / f'{sheet}.png', 1, 7)
        for k in range(left + spent):
            img.alpha_composite(full if k < left else empty, (168 + k * 9, y + 4))
    # the stats and the abilities
    stats = [('str', 'STR 2', 0.2, 'E'), ('spi', 'SPI 5', 0.5, 'd'), ('dex', 'DEX 1', 0.1, 'z'), ('dev', 'DEV 6', 0.6, 'q'), ('def', 'DEF 7', 0.7, 'n'), ('spd', 'SPD 1', 0.1, 'c')]
    for i, (sid, label, fill, role) in enumerate(stats):
        x, y = 334 + (i % 2) * 92, top + 18 + (i // 2) * 40
        img.alpha_composite(pics[f'icon-stat-{sid}'], (x, y))
        text(label, x + 30, y + 1, 12, 't')
        d.rectangle((x + 30, y + 17, x + 84, y + 22), fill=C('O'))
        d.rectangle((x + 31, y + 18, x + 31 + int(52 * fill), y + 21), fill=C(role))
    img.alpha_composite(pics['ui-chevron-left-default'], (519, top + 66))
    img.alpha_composite(pics['ui-chevron-right-default'], (725, top + 66))
    abilities = [('Attack', 'd'), ('Study', 'd'), ('Echo', 'q'), ('Detonate', 'd'), ('Spore Puff', 'z'), ('Light Step', None)]
    for i, (name, pip) in enumerate(abilities):
        x, y = 532 + (i % 2) * 96, top + 6 + (i // 2) * 42
        img.alpha_composite(nine(pics['ui9-button-default'], 94, 44, BTN_MARGINS), (x, y))
        text(name, x + 47, y + 16, 12, 't', 'mm')
        if pip:
            for k in range(3):
                oval(x + 39 + k * 8, y + 29, 2.6, 2.6, pip, 16)
        else:
            text('Passive', x + 47, y + 29, 9, 'z', 'mm')
    for i in range(3):
        img.alpha_composite(pics['ui-dot-page-on' if i == 0 else 'ui-dot-page-off'], (612 + i * 18, top + ph - 18))
    # the gear
    for i, (slot, name, empty) in enumerate((('weapon', 'Worn Sword', False), ('armor', 'Leather Jerkin', False), ('trinket', 'Empty', True))):
        y = top + 8 + i * 44
        img.alpha_composite(Image.open(A / 'slot-icons' / f'slot-{slot}.png').convert('RGBA'), (762, y + 6))
        img.alpha_composite(nine(pics['ui9-button-disabled' if empty else 'ui9-button-pressed'], 136, 44, BTN_MARGINS), (800, y))
        text(name, 868, y + 20, 12, 'l' if empty else 't', 'mm')
    out = img.resize((W * scale, H * scale), Image.NEAREST)
    out.save(path)
    return path



def build_assets():
    """Every picture of the kit as a still in category UI, placed nowhere, in sprites/assets/ui-kit/ (a nine-slice carries its margins as `nine_slice`)."""
    from assetkit import family
    out = []
    for pid, label, rows, extra in pictures():
        w, h = len(rows[0]), len(rows)
        make = family(CATEGORY, w, h, (w // 2, h // 2), place='none', folder=FOLDER)
        attrs = {'nine_slice': dict({'repeat': TILE, **extra['nine']}, axis_stretch='tile')} if 'nine' in extra else {}
        out.append(make(pid, label, 'still', [rows], **attrs))
    return out


def package_json():
    info = {}
    for pid, label, rows, extra in pictures():
        entry = {'label': label, 'file': f'{pid}.png', 'size': [len(rows[0]), len(rows)]}
        if 'nine' in extra:
            entry['nine_slice'] = dict({'repeat': TILE, **extra['nine']}, axis_stretch='tile')
        info[pid] = entry
    return {'about': 'The character screen UI kit (tools/make_ui_kit.py). A nine_slice entry is one texture per state with fixed margins (left, top, right, bottom): corners fixed, '
                     'edges and middle tiled, so set the NinePatchRect axis stretch to Tile. `slab` is the depth under a button (part of the bottom margin); `above` is the rows over the '
                     'Hire button for its mushrooms (part of the top margin), so lay the button out from its body, not its texture top. See README.md.',
            'pictures': info}


def write_package(folder):
    """Beside the sheets (make_assets.py writes those): ui-kit.json, every picture's size and each nine-slice's margins, and README.md."""
    import json
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'ui-kit.json').write_text(json.dumps(package_json(), indent=1))
    (folder / 'README.md').write_text(README)
    return folder


def write_preview_package(folder):
    """The same folder without the asset build, sheets included, for a look."""
    rgb = _rgb()
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for pid, _, rows, _ in pictures():
        image(rows, rgb).save(folder / f'{pid}.png')
    return write_package(folder)


README = """# The character screen UI kit

The pieces of the Town / recruit screen (`tools/make_ui_kit.py`, category **UI**), drawn to the existing UI's measurements: the nine-slice button is the
button's own art (`../buttons/`), the portrait frame has the panel's corners (`../panel/`). Palette roles only, lit from the upper left. `ui-kit.json` has every
size and margin. `python3 tools/make_ui_kit.py --mock previews/ui-mock.png` draws the whole screen from these pieces.

## Nine-slices

One texture per state with fixed margins, the way Godot's `NinePatchRect` takes it: the corners stay put, the edges and the middle repeat every 64 pixels.
Set the axis stretch to **Tile** (or Tile Fit), never Stretch, or the moss and the bevel smear.

| Files | Size | Margins (left, top, right, bottom) | Use |
|---|---|---|---|
| `ui9-button-default`, `-hover`, `-pressed`, `-disabled` | 144 x 48 | 40, 22, 40, 22 | every button: tabs, abilities, the gear names. `pressed` is also the selected tab. The bottom 4 rows are the slab under it |
| `ui9-hire-default`, `-hover`, `-pressed`, `-disabled` | 144 x 62 | 40, 36, 40, 22 | the gold Hire button. The top 14 rows are the mushrooms over its body: place it by its body, not the texture's top |
| `ui9-portrait` | 144 x 144 | 40, 40, 40, 40 | the copper frame behind a character's picture |

## Stat icons

`icon-stat-str`, `-dex`, `-def`, `-spi`, `-dev`, `-spd`: 24 x 24, a 16 x 16 symbol set in a square tinted for the stat (a war hammer on red, a feather on teal,
a shield on indigo, a star on grape, a candle on abyss teal, a lightning bolt on magenta). Put each beside its label and value.

## The carousel

- `ui-carousel-left-STATE`, `ui-carousel-right-STATE` (default, hover, pressed, disabled): 36 x 36, the square icon button with a chevron, to step through the recruits.
- `ui-chevron-left-STATE`, `ui-chevron-right-STATE` (default, hover, disabled): 10 x 16, to page the abilities.
- `ui-dot-page-on`, `ui-dot-page-off`: 12 x 12 page dots, gold for this page, hollow for the others. No "page 1 of 3" text: the dots say it.

## The shop

The Bazaar's shop screen (`python3 tools/mock_shop.py previews/shop-mock.png` draws it):

| Files | Size | Use |
|---|---|---|
| `ui9-card-normal`, `-hover`, `-selected`, `-dimmed` | 96 x 48, margins 16 | an item in the stock list: `selected` has a gold rim and a tab on its left, `dimmed` is an item the chosen hero cannot use |
| `ui-icon-frame` | 40 x 40 | the square an item's 32 x 32 icon sits in (on a card, at 2x in the detail panel) |
| `ui-sale-ribbon` | 34 x 13 | over a price tag when the item is on sale; the game writes SALE on it, and the old price struck through beside the tag |
| `ui9-chip` | 28 x 14, margins 6, repeat 16 | a stat on a card (with the stat icon's middle at its left), an ability an item teaches |
| `ui-arrow-up`, `ui-arrow-down` | 7 x 6 | beside a stat in the detail panel: better (green) or worse (red) than what the chosen hero has |
| `ui-lock` | 9 x 10 | on the icon of an item the chosen hero cannot use |
| `ui9-price`, `ui9-price-dear` | 32 x 18, margins 8, repeat 16 | a card's price; `-dear` (a red rim, the number in red) when the party cannot afford it |
| `ui9-scroll-track`, `ui9-scroll-thumb` | 8 x 24 and 6 x 16, margins 4 top and bottom | the list's scrollbar; both stretch down |

Spirit, movement and action on this screen are the game's own point dots (`ui-dot-yellow`, `ui-movement-dot`, `ui-dot-red`), a row each, labelled SPI, MOV and ACT.
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--preview', type=Path)
    parser.add_argument('--package', type=Path, help='every picture as its own PNG and ui-kit.json, in one folder')
    parser.add_argument('--mock', type=Path, help='the Town screen of the concept, built from the kit, at 2x')
    args = parser.parse_args()
    if args.preview:
        args.preview.parent.mkdir(parents=True, exist_ok=True)
        preview(args.preview)
        print('the UI kit ->', args.preview)
    if args.package:
        print('the package ->', write_preview_package(args.package))
    if args.mock:
        args.mock.parent.mkdir(parents=True, exist_ok=True)
        print('the mock-up ->', mock(args.mock))


if __name__ == '__main__':
    main()
