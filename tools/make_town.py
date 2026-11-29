#!/usr/bin/env python3
"""The Town: the picture shown when the party visits the Town (the bazaar's companion, make_bazaar.py), 512 x 256, the pieces a live version of it needs, and its layout for the game.

The town is one piece of ground in the ground's own projection, an irregular band across the picture so it is naturally twice as wide as it is tall: rounded at the ends, its back and
front edges wandering, on a base of earth with a soft, uneven bottom. Along the back a row of houses of every size, storey, wall and roof (the building kit, make_buildings.py) with alleys
between some and the chapel and its bell tower in the middle; a cobbled street that follows the town's curve and widens to a square with a well; in front, the market (the game's own low
structures: stalls, crates, hay, carts, wagons), trees, benches, flower beds, lamps, bunting, a signpost, smoke from the chimneys, and the people (the bases' own sprites).
The layout is drawn by a seeded random generator, so it is the same every time; change SEED for another town.

New pieces (the ones the game did not have), in the low structures' format: drawn in the same projection, one picture covering the footprint, anchored at the middle of the footprint on
the ground (see sprites/assets/low-structures/README.md):
    town-well            1 x 1, blocks                  a round stone well with a little roof
    town-lamp            1 x 1, blocks, 4 frames 6 fps   an iron street lamp, its flame flickering
    town-bench-x/-y      1 x 1, cover                    a wooden bench along x or y
    town-signpost        1 x 1, blocks                   a post with two pointing boards
    town-barrels         1 x 1, blocks                   three plain barrels (the destructibles' barrel stack does not go to the game)
    town-flowers-a/-b    1 x 1, walkable, flat           a bed of flowers on the ground
    town-bunting-x/-y    2 x 1 / 1 x 2, 4 frames 4 fps   two poles with a string of flags between them, swaying
    town-smoke           16 x 40, 8 frames 6 fps         smoke from a chimney: anchor it on the chimney's top
The picture uses these and the existing pieces, so a live town built from town.json looks like it.

    python3 tools/make_assets.py --png-dir sprites/assets                 builds sprites/assets/town/ (the sheets, town-view.png, town.json, town-pieces.json, README.md)
    python3 tools/make_town.py --preview previews/town.png               the picture at 1x and 3x
    python3 tools/make_town.py --png previews/town-512.png               the 512 x 256 picture alone
    python3 tools/make_town.py --package previews/town                   the same folder without the asset build, for a look
    python3 tools/make_town.py --pieces previews/town-pieces.png         the new pieces enlarged, every frame
"""
import argparse
import json
import math
import random
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extract_poses as ep  # noqa: E402
import make_buildings as mbd  # noqa: E402
import prop3d as p3  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / 'sprites' / 'assets'
SPRITES = ROOT / 'sprites'
W, H = 512, 256
RGB = {c: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for c, _, _, _, h in ep.ROLES}
SEED = 7
SPAN = 14                 # columns x - y from -SPAN to SPAN
BACK, FRONT = 13, 23      # rows x + y the town can reach, at its deepest
GRASS, COBBLE = 'ground-0-0', 'ground-8-5'
OX, OY = 520, 150         # where world (0, 0) lands on the working canvas
FOLK = [('human', 'SE'), ('slim-sleek', 'NE'), ('human-sleek', 'SE'), ('slim', 'SE'), ('verdant', 'NE'), ('human', 'NE'), ('paladin', 'SE'),
        ('ranger', 'SE'), ('dog', 'SE'), ('alpaca', 'SE'), ('blossom', 'SE')]


# --- the geometry ------------------------------------------------------------------------------
def cell(s, d):
    return (s + d) // 2, (s - d) // 2


def to_screen(X, Y, Z=0.0):
    return OX + 16 * (X - Y), OY + 8 * (X + Y) - 16 * Z


def smooth_noise(rng, n=3, amp=1.0):
    """A wandering curve over the columns: a few sines with random phases and frequencies."""
    waves = [(rng.uniform(0.15, 0.5), rng.uniform(0, 2 * math.pi), rng.uniform(0.4, 1.0)) for _ in range(n)]
    total = sum(w for _, _, w in waves)
    return lambda d: amp * sum(w * math.sin(f * d + p) for f, p, w in waves) / total


class RecordingTown(mbd.Town):
    """The building kit's Town, which also notes every house and tower as the game's own building definition (BuildingPieces in the game: kind, x, z, w, d, storeys or levels,
    material, roof, ridge, door and door_at, brace, belfry, weather, seed), so the game can lay the same buildings out with its own renderer. Its z is our y."""

    def __init__(self):
        super().__init__()
        self.defs = []

    def house(self, x0, y0, w, l, floors, mat='timber', roof='tile', ridge='x', door=1, brace=False):
        super().house(x0, y0, w, l, floors, mat, roof, ridge, door, brace)
        self.defs.append({'kind': 'house', 'x': x0, 'z': y0, 'w': w, 'd': l, 'storeys': floors, 'material': mat, 'roof': roof, 'ridge': 'x' if ridge == 'x' else 'z',
                          'door': '+z', 'door_at': door, 'brace': brace, 'seed': len(self.defs) + 1})

    def tower(self, x0, y0, size, levels, mat='stone', roof=None, belfry=0, slits=True):
        super().tower(x0, y0, size, levels, mat, roof, belfry, slits)
        d = {'kind': 'tower', 'x': x0, 'z': y0, 'w': size, 'd': size, 'levels': levels, 'material': mat, 'belfry': belfry, 'seed': len(self.defs) + 1}
        if roof:
            d['roof'] = roof
        self.defs.append(d)

    def weather(self, seed, amount):
        super().weather(seed=seed, amount=amount)
        for d in self.defs:
            d['weather'] = amount


