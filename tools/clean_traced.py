#!/usr/bin/env python3
"""Clean up a traced set: a base whose PNGs are its source (drawn or traced from a pose guide with trace_guide.py, so there is no generator to fix instead).

Per frame, in this order:
    motes       a small group of painted pixels not joined to the body (at most MOTE pixels, joined by any of the 8 neighbours) floating beside or above it is a crumb left by the tracing: it goes
                (one at or below the body's lower edge is a trailing wisp and stays)
    shadow      (only with --drop-shadow) a long flat slab along the bottom (a row at least SLAB wide of outline and darks only, and everything under it) is a traced ground shadow;
                the game draws its own. Off by default: on a floater the slab can be what reaches its ground band, so taking it away lifts it off its line
    aura        (only with --strip-aura) a ragged dark halo round the upper body: dark pixels not touching the pale body go and the body is outlined again, one pixel all round;
                the bottom WISPS rows (a floater's trailing wisps) are left alone
    polish      pixelpolish.standard: nubs trimmed, lone shading flecks cleared (`--protect` roles left as drawn)

    python3 tools/clean_traced.py spirit --protect m --out previews/spirit-clean       write a cleaned copy and a before/after (previews/spirit-clean.png)
    python3 tools/clean_traced.py spirit --protect m --in-place                         overwrite sprites/spirit (a copy of the old one goes to sprites/spirit.bak first)
    python3 tools/extract_poses.py --merge spirit=sprites/spirit                       then the editor's base
"""
import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extract_poses as ep  # noqa: E402
import pixelpolish  # noqa: E402

CELL = 32
MOTE = 6                 # a detached group this small is a crumb
SLAB = 12                # a row of only darks this wide at the bottom is a traced shadow
DARK = 'Owxk'            # the roles a shadow is made of
AURA = 'wxk'             # the dark roles a traced halo is made of
WISPS = 6                # the bottom rows of a figure, where a floater's trailing wisps are, left alone by strip_aura
N8 = pixelpolish.N8
ROLES = {c: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for c, _, _, _, h in ep.ROLES}
BACK = {v: k for k, v in ROLES.items()}


def groups(g):
    """The painted pixels in groups joined by any of their 8 neighbours, largest first (ties: the one starting highest, then leftmost)."""
    seen, out = set(), []
    for y in range(CELL):
        for x in range(CELL):
            if g[y][x] == '.' or (x, y) in seen:
                continue
            stack, part = [(x, y)], []
            seen.add((x, y))
            while stack:
                px, py = stack.pop()
                part.append((px, py))
                for dx, dy in N8:
                    q = (px + dx, py + dy)
                    if 0 <= q[0] < CELL and 0 <= q[1] < CELL and q not in seen and g[q[1]][q[0]] != '.':
                        seen.add(q)
                        stack.append(q)
            out.append(sorted(part, key=lambda p: (p[1], p[0])))
    return sorted(out, key=lambda p: (-len(p), p[0][1], p[0][0]))


def drop_motes(g):
    """The small groups floating beside or above the body go. One at or below the body's lower edge is a trailing wisp (a floater hangs by them into its ground band), so it stays."""
    parts = groups(g)
    if not parts:
        return g
    body_low = max(y for _, y in parts[0])
    for part in parts[1:]:
        if len(part) <= MOTE and max(y for _, y in part) < body_low - 2:
            for x, y in part:
                g[y][x] = '.'
    return g


