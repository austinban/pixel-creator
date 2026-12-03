#!/usr/bin/env python3
"""Round menu buttons with an icon, for the game's UI: PARTY (three heroes, the front one in brick red), MAP (a folded chart with a lake, a hill, a dotted route and a red X), TAVERN (a foaming
tankard) and BAZAAR (a market stall under a striped awning, with wares and coins on the counter).

Each is a 48 x 48 brass medallion: a rim lit from the upper left with four rivets, a dark glass face and the icon embossed on it in gold, with a one-pixel drop shadow. Four states, four cells side by side
in one sheet (`ui-menu-party.png`, `ui-menu-map.png`, `ui-menu-tavern.png`, `ui-menu-bazaar.png`):
    default   dark indigo glass, the icon in gold with the heroes' coat red and the chart's paper cream and gold
    hovered   the glass lit blue, the icon brighter and haloed in blue
    alert     (Party only, `ui-menu-party-alert`, 8 frames at 8 fps, a loop) level ups pending: the rim, glass and halo pulse from amber to yellow and indigo to magenta, with a gold up arrow badge at the top right
    active    a cyan ring round the face, the icon cyan-white and pressed one pixel down, haloed in cyan (the chosen menu, and a press)
    disabled  the brass gone to cold pewter, the glass dark, the icon flat steel and lavender with no halo and no press (not available yet)
The button has no label; the game draws its own. The icons are drawn once as layered codes (heroes behind and in front; the chart's panels, fold, lake, hill, route and X) and the states recolour the codes, so a new
icon is one more function in `ICONS` and its code letters in TREAT. Palette roles only.

    python3 tools/make_menu_buttons.py --preview previews/menu-buttons.png     every button in its four states at 4x and 1x, and the alert loop
"""
import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assetkit import family, write_json  # noqa: E402

FOLDER = 'menu-buttons'
CATEGORY = 'UI'
N = 48                    # the button's cell
ICON = 24                 # the icon's cell, in the middle of the face
ORDER = ['default', 'hovered', 'active', 'disabled']
LIGHT = (-0.45, -0.89)
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