class Layout:
    """Where everything is: the town's cells, its street and square, the buildings, the pieces, the trees, the people and the routes they walk."""

    def __init__(self, seed=SEED):
        rng = random.Random(seed)
        self.rng = rng
        back_wob, front_wob, mid_wob = smooth_noise(rng, amp=1.3), smooth_noise(rng, amp=1.6), smooth_noise(rng, amp=0.9)
        self.cells, self.edge = set(), {}
        for d in range(-SPAN, SPAN + 1):
            t = abs(d) / SPAN
            shrink = 1 - math.sqrt(max(0.0, 1 - t ** 2.2))                     # 0 in the middle, 1 at the ends: the ends are rounded
            back = BACK + round(shrink * 4 + back_wob(d))
            front = FRONT - round(shrink * 4.5 + front_wob(d) + 0.6)
            if front - back < 2:
                continue
            for s in range(back, front + 1):
                if (s + d) % 2 == 0:
                    self.cells.add(cell(s, d))
            self.edge[d] = (back, front)
        # the street: two rows following the middle of the town, never stepping more than one row from one column to the next
        self.street, prev = set(), None
        for d in sorted(self.edge):
            b, f = self.edge[d]
            m = round((b + f) / 2 + mid_wob(d) * 0.6)
            if prev is not None:
                m = max(prev - 1, min(prev + 1, m))
            prev = m
            for s in (m, m + 1):
                if b < s <= f and (s + d) % 2 == 0:
                    self.street.add(cell(s, d))
            self.edge[d] = (b, f, m)
        self.square = {cell(s, d) for d in range(-3, 4) for s in range(self.edge[d][2], self.edge[d][2] + 3) if (s + d) % 2 == 0 and cell(s, d) in self.cells}
        self.paved = self.street | self.square
        self.taken = set(self.paved)
        self.pieces = []          # {'piece', 'cell', 'size', ...}
        self.trees = []           # {'tree', 'cell'}
        self.buildings = RecordingTown()
        self.smoke = []           # chimney tops (x, y, level)
        self.folk = []            # {'base', 'facing', 'flip', 'path'}
        self._houses()
        self._front_houses()
        self._market()
        self._greenery()
        self._people()

    # what may go where
    def free(self, cells):
        return all(c in self.cells and c not in self.taken for c in cells)

    def foot(self, at, size):
        return [(at[0] + i, at[1] + j) for i in range(size[0]) for j in range(size[1])]

    def place(self, piece, at, size=(1, 1), **extra):
        cells = self.foot(at, size)
        if not self.free(cells):
            return False
        self.taken.update(cells)
        self.pieces.append(dict(piece=piece, cell=list(at), size=list(size), **extra))
        return True

    def _houses(self):
        """Along the back: the chapel and its tower in the middle, then houses outwards to each end, each a random size and style, set back or forward a row, an alley now and then."""
        rng, t = self.rng, self.buildings

        def back_of(d):
            return self.edge[d][0] if d in self.edge else None

        def try_house(d0, w, l, set_forward):
            s0 = back_of(d0)
            if s0 is None:
                return None
            s0 += set_forward + ((s0 + set_forward + d0) % 2)
            x0, y0 = cell(s0, d0)
            cells = self.foot((x0, y0), (w, l))
            return (x0, y0) if self.free(cells) else None

        cx, cy = None, None
        for fwd in (0, 1, 2):                                                    # the chapel: a stone hall, its bell tower beside it
            at = try_house(-2, 3, 2, fwd)
            if at and self.free(self.foot((at[0] + 3, at[1]), (1, 1))):
                cx, cy = at
                break
        if cx is not None:
            t.house(cx, cy, 3, 2, 2, 'stone', 'slate', 'x', door=1)
            t.tower(cx + 3, cy, 1, 6, belfry=2)
            self.taken.update(self.foot((cx, cy), (4, 2)))
        for direction in (-1, 1):
            d = -5 if direction < 0 else 4
            while -SPAN + 1 <= d <= SPAN - 1:
                w, l = rng.choice([(2, 2), (3, 2), (2, 2), (2, 3)])
                d0 = d if direction > 0 else d - (w - 1)
                at = None
                for fwd in rng.sample([0, 1], 2):
                    at = try_house(d0, w, l, fwd)
                    if at:
                        break
                if not at:
                    d += direction
                    continue
                floors = rng.choice([1, 2, 2])
                mat = rng.choice(['timber', 'timber', 'stone'])
                roof = rng.choice(['tile', 'tile', 'slate']) if mat == 'timber' else rng.choice(['slate', 'teal', 'tile'])
                ridge = 'x' if l == 2 else 'y'
                t.house(at[0], at[1], w, l, floors, mat, roof, ridge, door=rng.randrange(max(1, (w if ridge == 'x' else l) - 1)), brace=(mat == 'timber' and floors == 2))
                self.taken.update(self.foot(at, (w, l)))
                if floors == 2 and rng.random() < 0.8:
                    t.put(at[0] + 1, at[1], 2 * floors, 'chimney-ne')
                    self.smoke.append((at[0] + 1, at[1], 2 * floors + 1))
                gap = 1 if rng.random() < 0.35 else 0                         # an alley
                d += direction * ((w + l - 1) + gap) if direction > 0 else direction * ((w + l - 1) + gap)
        t.weather(seed=self.rng.randrange(1000), amount=0.3)

    def _front_houses(self):
        """In front of the street, away from the square: smaller houses facing it, so towards the ends the street runs between two rows of buildings."""
        rng, t = self.rng, self.buildings
        for side in (-1, 1):
            d = 7 * side
            while -SPAN + 1 <= d <= SPAN - 1:
                if d not in self.edge or rng.random() < 0.3:
                    d += side
                    continue
                m = self.edge[d][2]
                w, l = rng.choice([(2, 2), (2, 2), (3, 2)])
                d0 = d if side > 0 else d - (w - 1)
                s0 = m + 2 + ((m + 2 + d0) % 2)
                at = cell(s0, d0)
                if not self.free(self.foot(at, (w, l))):
                    d += side
                    continue
                mat = rng.choice(['timber', 'stone'])
                t.house(at[0], at[1], w, l, 1, mat, rng.choice(['tile', 'slate']) if mat == 'timber' else rng.choice(['slate', 'teal']), 'x', door=0)
                self.taken.update(self.foot(at, (w, l)))
                d += side * (w + l)

    def _market(self):
        """The well in the square; stalls along its front; the goods of a market round it; lamps, bunting and a signpost along the street."""
        rng = self.rng
        mid = [c for c in sorted(self.square) if c[0] - c[1] == 0]
        if mid:
            well = mid[len(mid) // 2]
            self.taken.discard(well)
            self.place('town-well', well)
        # lamps and a signpost first, before the stalls and goods take the street's edges: a lamp every few columns on the cell just off the street, either side, nudged a column if need be
        def beside_street(name, d):
            for dd in (0, 1, -1, 2, -2):
                if d + dd not in self.edge:
                    continue
                m = self.edge[d + dd][2]
                for s in (m - 1, m + 2, m - 2, m + 3):
                    if (s + d + dd) % 2 == 0 and self.place(name, cell(s, d + dd)):
                        return True
            return False
        for d in range(-SPAN + 2, SPAN - 1, 5):
            beside_street('town-lamp', d)
        beside_street('town-signpost', min(self.edge) + 2)
        front_of_square = sorted({cell(self.edge[d][2] + 3, d) for d in range(-5, 6) if (self.edge[d][2] + 3 + d) % 2 == 0})
        stalls = ['low-stall-1x1', 'low-stall-1x1-cool', 'low-stall-2x1', 'low-stall-1x1']
        for c in front_of_square:
            name = stalls[len([p for p in self.pieces if 'stall' in p['piece']]) % len(stalls)]
            size = (2, 1) if name.endswith('2x1') else (1, 1)
            self.place(name, c, size)
        goods = [('low-crates-1x1-h1', (1, 1)), ('low-hay-1x1-h1', (1, 1)), ('low-cart-hay', (1, 1)), ('low-cart-crates', (1, 1)), ('town-barrels', (1, 1)),
                 ('low-crates-1x1-h2', (1, 1)), ('low-wagon-2x1-hay', (2, 1)), ('town-barrels', (1, 1))]
        near = [c for c in sorted(self.cells - self.taken) if any((c[0] + dx, c[1] + dy) in self.paved for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        rng.shuffle(near)
        for name, size in goods:
            for c in list(near):
                if self.place(name, c, size):
                    near.remove(c)
                    break
        # lamps on the street's edge, every few columns; bunting across from the square; a signpost at the west end
        for d0, name, size in ((-9, 'town-bunting-x', (2, 1)), (7, 'town-bunting-y', (1, 2)), (-4, 'town-bunting-y', (1, 2)), (11, 'town-bunting-x', (2, 1))):
            done = False
            for dd in (0, 1, -1, 2, -2, 3, -3):                                  # bunting on the street's edges, across from each other, wherever two free cells are
                d = d0 + dd
                if d not in self.edge or done:
                    continue
                m = self.edge[d][2]
                for s in (m - 1, m + 2, m - 2, m + 3):
                    if (s + d) % 2 == 0 and self.place(name, cell(s, d), size):
                        done = True
                        break
        for k in range(3):
            for c in list(near):
                if self.place('town-bench-x' if k % 2 == 0 else 'town-bench-y', c):
                    near.remove(c)
                    break

    def _greenery(self):
        rng = self.rng
        grass = [c for c in sorted(self.cells - self.taken)]
        rng.shuffle(grass)
        trees = ['tree-broad-oak', 'tree-small-pine', 'tree-small-pine', 'bush-berry-bush', 'bush-hedge', 'tree-broad-oak', 'tree-small-pine', 'bush-berry-bush', 'tree-small-pine']
        for name in trees:
            for c in list(grass):
                s = c[0] + c[1]
                if s >= max(self.edge[c[0] - c[1]][2] + 2, 0) or abs(c[0] - c[1]) > SPAN - 4:      # in front of the street, or near the ends, so nothing tall hides the houses
                    if self.free([c]):
                        self.taken.add(c)
                        self.trees.append(dict(tree=name, cell=list(c)))
                        grass.remove(c)
                        break
        for k, c in enumerate(grass[:9]):
            self.place('town-flowers-a' if k % 2 == 0 else 'town-flowers-b', c)

    def _people(self):
        """Each person stands somewhere on the street and walks a loop along it: there and back between two points, by the shortest way over paved, free cells."""
        rng = self.rng
        walk = sorted(c for c in self.paved if c not in self.taken or c in self.street)
        walk = [c for c in walk if not any(c in self.foot(p['cell'], p['size']) for p in self.pieces)]
        walkable = set(walk)
        starts = list(walk)
        rng.shuffle(starts)
        used = set()
        for base, facing in FOLK:
            if not (SPRITES / base / f'{base}-charging{facing}.png').exists():
                continue
            start = next((c for c in starts if c not in used), None)
            if start is None:
                break
            used.add(start)
            goal = rng.choice(walk)
            path = route(walkable, start, goal) or [start]
            self.folk.append(dict(base=base, facing=facing, flip=rng.random() < 0.5, path=[list(c) for c in path]))

    def to_json(self):
        xs = [c[0] for c in self.cells]
        ys = [c[1] for c in self.cells]
        w, h = max(xs) + 1, max(ys) + 1
        rows = [''.join('1' if (x, y) in self.cells else '.' for x in range(w)) for y in range(h)]
        surfaces = [''.join('s' if (x, y) in self.paved else ('g' if (x, y) in self.cells else '.') for x in range(w)) for y in range(h)]
        return {
            'about': 'The Town for the game: one level of ground (rows[y][x]: 1 = a ground cell at height 1, . = none), its surface (surfaces[y][x]: s = cobbles, g = grass), the buildings '
                     '(buildings: the game\'s own definitions, x and z its cells, for BuildingPieces; kit_pieces: the same buildings as kit pieces [x, y, level, id] (buildings.json), chimneys included), the pieces (low structures, destructibles and the town-* pieces in this folder; cell = the footprint\'s back corner), trees (trees.json), '
                     'chimney tops for town-smoke ([x, y, level]: anchor the smoke on the middle of that cell, level * 16 pixels up), and the people: a base, the facing its standing sprite uses, '
                     'and a route of cells to walk there and back along. See README.md.',
            'size': [w, h], 'rows': rows, 'surfaces': surfaces,
            'buildings': self.buildings.defs,
            'kit_pieces': [list(p) for p in sorted(self.buildings.pieces, key=lambda p: (p[0] + p[1], p[2]))],
            'pieces': self.pieces, 'trees': self.trees, 'smoke': [list(s) for s in self.smoke], 'people': self.folk,
            'picture': {'file': 'town-view.png', 'size': [W, H]},
        }


def route(walkable, a, b):
    """The shortest way from a to b over the walkable cells (4 neighbours), or None."""
    prev, q = {a: None}, deque([a])
    while q:
        c = q.popleft()
        if c == b:
            out = []
            while c is not None:
                out.append(c)
                c = prev[c]
            return out[::-1]
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (c[0] + dx, c[1] + dy)
            if n in walkable and n not in prev:
                prev[n] = c
                q.append(n)
    return None


# --- the new pieces -------------------------------------------------------------------------------
def striped(a, b):
    ramps = {r: [(0.6, r), (0.35, p3.tint(r, 1)), (-9, p3.tint(r, 2))] for r in (a, b)}

    def painter(s, n, P):
        x, y, z = P
        stripe = a if int(math.floor((x - y) * p3.LEVEL / 3)) % 2 == 0 else b
        return p3.ramp_of(ramps[stripe], p3.lum_of(n))
    return painter


FLAME = [('d', 'b'), ('t', 'd'), ('d', 'b'), ('b', 'a')]                     # the lamp's flame, frame by frame: lit, flaring, lit, dimming
p3.MATERIALS.update({'water': p3.paint_plain(p3.WATER), 'board': p3.paint_wood})
for k, (a, b) in enumerate(FLAME):
    p3.MATERIALS[f'flame{k}'] = p3.paint_plain([(0.4, a), (-9, b)])


def scene_rows(solids, fx=1, fy=1, zmax=1.4, marks=None):
    sc = p3.Scene(fx, fy, zmax)
    sc.draw(solids)
    if marks:
        marks(sc)
    return sc.finish(), sc.anchor, (sc.w, sc.h)


def well_frames():
    rows, anchor, size = scene_rows([p3.prism(0.5, 0.5, 0.34, 8, 0, 0.36, 'stone', seed=2), p3.prism(0.5, 0.5, 0.25, 8, 0.3, 0.37, 'water'),
                                     p3.box(0.17, 0.24, 0.47, 0.53, 0.36, 1.0, 'wood'), p3.box(0.76, 0.83, 0.47, 0.53, 0.36, 1.0, 'wood'),
                                     p3.box(0.17, 0.83, 0.47, 0.53, 0.94, 1.0, 'wood'), p3.pyramid(0.5, 0.5, 0.44, 1.0, 0.36, 'red')])
    return [rows], anchor, size


def lamp_frames():
    frames = []
    for k in range(4):
        rows, anchor, size = scene_rows([p3.box(0.46, 0.54, 0.46, 0.54, 0, 1.15, 'iron'), p3.box(0.4, 0.6, 0.4, 0.6, 1.15, 1.36, f'flame{k}'),
                                         p3.box(0.37, 0.63, 0.37, 0.63, 1.36, 1.42, 'iron'), p3.box(0.42, 0.58, 0.42, 0.58, 0, 0.12, 'iron')], zmax=1.5)
        frames.append(rows)
    return frames, anchor, size


def bench_frames(axis):
    if axis == 'x':
        parts = [p3.box(0.15, 0.85, 0.4, 0.62, 0.22, 0.3, 'wood', seed=1, grain='x'), p3.box(0.15, 0.85, 0.36, 0.42, 0.3, 0.6, 'wood', seed=2),
                 p3.box(0.18, 0.26, 0.42, 0.6, 0, 0.22, 'wood'), p3.box(0.74, 0.82, 0.42, 0.6, 0, 0.22, 'wood')]
    else:
        parts = [p3.box(0.4, 0.62, 0.15, 0.85, 0.22, 0.3, 'wood', seed=1, grain='y'), p3.box(0.36, 0.42, 0.15, 0.85, 0.3, 0.6, 'wood', seed=2),
                 p3.box(0.42, 0.6, 0.18, 0.26, 0, 0.22, 'wood'), p3.box(0.42, 0.6, 0.74, 0.82, 0, 0.22, 'wood')]
    rows, anchor, size = scene_rows(parts, zmax=1.0)
    return [rows], anchor, size


def signpost_frames():
    rows, anchor, size = scene_rows([p3.box(0.45, 0.55, 0.45, 0.55, 0, 1.25, 'wood', seed=3), p3.box(0.5, 0.95, 0.46, 0.54, 0.9, 1.08, 'crate', seed=4),
                                     p3.box(0.46, 0.54, 0.05, 0.5, 0.62, 0.8, 'crate', seed=5)], zmax=1.4)
    return [rows], anchor, size


def flower_frames(variant):
    """A bed of flowers flat on the ground: a darker patch of leaves with flowers dotted over it."""
    colours = 'jdtv' if variant == 'a' else 'cdyt'

    def marks(sc):
        rng = random.Random(41 if variant == 'a' else 43)
        cx, cy = sc.project(0.5, 0.5)
        sc.ellipse(cx, cy, 11, 5, 'B', ring=False, under=True)
        sc.ellipse(cx, cy, 9, 4, 'A', ring=False)
        for k in range(14):
            a, r = rng.uniform(0, 2 * math.pi), rng.uniform(0, 1) ** 0.5
            x, y = cx + math.cos(a) * r * 9, cy + math.sin(a) * r * 4
            sc.pixel(x, y, colours[k % 4])
            sc.pixel(x, y - 1, colours[k % 4]) if k % 3 == 0 else None
    rows, anchor, size = scene_rows([], zmax=0.4, marks=marks)
    return [rows], anchor, size


def bunting_frames(axis):
    """Two poles a footprint apart with a string of flags between them; the string sags and swings a pixel from frame to frame."""
    fx, fy = (2, 1) if axis == 'x' else (1, 2)
    if axis == 'x':
        a, b = (0.3, 0.5), (1.7, 0.5)
    else:
        a, b = (0.5, 0.3), (0.5, 1.7)
    frames = []
    for k in range(4):
        def marks(sc, k=k):
            (x0, y0), (x1, y1) = sc.project(a[0], a[1], 1.5), sc.project(b[0], b[1], 1.5)
            n = int(math.hypot(x1 - x0, y1 - y0))
            sway = (0, 1, 2, 1)[k]
            pts = [(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n + (6 + sway) * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]
            for x, y in pts:
                sc.pixel(x, y, 'k')
            for j, (x, y) in enumerate(pts[3:-2:4]):
                c = 'Edzn'[j % 4]
                lean = (k + j) % 2
                for dy in range(1, 4):
                    for dx in range(-(3 - dy) // 2 - 1 + lean * (dy == 3), (3 - dy) // 2 + 1):
                        sc.pixel(x + dx, y + dy, c)
        parts = [p3.box(a[0] - 0.05, a[0] + 0.05, a[1] - 0.05, a[1] + 0.05, 0, 1.6, 'wood', seed=6), p3.box(b[0] - 0.05, b[0] + 0.05, b[1] - 0.05, b[1] + 0.05, 0, 1.6, 'wood', seed=7)]
        rows, anchor, size = scene_rows(parts, fx, fy, zmax=1.8, marks=marks)
        frames.append(rows)
    return frames, anchor, size


def barrels_frames():
    """Two barrels side by side and a third on top, plain (the destructibles' barrel stack is not one the game takes)."""
    rows, anchor, size = scene_rows([p3.prism(0.32, 0.36, 0.17, 8, 0, 0.48, 'wood', seed=1), p3.prism(0.66, 0.62, 0.17, 8, 0, 0.48, 'wood', seed=2),
                                     p3.prism(0.48, 0.48, 0.16, 8, 0.48, 0.92, 'wood', seed=3)], zmax=1.1)
    return [rows], anchor, size


SMOKE_W, SMOKE_H = 16, 40


def smoke_frames():
    """Puffs rising from the bottom middle and drifting right as they go, growing and thinning, eight frames that loop; anchored at the chimney's top (the bottom middle)."""
    frames = []
    for k in range(8):
        g = [['.'] * SMOKE_W for _ in range(SMOKE_H)]
        for p in range(4):
            t = ((k / 8) + p / 4) % 1.0                                   # how far up this puff is, 0 to 1
            cx = 6 + t * 6 + math.sin(t * 6 + p) * 0.8
            cy = SMOKE_H - 3 - t * (SMOKE_H - 8)
            r = 1.2 + t * 2.6
            if t > 0.92:
                continue
            for y in range(SMOKE_H):
                for x in range(SMOKE_W):
                    dd = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                    if dd <= r:
                        lit = (x + 0.5 - cx) + (y + 0.5 - cy) < 0
                        g[y][x] = ('t' if lit else 'C') if t < 0.55 else ('C' if lit else 'p')
        frames.append([''.join(r) for r in g])
    return frames, (SMOKE_W // 2, SMOKE_H - 1), (SMOKE_W, SMOKE_H)


NEW_PIECES = {
    # id: (frames maker, footprint, fps, what it is to a unit)
    'town-well': (well_frames, (1, 1), 0, {'blocks': True}),
    'town-lamp': (lamp_frames, (1, 1), 6, {'blocks': True, 'light': True}),
    'town-bench-x': (lambda: bench_frames('x'), (1, 1), 0, {'blocks': False, 'cover_levels': 0.5}),
    'town-bench-y': (lambda: bench_frames('y'), (1, 1), 0, {'blocks': False, 'cover_levels': 0.5}),
    'town-signpost': (signpost_frames, (1, 1), 0, {'blocks': True}),
    'town-barrels': (barrels_frames, (1, 1), 0, {'blocks': True, 'cover_levels': 1.0}),
    'town-flowers-a': (lambda: flower_frames('a'), (1, 1), 0, {'walkable': True, 'flat': True}),
    'town-flowers-b': (lambda: flower_frames('b'), (1, 1), 0, {'walkable': True, 'flat': True}),
    'town-bunting-x': (lambda: bunting_frames('x'), (2, 1), 4, {'blocks': False}),
    'town-bunting-y': (lambda: bunting_frames('y'), (1, 2), 4, {'blocks': False}),
    'town-smoke': (smoke_frames, None, 6, {'decoration': True}),
}
LABELS = {'town-well': 'Well', 'town-lamp': 'Street lamp (flickering)', 'town-bench-x': 'Bench along x', 'town-bench-y': 'Bench along y', 'town-signpost': 'Signpost', 'town-barrels': 'Barrels',
          'town-flowers-a': 'Flower bed (pink and yellow)', 'town-flowers-b': 'Flower bed (red and yellow)', 'town-bunting-x': 'Bunting on poles along x (swaying)',
          'town-bunting-y': 'Bunting on poles along y (swaying)', 'town-smoke': 'Chimney smoke'}
_MADE = {}


def made(pid):
    if pid not in _MADE:
        _MADE[pid] = NEW_PIECES[pid][0]()
    return _MADE[pid]


# --- the picture -----------------------------------------------------------------------------------
def rows_image(rows):
    from PIL import Image
    im = Image.new('RGBA', (len(rows[0]), len(rows)), (0, 0, 0, 0))
    for y, line in enumerate(rows):
        for x, c in enumerate(line):
            if c != '.':
                im.putpixel((x, y), RGB[c] + (255,))
    return im


def data_assets():
    """The assets the town is made of that other families draw: the low structures, the ground tiles and the trees, from the build cache (so a build never reads its own output)."""
    import buildcache
    return {a['id']: a for name in ('low-structures', 'ground', 'trees') for a in buildcache.assets_of(name)}


def piece_image(pid, assets):
    """The first frame of a piece and its anchor: a new town-* piece from here, any other from assets/data.js."""
    if pid in NEW_PIECES:
        frames, anchor, _ = made(pid)
        return rows_image(frames[0]), anchor
    a = assets[pid]
    return rows_image(a['frames'][0]), (a['anchor']['x'], a['anchor']['y'])


def tree_image(name, assets):
    a = assets[name]
    return rows_image(a['frames'][0]), (a['anchor']['x'], a['anchor']['y'])


def person_image(base, facing, flip):
    from PIL import Image, ImageOps
    im = Image.open(SPRITES / base / f'{base}-charging{facing}.png').convert('RGBA').crop((0, 0, 32, 32))
    return (ImageOps.mirror(im) if flip else im), (16, 27)


def base_of_earth(ground_img, rng):
    """Under the ground, a base of earth with a soft, uneven bottom: it fills the zigzag of the ground blocks' lower edge and runs a little further down, in bands of clay, lit on the right."""
    from PIL import Image
    w, h = ground_img.size
    alpha = ground_img.getchannel('A')
    low = {}
    for x in range(w):
        col = [y for y in range(h) if alpha.getpixel((x, y))]
        if col:
            low[x] = max(col)
    xs = sorted(low)
    x0, x1 = xs[0], xs[-1]
    wob = smooth_noise(rng, n=4, amp=4.0)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    mid = (x0 + x1) / 2
    for x in xs:
        reach = max(low.get(x + dx, 0) for dx in range(-18, 19))           # the deepest the ground gets near here: the bottoms of the zigzag
        end = min(x - x0, x1 - x) / 40.0                                   # thinner at the two ends
        bottom = int(reach + (7 + wob(x / 9.0)) * min(1.0, end))
        for y in range(low[x] + 1, bottom + 1):
            band = ((y // 4) + (1 if p3.noise(x // 9, y // 4, 3) < 0.25 else 0)) % 3
            lit = x > mid + (p3.noise(y // 6, 1, 5) - 0.5) * 30
            c = (('a', 'e', 'a') if lit else ('e', 'f', 'e'))[band]
            if y > bottom - 2:
                c = 'f' if lit else 'g'
            out.putpixel((x, y), RGB[c] + (255,))
    o = out.copy()                                                          # an outline under it and at its sides
    a2 = out.getchannel('A')
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if not a2.getpixel((x, y)) and not alpha.getpixel((x, y)) and any(a2.getpixel((x + dx, y + dy)) for dx, dy in ((0, -1), (1, 0), (-1, 0))):
                o.putpixel((x, y), RGB['O'] + (255,))
    for k in range(7):                                                      # roots trailing off it
        x = int(x0 + (k + 0.6) / 7 * (x1 - x0))
        if x not in low:
            continue
        col = [y for y in range(h) if o.getchannel('A').getpixel((x, y))]
        y0 = max(col) - 2
        for y in range(y0, y0 + 4 + int(p3.noise(k, 2, 7) * 7)):
            xx = x + int(math.sin(y * 0.6 + k) * 1.2)
            o.putpixel((xx, y), RGB['g' if (y - y0) < 4 else 'f'] + (255,))
    return o


class Picture:
    def __init__(self):
        self.items = []

    def add(self, key, left, top, im):
        self.items.append((key, len(self.items), int(left), int(top), im))

    def at(self, X, Y, im, anchor, key, Z=0.0):
        sx, sy = to_screen(X, Y, Z)
        self.add(key, sx - anchor[0], sy - anchor[1], im)

    def render(self, size=(1100, 560)):
        from PIL import Image
        img = Image.new('RGBA', size, (0, 0, 0, 0))
        for _, _, left, top, im in sorted(self.items, key=lambda t: t[:2]):
            img.alpha_composite(im, (left, top))
        return img


def build(layout=None):
    """The 512 x 256 picture of the layout."""
    from PIL import Image
    layout = layout or Layout()
    assets = data_assets()
    frames = {i: a['frames'][0] for i, a in assets.items() if i in (GRASS, COBBLE)}
    ground, pic = Picture(), Picture()
    for x, y in sorted(layout.cells, key=lambda c: (c[0] + c[1], c[0])):
        ground.add((x + y, 0), OX + 16 * (x - y) - 16, OY + 8 * (x + y), rows_image(frames[COBBLE if (x, y) in layout.paved else GRASS]))
    by_id = {}
    for piece in mbd.KIT:
        for orient in mbd.ORIENTS:
            by_id[mbd.piece_id(piece, orient)[len('bld-'):]] = (piece, orient)
    cache = {}
    for x, y, k, pid in layout.buildings.pieces:
        piece, orient = by_id[pid]
        if pid not in cache:
            rows, levels = mbd.piece_rows(piece, orient)
            cache[pid] = (rows_image(rows), levels)
        im, levels = cache[pid]
        pic.add((x + y, k, 0), OX + 16 * (x - y) - 16, OY + 8 * (x + y) - 16 * (k + levels), im)
    for p in layout.pieces:
        (cx, cy), (fx, fy) = p['cell'], p['size']
        im, anchor = piece_image(p['piece'], assets)
        flat = NEW_PIECES.get(p['piece'], (None, None, None, {}))[3].get('flat')
        pic.at(cx + fx / 2, cy + fy / 2, im, anchor, (cx + cy + fx + fy - 2, -0.5 if flat else 0.5, 1))
    for t in layout.trees:
        cx, cy = t['cell']
        im, anchor = tree_image(t['tree'], assets)
        pic.at(cx + 0.5, cy + 0.5, im, anchor, (cx + cy, 0.5, 1))
    for f in layout.folk:
        cx, cy = f['path'][0]
        im, anchor = person_image(f['base'], f['facing'], f['flip'])
        pic.at(cx + 0.5, cy + 0.5, im, anchor, (cx + cy, 0.6, 2))
    smoke_frames_, smoke_anchor, _ = made('town-smoke')
    for k, (x, y, lv) in enumerate(layout.smoke):
        pic.at(x + 0.5, y + 0.5, rows_image(smoke_frames_[(k * 3) % 8]), smoke_anchor, (x + y + 50, 9, 0), Z=lv)
    ground_img = ground.render()
    img = Image.new('RGBA', ground_img.size, (0, 0, 0, 0))
    img.alpha_composite(base_of_earth(ground_img, random.Random(SEED + 1)))
    img.alpha_composite(ground_img)
    img.alpha_composite(pic.render())
    town = img.crop(img.getbbox())
    if town.width > W or town.height > H:
        print(f'the town is {town.width} x {town.height}, larger than {W} x {H}', file=sys.stderr)
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    out.alpha_composite(town, ((W - town.width) // 2, (H - town.height) // 2))
    return out, town.size


# --- the package --------------------------------------------------------------------------------
def sheet_image(frames):
    from PIL import Image
    ims = [rows_image(f) for f in frames]
    sheet = Image.new('RGBA', (ims[0].width * len(ims), ims[0].height), (0, 0, 0, 0))
    for k, im in enumerate(ims):
        sheet.alpha_composite(im, (k * im.width, 0))
    return sheet


FOLDER = 'town'
CATEGORY = 'Town'
BACK_ROLE = {v: k for k, v in RGB.items()}


def image_rows(im):
    """An RGBA picture back to rows of palette roles (every pixel of it is a role or empty)."""
    return [''.join('.' if im.getpixel((x, y))[3] == 0 else BACK_ROLE[im.getpixel((x, y))[:3]] for x in range(im.width)) for y in range(im.height)]


def build_assets():
    """The new pieces (category Town, each anchored at the middle of its footprint on the ground; town-smoke at the chimney top) and the picture, `town-view` (512 x 256, placed nowhere)."""
    from assetkit import family
    out = []
    for pid, (_, fp, fps, attrs) in NEW_PIECES.items():
        frames, anchor, size = made(pid)
        make = family(CATEGORY, size[0], size[1], anchor, place='ground' if fp else 'none', folder=FOLDER)
        extra = dict(attrs)
        if fp:
            extra['footprint'] = {'size': list(fp), 'cells': [[i, j] for i in range(fp[0]) for j in range(fp[1])]}
        out.append(make(pid, LABELS[pid], 'animation' if len(frames) > 1 else 'still', frames, fps=fps, cols=len(frames), rows=1, **extra))
    make = family(CATEGORY, W, H, (W // 2, H // 2), place='none', folder=FOLDER)
    out.append(make('town-view', 'The Town (the picture shown when the party visits it)', 'still', [image_rows(build()[0])]))
    return out


def write_package(folder):
    """Beside the sheets (make_assets.py writes those): town-pieces.json (the new pieces' numbers), town.json (the layout, for building the town live) and README.md."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    info = {}
    for pid, (_, fp, fps, attrs) in NEW_PIECES.items():
        frames, anchor, size = made(pid)
        info[pid] = dict(label=LABELS[pid], file=f'{pid}.png', cell=list(size), frames=len(frames), fps=fps, anchor=list(anchor),
                         footprint=list(fp) if fp else None, **attrs)
    (folder / 'town-pieces.json').write_text(json.dumps({'about': 'The new town pieces in this folder: cell, frames (side by side), fps, anchor (the middle of the footprint on the ground; '
                                                                 'town-smoke: the chimney top) and what each is to a unit. See README.md.', 'pieces': info}, indent=1))
    (folder / 'town.json').write_text(json.dumps(Layout().to_json(), indent=1))
    (folder / 'README.md').write_text(README)
    return folder


def write_preview_package(folder):
    """Everything in one folder without the asset build: the sheets, the picture and the package (for a look before wiring anything)."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for a in build_assets():
        sheet_image(a['frames']).save(folder / f"{a['id']}.png")
    return write_package(folder)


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
    rows = []
    for pid in NEW_PIECES:
        frames, anchor, size = made(pid)
        rows.append((pid, [rows_image(f) for f in frames]))
    wmax = max(sum(im.width * scale + 6 for im in ims) for _, ims in rows) + 170
    hsum = sum(max(im.height for im in ims) * scale + 10 for _, ims in rows) + 10
    sheet = Image.new('RGBA', (wmax, hsum), (60, 64, 74, 255))
    d = ImageDraw.Draw(sheet)
    y = 6
    for pid, ims in rows:
        d.text((6, y + 6), pid, fill=(230, 220, 200, 255))
        x = 170
        for im in ims:
            sheet.alpha_composite(im.resize((im.width * scale, im.height * scale), Image.NEAREST), (x, y))
            x += im.width * scale + 6
        y += max(im.height for im in ims) * scale + 10
    sheet.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--preview', type=Path)
    parser.add_argument('--png', type=Path, help='the 512 x 256 picture alone')
    parser.add_argument('--package', type=Path, help='a folder for the new pieces, town.json and the picture')
    parser.add_argument('--pieces', type=Path, help='the new pieces enlarged')
    args = parser.parse_args()
    if args.preview:
        args.preview.parent.mkdir(parents=True, exist_ok=True)
        print('the town is', preview(args.preview))
    if args.png:
        build()[0].save(args.png)
    if args.package:
        print('package ->', write_preview_package(args.package))
    if args.pieces:
        preview_pieces(args.pieces)


README = '''# The Town

The Town the party visits, made by `tools/make_town.py` in pixel-creator. It comes in two forms, built from one layout so they match:

- **`town-view.png`**: a 512 x 256 picture (twice as wide as tall, transparent background), the bazaar's companion. Use it wherever a still is enough (a menu, a loading card, the map pin's hover).
- **`town.json`**: the same town as data, for building it **live** in the game, with the townsfolk walking about.

The new pieces the live town needs, which the game did not have, are here as sheets. Everything else it uses is art the game already syncs: the building kit (its chimneys included: `chimney-ne` on `bld-extras`), the low structures, the trees, the ground and the characters.

## The new pieces

Each piece is drawn in the low structures' format (see `low-structures/README.md`): the ground's projection, one picture covering the footprint, **anchored at the middle of the footprint on the ground**. Sheets are frames side by side. `town-pieces.json` has every number.

| File | Footprint | Frames | What it is to a unit |
|---|---|---|---|
| `town-well.png` | 1 x 1 | 1 | blocks |
| `town-lamp.png` | 1 x 1 | 4 at 6 fps, looping (the flame flickers) | blocks, gives light |
| `town-bench-x.png`, `town-bench-y.png` | 1 x 1 | 1 | half-height cover |
| `town-signpost.png` | 1 x 1 | 1 | blocks |
| `town-barrels.png` | 1 x 1 | 1 | blocks, full-height cover |
| `town-flowers-a.png`, `town-flowers-b.png` | 1 x 1 | 1 | flat: walk over it, draw it with the ground |
| `town-bunting-x.png` (2 x 1), `town-bunting-y.png` (1 x 2) | 2 cells | 4 at 4 fps, looping (the flags sway) | the poles block; the cells between them do not |
| `town-smoke.png` | none (16 x 40) | 8 at 6 fps, looping | decoration: anchor its bottom middle on a chimney's top |

## What `town.json` holds

The town's cells are `(x, z)` in the game's terms (pixel-creator calls the second one `y`).

| Key | What it is |
|---|---|
| `size` | `[width, depth]` of the grid in cells |
| `rows` | `rows[z][x]`: `1` is a ground cell at height 1, `.` is no ground. The town is one level; its shape is irregular, so many cells are `.` |
| `surfaces` | `surfaces[z][x]`: `s` is cobbles (the street and the square), `g` is grass |
| `buildings` | the game's own building definitions, the ones `BuildingPieces.generate` reads: `{kind, x, z, w, d, storeys` or `levels, material, roof, ridge, door, door_at, brace, belfry, weather, seed}` |
| `kit_pieces` | the same buildings already laid out as kit pieces `[x, z, level, id]`, **chimneys included** (the definitions have no chimneys) |
| `pieces` | `{piece, cell, size}`: a low structure (`low-*`) or a new `town-*` piece. `cell` is the footprint's back corner (smallest x and z) |
| `trees` | `{tree, cell}`: an id from `trees.json` |
| `smoke` | `[x, z, level]`: a chimney top. Put `town-smoke`'s anchor on the middle of that cell, `level` levels up |
| `people` | `{base, facing, flip, path}`: a character set, the sprite it stands in, whether to mirror it, and a route of cells to walk, there and back |

## Making it live in the game

This works with what the game already has: `BattleGrid`, `BuildingRenderer`, `PieceKit`, `UnitSpriteSet`, `GridPathfinder` and `ArtScale`. It needs one new scene and no new rendering system.

### 1. How the files get to the game

The game's sync brings this folder across: the `town-*.png` sheets and `town-view.png` go to `assets/sprites/town/` (`tools/game_export.py`, `EXPORT`), and `town.json` and `town-pieces.json` beside them (`raw_files`). Run `python3 tools/sync_sprites.py` in the game after this repo's commit is in; the sync reads a commit, not the working tree.

### 2. The ground

Build a `BattleGrid` the way the battle maps do: one `GridTile` per `1` in `rows`, at height 1, with the surface from `surfaces` (`s` is the cobble/stone surface the market map uses, `g` is grass). Cells marked `.` have no tile. The shape is irregular, so the grid is sparse, which `BattleGrid` already handles (`has_cell`). Then let the usual ground builder turn it into columns. The picture's earth base is the same idea as the game's `COLUMN_SKIRT`.

### 3. The buildings

Pass `town.json`'s `buildings` straight to `BuildingRenderer.render(grid, buildings, parent, time, view_turn)`. The definitions use the game's own keys, so the houses, the chapel and the bell tower come out as `BuildingPieces` lays them out, turning with the view like any other building.

**Chimneys:** the definitions don't have chimneys. Either add `chimney-ne` pieces from `kit_pieces` (the entries whose id starts with `chimney`) as extra pieces, or teach `BuildingPieces` a `chimney` key. The smoke goes on those chimneys.

### 4. The pieces and the trees

- **Low structures:** place them exactly as `MarketMap.pieces()` does, `{"piece": id, "cell": Vector2i(x, z)}`, through `PieceKit`. They keep their walkable tops and cover.
- **The `town-*` pieces:** teach `PieceKit` to read `assets/sprites/town/town-pieces.json` next to `low-structures.json`. It has the same fields: footprint, anchor, `blocks` / `walkable`.
  - The animated ones (`fps > 0`) become an `AnimatedSprite3D` instead of a `Sprite3D`: frames sliced from the sheet, looping at `fps`, `pixel_size = ArtScale.PIXEL_SIZE`, billboarded like the other props.
  - The flower beds are flat: draw them on the ground, under everything.
- **Trees:** as the battle maps place them, from `trees.json`.
- **Smoke:** an `AnimatedSprite3D` per entry in `smoke`, its bottom middle on the chimney's top (`grid.world_position(cell)` raised `level * 16` art pixels with `ArtScale.pixels_to_height`), 8 frames at 6 fps, looping. Start each one on a different frame so they don't puff in step.

### 5. The people

The townsfolk aren't combat units, so give them a small node of their own (a `Townsperson`), not a `Unit`:

1. **Sprite:** an `AnimatedSprite3D` with the frames from `UnitSpriteSet.load_set("res://assets/sprites/<base>", <base>)`, the same as units, at `ArtScale.PIXEL_SIZE`, feet on the cell (row 27 of the 32 x 32 cell is the ground).
2. **Walking:** take `path`, and tween from `grid.world_position(cell)` to the next one at about 1.5 cells a second, playing `walking` in the facing of the step. Use the same rule as `UnitMotion._turn_between`:
   - a step to +x plays `walkingSE`,
   - to -z plays `walkingNE`,
   - to -x and +z play those two mirrored (`flip_h`).
3. **Pausing:** at each end of the path, stand for 1 to 4 seconds (random) in `charging` (the standing pose), then walk back.
4. **Wandering instead (optional):** once a person reaches the end, pick a new goal among the cobbled cells and ask `GridPathfinder.path_to` for the way. Only street and square cells with no blocking piece count as walkable, so people stay on the paving and walk round the stalls.
5. **Not bumping into each other:** keep a small dictionary of the cells people are standing on or stepping into. If the next cell is taken, wait half a second and try again, or turn round. It's a town, not a battle, so walking through each other now and then is fine too.
6. **Starting:** start everyone at a random point along their path and a random time into their pause, so they don't all set off together.

### 6. The scene

A `TownScene` (`Node3D`) that:
- loads `town.json`,
- builds the grid, buildings, pieces, trees, smoke and people as above,
- sits under the battle camera's fixed angle (the 30 degree pitch `ArtScale` assumes), framed on the middle of the street,
- puts the town UI over it: the bazaar, the rest and the shops.

`TimeOfDay` lights the buildings as on the battlefield. A dusk town with the lamps lit is a nice touch, since the lamps are marked `light`.

### Checking it

- The live town at its default view should match `town-view.png`, building for building.
- People should only walk on cobbles and never through a stall, the well or a lamp.
- Every animated piece should loop without a jump: frame 1 follows the last cleanly.
'''


if __name__ == '__main__':
    main()
