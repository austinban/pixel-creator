#!/usr/bin/env python3
"""The tavern's stone platform: the dais the recruits stand on while the party chooses who to hire, after the concept.

One piece in the low structures' format (one picture covering its footprint, anchored at the middle of the footprint on the ground), drawn with prop3d in the ground's projection:
an octagonal slab of old flagstones a level high, standing on a lower lip of stone a third of a level high that runs round it, so it reads as two worn tiers. The top is laid
in staggered courses of big flags with dark joints, a few cracked, some lighter; moss creeps in over the edges, fills joints and patches the stones; the sides are coursed stone,
moss hanging over their top edge. The top is flat at one level, so characters stand on it (`top_level`). At the front of its middle, centred on FOCUS_AT, a small
dais of paler dressed stone a third of a level higher, a round stone with a pale ring inlaid in its top: the recruit in focus stands there.

    python3 tools/make_assets.py --png-dir sprites/assets                                builds sprites/assets/tavern/ (the picture, tavern-platform.json, README.md)
    python3 tools/make_tavern_platform.py --preview previews/tavern-platform.png     the platform alone, and with recruits standing on it
"""
import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prop3d as p3  # noqa: E402

N = 8                     # the footprint is N x N cells, its corners cut off by the octagon
TOP = 1.0                 # the slab's top, in levels: characters stand here
LIP = 0.34                # the lower step's top
INSET = 0.42              # how far in from the lip the slab starts
SEED = 3
FOCUS = (5, 5)            # the cell whose front corner the dais stands on, at the front of the slab's middle
FOCUS_AT = (6.0, 6.0)     # the dais's middle (and where the recruit in focus stands): that corner, as far forward as it can sit and stay on the slab
DAIS_TOP = TOP + 0.34     # a third of a level above the slab
DAIS_R = 0.72             # its apothem, in cells
ROOT = Path(__file__).resolve().parent.parent

FLAGS = ['q', 'q', 'q', 'p', 'q', 'p']            # the flags' tones, one per stone: mostly the one sage, a few a shade darker
JOINT = 'l'
MOSS = ('z', 'A', 'B')


def noise(a, b, salt=0):
    return p3.noise(int(a) & 0xFFFF, int(b) & 0xFFFF, (salt + SEED) & 0xFFFF)


def octagon_edge(x, y, r):
    """How far (x, y) is inside a regular octagon of apothem r centred on the footprint (negative outside), in cells."""
    cx = cy = N / 2
    dx, dy = abs(x - cx), abs(y - cy)
    return min(r - dx, r - dy, (r - (dx + dy) / math.sqrt(2) * 1.0) if False else r * 1.0 - (dx + dy) * math.cos(math.pi / 4) - (r - r * math.cos(math.pi / 8)) * 0)


def flag_of(x, y, size=(0.92, 0.62)):
    """Which flagstone (x, y) is on, and how near its edges it is: staggered courses along x, each course nudged a little."""
    w, h = size
    row = math.floor(y / h)
    shift = (row % 2) * w * 0.5 + (noise(row, 1, 7) - 0.5) * w * 0.4
    col = math.floor((x + shift) / w)
    fx, fy = (x + shift) / w - col, y / h - row
    return (row, col), min(fx, 1 - fx) * w, min(fy, 1 - fy) * h


def clump(x, y, scale, salt):
    """A smooth, clumpy field over the top (0..1): moss grows in patches, not specks."""
    gx, gy = x * scale, y * scale
    x0, y0 = math.floor(gx), math.floor(gy)
    fx, fy = gx - x0, gy - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = noise(x0, y0, salt), noise(x0 + 1, y0, salt)
    c, d = noise(x0, y0 + 1, salt), noise(x0 + 1, y0 + 1, salt)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def top_deco(r):
    def deco(s, n, P, role):
        x, y, z = P
        field = clump(x, y, 1.6, 21) * 0.7 + clump(x, y, 4.0, 22) * 0.3
        if n[2] < 0.9:                                                          # a side: coursed stone, moss hanging over its top edge in places
            if z > s.top - 0.07 and field > 0.55:
                return MOSS[1] if field < 0.7 else MOSS[0]
            if z > s.top - 0.2 and field > 0.72 and noise(x * 30 + y * 30, 5, 13) < 0.35:
                return MOSS[2]                                                  # a strand hanging lower
            return role
        (row, col), ex, ey = flag_of(x, y) if s.top > LIP + 0.01 else flag_of(x, y, (0.62, 0.42))
        joint = min(ex, ey) < 0.045
        edge = octagon_edge(x, y, r)
        stone = FLAGS[int(noise(row, col, 1) * len(FLAGS))]
        rim = edge < 0.6 and field > 0.42 + edge * 0.45                         # moss in from the rim, thickest at the very edge
        patch = field > 0.8
        if joint:
            return MOSS[2] if (field > 0.74 or rim) else 'k'
        if rim or patch:
            fine = clump(x, y, 9.0, 24)
            return MOSS[0] if fine > 0.62 else MOSS[1] if fine > 0.25 else MOSS[2]
        crack = noise(row, col, 5) < 0.16 and abs((x * 7 + y * 3 + noise(row, col, 6) * 9) % 2.2 - 1.1) < 0.045
        if crack:
            return 'k'
        if min(ex, ey) < 0.085 and (ex < ey) == (noise(row, col, 8) < 0.5):
            return 'r' if stone == 'q' else 'q'                                 # a worn, lighter lip on one edge of a stone
        return stone
    return deco


