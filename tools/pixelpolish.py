#!/usr/bin/env python3
"""A pixel-level cleanup pass on a rendered frame, the hand-pixeller's last touch done by rule so it survives every rebuild.

A creature opts in by setting `polish` (see creature.run): a function from (lines, action, facing, index) to lines. `standard(protect)` makes the usual one:

    nubs        a single interior pixel poking out of solid body (one filled neighbour, and that one well surrounded) becomes outline, and the outline left with nothing to outline goes;
                thin lines (tails, staffs, antennae) are left alone
    speckle     an interior pixel with no 4-neighbour of its own role (a lone fleck from the 3D shading) takes the role most of its neighbours have
                (`protect` lists roles never touched: eyes and small accents that are meant to be one pixel)

Both are deterministic (a fixed scan order, ties broken by role) and never touch the outline's coverage: every painted pixel on the edge stays outlined.
"""

N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
N8 = N4 + ((1, 1), (1, -1), (-1, 1), (-1, -1))


def _grid(lines):
    return [list(r) for r in lines]


def _at(g, x, y):
    return g[y][x] if 0 <= y < len(g) and 0 <= x < len(g[0]) else '.'


def interior(c):
    return c not in '.O'


def trim_nubs(g, protect=''):
    """A pixel sticking out on its own: an interior pixel with exactly one interior 4-neighbour and outline or nothing on its other three sides."""
    h, w = len(g), len(g[0])
    src = [r[:] for r in g]                                         # decide from the frame as drawn, so trimming one tip never makes the next pixel a tip (a tail would unravel)
    for y in range(h):
        for x in range(w):
            c = src[y][x]
            if not interior(c) or c in protect:
                continue
            filled = [(dx, dy) for dx, dy in N4 if interior(_at(src, x + dx, y + dy))]
            if len(filled) == 1 and filled[0][1] != -1:            # held only from below or the side: a spike up or out (a dangling pixel below is a foot or a drip, left alone)
                hx, hy = x + filled[0][0], y + filled[0][1]
                if sum(interior(_at(src, hx + dx, hy + dy)) for dx, dy in N4) >= 3:        # and what holds it is solid body, not the next step of a thin line (a tail, a staff, an antenna)
                    g[y][x] = 'O'
    for y in range(h):                                              # outline that no longer outlines anything
        for x in range(w):
            if g[y][x] == 'O' and not any(interior(_at(g, x + dx, y + dy)) for dx, dy in N8):
                g[y][x] = '.'
    return g


def despeckle(g, protect='', head_only=''):
    """A lone fleck: an interior pixel none of whose 4 neighbours shares its role takes the commonest interior role among its 4 neighbours (ties: the role first in sort order).
    `head_only` roles are protected only in the head (the top HEAD share of the figure's height) and cleaned below it: an eye colour the clothes also use."""
    h, w = len(g), len(g[0])
    src = [r[:] for r in g]
    rows = [y for y in range(h) if any(interior(c) for c in src[y])]
    head_end = rows[0] + HEAD * (rows[-1] - rows[0] + 1) if rows else 0
    for y in range(h):
        for x in range(w):
            c = src[y][x]
            if not interior(c) or c in protect or (c in head_only and y < head_end):
                continue
            around = [_at(src, x + dx, y + dy) for dx, dy in N4]
            if c in around:
                continue
            roles = [r for r in around if interior(r)]
            if len(roles) < 3:                                       # on the edge: its look is the silhouette's, leave it
                continue
            best = sorted(set(roles), key=lambda r: (-roles.count(r), r))[0]
            g[y][x] = best
    return g


HEAD = 0.45             # the share of a figure's height, from the top, that counts as its head for `head_only`


def standard(protect='', nubs=True, head_only=''):
    """The usual pass: trim the nubs (unless `nubs` is False: a build whose height or walk sits on a convention's limit), then clear the flecks. `protect` is a string of roles left exactly as drawn."""
    def polish(lines, action, facing, index):
        g = _grid(lines)
        if nubs:
            trim_nubs(g, protect)
        despeckle(g, protect, head_only)
        return [''.join(r) for r in g]
    return polish
