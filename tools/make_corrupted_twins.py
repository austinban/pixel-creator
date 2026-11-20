#!/usr/bin/env python3
"""Corrupted twins: for a piece of scenery that has no corrupted version, the same picture gone wrong. The ground, the water, the trees, the bushes, the docks, the bridge, the reeds and the shelf fungus
already have one; this makes the rest (rocks, stairs, ramps, ruins, low structures, graveyard, the plank and broken bridges, stepping stones, rowboats, the dead tree, the building kit) so the game can swap
a tile's scenery for its twin when the ground around it is corrupted.

A twin is the SAME picture: the same cell, footprint, anchor, heights and walkability (every key of the original's record but its id, label and frames), and every pixel the original paints is
still painted, so a swap never moves or reshapes anything. It is made from the original's own frames, by role, in three steps:

    1  recolour    the stone to bruised plum and lavender, wood and hay to livid flesh, moss to teal, rune glow to magenta, water to the corrupted water's teal
    2  veins       thin magenta veins that run down from the top edge over the faces (a lit node now and then), the same on every frame of an animation
    3  growth      caps of mushrooms on the top edge and nodules on the faces. Only a piece that does not carry a unit or join another (a rock, a ruin, a gravestone) lets a cap rise above its own
                   silhouette, and then only into the empty rows the picture already has above it; a floor, a ledge, a stair, a ramp, a deck or a building tile stays flat on top.

The id is the original's id plus `-corrupted` (`ruin-wall-x-h2` becomes `ruin-wall-x-h2-corrupted`; a building sheet `bld-stone-wall` becomes `bld-stone-wall-corrupted`). Pieces that are already fungal
(`-grown`, `-aged`, the corrupted terrain, docks, reeds, the corrupted bridge, waterfalls) are left alone.

Palette roles only; deterministic (a hash of the position and the id, no random).

    python3 tools/make_corrupted_twins.py --preview previews/corrupted-twins          contact sheets, original beside twin, one PNG per group
    python3 tools/make_corrupted_twins.py --list                                      the audit: every source, whether it has a twin, and what it was given
"""
import argparse
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fx import hashed  # noqa: E402

FOLDER = 'corrupted-twins'
CATEGORY = 'Corrupted Twins'
SUFFIX = '-corrupted'

# Registry units whose assets get a twin, and what the twin is allowed to do (see `corrupt`).
#   protrude   caps may rise above the silhouette (a blocker with no flat top that matters)
#   water      the piece stands in water: water roles go to the corrupted water's teal
#   glow       rune glow (cyan) becomes magenta
SOURCES = [
    # (unit, group, only ids matching, skip ids matching, options)
    ('rocks', 'rocks', None, None, dict()),
    ('stairs', 'stairs', None, None, dict(flat=True)),
    ('scaffold-stairs', 'scaffold-stairs', None, None, dict(flat=True)),
    ('ruins', 'ruins', None, ('-grown',), dict()),
    ('low-structures', 'low-structures', None, None, dict(flat=True)),
    ('graveyard', 'graveyard', None, None, dict(glow=True)),
    ('bridges', 'bridges', None, ('bridge-arch-', 'bridge-corrupt-'), dict(flat=True)),
    ('water-props', 'water-props', ('rowboat-', 'stepping-'), None, dict(water=True, flat=True)),
    ('trees', 'trees', ('tree-dead-tree',), None, dict()),
    ('buildings', 'buildings', None, ('-aged',), dict(flat=True, tile=True)),
    ('building-decks', 'buildings', None, None, dict(flat=True, tile=True)),
]