def solids():
    c = N / 2
    r_lip = N / 2
    r_top = N / 2 - INSET
    lip = p3.prism(c, c, r_lip, 8, 0, LIP, 'stone', seed=SEED + 1, turn=0.0)
    slab = p3.prism(c, c, r_top, 8, LIP - 0.02, TOP, 'stone', seed=SEED + 2, turn=0.0)
    lip.deco = top_deco(r_lip)
    slab.deco = top_deco(r_top)
    fx, fy = FOCUS_AT
    dais = p3.prism(fx, fy, DAIS_R, 8, TOP - 0.02, DAIS_TOP, 'stone', seed=SEED + 3, turn=math.pi / 8)
    dais.deco = dais_deco(fx, fy)
    return [lip, slab, dais]


def dais_deco(fx, fy):
    """The dais: dressed stone, paler than the slab, its top a single round stone with a pale ring inlaid in it and eight dressed segments round that; a little moss at its foot."""
    def deco(s, n, P, role):
        x, y, z = P
        dx, dy = x - fx, y - fy
        r = math.hypot(dx, dy)
        if n[2] < 0.9:
            if z < TOP + 0.08 and clump(x, y, 3.0, 31) > 0.55:
                return MOSS[1]
            return p3.LIGHTER.get(role, role) if role in ('l', 'k', 'p') else role      # a step paler than the slab's sides
        if r < 0.24:
            return 'r' if (dx + dy) < -0.1 else 'q'                               # the round stone in the middle, lit from the upper left
        if r < 0.33:
            return 't' if (dx + dy) < 0.2 else 'r'                                # the inlaid ring
        if r < 0.38:
            return 'k'                                                            # its joint
        seg = int(((math.atan2(dy, dx) + math.pi) / (2 * math.pi)) * 8 + 0.5) % 8
        a = (math.atan2(dy, dx) + math.pi) / (2 * math.pi) * 8 + 0.5
        if abs(a - round(a)) < 0.06 and r < DAIS_R * 0.95:
            return 'k'                                                            # the joints between the segments
        return 'r' if (noise(seg, 1, 33) < 0.35 and (dx + dy) < 0) else 'q'
    return deco


def render():
    """The platform: (rows, anchor, size), anchor the middle of the footprint on the ground."""
    sc = p3.Scene(N, N, DAIS_TOP + 0.2)
    sc.draw(solids())
    sc.seams()
    dais = 2                                                                    # the dais's index in solids(): outline it where it meets the slab, so it stands off it
    for y in range(sc.h):
        for x in range(sc.w):
            if sc.who[y][x] != dais:
                continue
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < sc.w and 0 <= ny < sc.h and sc.who[ny][nx] not in (None, dais) and sc.depth[ny][nx] < sc.depth[y][x]:
                    sc.grid[y][x] = 'O'
                    break
    rows = sc.finish()
    return rows, sc.anchor, (sc.w, sc.h)


def top_cells():
    """The footprint's cells that are the slab's flat top (a character can stand there, one level up)."""
    cover = p3.top_cover(solids(), [(i, j) for i in range(N) for j in range(N)], TOP)
    return sorted(c for c, v in cover.items() if v >= 0.6)