def drop_shadow(g):
    """The lowest row that is a long run of darks and nothing else, with everything below it, if it sits under the body."""
    rows = [y for y in range(CELL) if any(c != '.' for c in g[y])]
    if not rows:
        return g
    for y in range(rows[-1], rows[0] + (rows[-1] - rows[0]) * 2 // 3, -1):
        line = ''.join(g[y]).strip('.')
        if len(line) >= SLAB and set(line) <= set(DARK + '.') and line.count('.') <= 2:
            top = y
            while top - 1 >= 0 and len(''.join(g[top - 1]).strip('.')) >= SLAB and set(''.join(g[top - 1]).strip('.')) <= set(DARK + '.'):
                top -= 1
            for yy in range(top, CELL):
                g[yy] = ['.'] * CELL
            for x in range(CELL):                                            # outline the body again where the slab was holding it
                if top - 1 >= 0 and g[top - 1][x] not in '.O':
                    g[top - 1][x] = 'O'
            return drop_motes(g)
    return g


def strip_aura(g, wisps=WISPS):
    """A ragged dark halo round the body: in all but the bottom `wisps` rows of the figure (where a floater's trailing wisps reach its ground band), a dark pixel (AURA) with no pale body
    pixel among its 4 neighbours goes, and so does any outline left outlining nothing; then the body is outlined again, one pixel all round. What touches the body stays, so its own shading does."""
    rows = [y for y in range(CELL) if any(c != '.' for c in g[y])]
    if not rows:
        return g
    keep_from = rows[-1] - wisps + 1
    body = lambda c: c not in '.' + AURA + 'O'
    src = [r[:] for r in g]
    for y in range(min(keep_from, CELL)):
        for x in range(CELL):
            if src[y][x] in AURA and not any(body(pixelpolish._at(src, x + dx, y + dy)) for dx, dy in pixelpolish.N4):
                g[y][x] = '.'
    for y in range(min(keep_from, CELL)):
        for x in range(CELL):
            if g[y][x] == 'O' and not any(pixelpolish._at(g, x + dx, y + dy) not in '.O' for dx, dy in N8):
                g[y][x] = '.'
    src = [r[:] for r in g]
    for y in range(CELL):                                                    # the outline again: every empty pixel beside something painted that is not outline
        for x in range(CELL):
            if src[y][x] == '.' and any(pixelpolish._at(src, x + dx, y + dy) not in '.O' for dx, dy in pixelpolish.N4):
                g[y][x] = 'O'
    return g


def clean(lines, protect, shadow=False, aura=False):
    g = [list(r) for r in lines]
    drop_motes(g)
    if shadow:
        drop_shadow(g)
    if aura:
        strip_aura(g)
        drop_motes(g)
    out = pixelpolish.standard(protect)([''.join(r) for r in g], '', '', 0)
    return out


def read(path):
    from PIL import Image
    im = Image.open(path).convert('RGBA')
    cols, rows = im.width // CELL, im.height // CELL
    frames = [[''.join('.' if im.getpixel((fx * CELL + x, fy * CELL + y))[3] == 0 else BACK[im.getpixel((fx * CELL + x, fy * CELL + y))[:3]] for x in range(CELL)) for y in range(CELL)]
              for fy in range(rows) for fx in range(cols)]
    return frames, cols, rows


def write(frames, cols, rows, path):
    from PIL import Image
    im = Image.new('RGBA', (cols * CELL, rows * CELL), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        ox, oy = (i % cols) * CELL, (i // cols) * CELL
        for y, r in enumerate(f):
            for x, c in enumerate(r):
                if c != '.':
                    im.putpixel((ox + x, oy + y), ROLES[c] + (255,))
    im.save(path)


def before_after(name, src, dst, out, scale=5):
    """Every pose of the set, before above after, at `scale`."""
    from PIL import Image, ImageDraw
    sheets = sorted(Path(src).glob(f'{name}-*.png'))
    pairs = [(p.stem[len(name) + 1:], Image.open(p).convert('RGBA'), Image.open(Path(dst) / p.name).convert('RGBA')) for p in sheets]
    w = 110 + max(a.width for _, a, _ in pairs) * scale
    h = sum(2 * a.height * scale + 10 for _, a, _ in pairs)
    sheet = Image.new('RGBA', (w, h), (60, 64, 74, 255))
    d = ImageDraw.Draw(sheet)
    y = 0
    for pose, a, b in pairs:
        d.text((4, y + 4), pose, fill=(230, 220, 200, 255))
        d.text((4, y + a.height * scale + 4), 'after', fill=(170, 200, 190, 255))
        sheet.alpha_composite(a.resize((a.width * scale, a.height * scale), Image.NEAREST), (110, y))
        sheet.alpha_composite(b.resize((b.width * scale, b.height * scale), Image.NEAREST), (110, y + a.height * scale))
        y += 2 * a.height * scale + 10
    sheet.save(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('name', help='the set, e.g. spirit (its sheets are sprites/NAME/NAME-POSE.png)')
    parser.add_argument('--protect', default='', help='roles left exactly as drawn (eyes, small accents)')
    parser.add_argument('--out', type=Path, help='write the cleaned copy here, and a before/after beside it')
    parser.add_argument('--strip-aura', action='store_true', help='also strip a ragged dark halo round the body and outline it cleanly again (see above)')
    parser.add_argument('--drop-shadow', action='store_true', help='also take away a traced ground shadow (see above)')
    parser.add_argument('--in-place', action='store_true', help='overwrite sprites/NAME (backed up to sprites/NAME.bak first)')
    args = parser.parse_args()
    src = Path('sprites') / args.name
    if args.in_place:
        bak = Path('sprites') / f'{args.name}.bak'
        if not bak.exists():
            shutil.copytree(src, bak)
        dst = src
        src_read = bak
    elif args.out:
        dst = args.out
        dst.mkdir(parents=True, exist_ok=True)
        src_read = src
    else:
        parser.error('say --out DIR or --in-place')
    for sheet in sorted(src_read.glob(f'{args.name}-*.png')):
        frames, cols, rows = read(sheet)
        write([clean(f, args.protect, args.drop_shadow, args.strip_aura) for f in frames], cols, rows, dst / sheet.name)
    if args.out:
        before_after(args.name, src_read, dst, str(args.out) + '.png')
        print('cleaned copy ->', dst, '; before/after ->', str(args.out) + '.png')
    else:
        print(f'cleaned {src} in place (the old one is in {src_read})')


if __name__ == '__main__':
    main()
