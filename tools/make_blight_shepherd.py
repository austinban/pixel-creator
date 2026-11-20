#!/usr/bin/env python3
"""The Blight Shepherd: the blight's herder, a corruptor that calls the rotted flocks to market and spreads the rot under people's feet.

The slim person's rig (make_slim.py, humanoid.py) so every pose, the lean, the walk and the guard hand come with it, but stretched wrong: arms far too long
ending in long thin fingers, the head slung forward off a stooped back with a hump of shawl over it. The face is a bleached alpaca skull, a long muzzle and big
dark sockets glowing sickly green, with a crown of bracket fungi growing off it like antlers. It wears a patched poncho of matted alpaca fleece with mushrooms
through it, its hem trailing thin red mycelium threads that touch the ground, and hooves under it. It carries a crook of twisted bone and root (part of the
body art, held in the strike hand and swung with it) with a small lantern of drifting green spores from the hook, and a sheep bell on a cord at the belt.
Everything is palette roles, so it recolours like the rest.

    python3 tools/make_blight_shepherd.py --model previews/blight-shepherd-3d.png      look at the 3D model first
    python3 tools/make_blight_shepherd.py sprites/blight-shepherd [--preview sheet.png]

    python3 tools/extract_poses.py --merge blight-shepherd=sprites/blight-shepherd

Its weak pose is a kneel, so 'blight-shepherd' is in KNEELERS in tools/conventions.py.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import conventions  # noqa: E402
import make_slim  # noqa: E402

from creature import add, mm, mv, part, rx, rz, sub  # noqa: E402
from humanoid import Humanoid, bone3, run  # noqa: E402

HEAD_Y = 17.8                    # the middle of the skull: lower than the slim's, the back is stooped
SHOULDER_Y = 12.6


def unit(v):
    n = math.sqrt(sum(c * c for c in v)) or 1.0
    return tuple(c / n for c in v)


def scale3(v, k):
    return tuple(c * k for c in v)


def skull(j, pose):
    """A big, flat, bright alpaca skull: a broad face plate, a long muzzle drooping to a dark nose, a slack jaw and teeth line, two huge dark sockets with a bright green glint in each."""
    R = j['head_R']
    y = HEAD_Y
    droop = -0.55
    RM = mm(R, rz(droop))
    c, sn = math.cos(droop), math.sin(droop)

    def snout(x, dy, z):                      # a point on the muzzle, swung down about the middle of the skull
        return j['head'](x * c - dy * sn, y + x * sn + dy * c, z)

    parts = [
        part(snout(5.6, -0.8, 0), (4.3, 1.35, 1.8), 'skin', 'head', RM),                    # the long muzzle (one piece with the cranium, so it is one flat bone)
        part(snout(9.6, -1.0, 0), (1.3, 1.2, 1.4), 'nose', 'nose', RM),                     # the dark nose end
        part(snout(5.4, -3.4, 0), (3.4, 0.6, 1.4), 'jaw', 'jaw', mm(R, rz(droop - 0.25))),                       # the lower jaw, a little ajar
        part(snout(5.8, -2.3, 0), (3.6, 0.35, 1.5), 'socket', 'gap', RM),                   # the dark gap between: a mouth line
    ]
    for side in (-1, 1):
        parts.append(part(j['head'](2.6, y + 0.7, side * 2.5), (2.2, 3.0, 1.7), 'socket', 'socket', R))     # the two huge eye sockets
        if pose.get('eyes') == 'open':
            parts.append(part(j['head'](4.2, y + 0.9, side * 2.4), (1.1, 1.7, 1.0), 'glow', 'glow', R))      # a bright green glint in each
    return parts


def bracket(centre, size, R, mat, name, tilt=0.0):
    """One bracket fungus: a flat shelf."""
    return part(centre, (size, size * 0.3, size * 0.78), mat, name, mm(R, rz(tilt)))


def antlers(j, pose):
    """ONE bold pair of antlers: a thick root beam up and out of each side of the skull, a tine forking off it, and a big bracket fungus shelf on each tip."""
    R = j['head_R']
    y = HEAD_Y
    parts = []
    for side in (-1, 1):
        beam = [(-1.0, y + 3.2, side * 2.2), (-1.2, y + 4.6, side * 3.8), (-1.2, y + 5.6, side * 5.6)]
        for a, b in zip(beam, beam[1:]):
            parts.append(bone3(j['head'](*a), j['head'](*b), 0.8, 'root', 'antler' + str(side)))
        tine = [(-1.2, y + 4.6, side * 3.8), (-1.2, y + 6.2, side * 3.4)]
        parts.append(bone3(j['head'](*tine[0]), j['head'](*tine[1]), 0.7, 'root', 'antler' + str(side)))
        parts.append(bracket(j['head'](-1.2, y + 6.0, side * 6.6), 2.6, R, 'fungus', 'shelf' + str(side), 0.2 * side))
        parts.append(bracket(j['head'](-1.2, y + 7.0, side * 3.4), 2.0, R, 'fungus2', 'shelfb' + str(side), -0.2 * side))
    return parts


def hand_axis(j, side):
    """The forearm's direction (elbow to wrist) and the wrist."""
    arm = j.get('arm_' + side)
    if arm:
        d = sub(arm[2], arm[1])
        return unit(d), arm[2]
    return (0.0, -1.0, 0.0), j['hand_' + side]