def preview(path, scale=3):
    from PIL import Image, ImageOps
    rgb = p3.role_rgb()
    rows, (ax, ay), (w, h) = render()
    plat = p3.rows_to_image(rows, rgb)
    sheet = Image.new('RGBA', (w * scale * 2 + 40, h * scale + 70 + 20), (40, 44, 58, 255))
    sheet.alpha_composite(plat.resize((w * scale, h * scale), Image.NEAREST), (10, 60))
    # beside it, the same with recruits standing on the top, at the game's own size (one level up), shown at the same scale
    stage = Image.new('RGBA', (w, h + 40), (0, 0, 0, 0))
    stage.alpha_composite(plat, (0, 40))
    cells = top_cells()
    picks = [(4, 4, 'ninja'), (2, 5, 'golden-mushroom'), (5, 2, 'ranger'), (3, 2, 'fey'), (6, 5, 'blood-cultist'), (5, 6, 'paladin'), (2, 3, 'human')]
    sprites = ROOT / 'sprites'

    def at(i, j):
        X, Y = i + 0.5, j + 0.5
        return ax + 16 * (X - Y) - 16 * (N / 2 - N / 2), 40 + ay + 8 * (X + Y) - 8 * N - 16 * TOP
    picks = [p for p in picks if (p[0], p[1]) != FOCUS] + [(FOCUS[0], FOCUS[1], 'ninja')]
    picks = [p for p in picks if p[2] != 'ninja' or (p[0], p[1]) == FOCUS] + [(4, 3, 'slim')]
    for i, j, base in sorted(picks, key=lambda p: p[0] + p[1]):
        f = sprites / base / f'{base}-chargingSE.png'
        focus = (i, j) == FOCUS
        if not f.exists() or (not focus and (i, j) not in cells):
            continue
        im = Image.open(f).convert('RGBA').crop((0, 0, 32, 32))
        x, y = at(FOCUS_AT[0] - 0.5, FOCUS_AT[1] - 0.5) if focus else at(i, j)
        stage.alpha_composite(im, (int(x - 16), int(y - 27 - (16 * (DAIS_TOP - TOP) if focus else 0))))
    sheet.alpha_composite(stage.resize((w * scale, (h + 40) * scale), Image.NEAREST), (w * scale + 30, 60 - 40 * scale))
    sheet.save(path)
    return (w, h), len(cells)


FOLDER = 'tavern'
CATEGORY = 'Tavern'


def cell_levels():
    """Every cell a character can stand on and how high: the slab's top (TOP) and the dais (DAIS_TOP) where it covers most of a cell."""
    cells = [(i, j) for i in range(N) for j in range(N)]
    out = {c: TOP for c, v in p3.top_cover(solids(), cells, TOP).items() if v >= 0.6}
    out.update({c: DAIS_TOP for c, v in p3.top_cover(solids(), cells, DAIS_TOP).items() if v >= 0.6})
    return out


def info():
    levels = cell_levels()
    rows, anchor, size = render()
    return {
        'about': 'The tavern\'s stone platform, one picture in the low structures\' format: draw it with its anchor on the ground point of the middle of its footprint (cell (0, 0) is its '
                 'back corner). cell_levels: the cells a character can stand on and how many levels up. focus: where the recruit in focus stands, on the dais, in footprint '
                 'coordinates (a corner of four cells, not a cell\'s middle) and how high. See README.md.',
        'file': 'tavern-platform.png', 'size': list(size), 'anchor': list(anchor), 'footprint': [N, N],
        'top_level': TOP, 'cell_levels': {f'{i},{j}': v for (i, j), v in sorted(levels.items())},
        'focus': {'at': list(FOCUS_AT), 'level': DAIS_TOP, 'radius': DAIS_R},
    }


def build_assets():
    """The platform, a still in category Tavern, anchored at the middle of its footprint on the ground."""
    from assetkit import family
    rows, anchor, size = render()
    make = family(CATEGORY, size[0], size[1], anchor, place='ground', folder=FOLDER)
    i = info()
    return [make('tavern-platform', 'The tavern\'s stone platform, with a dais for the recruit in focus', 'still', [rows],
                 footprint={'size': [N, N], 'cells': [[a, b] for a in range(N) for b in range(N)]}, walkable=True,
                 cell_levels=i['cell_levels'], top_level=TOP, focus=i['focus'])]


def write_package(folder):
    import json
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'tavern-platform.json').write_text(json.dumps(info(), indent=1))
    (folder / 'README.md').write_text(README)
    return folder


README = """# The tavern's stone platform

The dais the recruits stand on in the tavern while the party chooses who to hire (`tools/make_tavern_platform.py`, category **Tavern**), drawn in the ground's projection.
`tavern-platform.png` is one picture in the low structures' format (`../low-structures/README.md`): its footprint is 8 x 8 cells (the corners cut off by the octagon), and it is
drawn with its anchor on the ground point of the middle of the footprint. `tavern-platform.json` has the numbers.

- **The slab**: an octagon of old flagstones one level high on a lower lip of stone, moss creeping in from the rim and hanging over the coursed sides. Its top is flat at
  `top_level` (1): `cell_levels` lists every cell a character can stand on and how many levels up.
- **The dais**: a small octagon of paler dressed stone at the front of the slab's middle, a third of a level higher, a round stone with a cream ring inlaid in its top. The recruit
  in focus stands on it at `focus.at` (footprint coordinates; it is the corner of four cells, so place the character at that exact point, not a cell's middle) and `focus.level`.

To stand a character on it: its feet go on the ground point of the cell's middle (or of `focus.at`), raised `level * 16` pixels.
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--preview', type=Path)
    args = parser.parse_args()
    if args.preview:
        args.preview.parent.mkdir(parents=True, exist_ok=True)
        size, n = preview(args.preview)
        print('the platform is', size, 'with', n, 'cells to stand on ->', args.preview)


if __name__ == '__main__':
    main()
