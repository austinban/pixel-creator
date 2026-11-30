#!/usr/bin/env python3
"""The Bazaar as a real place: the shop the party visits, rebuilt from blocks the game can lay out and walk on, the way the Town is (make_town.py). PREVIEW: not wired in.

A cut-away hall in the ground's projection, laid out as a band so it is twice as wide as it is tall (512 x 256): its back wall the building kit's own wall cubes (stone at the
armoury end, timber in the middle and at the general-goods end), three levels high, windows and doors in it; its front open to the camera; its floor the kit's walkable plank
decks (bld-flat-roof-plank, half a level up) on the ground, the ground as the battle maps have it: grass or cobbles on a block of the sheet's dirt. Three merchants' corners along it: weapons (racks, armour on a stand, a chest), the
middle (a long counter with the shopkeeper behind it, shelves of potions and books against the wall, a rug), and goods (jars, sacks, barrels, crates). Lamps between them.
Customers walk about on routes over the free floor.

New pieces, in the low structures' format (one picture covering the footprint, anchored at the middle of the footprint on the floor it stands on):
    bazaar-counter-3x1   a long wooden counter with wares on it                      blocks
    bazaar-shelf-x/-y    a tall shelf of potions and books, its back to -y or -x      blocks
    bazaar-rack          a rack of three blades                                      blocks
    bazaar-table         a small table under a striped cloth, goods on it             blocks
    bazaar-jars          clay jars                                                   cover
    bazaar-sacks         sacks of grain and a basket                                 cover
    bazaar-rug-2x2       a red and gold rug                                          flat, walkable
They stand on the deck, half a level up: in the picture and in the game, lift them by the deck's top (8 pixels).

    python3 tools/make_bazaar_hall.py --preview previews/bazaar-hall.png     the picture at 1x and 3x
    python3 tools/make_bazaar_hall.py --png previews/bazaar-hall-512.png     the 512 x 256 picture alone
    python3 tools/make_bazaar_hall.py --pieces previews/bazaar-pieces.png    the new pieces enlarged
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_buildings as mbd  # noqa: E402
import make_town as mt  # noqa: E402
import prop3d as p3  # noqa: E402

W, H = 512, 256
SEED = 5
ROOM = 4                  # each room's floor is ROOM x ROOM cells
WALL_SUM = 11             # x + y of each room's back corner (its wall's corner cube)
ROOMS = [(-9, 'stone', 'armoury'), (0, 'timber', 'shop'), (9, 'timber', 'goods')]     # (x - y of the back corner, the walls, what is sold there)
WALL_LEVELS = 3
SPAN = 13                 # the ground runs from x - y = -SPAN to SPAN
FRONT = WALL_SUM + 2 * ROOM + 2      # and back to front from the walls to one row of path in front of the rooms
DECK_LIFT = 8             # the plank deck's top is half a level (8 pixels) above the ground
DECK = 'bld-flat-roof-plank'
DIRT = 'ground-11-0'          # a full block of plain dirt from the ground sheet: the battle maps' own earth, stacked under every cell
DIRT_DEPTH = 1            # blocks of it under the surface, as the game ends a column one whole block down (ArtScale.COLUMN_SKIRT)
OX, OY = mt.OX, mt.OY
cell, to_screen, route = mt.cell, mt.to_screen, mt.route
FOLK = [('paladin', 'SE'), ('ranger', 'SE'), ('human', 'NE'), ('fey', 'SE'), ('slim-sleek', 'SE'), ('blossom', 'NE')]
KEEPER = ('golden-mushroom', 'SE')


# --- the new pieces ------------------------------------------------------------------------------
p3.MATERIALS.update({
    'potion-r': p3.paint_plain([(0.5, 'E'), (0.2, 'F'), (-9, 'G')]), 'potion-b': p3.paint_plain([(0.5, 'o'), (0.2, 'n'), (-9, 'm')]),
    'potion-g': p3.paint_plain([(0.5, 'z'), (0.2, 'A'), (-9, 'B')]), 'book-a': p3.paint_plain([(0.4, 'i'), (-9, 'h')]),
    'book-b': p3.paint_plain([(0.4, 'n'), (-9, 'm')]), 'book-c': p3.paint_plain([(0.4, 'b'), (-9, 'a')]),
    'gold': p3.paint_plain([(0.6, 't'), (0.35, 'd'), (0.1, 'b'), (-9, 'a')]), 'cloth-red': mt.striped('c', 't'), 'cloth-teal': mt.striped('q', 't'),
    'sack': p3.paint_plain([(0.6, 'C'), (0.3, 'b'), (-9, 'a')]), 'blade': p3.paint_plain([(0.55, 't'), (0.35, 'r'), (0.15, 'q'), (-9, 'p')]),
})


def counter_frames():
    """A long counter along x: a plank top on a panelled front, wares along it: potions, a stack of coins, a pair of scales, a ledger."""
    parts = [p3.box(0.08, 2.92, 0.22, 0.78, 0, 0.5, 'wood', seed=11, grain='x'), p3.box(0.02, 2.98, 0.16, 0.84, 0.5, 0.57, 'wood', seed=12, grain='x')]
    for k, m in enumerate(('potion-r', 'potion-b', 'potion-g')):
        parts.append(p3.prism(0.3 + 0.18 * k, 0.45, 0.06, 6, 0.57, 0.8, m, seed=k))
    parts += [p3.prism(1.25, 0.5, 0.11, 8, 0.57, 0.66, 'gold'), p3.prism(1.25, 0.5, 0.09, 8, 0.66, 0.73, 'gold'),
              p3.box(1.7, 1.74, 0.48, 0.52, 0.57, 0.95, 'iron'), p3.box(1.55, 1.9, 0.48, 0.52, 0.93, 0.96, 'iron'),
              p3.prism(1.57, 0.5, 0.07, 8, 0.8, 0.83, 'gold'), p3.prism(1.87, 0.5, 0.07, 8, 0.8, 0.83, 'gold'),
              p3.box(2.2, 2.6, 0.3, 0.62, 0.57, 0.63, 'book-a', seed=3), p3.box(2.25, 2.55, 0.33, 0.6, 0.63, 0.66, 'sack')]
    rows, anchor, size = mt.scene_rows(parts, 3, 1, zmax=1.2)
    return [rows], anchor, size


def shelf_frames(axis):
    """A tall shelf, three boards of potions and books; its back to -y (along x) or to -x (along y), so it stands against a wall."""
    def along(a0, a1, b0, b1, z0, z1, mat, seed=0):
        return p3.box(a0, a1, b0, b1, z0, z1, mat, seed=seed) if axis == 'x' else p3.box(b0, b1, a0, a1, z0, z1, mat, seed=seed)
    parts = [along(0.08, 0.92, 0.05, 0.16, 0, 1.8, 'wood', 21), along(0.08, 0.16, 0.05, 0.5, 0, 1.8, 'wood', 22), along(0.84, 0.92, 0.05, 0.5, 0, 1.8, 'wood', 23)]
    mats = ['potion-r', 'book-a', 'potion-b', 'book-b', 'potion-g', 'book-c']
    for i, z in enumerate((0.25, 0.8, 1.35)):
        parts.append(along(0.08, 0.92, 0.05, 0.5, z - 0.06, z, 'wood', 30 + i))
        for k in range(4):
            m = mats[(i * 2 + k) % len(mats)]
            a0 = 0.2 + k * 0.17
            if m.startswith('potion'):
                cx, cy = (a0 + 0.05, 0.3) if axis == 'x' else (0.3, a0 + 0.05)
                parts.append(p3.prism(cx, cy, 0.05, 6, z, z + 0.24, m, seed=k))
            else:
                parts.append(along(a0, a0 + 0.1, 0.18, 0.42, z, z + 0.32, m, seed=k))
    rows, anchor, size = mt.scene_rows(parts, zmax=2.0)
    return [rows], anchor, size


def rack_frames():
    """A weapon rack: a wooden frame along x with three blades standing in it, their hilts gold and red."""
    parts = [p3.box(0.1, 0.9, 0.42, 0.58, 0, 0.12, 'wood', 41), p3.box(0.1, 0.9, 0.42, 0.58, 0.95, 1.05, 'wood', 42),
             p3.box(0.1, 0.17, 0.44, 0.56, 0, 1.05, 'wood', 43), p3.box(0.83, 0.9, 0.44, 0.56, 0, 1.05, 'wood', 44)]
    for k, x in enumerate((0.3, 0.5, 0.7)):
        parts += [p3.box(x - 0.035, x + 0.035, 0.47, 0.53, 0.12, 1.35 - 0.1 * (k % 2), 'blade'), p3.box(x - 0.08, x + 0.08, 0.46, 0.54, 0.98, 1.03, 'gold'),
                  p3.box(x - 0.03, x + 0.03, 0.47, 0.53, 1.03, 1.15, 'red' if k != 1 else 'gold')]
    rows, anchor, size = mt.scene_rows(parts, zmax=1.6)
    return [rows], anchor, size


def table_frames():
    parts = [p3.box(0.15, 0.85, 0.15, 0.85, 0.42, 0.5, 'cloth-teal'), p3.box(0.18, 0.82, 0.18, 0.82, 0.12, 0.42, 'cloth-teal'),
             p3.prism(0.35, 0.4, 0.08, 6, 0.5, 0.75, 'potion-b'), p3.prism(0.6, 0.35, 0.1, 8, 0.5, 0.62, 'gold'), p3.box(0.45, 0.75, 0.55, 0.75, 0.5, 0.58, 'book-c')]
    rows, anchor, size = mt.scene_rows(parts, zmax=1.0)
    return [rows], anchor, size


def jars_frames():
    parts = [p3.prism(0.32, 0.35, 0.17, 8, 0, 0.5, 'clay', seed=1, lean=0.1), p3.prism(0.68, 0.45, 0.15, 8, 0, 0.42, 'clay', seed=2, lean=0.1),
             p3.prism(0.45, 0.72, 0.13, 8, 0, 0.34, 'clay', seed=3, lean=0.12), p3.prism(0.32, 0.35, 0.09, 8, 0.5, 0.56, 'clay', seed=4)]
    rows, anchor, size = mt.scene_rows(parts, zmax=0.9)
    return [rows], anchor, size


def sacks_frames():
    parts = [p3.prism(0.32, 0.38, 0.2, 8, 0, 0.42, 'sack', seed=1, lean=0.25), p3.prism(0.68, 0.4, 0.18, 8, 0, 0.36, 'sack', seed=2, lean=0.25),
             p3.prism(0.5, 0.72, 0.17, 8, 0, 0.26, 'hay', seed=3), p3.prism(0.5, 0.72, 0.15, 8, 0.26, 0.3, 'wood', seed=4)]
    rows, anchor, size = mt.scene_rows(parts, zmax=0.8)
    return [rows], anchor, size


def rug_frames():
    """A rug on the floor: a red field in a gold border with a diamond in the middle, flat on the deck."""
    def marks(sc):
        for y in range(sc.h):
            for x in range(sc.w):
                a, b = (x + 0.5 - sc.ox) / 16.0, (y + 0.5 - sc.oy) / 8.0
                X, Y = (a + b) / 2, (b - a) / 2
                if 0.15 <= X <= 1.85 and 0.15 <= Y <= 1.85:
                    edge = min(X - 0.15, 1.85 - X, Y - 0.15, 1.85 - Y)
                    mid = abs(X - 1) + abs(Y - 1)
                    sc.grid[y][x] = 'd' if edge < 0.12 else 'b' if edge < 0.2 else ('d' if 0.32 < mid < 0.42 else 'E' if mid < 0.32 else 'F')
    rows, anchor, size = mt.scene_rows([], 2, 2, zmax=0.3, marks=marks)
    return [rows], anchor, size


NEW_PIECES = {
    'bazaar-counter-3x1': (counter_frames, (3, 1), {'blocks': True}),
    'bazaar-shelf-x': (lambda: shelf_frames('x'), (1, 1), {'blocks': True}),
    'bazaar-shelf-y': (lambda: shelf_frames('y'), (1, 1), {'blocks': True}),
    'bazaar-rack': (rack_frames, (1, 1), {'blocks': True}),
    'bazaar-table': (table_frames, (1, 1), {'blocks': True}),
    'bazaar-jars': (jars_frames, (1, 1), {'blocks': False, 'cover_levels': 0.5}),
    'bazaar-sacks': (sacks_frames, (1, 1), {'blocks': False, 'cover_levels': 0.5}),
    'bazaar-rug-2x2': (rug_frames, (2, 2), {'walkable': True, 'flat': True}),
}
_MADE = {}


def made(pid):
    if pid not in _MADE:
        _MADE[pid] = NEW_PIECES[pid][0]()
    return _MADE[pid]


# --- the layout ----------------------------------------------------------------------------------
class Layout:
    """Three rooms side by side, each a ROOM x ROOM floor of plank decks with two straight walls along its back (its -x and -y sides) and its front open; between and in
    front of them the ground, grass with a cobbled path along the front, so customers walk from room to room. The pieces, the shopkeeper and the customers' routes."""

    def __init__(self, seed=SEED):
        rng = random.Random(seed)
        self.rng = rng
        self.wall, self.floor, self.rooms = set(), set(), []
        for d0, mat, trade in ROOMS:
            wx, wy = (WALL_SUM + d0) // 2, (WALL_SUM - d0) // 2
            walls = {(wx + i, wy) for i in range(ROOM + 1)} | {(wx, wy + j) for j in range(ROOM + 1)}
            floor = {(wx + 1 + i, wy + 1 + j) for i in range(ROOM) for j in range(ROOM)}
            self.wall |= walls
            self.floor |= floor
            self.rooms.append(dict(corner=(wx, wy), mat=mat, trade=trade, walls=walls, floor=floor))
        self.ground = set()
        for d in range(-SPAN, SPAN + 1):
            for s in range(WALL_SUM, FRONT + 1):
                trim = max(0, s - (FRONT - 1))
                c = cell(s, d)
                if (s + d) % 2 == 0 and abs(d) <= SPAN - trim and c not in self.wall and c not in self.floor and min(c) >= 0:      # no cell off the grid's corner
                    if any(abs(c[0] - fx) + abs(c[1] - fy) <= 2 for fx, fy in self.floor | self.wall) or s >= FRONT - 1:
                        self.ground.add(c)
        self.path = {c for c in self.ground if c[0] + c[1] >= FRONT - 1}
        self.cells = self.wall | self.floor | self.ground
        self.kit, self.pieces, self.taken, self.folk = [], [], set(), []
        self._walls()
        self._furnish()
        self._people()

    def _walls(self):
        """Each room's two walls, three levels of the kit's cubes: the wall along x shows its +y face (the kit's SE pieces), the wall along y its +x face (NE); the corner
        cube both. A window on the middle level now and then, a door low on each room's x wall, vines on top here and there."""
        rng = self.rng
        for room in self.rooms:
            wx, wy = room['corner']
            mat = room['mat']
            door_at = 2
            for (x, y) in sorted(room['walls']):
                face = 'se' if y == wy and x != wx else 'ne'
                for lv in range(WALL_LEVELS):
                    if lv == 0:
                        feat = 'door-low' if (y == wy and x - wx == door_at) else rng.choice(['plain', 'plain', 'mossy' if mat == 'stone' else 'peeled'])
                    elif lv == 1:
                        feat = 'door-up' if (y == wy and x - wx == door_at) else rng.choice(['window', 'plain', 'window'] if (x, y) != (wx, wy) else ['plain'])
                    else:
                        feat = rng.choice(['plain', 'plain', 'vines-hang'])
                    if (x, y) == (wx, wy):
                        feat = 'plain'
                    self.kit.append([x, y, lv, f'{mat}-{feat}-{face}'])

    def free(self, cells, outside=False):
        return all(c in (self.ground if outside else self.floor) and c not in self.taken for c in cells)

    def place(self, piece, at, size=(1, 1), outside=False):
        cells = [(at[0] + i, at[1] + j) for i in range(size[0]) for j in range(size[1])]
        if not self.free(cells, outside):
            return False
        if not NEW_PIECES.get(piece, (None, None, {}))[2].get('flat'):
            self.taken.update(cells)
        self.pieces.append({'piece': piece, 'cell': list(at), 'size': list(size), 'on': 'ground' if outside else 'deck'})
        return True

    def _furnish(self):
        """Each room furnished for its trade along its two walls, with room left to walk in front; lamps and a few goods outside between the rooms."""
        for room in self.rooms:
            wx, wy = room['corner']
            along_x = [(wx + 1 + i, wy + 1) for i in range(ROOM)]                     # the floor along the wall that runs along x
            along_y = [(wx + 1, wy + 2 + j) for j in range(ROOM - 1)]                 # and along the other wall
            if room['trade'] == 'armoury':
                for c, name in zip(along_x, ('bazaar-rack', 'bazaar-rack', 'low-crates-1x1-h1', 'bazaar-rack')):
                    self.place(name, c)
                for c, name in zip(along_y, ('bazaar-rack', 'town-barrels', 'low-crates-1x1-h2')):
                    self.place(name, c)
                self.place('bazaar-table', (wx + 3, wy + 3))
            elif room['trade'] == 'shop':
                for c in along_x:
                    self.place('bazaar-shelf-x', c)
                self.keeper_at = (wx + 2, wy + 2)
                self.taken.add(self.keeper_at)
                self.place('bazaar-counter-3x1', (wx + 1, wy + 3), (3, 1))
                self.place('bazaar-shelf-y', (wx + 1, wy + 2))
                self.place('bazaar-rug-2x2', (wx + 2, wy + 4), (2, 1)) if False else None
            else:
                for c, name in zip(along_x, ('bazaar-shelf-x', 'bazaar-jars', 'bazaar-sacks', 'town-barrels')):
                    self.place(name, c)
                for c, name in zip(along_y, ('bazaar-shelf-y', 'bazaar-sacks', 'bazaar-jars')):
                    self.place(name, c)
                self.place('low-crates-1x1-h1', (wx + 4, wy + 3))
        gaps = sorted(c for c in self.ground if c not in self.path)
        for d0 in (-5, 4):                                                        # a lamp in each gap between the rooms, by the path
            spot = min((c for c in gaps if abs((c[0] - c[1]) - d0) <= 1), key=lambda c: -(c[0] + c[1]), default=None)
            if spot:
                self.place('town-lamp', spot, outside=True)
        for name, d in (('town-barrels', -12), ('low-crates-1x1-h1', 12), ('bazaar-sacks', -11)):
            spot = min((c for c in self.ground - self.taken if abs((c[0] - c[1]) - d) <= 1 and c not in self.path), key=lambda c: c[0] + c[1], default=None)
            if spot:
                self.place(name, spot, outside=True)

    def _people(self):
        rng = self.rng
        walk = sorted(c for c in self.floor | self.ground if c not in self.taken)
        walkable = set(walk)
        starts = list(walk)
        rng.shuffle(starts)
        self.folk.append({'base': KEEPER[0], 'facing': KEEPER[1], 'flip': False, 'path': [list(self.keeper_at)], 'keeper': True})
        used = {self.keeper_at}
        for base, facing in FOLK:
            if not (mt.SPRITES / base / f'{base}-charging{facing}.png').exists():
                continue
            start = next(c for c in starts if c not in used)
            used.add(start)
            path = route(walkable, start, rng.choice(walk)) or [start]
            self.folk.append({'base': base, 'facing': facing, 'flip': rng.random() < 0.5, 'path': [list(c) for c in path]})

    def to_json(self):
        xs = [c[0] for c in self.cells]
        ys = [c[1] for c in self.cells]
        w, h = max(xs) + 1, max(ys) + 1
        return {
            'about': 'The Bazaar hall for the game. rows[z][x]: 1 a ground cell at height 1, . none. floor[z][x]: d a room\'s floor cell with a plank deck on it (the kit piece '
                     'bld-flat-roof-plank, frame 0, its walkable top half a level up), w a wall cell, s the cobbled path in front, g grass. wall: the back wall as kit pieces [x, z, level, id] (buildings.json). '
                     'pieces: {piece, cell, size, on} (cell the footprint\'s back corner; on: deck or ground). people: a base, its facing, a mirror flag and a route; the keeper stays put.',
            'size': [w, h],
            'rows': [''.join('1' if (x, y) in self.cells else '.' for x in range(w)) for y in range(h)],
            'floor': [''.join('w' if (x, y) in self.wall else 'd' if (x, y) in self.floor else 's' if (x, y) in self.path else 'g' if (x, y) in self.ground else '.' for x in range(w)) for y in range(h)],
            'deck': DECK, 'deck_top_levels': 0.5,
            'wall': sorted(self.kit, key=lambda p: (p[0] + p[1], p[2])),
            'pieces': self.pieces, 'people': self.folk, 'picture': {'file': 'bazaar-view.png', 'size': [W, H]},
        }