def fingers(j, pose):
    """Too many, too long, too thin: long finger bones out of each wrist along the forearm. The strike hand grips the crook, so it has shorter ones."""
    parts = []
    for side in ('R', 'L'):
        d, w = hand_axis(j, side)
        z = -1 if side == 'L' else 1
        grip = (side == 'L')
        for n, off in enumerate((-0.9, 0.0, 0.9)):
            length = 3.4
            start = add(w, (0.0, 0.0, off))
            end = add(start, add(scale3(d, length), (0.3 if grip else 0.0, 0.0, off * 0.6)))
            parts.append(bone3(start, end, 0.26, 'finger', 'finger' + side + str(n), grow=0.25))
    return parts


def crook(j, pose):
    """A crook of twisted bone and root, held out to the side in the strike hand and swung with it, so it shows from either view: a pale shaft, a hook, and a lantern of green spores hung from it in a warm glow."""
    swing = pose.get('crook') == 'swing'
    d, w = hand_axis(j, 'L')
    if not swing:
        d = unit(add(scale3(d, 0.25), (0.0, -1.0, 0.0)))          # carried: upright
    if pose['pitch'] > 80:                                # fallen: it lies by the hand
        d = unit((0.5, -0.1, -0.9))
    w = add(w, (0.4, 0.0, -1.0))
    d = unit(add(d, (0.0, 0.0, 0.4)))                      # leaning out from the body, so the whole shaft shows beside it
    reach = 0.5 if pose['pitch'] > 80 else (0.65 if swing else 1.0)
    if pose['hands']['L'][1] > 0:
        reach *= 0.6                                      # arms thrown up: a shorter crook, or it leaves the cell
    butt = add(w, scale3(d, 5.0 * reach))
    head = add(w, scale3(d, -9.0 * reach))
    up = scale3(d, -1.0)
    hook_a = add(head, add(scale3(up, 1.8), (0.0, 0.0, 0.0)))
    hook_b = add(hook_a, add(scale3(up, 0.7), (0.0, 0.0, -1.7)))
    hook_c = add(hook_b, add(scale3(up, -0.6), (0.0, -1.0, -1.1)))
    parts = [bone3(butt, head, 1.4, 'wood', 'crook', grow=0.3),
             bone3(head, hook_a, 1.2, 'wood', 'crook', grow=0.2),
             bone3(hook_a, hook_b, 1.1, 'wood', 'crook', grow=0.2),
             bone3(hook_b, hook_c, 0.9, 'wood', 'crook', grow=0.2),
             part(add(butt, scale3(sub(head, butt), 0.35)), (1.1, 1.0, 1.1), 'bone', 'knot')]
    lx, ly, lz = hook_c
    ly = max(ly - 1.8, 4.8)
    parts += [
        part((lx, ly + 1.1, lz), (0.4, 0.9, 0.4), 'frame', 'chain'),
        part((lx, ly - 0.2, lz), (1.9, 1.9, 1.9), 'lamp', 'lampglow'),                         # a big warm lantern: the one warm light on it
        part((lx, ly - 2.4, lz), (1.2, 0.35, 1.2), 'frame', 'base'),
    ]
    for dx, dy, dz in ((1.6, 0.8, 0.8), (-1.5, -1.2, -0.8), (0.9, -2.4, 1.0)):                # the green spores drifting
        parts.append(part((lx + dx, ly + dy, lz + dz), (0.5, 0.5, 0.5), 'spore', 'spore'))
    return parts