# --- recolouring -----------------------------------------------------------------------------
# Stone: mint, teal, steel, lavender, indigo, grape  ->  steel-lilac, lavender, purple, plum, indigo, grape. Moss and grass: teal.
STONE_MAP = {'r': 'p', 'q': 'l', 'p': 'k', 'l': 'w', 'k': 'x', 'w': 'x', 'z': 'r', 'A': 'q', 'B': 's', 'y': 'j', 'm': 'k', 'n': 'l', 'C': 'f', 't': 't'}
# Wood, hay and cloth: orange, amber, yellow, coral and salmon -> livid flesh: orchid, plum, coral; the dark browns to eggplant.
WOOD_MAP = {'t': 'c', 'a': 'l', 'b': 'f', 'd': 'c', 'C': 'f', 'e': 'g', 'f': 'u', 'g': 'w', 'k': 'x', 'c': 'e', 'z': 'r', 'A': 'q', 'B': 's', 'x': 'x', 'q': 'l', 'r': 'f', 'p': 'u', 'l': 'g', 'w': 'x'}
GLOW_MAP = {'o': 'j', 'n': 'i', 'm': 'h'}
WATER_MAP = {'o': 'q', 'n': 's', 'm': 'D'}
# What a role becomes when it is stained, one step darker in the same family.
DARKER = {'f': 'u', 'l': 'g', 'u': 'w', 'g': 'x', 'w': 'x', 'q': 's', 'r': 'q', 'e': 'g', 'c': 'e', 'x': 'x', 'k': 'x', 's': 'D', 'j': 'i', 'i': 'h', 'h': 'u', 'p': 'l'}
WARM = set('abdeC')

CAPS = (('r', 'q', 's', 'k'), ('v', 'f', 'u', 'w'), ('j', 'i', 'h', 'u'))      # light, base, shade, deep: teal, violet, pink
STEM = ('t', 'r', 'p')


def is_wood(frames):
    """A picture is timber, hay or cloth when its warm roles outweigh its stone ones."""
    warm = stone = 0
    for rows in frames:
        for row in rows:
            for ch in row:
                warm += ch in WARM
                stone += ch in 'prqlk'
    return warm > stone * 0.6


def recolour(rows, wood, glow, water):
    table = dict(WOOD_MAP if wood else STONE_MAP)
    if glow:
        table.update(GLOW_MAP)
    if water:
        table.update(WATER_MAP)
    return [[table.get(ch, ch) if ch not in '.O' else ch for ch in row] for row in rows]


# --- the growth ------------------------------------------------------------------------------
class Pic:
    def __init__(self, rows):
        self.g = [list(r) for r in rows]
        self.h, self.w = len(self.g), len(self.g[0])
        self.base = [list(r) for r in rows]          # what was painted before any growth, to keep the silhouette

    def get(self, x, y):
        return self.g[y][x] if 0 <= x < self.w and 0 <= y < self.h else '.'

    def painted(self, x, y):
        return self.get(x, y) != '.'

    def body(self, x, y):
        """Painted and not outline."""
        return self.get(x, y) not in '.O'

    def put_on(self, x, y, c):
        if self.body(x, y):
            self.g[y][x] = c


def top_edge(pic):
    """For each column, the first painted row, and whether there is empty room above it."""
    out = {}
    for x in range(pic.w):
        for y in range(pic.h):
            if pic.painted(x, y):
                out[x] = y
                break
    return out


def headroom(pic, x, y0):
    n = 0
    y = y0 - 1
    while y >= 0 and not pic.painted(x, y):
        n += 1
        y -= 1
    return n


def cap(pic, x, foot, size, kind, protrude, room):
    """A mushroom with its foot at (x, foot). It is drawn where there is empty room (only if `protrude`, and only as high as `room`) or on body pixels."""
    hi, base, shade, deep = CAPS[kind]
    stem_h, cap_w, cap_h = {1: (1, 5, 3), 2: (2, 7, 4)}[size]
    total = stem_h + cap_h
    if protrude and room < total:
        size = 1
        stem_h, cap_w, cap_h = 1, 5, 3
        total = 4
        if room < total:
            return False
    top = foot - stem_h
    cells = []
    for k in range(stem_h):
        cells.append((x, foot - 1 - k, STEM[0]))
    for j in range(cap_h):
        half = (cap_w / 2) * (max(0.0, 1 - ((cap_h - 1 - j) / cap_h) ** 2)) ** 0.5 + 0.4
        for i in range(-int(half), int(half) + 1):
            tone = hi if (i < -half * 0.35 and j < cap_h - 1) else base if i < half * 0.45 else shade
            if j == cap_h - 1:
                tone = deep
            cells.append((x + i, top - (cap_h - 1 - j) - 1, tone))
    if size == 2:
        cells.append((x - 1, top - cap_h + 1, 't'))
    else:
        cells.append((x, top - cap_h, 't'))
    for cx, cy, c in cells:
        if not (0 <= cx < pic.w and 0 <= cy < pic.h):
            continue
        if pic.base[cy][cx] == '.':
            if protrude:
                pic.g[cy][cx] = c
        elif pic.base[cy][cx] != 'O':
            pic.g[cy][cx] = c
    return True