# --- the picture -----------------------------------------------------------------------------------
def piece_image(pid, assets):
    if pid in NEW_PIECES:
        frames, anchor, _ = made(pid)
        return mt.rows_image(frames[0]), anchor
    return mt.piece_image(pid, assets)


def build(layout=None):
    from PIL import Image
    import buildcache
    layout = layout or Layout()
    assets = mt.data_assets()
    deck = [a for a in buildcache.assets_of('building-decks') if a['id'] == DECK][0]
    deck_im = mt.rows_image(deck['frames'][0])
    grass = mt.rows_image(assets[mt.GRASS]['frames'][0])
    cobble = mt.rows_image(assets[mt.COBBLE]['frames'][0])
    ground, pic = mt.Picture(), mt.Picture()
    dirt = mt.rows_image(assets[DIRT]['frames'][0])
    for x, y in sorted(layout.cells, key=lambda c: (c[0] + c[1], c[0])):
        for k in range(DIRT_DEPTH, 0, -1):                                    # the dirt under the surface, lowest first, so each block is covered by the one on top
            ground.add((x + y, -k), OX + 16 * (x - y) - 16, OY + 8 * (x + y) + 16 * k, dirt)
        ground.add((x + y, 0), OX + 16 * (x - y) - 16, OY + 8 * (x + y), cobble if (x, y) in layout.path else grass)
    by_id = {}
    for piece in mbd.KIT:
        for orient in mbd.ORIENTS:
            by_id[mbd.piece_id(piece, orient)[len('bld-'):]] = (piece, orient)
    cache = {}
    for x, y, k, pid in layout.kit:
        piece, orient = by_id[pid]
        if pid not in cache:
            rows, levels = mbd.piece_rows(piece, orient)
            cache[pid] = (mt.rows_image(rows), levels)
        im, levels = cache[pid]
        pic.add((x + y, k, 0), OX + 16 * (x - y) - 16, OY + 8 * (x + y) - 16 * (k + levels), im)
    for x, y in layout.floor:                                                  # the deck on every floor cell, as the kit lays a piece on its cell
        pic.add((x + y, -1, 0), OX + 16 * (x - y) - 16, OY + 8 * (x + y) - 16, deck_im)
    for p in layout.pieces:
        (cx, cy), (fx, fy) = p['cell'], p['size']
        im, anchor = piece_image(p['piece'], assets)
        flat = NEW_PIECES.get(p['piece'], (None, None, {}))[2].get('flat')
        sx, sy = to_screen(cx + fx / 2, cy + fy / 2)
        lift = DECK_LIFT if p.get('on', 'deck') == 'deck' else 0
        pic.add((cx + cy + fx + fy - 2, -0.5 if flat else 0.5, 1), sx - anchor[0], sy - anchor[1] - lift, im)
    for f in layout.folk:
        cx, cy = f['path'][0]
        im, anchor = mt.person_image(f['base'], f['facing'], f['flip'])
        sx, sy = to_screen(cx + 0.5, cy + 0.5)
        pic.add((cx + cy, 0.6, 2), sx - anchor[0], sy - anchor[1] - (DECK_LIFT if (cx, cy) in layout.floor else 0), im)
    ground_img = ground.render()
    img = Image.new('RGBA', ground_img.size, (0, 0, 0, 0))
    img.alpha_composite(ground_img)
    img.alpha_composite(pic.render())
    hall = img.crop(img.getbbox())
    if hall.width > W or hall.height > H:
        print(f'the hall is {hall.width} x {hall.height}, larger than {W} x {H}', file=sys.stderr)
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    out.alpha_composite(hall, ((W - hall.width) // 2, (H - hall.height) // 2))
    return out, hall.size


def preview(path, scale=3):
    from PIL import Image
    img, size = build()
    bg = Image.new('RGBA', (W * scale + 20, H * (scale + 1) + 30), (60, 64, 74, 255))
    bg.alpha_composite(img, (10, 10))
    bg.alpha_composite(img.resize((W * scale, H * scale), Image.NEAREST), (10, H + 20))
    bg.save(path)
    return size


def preview_pieces(path, scale=4):
    from PIL import Image, ImageDraw
    rows = [(pid, mt.rows_image(made(pid)[0][0])) for pid in NEW_PIECES]
    wsum = sum(im.width * scale + 16 for _, im in rows) + 10
    hmax = max(im.height for _, im in rows) * scale + 40
    sheet = Image.new('RGBA', (wsum, hmax), (60, 64, 74, 255))
    d = ImageDraw.Draw(sheet)
    x = 10
    for pid, im in rows:
        sheet.alpha_composite(im.resize((im.width * scale, im.height * scale), Image.NEAREST), (x, 30))
        d.text((x, 8), pid, fill=(230, 220, 200, 255))
        x += im.width * scale + 16
    sheet.save(path)


FOLDER = 'bazaar-hall'
CATEGORY = 'Bazaar'


def pieces_json():
    info = {}
    for pid, (_, fp, attrs) in NEW_PIECES.items():
        frames, anchor, size = made(pid)
        info[pid] = dict(file=f'{pid}.png', cell=list(size), anchor=list(anchor), footprint=list(fp), frames=len(frames), **attrs)
    return {'about': 'The new Bazaar pieces: cell, anchor (the middle of the footprint on the floor it stands on), footprint and what each is to a unit. On a deck, lift a piece '
                     'by the deck\'s top (half a level, 8 pixels). See README.md.', 'pieces': info}


def build_assets():
    """The new pieces (category Bazaar, anchored at the middle of their footprint on the floor they stand on) and the picture, `bazaar-view` (512 x 256, placed nowhere)."""
    from assetkit import family
    out = []
    for pid, (_, fp, attrs) in NEW_PIECES.items():
        frames, anchor, size = made(pid)
        make = family(CATEGORY, size[0], size[1], anchor, place='ground', folder=FOLDER)
        extra = dict(attrs, footprint={'size': list(fp), 'cells': [[i, j] for i in range(fp[0]) for j in range(fp[1])]}, stands_on='deck')
        out.append(make(pid, LABELS[pid], 'still', frames, **extra))
    make = family(CATEGORY, W, H, (W // 2, H // 2), place='none', folder=FOLDER)
    out.append(make('bazaar-view', 'The Bazaar (the picture shown when the party visits it)', 'still', [mt.image_rows(build()[0])]))
    return out


def write_package(folder):
    """Beside the sheets (make_assets.py writes those): bazaar.json (the layout, for building it live), bazaar-pieces.json (the new pieces' numbers) and README.md."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'bazaar-pieces.json').write_text(json.dumps(pieces_json(), indent=1))
    (folder / 'bazaar.json').write_text(json.dumps(Layout().to_json(), indent=1))
    (folder / 'README.md').write_text(README)
    return folder


def write_preview_package(folder):
    """The same folder without the asset build, the sheets included, for a look."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for a in build_assets():
        mt.rows_image(a['frames'][0]).save(folder / f"{a['id']}.png")
    return write_package(folder)


LABELS = {'bazaar-counter-3x1': 'Bazaar counter, 3 x 1, with wares', 'bazaar-shelf-x': 'Bazaar shelf of potions and books, back to -y', 'bazaar-shelf-y': 'Bazaar shelf of potions and books, back to -x',
          'bazaar-rack': 'Weapon rack', 'bazaar-table': 'Small table under a cloth, goods on it', 'bazaar-jars': 'Clay jars', 'bazaar-sacks': 'Sacks and a basket', 'bazaar-rug-2x2': 'Rug, 2 x 2 (flat)'}

README = """# The Bazaar

The Bazaar the party visits, as a real place (`tools/make_bazaar_hall.py`, category **Bazaar**), in two forms from one seeded layout so they match: `bazaar-view.png`, a
512 x 256 picture, and `bazaar.json`, the same Bazaar as data for building it live in the game with the customers walking about. (The old one-picture shop is `../bazaar-shop.png`.)

Three rooms side by side, an armoury in stone, the shop with its counter and shopkeeper, and a goods room, each a 4 x 4 floor of the kit's plank decks (`bld-flat-roof-plank`, frame 0,
its walkable top half a level up) with two straight back walls of the building kit's wall cubes, three levels high, its front open. They stand on one piece of ground built as the
battle maps have it, grass and a cobbled path in front, each column on a block of the ground sheet's dirt.

## The new pieces

In the low structures' format (`../low-structures/README.md`): one picture covering the footprint, anchored at the middle of the footprint on the floor it stands on. Inside a room
that floor is the deck: lift the piece half a level (8 pixels). `bazaar-pieces.json` has every number.

| File | Footprint | What it is to a unit |
|---|---|---|
| `bazaar-counter-3x1.png` | 3 x 1 | blocks |
| `bazaar-shelf-x.png`, `bazaar-shelf-y.png` | 1 x 1 | blocks; its back to -y or -x, to stand against a wall |
| `bazaar-rack.png` | 1 x 1 | blocks |
| `bazaar-table.png` | 1 x 1 | blocks |
| `bazaar-jars.png`, `bazaar-sacks.png` | 1 x 1 | half cover |
| `bazaar-rug-2x2.png` | 2 x 2 | flat, walkable |

## What `bazaar.json` holds

Cells are `(x, z)` in the game's terms.

| Key | What it is |
|---|---|
| `rows` | `rows[z][x]`: `1` a ground cell at height 1, `.` none |
| `floor` | `floor[z][x]`: `d` a room's floor (the deck on it), `w` a wall cell, `s` the cobbled path, `g` grass |
| `deck`, `deck_top_levels` | the deck piece on every `d` cell, and how high its walkable top is |
| `wall` | the rooms' walls as kit pieces `[x, z, level, id]` (`../buildings/buildings.json`) |
| `pieces` | `{piece, cell, size, on}`: a low structure, a Town piece (`town-barrels`, `town-lamp`) or a new one; `on` is `deck` or `ground` |
| `people` | `{base, facing, flip, path}`: the shopkeeper (`keeper: true`, he stays put) and the customers, each with a route of cells to walk there and back |

## Making it live in the game

As the Town (`../town/README.md`): a `BattleGrid` from `rows` (cobbles on `s`, grass on `g`), the deck on every `d` cell as a kit piece at level 0 with its cells walkable half a level
up, every `wall` entry as a raw kit piece (blocked), the pieces through `PieceKit` and these JSON files (lifted on the deck), and the people as the Town's townsfolk walking their
routes, on the deck inside a room and on the ground outside.
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--preview', type=Path)
    parser.add_argument('--png', type=Path)
    parser.add_argument('--pieces', type=Path)
    parser.add_argument('--package', type=Path, help='the picture, the new pieces, bazaar-pieces.json and bazaar.json in one folder')
    args = parser.parse_args()
    if args.preview:
        args.preview.parent.mkdir(parents=True, exist_ok=True)
        print('the hall is', preview(args.preview))
    if args.png:
        build()[0].save(args.png)
    if args.pieces:
        preview_pieces(args.pieces)
    if args.package:
        print('package ->', write_preview_package(args.package))


if __name__ == '__main__':
    main()
