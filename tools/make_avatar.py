#!/usr/bin/env python3
"""The avatar: a profile-picture character, a white man in a brick-red hoodie with the hood up, round wire glasses, short silver hair and grey scruff.

Built the way the other people are (see humanoid.py): a 3D model of ellipsoids, rendered by creature.py in the same 32 x 32 cells, the same 14 poses and the same palette roles, so he walks, fights and
dies like every other base and can be recoloured. What he wears: a hoodie with the hood down, bunched round the back of his neck, the drawstrings hanging at his chest, a kangaroo pocket and a
ribbed hem; jeans; light trainers; round thin glasses (two rings, a bridge and arms back to the ears); and a short grey stubble over his jaw and cheeks.

    python3 tools/make_avatar.py --model previews/avatar-3d.png         look at the 3D model first
    python3 tools/make_avatar.py sprites/avatar [--preview sheet.png]
    python3 tools/make_avatar.py sprites/avatar --profile profile        also write the profile picture (square, 512 x 512: him at the lake, at the game's pixel size) into profile/
    python3 tools/extract_poses.py --merge avatar=sprites/avatar        (only once he is approved)
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from creature import mm, part, rx, rz  # noqa: E402
from humanoid import Humanoid, run  # noqa: E402

HEAD_Y = 18.6                         # the middle of the head, from BODY in humanoid.py
HEAD = (4.8, 4.6, 4.5)                # its radii
GLASS_R = 1.6                         # how big each round lens is (the disk is a little bigger than this)
HOOD = (5.3, 5.6, 5.3)                # the hood's radii: a shell set well back over the skull, so the whole face and a grey fringe are open to the front
HOOD_BACK = 2.5                       # how far back from the head's middle the shell sits
RIM_X = 1.7                           # how far forward the ring round the face sits
RIM_RADIUS = 4.9                      # and how wide it is there
RIM_PIECES = 24


def glasses(j):
    """Two round lenses, each one big flat solid disk in front of an eye (the eyes are only drawn where the head shows, so they vanish behind them) with no rim, a bridge between them, and arms running back along the sides of the head to the ears."""
    R = j['head_R']
    parts = []
    for side in (-1, 1):
        zc = side * 2.2
        parts.append(part(j['head'](HEAD[0] - 0.25, HEAD_Y + 0.15, zc), (0.6, GLASS_R + 0.2, GLASS_R + 0.2), 'lens', 'lens', R))     # the lens: one big flat solid disk in front of the eye, no rim
        for k in range(8):                                               # the arm back along the side of the head, a little above the ear, one solid piece
            parts.append(part(j['head'](HEAD[0] - 1.9 - k * 0.7, HEAD_Y + 0.35, side * (HEAD[2] - 0.5 - 0.04 * k)), (0.8, 0.34, 0.34), 'glass', 'glass', R))
    parts.append(part(j['head'](HEAD[0] - 0.1, HEAD_Y + 0.5, 0), (0.5, 0.45, 1.1), 'glass', 'glass', R))        # the bridge
    return parts


def scruff(j):
    """A short grey stubble: a thin shell over the lower face, from the cheeks round the jaw to the chin and a moustache above the mouth."""
    R = j['head_R']
    return [
        part(j['head'](0.55, HEAD_Y - 2.6, 0), (4.3, 2.15, 4.05), 'beard', 'beard', R),               # cheeks, jaw and chin
        part(j['head'](3.3, HEAD_Y - 1.2, 0), (1.5, 0.6, 2.2), 'beard', 'beard', R),                  # the moustache
        part(j['head'](3.5, HEAD_Y - 4.1, 0), (1.5, 1.0, 1.6), 'beard', 'beard', R),                  # and the chin, a little forward
    ]


def hood(j):
    """The hood up: a shell set back over the skull, a soft peak behind, and a ring of small pieces for its edge round the face (the ranger's way, with a wider opening)."""
    R = j['head_R']
    parts = [
        part(j['head'](-HOOD_BACK, HEAD_Y + 1.0, 0), HOOD, 'hood', 'hood', R),
        part(j['head'](-HOOD_BACK - 4.3, HEAD_Y + 0.4, 0), (2.4, 2.1, 2.1), 'hood', 'hood', mm(R, rz(0.5))),
    ]
    for i in range(RIM_PIECES):
        angle = math.radians(-100 + 380 * i / (RIM_PIECES - 1))
        yc = HEAD_Y + 0.4 + RIM_RADIUS * math.cos(angle)
        zc = RIM_RADIUS * math.sin(angle)
        if yc < HEAD_Y - 2.8:
            continue
        parts.append(part(j['head'](RIM_X, yc, zc), (1.4, 2.0, 0.9), 'rim', 'rim', mm(R, rx(angle + math.pi / 2))))
    return parts


def hoodie(j, pose):
    """The hood up over the head with the face left open (the ranger's hood), a collar of it round the neck, two cords at the chest, a pocket and a ribbed hem."""
    R = j['body_R']
    parts = hood(j)
    parts.append(part(j['body'](0.3, 14.1, 0), (2.4, 1.3, 4.4), 'hood', 'hood', R))                 # the hood's base, round the neck and shoulders
    parts.append(part(j['body'](0.0, 9.2, 0), (3.7, 0.65, 3.1), 'hem', 'hem', R))                    # the ribbed hem
    parts.append(part(j['body'](3.55, 9.9, 0), (0.55, 1.5, 2.7), 'pocket', 'pocket', R))              # the kangaroo pocket
    for side in (-1, 1):                                                                              # two drawstrings hanging from the collar
        parts.append(part(j['body'](3.5, 12.6, side * 1.0), (0.3, 1.5, 0.3), 'cord', 'cord', R))
        parts.append(part(j['body'](3.5, 11.0, side * 1.0), (0.4, 0.4, 0.4), 'cord', 'cord', R))
    return parts


def gear(j, pose):
    return glasses(j) + scruff(j) + hoodie(j, pose)


CREATURE = Humanoid(
    'avatar',
    ramps={
        'skin': ('t', 'C', 'c', 'e'),        # fair: cream, sand, then salmon and coral for the warm shadows
        'hair': ('t', 'p', 'l', 'k'),        # silver
        'beard': ('C', 'p', 'l', 'k'),       # grey with a little blonde at its lit edge
        'glass': ('t', 'q', 'p', 'l'),       # silver wire for the rims, bridge and arms
        'lens': ('t', 'r', 'q', 'p'),        # the lenses: light glass, cream and mint over teal, with a steel edge
        'shirt': ('a', 'F', 'G', 'x'),       # a brick hoodie: terracotta, red, blood, eggplant
        'hood': ('a', 'F', 'G', 'x'),
        'rim': ('F', 'G', 'x', 'x'),         # the hood's edge round the face, a shade deeper
        'hem': ('F', 'G', 'x', 'x'),
        'pocket': ('F', 'G', 'x', 'x'),
        'cord': ('t', 'C', 'p', 'l'),        # cream drawstrings
        'pants': ('p', 'l', 'k', 'w'),       # jeans
        'shoes': ('t', 'C', 'p', 'l'),       # light trainers
        'belt': ('k', 'w', 'x', 'x'),        # under the hoodie, so it only shows when he lies down
    },
    hair='short',
    accessories=gear,
)

PROFILE = 512                            # the profile picture is square (1 x 1), this many pixels a side
PROFILE_VIEW = 128                       # the picture is a 128 x 128 window onto the lake at the game's own pixel size (a sprite is 32 x 32, a ground tile 32 wide), scaled up by a whole number: every pixel is a square of 4
PROFILE_CELL = (5, 7)                    # the lake's grass cell he stands on: on the shore at the front, the water behind him


def profile_pictures(sprite_dir, out_dir):
    """The profile picture, square (1 x 1) and at the same pixel size as everything in the game: his own 32 x 32 standing sprite on the grass at the edge of the lake in make_water.py's scene (the same
    animated water and grass tiles as the terrain page), a 128 x 128 window of it scaled up whole to 512 x 512. He has to be drawn first (this uses his sprite)."""
    import make_water as mw
    from PIL import Image
    rgb = mw._rgb()
    n, head = 9, 40
    art = mw.scene('original', 'sunken', 0, rgb, {}, n=n, head=head)
    x, y = PROFILE_CELL
    sx, sy = (x - y) * 16 + (n - 1) * 16, (x + y) * 8 + head          # the tile's corner, as the lake lays it out
    feet = (sx + 16, sy + 8)                                           # the middle of the grass tile's top face
    sprite = Image.open(Path(sprite_dir) / 'avatar-chargingSE.png').convert('RGBA')
    art.alpha_composite(sprite, (feet[0] - 16, feet[1] - 27))          # his feet are row 27 of his sprite
    left, top = feet[0] - PROFILE_VIEW // 2, feet[1] - PROFILE_VIEW // 2 - 18
    view = art.crop((left, top, left + PROFILE_VIEW, top + PROFILE_VIEW))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    view.resize((PROFILE, PROFILE), Image.NEAREST).save(out / 'avatar-profile-512.png')


if __name__ == '__main__':
    import argparse
    pre = argparse.ArgumentParser(add_help=False)
    pre.add_argument('--profile')
    known, rest = pre.parse_known_args()
    sys.argv = [sys.argv[0]] + rest
    run(CREATURE)
    if known.profile:
        profile_pictures(next((a for a in rest if not a.startswith('-')), 'sprites/avatar'), known.profile)
        print('profile picture ->', known.profile)