def veins(pic, seed, count):
    """Veins from the top edge down over the faces, drawn only on body pixels, with the odd lit node."""
    edge = top_edge(pic)
    cols = sorted(edge)
    if not cols:
        return
    placed = []
    for k in range(count * 4):
        if len(placed) >= count:
            break
        x = cols[int(hashed(seed, k, 11) * len(cols))]
        if any(abs(x - p) < 5 for p in placed):
            continue
        y = edge[x]
        while y < pic.h and pic.get(x, y) in 'O.':
            y += 1
            if y - edge[x] > 4:
                break
        if not pic.body(x, y):
            continue
        placed.append(x)
        length = 5 + int(hashed(seed, k, 12) * 12)
        for step in range(length):
            if not pic.body(x, y):
                break
            c = 'f' if step % 3 else 'g'
            if step % 9 == 7:
                c = 'i'
            pic.g[y][x] = c
            r = hashed(x + step, y, seed + 3)
            x += -1 if r < 0.22 else 1 if r > 0.78 else 0
            y += 1


def stains(pic, seed):
    """Darker, bruised blotches (a few pixels across) over the body, so a flat face stops being a clean one."""
    for y in range(pic.h):
        for x in range(pic.w):
            if not pic.body(x, y):
                continue
            n = hashed(x // 3, y // 3, seed)
            if n < 0.08:
                pic.g[y][x] = DARKER.get(pic.g[y][x], pic.g[y][x])


def nodules(pic, seed, density, protect_top=False):
    """Small lit nodules: a pink bump with a pale glint, on the body, apart from each other."""
    placed = []
    for y in range(2, pic.h - 2):
        for x in range(2, pic.w - 2):
            if not (pic.body(x, y) and pic.body(x + 1, y) and pic.body(x, y + 1) and pic.body(x + 1, y + 1)):
                continue
            if hashed(x, y, seed + 21) >= density:
                continue
            if any(abs(x - px) < 7 and abs(y - py) < 6 for px, py in placed):
                continue
            placed.append((x, y))
            pic.g[y][x] = 'i'
            pic.g[y][x + 1] = 'h'
            pic.g[y + 1][x] = 'h'
            pic.g[y + 1][x + 1] = 'u'
            pic.g[y][x] = 'j'
            if hashed(x, y, seed + 22) < 0.5:
                pic.g[y][x + 1] = 'i'


def corrupt_frames(frames, seed, flat=False, glow=False, water=False, tile=False, wood=None, protrude_ok=True):
    """The twin's frames. Every frame of one asset gets the same veins, nodules and caps wherever the picture is the same, because they are hashed from the position and the asset's seed."""
    wood = is_wood(frames) if wood is None else wood
    out = []
    for fi, rows in enumerate(frames):
        pic = Pic(recolour(rows, wood, glow, water))
        area = sum(ch not in '.O' for r in rows for ch in r)
        stains(pic, seed)
        veins(pic, seed + 5, max(1, round(area / 600)) if not tile else max(1, round(area / 800)))
        nodules(pic, seed, 0.003 if flat else 0.005)
        if protrude_ok and not flat:
            edge = top_edge(pic)
            placed = []
            for x in sorted(edge):
                y0 = edge[x]
                if len(placed) >= 1 + area // 250 or hashed(x, y0, seed + 31) > 0.085 or any(abs(x - px) < 9 for px in placed):
                    continue
                room = headroom(pic, x, y0)
                size = 2 if hashed(x, y0, seed + 32) > 0.55 else 1
                if cap(pic, x, y0, size, int(hashed(x, y0, seed + 33) * 3), True, room):
                    placed.append(x)
        elif not tile:
            # flat pieces: a few small caps on the body only, at the lower edge, never above the silhouette
            edge = top_edge(pic)
            placed = []
            bottom = {}
            for x in range(pic.w):
                for y in range(pic.h - 1, -1, -1):
                    if pic.painted(x, y):
                        bottom[x] = y
                        break
            for x in sorted(bottom):
                yb = bottom[x]
                if yb < 5 or hashed(x, yb, seed + 41) > 0.05 or any(abs(x - px) < 11 for px in placed):
                    continue
                if pic.base[yb - 1][x] in '.O':
                    continue
                cap(pic, x, yb - 1, 1, int(hashed(x, yb, seed + 43) * 3), False, 0)
                placed.append(x)
        out.append([''.join(r) for r in pic.g])
    return out


def seed_of(text):
    n = 0
    for ch in text:
        n = (n * 131 + ord(ch)) & 0xFFFFFF
    return n


def twin_of(record, **opts):
    """The twin of one asset record: the same record with its frames corrupted."""
    new = copy.deepcopy(record)
    new['id'] = record['id'] + SUFFIX
    new['label'] = record['label'] + ', corrupted'
    new['category'] = CATEGORY
    new['folder'] = FOLDER
    new['twin_of'] = record['id']
    new['frames'] = corrupt_frames(record['frames'], seed_of(record['id']), **opts)
    return new


def sources():
    """(group, record, options) for every asset that gets a twin."""
    import buildcache
    out = []
    for unit, group, only, skip, opts in SOURCES:
        for rec in buildcache.assets_of(unit):
            rid = rec['id']
            if only and not any(rid.startswith(o) for o in only):
                continue
            if skip and any(s in rid for s in skip):
                continue
            if rid.endswith(SUFFIX) or '-grown' in rid:
                continue
            opts = dict(opts)
            if rec.get('walkable'):
                opts['flat'] = True          # a unit stands on it: its top stays flat
            out.append((group, rec, opts))
    return out


def build_assets():
    return [twin_of(rec, **opts) for _, rec, opts in sources()]


def write_package(folder):
    """corrupted-twins.json: every twin and the id it replaces, and a README saying how the game uses them."""
    from assetkit import write_json
    twins = {rec['id'] + SUFFIX: {'twin_of': rec['id'], 'group': group} for group, rec, _ in sources()}
    write_json(folder, 'corrupted-twins.json', 'Each corrupted twin and the asset it replaces: the same cell, footprint, anchor and heights. See README.md beside this file.', {'twins': twins})
    (Path(folder) / 'README.md').write_text(
        '# Corrupted twins\n\nFor each rock, stair, ruin, low structure, graveyard piece, plank or broken bridge, rowboat, stepping stone, the dead tree and every building-kit sheet, the same picture gone wrong: '
        'plum and lavender stone, livid flesh wood, teal moss, magenta veins and small mushrooms. The id is the original with `-corrupted` added; the size, anchor, footprint, heights and walkability are the '
        "original's, and every pixel the original paints is still painted, so a tile's scenery can be swapped for its twin when the ground is corrupted. A walkable piece keeps a flat top.\n\n"
        '`corrupted-twins.json` lists each twin and what it replaces. Made by `tools/make_corrupted_twins.py` from the originals, so a changed original comes through.\n')


# --- preview ---------------------------------------------------------------------------------
def render(frames_a, frames_b, rec, scale):
    from PIL import Image
    import extract_poses as ep
    rgb = {c: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,) for c, _, _, _, h in ep.ROLES}

    def image(rows):
        im = Image.new('RGBA', (len(rows[0]), len(rows)), (0, 0, 0, 0))
        for y, r in enumerate(rows):
            for x, ch in enumerate(r):
                if ch != '.':
                    im.putpixel((x, y), rgb[ch])
        return im
    return [image(r) for r in frames_a], [image(r) for r in frames_b]


