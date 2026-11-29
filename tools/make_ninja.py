#!/usr/bin/env python3
"""The ninja, dressed as a Mire Stalker: a bog hunter, the Slim build restyled (see make_slim.py and humanoid.py).

The same slim body, so every pose, the lean, the walk and the weapon hand come with it (its tuned numbers started as copies of the Slim's, then were tuned for its own head). What it wears, to fit the
world while still reading as the stealthy assassin: a moss-dyed hood over the whole head with moss growing on its crown, muddy linen wound over the mouth and chin under the eye slit, strands of weed
trailing from the back of the hood (where a headband's tails would be), dark teal wraps with gloves and a neck wrap in place of bare skin, and a leather belt of pouches (the smoke bombs: marsh fog).
The class and its sprite set keep the name `ninja` (the game reads it, and the Shadow Clone uses the same set). Everything is palette roles, so it recolours like the rest.

    python3 tools/make_ninja.py --model previews/ninja-3d.png
    python3 tools/make_ninja.py sprites/ninja [--preview sheet.png]
    python3 tools/extract_poses.py --merge ninja=sprites/ninja
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_slim  # noqa: E402
import pixelpolish  # noqa: E402
import math  # noqa: E402

from creature import deg, mm, part, rx, rz  # noqa: E402
from humanoid import Humanoid, run  # noqa: E402

HEAD_Y = 18.6        # the middle of the head, from BODY in humanoid.py
HOOD = (5.25, 5.55, 5.3)      # the hood's radii: it wraps the whole head, and is a little tall like the other builds' hair
SLIT_HALF_HEIGHT = 1.9        # half the eye slit's height: tall, with room for 3-pixel eyes
SLIT_HALF_WIDTH = 3.6         # half the eye slit's width, side to side
MOSS = ((0.6, -1.6, 1.3), (-1.2, 1.4, 1.5), (-2.8, -0.4, 1.2), (1.6, 1.8, 0.9))      # clumps of moss on the crown: x, z and size
BELT_Y = 9.5
POUCHES = (-2.2, 0.2, 2.4)    # where the pouches sit across the front of the belt


def strand(j, x, y, z, length, mat, width=0.45):
    """A strand of weed hanging from the back of the hood: tied at (x, y, z) on the head and falling down and a little back."""
    knot = j['head'](x, y, z)
    down = (-0.3, -0.95, 0.0)
    centre = tuple(knot[i] + down[i] * length for i in range(3))
    return part(centre, (length, width, 0.5), mat, 'band', rz(math.atan2(down[1], down[0])))


def gear(j, pose):
    """The hood, the eye slit, the linen over the mouth, the moss and weed, and the belt of pouches. The head's pieces follow the head and turn with it."""
    R = j['head_R']
    B = j['body_R']
    parts = [
        part(j['head'](0.0, HEAD_Y + 0.35, 0), HOOD, 'cloth', 'mask', R),                                  # a hood that wraps the whole head, face included
        part(j['head'](3.9, HEAD_Y - 0.2, 0), (1.55, SLIT_HALF_HEIGHT, SLIT_HALF_WIDTH), 'skin', 'head', R),   # the only skin showing: a strip across the eyes, pushed out through the hood
        part(j['head'](3.1, HEAD_Y - 2.6, 0), (2.1, 1.7, 3.9), 'wrap', 'mask', R),                         # muddy linen wound over the mouth and chin
        part(j['head'](3.3, HEAD_Y - 1.4, 0), (1.6, 0.35, 3.6), 'wrap', 'mask', mm(R, rx(deg(6)))),         # and its top turn, a band just under the eyes
        strand(j, -5.0, HEAD_Y + 1.2, 1.1, 2.6, 'weed'),
        strand(j, -5.0, HEAD_Y + 0.8, -0.9, 2.2, 'weed'),
        strand(j, -4.6, HEAD_Y + 2.2, 0.1, 1.6, 'moss', 0.5),
        part(j['body'](0, BELT_Y, 0), (3.72, 0.9, 3.1), 'belt', 'torso', B),                                # the leather belt
    ]
    parts += [part(j['head'](x, HEAD_Y + 5.0 - 0.15 * abs(x), z), (s, 0.7, s), 'moss', 'mask', R) for x, z, s in MOSS]
    parts += [part(j['body'](3.55 - 0.25 * abs(z), BELT_Y - 0.5, z), (0.68, 0.85, 0.85), 'pouch', 'torso', B) for z in POUCHES]
    return parts


CREATURE = Humanoid(
    'ninja',
    ramps={
        'shirt': ('q', 's', 'D', 'x'),           # moss-dyed wraps: teal into deep teal and abyss
        'pants': ('s', 'D', 'x', 'x'),
        'shoes': ('D', 'x', 'x', 'x'),
        'hair': ('s', 'D', 'x', 'x'),            # under the hood
        'cloth': ('q', 's', 'D', 'x'),           # the hood, gloves and neck wrap
        'wrap': ('C', 'b', 'a', 'g'),            # muddy linen over the face
        'moss': ('z', 'A', 'B', 's'),
        'weed': ('A', 'B', 's', 'D'),
        'belt': ('a', 'g', 'w', 'x'),            # leather
        'pouch': ('b', 'a', 'g', 'w'),
        'skin': ('k', 'w', 'x', 'x'),            # the eye slit: a dark gap in the hood, so the eyes glow out of it
    },
    body=dict(make_slim.CREATURE.body, hand_mat='cloth', neck_mat='cloth'),
    hair='none',                                 # the hood replaces the hair
    accessories=gear,
    tuning='ninja',                              # its own tuned numbers, started from the Slim's (tools/data/ninja_*.json)
    tweaks=make_slim.CREATURE.tweaks,
    calibrate_like=make_slim.CREATURE,           # drawn on the Slim's grid, so the walk samples identically
)

CREATURE.eye_reach = 2.0                          # the slit stands out of the hood, so its eyes are painted on it from further in
CREATURE.eye_colour = 'r'                         # the eyes: mint slits glowing out of the dark slit in the hood
CREATURE.eye_white = None
CREATURE.tall_eyes = True                         # each eye a vertical slit, 3 pixels tall; only the eyes the render can see are drawn (a turned head shows one)
CREATURE.polish = pixelpolish.standard(protect='rzABab')      # trim the nubs and clear lone flecks; leave the eyes, the moss and the pouches as drawn

if __name__ == '__main__':
    run(CREATURE)