# the icons as codes
# B back hero body, b back hero head, F front hero body, H front head; P/Q/R chart panels (left, middle, right), f fold, L lake, G hill, r route, X the mark
def _disk(cx, cy, r, x, y):
    return (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r


def _bust(g, cx, head_y, r, half, bottom, body, head):
    sy = int(head_y + r + 1)
    for y in range(sy, bottom):
        k = min(1.0, (y - sy + 0.5) / 4.0)
        reach = half * math.sqrt(max(0.0, 1 - (1 - k) ** 2))
        for x in range(ICON):
            if abs(x + 0.5 - cx) <= reach:
                g[y][x] = body
    for y in range(ICON):
        for x in range(ICON):
            if _disk(cx, head_y, r + 1.0, x, y):
                g[y][x] = '.'
            if _disk(cx, head_y, r, x, y):
                g[y][x] = head


def party_codes():
    g = [['.'] * ICON for _ in range(ICON)]
    _bust(g, 5.5, 8.0, 2.6, 4.6, 21, 'B', 'b')
    _bust(g, 18.5, 8.0, 2.6, 4.6, 21, 'B', 'b')
    front = [['.'] * ICON for _ in range(ICON)]
    _bust(front, 12, 6.5, 3.4, 6.8, 22, 'F', 'H')
    for y in range(ICON):
        for x in range(ICON):
            if front[y][x] == '.':
                if g[y][x] != '.' and any(0 <= x + dx < ICON and 0 <= y + dy < ICON and front[y + dy][x + dx] != '.' for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                    g[y][x] = '.'
            else:
                g[y][x] = front[y][x]
    return g


def map_codes():
    g = [['.'] * ICON for _ in range(ICON)]
    for i, (x0, x1, top, bot) in enumerate([(1, 8, 6, 20), (8, 15, 4, 18), (15, 22, 6, 20)]):
        for y in range(top, bot):
            for x in range(x0, x1):
                g[y][x] = 'PQR'[i]
            g[y][x1 - 1] = 'f'
    for y, x in [(9, 3), (9, 4), (9, 5), (10, 3), (10, 4), (10, 5), (10, 6), (11, 4), (11, 5)]:
        g[y][x] = 'L'
    for y, x in [(16, 17), (16, 18), (15, 18), (15, 19), (14, 19), (15, 20), (16, 19), (16, 20), (16, 21)]:
        g[y][x] = 'G'
    for x, y in [(4, 16), (6, 14), (9, 13), (11, 11), (13, 13), (15, 12), (17, 10)]:
        g[y][x] = 'r'
        if x % 4 == 0:
            g[y][x + 1] = 'r'
    for d in (-2, -1, 0, 1, 2):
        for sx, sy in ((19 + d, 9 + d), (19 + d, 9 - d)):
            g[sy][sx] = 'X'
    return g


# M mug wood, N hoops, U handle, W foam, V foam shade
def tavern_codes():
    g = [['.'] * ICON for _ in range(ICON)]
    x0, x1, top, bot = 5, 16, 9, 22
    for y in range(top, bot):
        for x in range(x0, x1):
            g[y][x] = 'N' if y in (11, 19) else 'M'
    for y in range(11, 20):                           # the handle, a hollow loop
        for x in range(16, 21):
            d = math.hypot((x + 0.5 - 16) / 4.2, (y + 0.5 - 15.5) / 4.6)
            if 0.55 <= d <= 1.0:
                g[y][x] = 'U'
    for y in range(3, 11):                            # the foam, heaped and spilling over the rim
        for x in range(3, 19):
            blobs = [(7, 6.5, 3.2), (11.5, 5.2, 3.4), (15, 7, 2.8), (5.2, 9.2, 1.9), (16.2, 9.6, 1.6)]
            if any(_disk(cx, cy, r, x, y) for cx, cy, r in blobs) or (y >= 8 and 4 <= x < 17):
                g[y][x] = 'W'
    for y, x in [(9, 8), (9, 9), (9, 12), (10, 13), (9, 14), (8, 10)]:
        g[y][x] = 'V'
    for y in (12, 13, 14):                            # a drip down the side
        g[y][5] = 'W' if y < 14 else 'V'
    return g

# K awning red, S awning cream, T posts, C counter top, D counter front, Y melons, Z coins, J jar
def bazaar_codes():
    g = [['.'] * ICON for _ in range(ICON)]
    for y in range(3, 10):                            # the awning, a striped slope
        t = (y - 3) / 6
        half = 6 + t * 5.5
        for x in range(ICON):
            u = (x + 0.5 - 12) / half
            if abs(u) <= 1:
                g[y][x] = 'KS'[int((u + 1) * 3.5) % 2]
    for i in range(7):                                # scallops along the bottom edge
        cx = 12 - 11.5 + (i + 0.5) * 23 / 7
        for y in (10, 11):
            for x in range(ICON):
                if _disk(cx, 9.6, 1.7, x, y):
                    g[y][x] = 'KS'[i % 2]
    for x in (3, 20):                                 # the posts
        for y in range(12, 22):
            g[y][x] = 'T'
    for x in range(2, 22):                            # the counter
        g[16][x] = 'C'
        for y in range(17, 21):
            g[y][x] = 'D'
    for y in (18,):
        for x in range(3, 21, 4):
            g[y][x] = 'T'
    for cx, cy, r, c in [(7, 14.2, 2.0, 'Y'), (10.5, 14.6, 1.6, 'Y')]:  # wares on the counter
        for y in range(11, 16):
            for x in range(ICON):
                if _disk(cx, cy, r, x, y):
                    g[y][x] = c
    for y in range(12, 16):                           # a jar
        for x in (14, 15, 16):
            if not (y == 12 and x != 15):
                g[y][x] = 'J'
    for y, x in [(15, 17), (15, 18), (14, 18), (15, 19)]:   # a stack of coins
        g[y][x] = 'Z'
    return g


ICONS = {'party': party_codes, 'map': map_codes, 'tavern': tavern_codes, 'bazaar': bazaar_codes}



def circle_sd(r):
    c = N / 2
    return lambda x, y: r - math.hypot(x + 0.5 - c, y + 0.5 - c)


def facing(sd, x, y):
    """Which way the shape's edge faces at (x, y): 1 towards the light, -1 away."""
    gx = sd(x + 1, y) - sd(x - 1, y)
    gy = sd(x, y + 1) - sd(x, y - 1)
    n = math.hypot(gx, gy) or 1.0
    nx, ny = -gx / n, -gy / n                       # outward
    return nx * LIGHT[0] + ny * LIGHT[1]


def ramp_at(ramp, f):
    return ramp[max(0, min(len(ramp) - 1, int((1 - (f + 1) / 2) * len(ramp))))]


def blank():
    return [['.'] * N for _ in range(N)]



def medallion(state, brass=None, face=None, ring=None):
    """The brass disc in `state`; the alert animation passes its own brass ramp, face ramp and inner ring role."""
    sd = circle_sd(23.5)
    g = blank()
    brass = brass or {'default': 'tdba', 'hovered': 'tdbb', 'active': 'trqp', 'disabled': 'pplk'}[state]
    face = face or {'default': 'kkw', 'hovered': 'nmk', 'active': 'mkk', 'disabled': 'kxx'}[state]
    for y in range(N):
        for x in range(N):
            d = sd(x, y)
            if d < 0:
                if sd(x, y - 2) >= 0 and y > N // 2:
                    g[y][x] = 'x'                                      # the thickness below
                continue
            f = facing(sd, x, y)
            if d < 1:
                g[y][x] = 'O'
            elif d < 5:
                g[y][x] = ramp_at(brass, f if d < 3 else f * 0.6 - 0.2)
            elif d < 6:
                g[y][x] = ring or ('O' if state != 'active' else 'o')
            else:
                t = (y - 6) / (N - 12)
                pos = t * (len(face) - 1) + (BAYER[y % 4][x % 4] / 16 - 0.5) * 0.9
                g[y][x] = face[max(0, min(len(face) - 1, int(math.floor(pos + 0.5))))]
    for a in (45, 135, 225, 315):                                      # four rivets in the rim
        cx, cy = N / 2 + 20.2 * math.cos(math.radians(a)), N / 2 + 20.2 * math.sin(math.radians(a))
        for y in range(N):
            for x in range(N):
                if _disk(cx, cy, 1.4, x, y) and g[y][x] != '.':
                    g[y][x] = 't' if (x + 0.5 < cx and y + 0.5 < cy) else 'p' if (x + 0.5 > cx and y + 0.5 > cy) else 'l'
    return g



# how the states turn the icon's codes into roles: a one-letter value is that role, a two-letter value is the lit left half and the shaded right half; `shadow` is the drop shadow, `glow` the halo
TREAT = {
    'default': dict(B='lp', b='pq', F='bd', H='td', P='d', Q='t', R='d', f='b', L='n', G='A', r='a', X='E',
                    M='db', N='a', U='ba', W='t', V='C', K='EF', S='tC', T='ba', C='d', D='ba', Y='A', Z='d', J='q', shadow='x', glow=None),
    'hovered': dict(B='qr', b='rt', F='dt', H='tt', P='t', Q='t', R='d', f='C', L='o', G='z', r='a', X='E',
                    M='td', N='b', U='db', W='t', V='t', K='E', S='t', T='db', C='t', D='db', Y='z', Z='t', J='r', shadow='k', glow='n'),
    'active': dict(B='rt', b='tt', F='ot', H='tt', P='t', Q='r', R='r', f='q', L='n', G='q', r='n', X='o',
                   M='rt', N='q', U='rt', W='t', V='r', K='o', S='t', T='rt', C='t', D='rt', Y='r', Z='t', J='o', shadow='m', glow='o'),
    'disabled': dict(B='lk', b='ll', F='pl', H='pp', P='l', Q='p', R='l', f='k', L='k', G='k', r='k', X='k',
                     M='pl', N='k', U='pl', W='p', V='l', K='l', S='p', T='l', C='p', D='l', Y='k', Z='p', J='k', shadow='x', glow=None),
}


def draw_icon(g, name, state, dy=0, treat=None):
    codes = ICONS[name]()
    t = treat or TREAT[state]
    x0, y0 = (N - ICON) // 2, (N - ICON) // 2 + dy
    mask = {(x, y) for y in range(ICON) for x in range(ICON) if codes[y][x] != '.'}
    if t['glow']:                                                          # a halo round the icon
        for (x, y) in sorted(mask):
            for ddx in range(-2, 3):
                for ddy in range(-2, 3):
                    if abs(ddx) + abs(ddy) <= 2 and (x + ddx, y + ddy) not in mask and (x + ddx + ddy) % 2 == 0:
                        xx, yy = x0 + x + ddx, y0 + y + ddy
                        if 0 <= xx < N and 0 <= yy < N and g[yy][xx] not in '.O':
                            g[yy][xx] = t['glow']
    if t['shadow']:
        for (x, y) in sorted(mask):
            xx, yy = x0 + x + 1, y0 + y + 1
            if (x + 1, y + 1) not in mask and 0 <= xx < N and 0 <= yy < N and g[yy][xx] not in '.O':
                g[yy][xx] = t['shadow']
    for y in range(ICON):
        for x in range(ICON):
            c = codes[y][x]
            if c == '.':
                continue
            v = t[c]
            # a two-letter value is the lit left half and the shaded right half
            role = v if len(v) == 1 else (v[0] if x < ICON // 2 else v[1])
            g[y0 + y][x0 + x] = role
    return g


def button(name, state):
    """One 48 x 48 cell: the medallion in `state` with the icon `name` on it (a pixel lower when active)."""
    g = medallion(state)
    return [''.join(r) for r in draw_icon(g, name, state, 1 if state == 'active' else 0)]


LABELS = {'party': 'Party', 'map': 'Map', 'tavern': 'Tavern', 'bazaar': 'Bazaar'}

ALERT_FRAMES = 8
ALERT_FPS = 8


def _badge(g, cx, cy, phase):
    """A small gold disc with an up arrow, top right, for a pending level up; the arrow's tip is one pixel higher at the peak of the pulse."""
    for y in range(N):
        for x in range(N):
            r = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if r <= 5.6:
                g[y][x] = 'O'
            if r <= 4.6:
                g[y][x] = 't' if (x + 0.5 < cx and y + 0.5 < cy) else 'd' if r < 3.6 else 'b'
    lift = 1 if phase > 0.6 else 0
    for y, half in ((-3, 0), (-2, 1), (-1, 2)):
        for dx in range(-half, half + 1):
            g[int(cy) + y + 1 - lift][int(cx) + dx] = 'G'
    for y in (0, 1):
        for dx in (-1, 0):
            g[int(cy) + y + 1 - lift][int(cx) + dx] = 'G'
    return g


def alert_frame(i):
    """Frame i of the Party button with level ups pending: one slow pulse round the loop. At the peak the rim goes bright cream and gold, the glass shifts from indigo through plum to magenta, the ring
    inside the rim turns yellow, and the icon's halo grows and goes from amber to yellow; at the trough it is the default button with a dim ember."""
    phase = (1 - math.cos(2 * math.pi * i / ALERT_FRAMES)) / 2                      # 0 .. 1 .. 0
    step = 0 if phase < 0.2 else 1 if phase < 0.5 else 2 if phase < 0.85 else 3
    brass = ('tdba', 'tdba', 'ttdb', 'ttdd')[step]
    face = ('kkw', 'kkw', 'hkk', 'ihk')[step]
    ring = ('O', 'a', 'b', 'd')[step]
    g = medallion('default', brass=brass, face=face, ring=ring)
    treat = dict(TREAT['default'], glow=('a', 'a', 'b', 'd')[step], F=('bd', 'bd', 'dt', 'tt')[step], H=('td', 'td', 'tt', 'tt')[step])
    draw_icon(g, 'party', 'default', 0, treat)
    _badge(g, 38, 10 - (1 if phase > 0.6 else 0), phase)
    return [''.join(r) for r in g]


def build_assets():
    """Four 48 x 48 sheets of four states each (`ui-menu-party`, `ui-menu-map`, `ui-menu-tavern`, `ui-menu-bazaar`) and the Party button's 8-frame alert loop (`ui-menu-party-alert`), category UI, nothing placed on the map."""
    make = family(CATEGORY, N, N, (0, 0), place='none', folder=FOLDER)
    return [make(f'ui-menu-{name}', f'Menu button: {LABELS[name]}', 'variants', [button(name, st) for st in ORDER],
                 names=['Default', 'Hovered', 'Active', 'Disabled'], cols=4, rows=1,
                 button={'icon': name, 'states': ORDER, 'cell': [N, N]}) for name in ICONS] + [
        make('ui-menu-party-alert', 'Menu button: Party, level ups pending', 'animation', [alert_frame(i) for i in range(ALERT_FRAMES)], fps=ALERT_FPS,
             button={'icon': 'party', 'states': ['alert'], 'cell': [N, N], 'about': 'a looping pulse for the Party button while a hero has a level up waiting; hover, active and disabled still use the ui-menu-party cells'})]


def write_package(folder):
    write_json(folder, 'menu-buttons.json', 'The round icon menu buttons in this folder. See README.md beside this file.',
               {'cell': [N, N], 'states': ORDER, 'icon': {'size': [ICON, ICON], 'at': [(N - ICON) // 2, (N - ICON) // 2], 'active_offset': [0, 1]},
                'buttons': {name: f'ui-menu-{name}.png' for name in ICONS},
                'alert': {'file': 'ui-menu-party-alert.png', 'frames': ALERT_FRAMES, 'fps': ALERT_FPS, 'loop': True, 'for': 'party', 'about': 'level ups pending: play instead of the default cell, and fall back to the hovered, active or disabled cell of ui-menu-party while the pointer is on it'},
                'files': 'ui-menu-NAME.png, four cells side by side: default, hovered, active, disabled'})


def _image(rows, rgb):
    from PIL import Image
    im = Image.new('RGBA', (len(rows[0]), len(rows)), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c != '.':
                im.putpixel((x, y), rgb[c] + (255,))
    return im


def preview(path):
    """Each button in its four states at 4x, and below at 1x as the game draws it."""
    from PIL import Image
    import extract_poses as ep
    rgb = {c: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for c, _, _, _, h in ep.ROLES}
    pad = 12
    names = list(ICONS)
    per = len(ORDER) * (N * 4 + 6)
    sheet = Image.new('RGBA', (pad + len(names) * (per + 3 * pad), pad + N * 4 + pad + N + pad + N + pad), (30, 38, 40, 255))
    for k, name in enumerate(names):
        for i, st in enumerate(ORDER):
            im = _image(button(name, st), rgb)
            x = pad + k * (per + 3 * pad) + i * (N * 4 + 6)
            sheet.alpha_composite(im.resize((N * 4, N * 4), Image.NEAREST), (x, pad))
            sheet.alpha_composite(im, (pad + k * (per + 3 * pad) + i * (N + 6), pad + N * 4 + pad))
    for i in range(ALERT_FRAMES):
        sheet.alpha_composite(_image(alert_frame(i), rgb), (pad + i * (N + 6), pad + N * 4 + pad + N + pad))
    sheet.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--preview', type=Path)
    args = parser.parse_args()
    if args.preview:
        args.preview.parent.mkdir(parents=True, exist_ok=True)
        preview(args.preview)
        print('the menu buttons ->', args.preview)


if __name__ == '__main__':
    main()