def preview(out_prefix, scale=2):
    from PIL import Image, ImageDraw
    groups = {}
    for group, rec, opts in sources():
        groups.setdefault(group, []).append((rec, twin_of(rec, **opts)))
    back, panel, label = (34, 30, 52, 255), (52, 46, 78, 255), (230, 222, 200, 255)
    written = []
    for group, pairs in groups.items():
        # frames: the first frame of each (animations and sheets show the first four)
        cells = []
        for rec, twin in pairs:
            show = min(len(rec['frames']), 4)
            a, b = render(rec['frames'][:show], twin['frames'][:show], rec, scale)
            cells.append((rec, a, b))
        pad = 6
        columns = 3 if group in ('buildings', 'graveyard') else 2
        cell_w = max(sum(im.width for im in a) for _, a, _ in cells) * scale
        cell_h = max(max(im.height for im in a) for _, a, _ in cells) * scale
        pair_w = cell_w * 2 + pad * 3
        pair_h = cell_h + 18
        rows = -(-len(cells) // columns)
        sheet = Image.new('RGBA', (columns * pair_w + pad, rows * (pair_h + pad) + pad), back)
        draw = ImageDraw.Draw(sheet)
        for k, (rec, a, b) in enumerate(cells):
            cx = pad + (k % columns) * pair_w
            cy = pad + (k // columns) * (pair_h + pad)
            draw.text((cx, cy), rec['id'], fill=label)
            for side, ims in enumerate((a, b)):
                ox = cx + side * (cell_w + pad)
                draw.rectangle([ox, cy + 14, ox + cell_w, cy + 14 + cell_h], fill=panel)
                x = ox
                for im in ims:
                    big = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
                    sheet.alpha_composite(big, (x, cy + 14 + cell_h - big.height))
                    x += big.width
        path = Path(f'{out_prefix}-{group}.png')
        path.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(path)
        written.append(path)
    return written


# --- the ground sheet's missing cells -----------------------------------------------------------
GROUND = Path.home() / 'GitHub' / 'pixel-creator' / 'sprites' / 'assets' / 'ground.png'     # not committed, so read from the main checkout
STAIR_CELLS = [(0, 1), (1, 1)]
CRATE_FENCE_CELLS = [(c, r) for c in range(2, 8) for r in range(5, 10) if (c, r) not in ((2, 8), (4, 8))]


def ground_extras():
    """{(col, row): rows of roles} for the cells ground-corrupted.png leaves empty although the original has art there: the two stair cubes (which the game lays as ramps, WorldTiles.STAIRS)
    and the crates and fences. The same recolour as the rest of the sheet (make_corrupted_ground.TILE_MAP and WOOD_MAP), then the twins' veins on the faces."""
    import make_corrupted_ground as mcg
    orig = mcg.load_roles(GROUND)
    out = {}
    for cell in STAIR_CELLS + CRATE_FENCE_CELLS:
        c, r = cell
        rows = [''.join(orig.get(c * 32 + x, r * 32 + y) for x in range(32)) for y in range(32)]
        if all(ch == '.' for row in rows for ch in row):
            continue
        table = mcg.TILE_MAP if cell in STAIR_CELLS else mcg.WOOD_MAP
        rows = [''.join(table.get(ch, ch) if ch not in '.O' else ch for ch in row) for row in rows]
        pic = Pic(rows)
        stains(pic, seed_of('ground-%d-%d' % cell))
        veins(pic, seed_of('ground-%d-%d' % cell) + 5, 1)
        out[cell] = [''.join(row) for row in pic.g]
    return out


def preview_ground(path, scale=3):
    from PIL import Image
    import make_corrupted_ground as mcg
    import extract_poses as ep
    rgb = {c: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,) for c, _, _, _, h in ep.ROLES}
    orig = mcg.load_roles(GROUND)
    extras = ground_extras()
    cells = sorted(extras)
    sheet = Image.new('RGBA', (len(cells) * 34 * scale, 2 * 34 * scale), (34, 30, 52, 255))
    for k, cell in enumerate(cells):
        for row, rows in enumerate(([''.join(orig.get(cell[0] * 32 + x, cell[1] * 32 + y) for x in range(32)) for y in range(32)], extras[cell])):
            im = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
            for y, line in enumerate(rows):
                for x, ch in enumerate(line):
                    if ch != '.':
                        im.putpixel((x, y), rgb[ch])
            sheet.alpha_composite(im.resize((32 * scale, 32 * scale), Image.NEAREST), (k * 34 * scale, row * 34 * scale))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--preview', help='prefix of the contact sheets to write, e.g. previews/corrupted-twins')
    ap.add_argument('--scale', type=int, default=2)
    ap.add_argument('--list', action='store_true')
    args = ap.parse_args()
    if args.list:
        for group, rec, _ in sources():
            print(f"{group:16s} {rec['id']}{SUFFIX}")
    if args.preview:
        for p in preview(args.preview, args.scale):
            print(p)
        print(preview_ground(f'{args.preview}-ground-cells.png'))


if __name__ == '__main__':
    main()
