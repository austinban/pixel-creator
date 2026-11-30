#!/usr/bin/env python3
"""A mock-up of the Bazaar's shop screen, redesigned for a clearer flow of information, built from the UI kit (make_ui_kit.py), which has its pieces.

The layout: the header and the category tabs (Restock beside them); on the left the stock as a list of item cards (the icon in a fixed square, the name, a type line that says who
can use it, two stat chips, the price), an item the chosen hero cannot use dimmed with a lock, one the party cannot afford with its price in red; on the right the shop itself (the
Bazaar's shop room at its own size) and under it the chosen item in full: its stats against what the chosen hero has equipped (green up, red down), what it teaches, who can use it,
and the Buy button; along the bottom of that panel, who the party is buying for.

The shop's pieces, in the kit (ui9-card-*, ui-icon-frame, ui-sale-ribbon, ui9-chip, ui-arrow-up/-down, ui-lock, ui9-price(-dear), ui9-scroll-track/-thumb):
    item card (nine-slice)    normal, hover, selected (a gold rim), dimmed
    icon frame                a 40 x 40 square for a 32 x 32 item icon
    sale ribbon               a red pennant for the card's corner
    chip (nine-slice)         a small pill for a stat or an ability taught
    compare arrows            up (green) and down (red), 7 x 6
    lock                      a small padlock for an item the hero cannot use
    price tag (nine-slice)    a small gold pill for a card's price
    scrollbar                 a track and a thumb

    python3 tools/mock_shop.py previews/shop-mock.png            the screen at 2x
    python3 tools/mock_shop.py previews/shop-mock.png --pieces    and the new pieces, enlarged, beside it (shop-pieces.png)
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_ui_kit as kit  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
A, S = ROOT / 'sprites' / 'assets', ROOT / 'sprites'
round_rect, facing, BAYER, rows_of, outline = kit.round_rect, kit.facing, kit.BAYER, kit.rows_of, kit.outline


# the pieces are the kit's (make_ui_kit.py)
from make_ui_kit import CARD, CARD_M, card_texture, icon_frame, sale_ribbon, chip_texture, arrow, lock, price_texture, scrollbar  # noqa: E402,F401


# --- the mock-up --------------------------------------------------------------------------------------
STOCK = [   # name, icon file, type line, chips, price, state (normal / selected / dimmed), sale (old price)
    ('Shortbow', A / 'icon-weapon-shortbow.png', 'Bow  -  Ranger, Archer', [('dex', 'DMG +16'), ('spd', 'RCH 3-4')], 70, 'selected', None),
    ('Longbow', A / 'icon-weapon-longbow.png', 'Bow  -  Ranger, Archer', [('dex', 'DMG +30'), ('spd', 'RCH 3-6')], 380, 'normal', None),
    ('Heavy Sling', A / 'item-icons' / 'item-heavy_sling.png', 'Sling  -  anyone', [('str', 'DMG +12'), ('spd', 'RCH 2-4')], 45, 'normal', 90),
    ('Recurve Bow', A / 'item-icons' / 'item-recurve_bow.png', 'Bow  -  Ranger, Archer', [('dex', 'DMG +22'), ('spd', 'RCH 3-5')], 160, 'hover', None),
    ('Pike', A / 'item-icons' / 'item-pike.png', 'Polearm  -  Paladin, Squire', [('str', 'DMG +20'), ('spd', 'RCH 2')], 120, 'dimmed', None),
    ('Whetted Dagger', A / 'item-icons' / 'item-whetted_dagger.png', 'Dagger  -  Ninja, Ranger', [('dex', 'DMG +9'), ('spd', 'CRIT +10%')], 95, 'normal', None),
]
GOLD = 229


def mock(path, scale=2):
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    import make_panel as mp
    rgb = kit._rgb()
    img_ = kit.image
    pics = {pid: img_(rows, rgb) for pid, _, rows, _ in kit.pictures()}
    W, H = 960, 600
    C = lambda r: rgb[r] + (255,)                                              # noqa: E731
    img = Image.new('RGBA', (W, H), C('O'))
    px = img.load()
    for y in range(H):                                                         # the same dark lattice floor as the Town screen
        for x in range(W):
            u, v = (x + y * 2) % 32, (x - y * 2) % 32
            edge = max(abs(x - W / 2) / (W / 2), abs(y - H * 0.45) / (H * 0.55))
            if u == 0 or v == 0:
                px[x, y] = C('k') if edge < 0.7 else C('x')
    d = ImageDraw.Draw(img)
    d.fontmode = '1'
    font = lambda n: ImageFont.load_default(size=n)                            # noqa: E731

    def text(t, x, y, size=13, role='t', anchor='la', stroke=1):
        d.text((x, y), t, font=font(size), fill=C(role), anchor=anchor, stroke_width=stroke, stroke_fill=C('O'))
        return d.textlength(t, font=font(size))

    def put(im, x, y):
        img.alpha_composite(im, (int(x), int(y)))

    def nine(rows_or_im, w, h, m):
        im = rows_or_im if hasattr(rows_or_im, 'size') else img_(rows_or_im, rgb)
        return kit.nine_draw(im, w, h, m)

    def panel(x, y, w, h, seed=1):
        put(img_(mp.assemble(w, h, seed=seed), rgb), x, y - mp.PAD)

    def icon(path_, k=1):
        im = Image.open(path_).convert('RGBA').crop((0, 0, 32, 32))
        return im.resize((32 * k, 32 * k), Image.NEAREST) if k > 1 else im

    def sprite(base, k=1, flip=False):
        im = Image.open(S / base / f'{base}-chargingSE.png').convert('RGBA').crop((0, 0, 32, 32))
        im = ImageOps.mirror(im) if flip else im
        return im.resize((32 * k, 32 * k), Image.NEAREST) if k > 1 else im
    cm = dict(left=CARD_M, top=CARD_M, right=CARD_M, bottom=CARD_M)
    chip_m = dict(left=6, top=6, right=6, bottom=6)
    price_m = dict(left=8, top=8, right=8, bottom=8)
    cards = {st: img_(card_texture(st), rgb) for st in CARD}
    chip = img_(chip_texture(), rgb)
    # the header: Bazaar, the battle, the gold; the menu buttons at the top right
    panel(14, 26, 330, 80, seed=3)
    text('Bazaar', 38, 48, 26)
    text('Battle 2 of 8', 160, 58, 14, 'C')
    text('Gold', 160, 76, 14, 'd')
    text(str(GOLD), 198, 76, 14, 'c')
    put(Image.open(A / 'hud-icons' / 'icon-gold.png').convert('RGBA'), 228, 76)
    put(Image.open(A / 'menu-buttons' / 'ui-menu-party.png').convert('RGBA').crop((0, 0, 48, 48)), W - 122, 22)
    put(Image.open(A / 'menu-buttons' / 'ui-menu-map.png').convert('RGBA').crop((0, 0, 48, 48)), W - 66, 22)
    # Restock with its cost, beside the header where the shop's own actions are
    put(nine(pics['ui9-button-default'], 168, 48, kit.BTN_MARGINS), 356, 40)
    text('Restock  100', 428, 62, 14, 't', 'mm')
    put(Image.open(A / 'hud-icons' / 'icon-gold.png').convert('RGBA'), 476, 55)
    # back and the category tabs
    put(nine(pics['ui9-button-default'], 80, 48, kit.BTN_MARGINS), 14, 118)
    text('<  Back', 54, 140, 13, 't', 'mm')
    for i, (label, st) in enumerate((('Weapons', 'pressed'), ('Armour', 'default'), ('Trinkets', 'default'), ('Potions', 'default'))):
        x = 100 + i * 112
        put(nine(pics[f'ui9-button-{st}'], 108, 48, kit.BTN_MARGINS), x, 118)
        text(label, x + 54, 140 + (2 if st == 'pressed' else 0), 13, 'q' if st == 'pressed' else 't', 'mm')
    # the stock
    top = 178
    for i, (name, ipath, kind, chips, price, state, sale) in enumerate(STOCK):
        y = top + i * 66
        put(nine(cards[state], 540, 60, cm), 14, y)
        put(img_(icon_frame(), rgb), 26, y + 10)
        ic = icon(ipath)
        if state == 'dimmed':
            ic = Image.eval(ic, lambda v: v // 2) if False else ic
        put(ic, 30, y + 14)
        dim = state == 'dimmed'
        text(name, 78, y + 12, 15, 'p' if dim else 't')
        text(kind, 78, y + 32, 11, 'l' if dim else 'C')
        cx = 260
        for sid, label in chips:
            w = int(d.textlength(label, font=font(10))) + 30
            put(nine(chip, w, 14, chip_m), cx, y + 23)
            put(img_(kit.stat_square(sid), rgb).resize((12, 12), Image.NEAREST) if False else pics[f'icon-stat-{sid}'].crop((4, 4, 20, 20)).resize((16, 16)), cx - 2, y + 22)
            text(label, cx + 18, y + 25, 10, 'p' if dim else 't', stroke=0)
            cx += w + 8
        afford = price <= GOLD
        tag = nine(price_texture(afford), 74, 18, price_m)
        put(tag, 466, y + 21)
        text(str(price), 494, y + 30, 13, 't' if afford else 'E', 'mm')
        put(Image.open(A / 'hud-icons' / 'icon-gold.png').convert('RGBA'), 514, y + 22)
        if sale:                                                               # the sale: a ribbon on the tag, the old price struck through beside it
            put(img_(sale_ribbon(), rgb), 470, y + 4)
            text('SALE', 491, y + 10, 9, 't', 'mm', stroke=0)
            text(str(sale), 456, y + 30, 13, 'C', 'rm')
            d.line((434, y + 30, 457, y + 30), fill=C('E'), width=2)
        if dim:
            put(img_(lock(), rgb), 52, y + 36)
    put(img_(scrollbar(392, 0, 250), rgb), 560, top)
    # the shop: the Bazaar's shop room at its own size
    panel(586, 118, 360, 168, seed=7)
    view = Image.open(A / 'bazaar-hall' / 'bazaar-view.png').convert('RGBA')
    room = view.crop((150, 18, 362, 168))
    put(room, 586 + (360 - room.width) // 2, 118 + 10)
    # the chosen item, in full
    top2 = 300
    panel(586, top2, 360, 286, seed=9)
    put(img_(icon_frame(), rgb).resize((80, 80), Image.NEAREST), 602, top2 + 8)
    put(icon(STOCK[0][1], 2), 610, top2 + 16)
    text('Shortbow', 696, top2 + 12, 20)
    text('Bow  -  Ranger, Archer', 696, top2 + 38, 12, 'C')
    text('Compared with Wren\'s Worn Bow', 696, top2 + 58, 11, 'p')
    rows = [('dex', 'Damage', '+16', '+6', True), ('spi', 'Accuracy', '85%', '+5%', True), ('spd', 'Reach', '3-4', '', None), ('def', 'Defence', '+0', '-1', False)]
    for i, (sid, label, val, delta, up) in enumerate(rows):
        y = top2 + 100 + i * 28
        put(pics[f'icon-stat-{sid}'], 604, y)
        text(label, 634, y + 4, 13, 't')
        text(val, 760, y + 4, 13, 't')
        if delta:
            put(img_(arrow(up), rgb), 812, y + 8)
            text(delta, 824, y + 4, 13, 'z' if up else 'E')
    y = top2 + 212
    text('Teaches', 604, y, 12, 'C')
    cx = 664
    for label in ('Bash', 'Clear Shot'):
        w = int(d.textlength(label, font=font(11))) + 16
        put(nine(chip, w, 14, chip_m), cx, y - 1)
        text(label, cx + 8, y + 1, 11, 'q', stroke=0)
        cx += w + 6
    text('For', 604, top2 + 244, 12, 'C')
    for i, (base, sel) in enumerate((('ranger', True), ('golden-mushroom', False), ('paladin', False), ('fey', False))):
        x = 634 + i * 38
        fr = nine(pics['ui9-button-pressed' if sel else 'ui9-button-default'], 34, 34, dict(left=12, top=12, right=12, bottom=12)) if False else img_(icon_frame(), rgb).resize((40, 40))
        put(fr.crop((0, 0, 40, 40)).resize((34, 34), Image.NEAREST) if False else img_(icon_frame(), rgb).crop((3, 3, 37, 37)), x, top2 + 232)
        put(sprite(base), x + 1, top2 + 232 + 1)
        if sel:
            d.rectangle((x - 1, top2 + 231, x + 34, top2 + 266), outline=C('d'))
    buy = nine(pics['ui9-hire-default'], 150, 62, kit.HIRE_MARGINS)
    put(buy, 786, top2 + 222)
    text('Buy  70', 852, top2 + 222 + kit.HIRE_PAD + 22, 17, 't', 'mm', 2)
    put(Image.open(A / 'hud-icons' / 'icon-gold.png').convert('RGBA'), 884, top2 + 222 + kit.HIRE_PAD + 14)
    out = img.resize((W * scale, H * scale), Image.NEAREST)
    out.save(path)
    return path


def pieces(path, scale=4):
    from PIL import Image, ImageDraw
    rgb = kit._rgb()
    items = [('card normal', card_texture('normal')), ('card hover', card_texture('hover')), ('card selected', card_texture('selected')), ('card dimmed', card_texture('dimmed')),
             ('icon frame', icon_frame()), ('sale ribbon', sale_ribbon()), ('chip', chip_texture()), ('up', arrow(True)), ('down', arrow(False)), ('lock', lock()),
             ('price', price_texture(True)), ('price (too dear)', price_texture(False)), ('scrollbar', scrollbar(48, 6, 18))]
    ims = [(n, kit.image(r, rgb)) for n, r in items]
    W = sum(im.width * scale + 16 for _, im in ims) + 10
    H = max(im.height for _, im in ims) * scale + 40
    sheet = Image.new('RGBA', (W, H), (30, 30, 46, 255))
    d = ImageDraw.Draw(sheet)
    x = 10
    for n, im in ims:
        sheet.alpha_composite(im.resize((im.width * scale, im.height * scale), Image.NEAREST), (x, 30))
        d.text((x, 8), n, fill=(230, 220, 200, 255))
        x += im.width * scale + 16
    sheet.save(path)


if __name__ == '__main__':
    out = Path(sys.argv[1] if len(sys.argv) > 1 else 'previews/shop-mock.png')
    out.parent.mkdir(parents=True, exist_ok=True)
    print('the shop ->', mock(out))
    if '--pieces' in sys.argv:
        pieces(out.with_name('shop-pieces.png'))