def poncho(j, pose):
    """A poncho of matted fleece as big flat shapes (every part one piece, so there is no stripe where they overlap): a hump over the stooped back, a mantle over the shoulders, a skirt that ends well above the hooves, and one big patch."""
    R = j['body_R']
    parts = [part(j['body'](-2.2, SHOULDER_Y + 0.4, 0), (2.8, 2.6, 3.6), 'fleece', 'poncho', R),                 # the hump
             part(j['body'](0.0, SHOULDER_Y - 0.4, 0), (3.2, 1.8, 4.6), 'fleece', 'poncho', R)]                  # the mantle
    if pose['pitch'] < 80:                                                                                        # lying on its back, the skirt is under it
        for y, h, rx_, rz_ in ((10.0, 2.3, 3.2, 4.0), (7.8, 2.3, 3.4, 4.3)):
            parts.append(part(j['body'](-0.3, y, 0), (rx_, h, rz_), 'fleece', 'poncho', R))
        parts.append(part(j['body'](-0.3, 6.1, 0), (3.5, 1.1, 4.5), 'hem', 'poncho', R))                          # a dark frayed hem
        parts.append(part(j['body'](3.2, 8.6, -1.4), (0.8, 1.7, 2.0), 'patch', 'patch', R))                       # one big patch of teal cloth
    return parts


def mycelium(j, pose):
    """Thin red threads dragging off the back of the hem and trailing along the ground behind it, well clear of the hooves."""
    if pose['pitch'] > 80:
        return []
    parts = []
    for n, z in enumerate((-3.4, 3.6)):
        top = j['body'](-2.0, 6.2, z)
        mid = (top[0] - 1.8, 2.8, top[2] + z * 0.35)
        end = (top[0] - 4.6, 2.4, top[2] + z * 0.9)
        parts.append(bone3(top, mid, 0.38, 'thread', 'thread' + str(n), grow=0.15))
        parts.append(bone3(mid, end, 0.34, 'thread', 'thread' + str(n), grow=0.15))
    return parts


def bell(j, pose):
    """A tiny sheep bell on a cord at the belt."""
    R = j['body_R']
    return [part(j['body'](2.8, 10.4, 3.1), (0.25, 0.7, 0.25), 'cord', 'cord', R),
            part(j['body'](2.8, 9.0, 3.1), (0.8, 0.75, 0.8), 'brass', 'bell', R),
            part(j['body'](2.8, 8.4, 3.1), (0.3, 0.25, 0.3), 'cord', 'clapper', R)]


def gear(j, pose):
    return skull(j, pose) + antlers(j, pose) + poncho(j, pose) + mycelium(j, pose) + bell(j, pose) + fingers(j, pose) + crook(j, pose)


CREATURE = Humanoid(
    'blight-shepherd',
    ramps={
        'skin': ('t', 't', 'C', 'c'),         # bleached bone, bright
        'jaw': ('C', 'c', 'f', 'g'),
        'nose': ('g', 'x', 'x', 'x'),
        'socket': ('k', 'w', 'x', 'x'),       # black-violet pits
        'glow': ('z', 'z', 'A', 'B'),         # sickly green, the one cold light on the face
        'bone': ('t', 'C', 'c', 'f'),
        'hand': ('l', 'k', 'w', 'x'),         # the dark palms
        'finger': ('t', 'C', 'c', 'f'),       # long pale finger bones
        'root': ('v', 'u', 'w', 'x'),         # twisted purple root
        'wood': ('C', 'c', 'f', 'g'),
        'lamp': ('d', 'd', 'b', 'a'),        # the lantern's warm light, against the cold body and green spores
        'fungus': ('r', 'q', 's', 'D'),       # teal brackets
        'fungus2': ('v', 'u', 'w', 'x'),      # purple brackets
        'cap': ('E', 'F', 'G', 'G'),          # a few red caps
        'stem': ('t', 'C', 'c', 'f'),
        'fleece': ('q', 'p', 'l', 'k'),       # matted alpaca fleece, grubby
        'fleece2': ('l', 'k', 'w', 'x'),
        'hem': ('l', 'k', 'w', 'x'),
        'patch': ('q', 's', 'D', 'D'),        # patches of teal and plum cloth
        'patch2': ('f', 'u', 'w', 'x'),
        'thread': ('E', 'F', 'G', 'G'),       # mycelium: the red ramp
        'cord': ('d', 'b', 'a', 'e'),
        'brass': ('d', 'b', 'a', 'e'),
        'frame': ('l', 'k', 'w', 'x'),
        'spore': ('z', 'A', 'B', 'B'),
        'shirt': ('u', 'w', 'x', 'x'),        # the sleeves: a dark root purple
        'pants': ('l', 'k', 'w', 'x'),        # dark wool-wrapped legs
        'shoes': ('C', 'c', 'f', 'g'),        # pale horn hooves, the one bright thing down there
        'belt': ('b', 'a', 'e', 'f'),
    },
    hair='none',
    body={**make_slim.CREATURE.body, 'ears': False, 'bulk': 1.25,
          'arm_upper': 4.6, 'arm_lower': 5.4,            # arms too long
          'head_fwd': 0.9, 'head_y': HEAD_Y, 'head_rx': 4.2, 'head_ry': 3.7, 'head_rz': 3.5,
          'leg_upper': 3.1, 'leg_lower': 3.3, 'hip_y': 6.8,
          'shoulder_y': SHOULDER_Y, 'hand_mat': 'hand', 'neck_mat': 'hand', 'sleeve_mat': 'shirt', 'foot_rx': 1.5, 'foot_ry': 1.2, 'foot_rz': 1.2},
    calibrate_like=make_slim.CREATURE,
    scale=0.93,
    accessories=gear,
    tuning='slim',
)
CREATURE.eye_colour = 'z'
CREATURE.eye_reach = 2.0
_seen = set()
for _pid in sorted(CREATURE.poses):
    for _frame in CREATURE.poses[_pid]:
        if id(_frame) in _seen:
            continue
        _seen.add(id(_frame))
        _frame['spread'] = _frame.get('spread', 0) + 1.7          # the arms hang a little out from the body, so the crook is clear of it
for _action in ('attack', 'attackSE', 'attackNE'):
    for _frame in CREATURE.poses[_action]:
        _frame['crook'] = 'swing'

import copy  # noqa: E402


def _frames(pid):
    """The frames of one pose id (an action with a facing), made its own copy so a change touches only that facing."""
    base = CREATURE.poses.get(pid) or CREATURE.poses[pid[:-2]]
    CREATURE.poses[pid] = copy.deepcopy(base)
    return CREATURE.poses[pid]


def _sway(pid, deltas):
    for i, d in deltas.items():
        _frames(pid)[i]['sway'] = round(CREATURE.poses[pid][i].get('sway', 0) + d, 2)


_frames('releaseNE')[0]['hands'] = {'L': (0.3, 3.0), 'R': (0.3, 3.0)}      # the arms are long, so thrown up they would leave the cell
_frames('releaseSE')[0]['hands'] = {'L': (0.3, 3.0), 'R': (0.3, 3.0)}
for _f in _frames('walkingNE'):
    _f['feet'] = {k: (v[0] * 1.6, v[1]) for k, v in _f['feet'].items()}
_frames('weakSE')[0]['lift'] = -0.3
_frames('releaseNE')[0]['lift'] = -0.4
_frames('releaseSE')[0]['lift'] = -0.4
for _pid in ('attackNE', 'attackSE'):
    for _f in _frames(_pid):
        _f['lift'] = _f.get('lift', 0) - 0.55                  # a lower crouch keeps the antlers inside the cell through the swing
_frames('attackNE')[0]['hands']['L'] = (-5.2, -1.0)


def _tune_lean():
    """Its big skull and antlers carry the head's weight differently from the slim's, so each frame's sway is solved here the way tools/tune_lean.py does it (one steady
    sway for a whole walk, one per frame for the rest), instead of borrowing the slim's numbers."""
    import creature  # noqa: E402
    import tune_lean  # noqa: E402
    for pid, targets in conventions.LEAN.items():
        facing = pid[-2:]
        origin = creature.calibrate(CREATURE, facing)
        frames = _frames(pid)
        if pid.startswith('walking'):
            one = tune_lean.tune_walk(CREATURE, frames, facing, origin, targets)
            for f in frames:
                f['sway'] = one
        else:
            for f, target in zip(frames, targets):
                f['sway'] = tune_lean.tune_frame(CREATURE, f, facing, origin, target)[0]


CREATURE.bow_changes = {1: {'lift': -1.8}, 2: {'lift': -1.5}}      # the antlers need the bow draw crouched a little lower
_h = _frames('attackNE')[2]['hands']['L']
_frames('attackNE')[2]['hands']['L'] = (_h[0] + 0.4, _h[1])      # the crook is held a touch further out, so the hand stays within reach of the weapon's grip
_tune_lean()
for _f in _frames('walkingSE'):
    _f['sway'] -= 0.5

if __name__ == '__main__':
    run(CREATURE)
