# The character screen UI kit

The pieces of the Town / recruit screen (`tools/make_ui_kit.py`, category **UI**), drawn to the existing UI's measurements: the nine-slice button is the
button's own art (`../buttons/`), the portrait frame has the panel's corners (`../panel/`). Palette roles only, lit from the upper left. `ui-kit.json` has every
size and margin. `python3 tools/make_ui_kit.py --mock previews/ui-mock.png` draws the whole screen from these pieces.

## Nine-slices

One texture per state with fixed margins, the way Godot's `NinePatchRect` takes it: the corners stay put, the edges and the middle repeat every 64 pixels.
Set the axis stretch to **Tile** (or Tile Fit), never Stretch, or the moss and the bevel smear.

| Files | Size | Margins (left, top, right, bottom) | Use |
|---|---|---|---|
| `ui9-button-default`, `-hover`, `-pressed`, `-disabled` | 144 x 48 | 40, 22, 40, 22 | every button: tabs, abilities, the gear names. `pressed` is also the selected tab. The bottom 4 rows are the slab under it |
| `ui9-hire-default`, `-hover`, `-pressed`, `-disabled` | 144 x 62 | 40, 36, 40, 22 | the gold Hire button. The top 14 rows are the mushrooms over its body: place it by its body, not the texture's top |
| `ui9-portrait` | 144 x 144 | 40, 40, 40, 40 | the copper frame behind a character's picture |

## Stat icons

`icon-stat-str`, `-dex`, `-def`, `-spi`, `-dev`, `-spd`: 24 x 24, a 16 x 16 symbol set in a square tinted for the stat (a war hammer on red, a feather on teal,
a shield on indigo, a star on grape, a candle on abyss teal, a lightning bolt on magenta). Put each beside its label and value.

## The carousel

- `ui-carousel-left-STATE`, `ui-carousel-right-STATE` (default, hover, pressed, disabled): 36 x 36, the square icon button with a chevron, to step through the recruits.
- `ui-chevron-left-STATE`, `ui-chevron-right-STATE` (default, hover, disabled): 10 x 16, to page the abilities.
- `ui-dot-page-on`, `ui-dot-page-off`: 12 x 12 page dots, gold for this page, hollow for the others. No "page 1 of 3" text: the dots say it.

## The shop

The Bazaar's shop screen (`python3 tools/mock_shop.py previews/shop-mock.png` draws it):

| Files | Size | Use |
|---|---|---|
| `ui9-card-normal`, `-hover`, `-selected`, `-dimmed` | 96 x 48, margins 16 | an item in the stock list: `selected` has a gold rim and a tab on its left, `dimmed` is an item the chosen hero cannot use |
| `ui-icon-frame` | 40 x 40 | the square an item's 32 x 32 icon sits in (on a card, at 2x in the detail panel) |
| `ui-sale-ribbon` | 34 x 13 | over a price tag when the item is on sale; the game writes SALE on it, and the old price struck through beside the tag |
| `ui9-chip` | 28 x 14, margins 6, repeat 16 | a stat on a card (with the stat icon's middle at its left), an ability an item teaches |
| `ui-arrow-up`, `ui-arrow-down` | 7 x 6 | beside a stat in the detail panel: better (green) or worse (red) than what the chosen hero has |
| `ui-lock` | 9 x 10 | on the icon of an item the chosen hero cannot use |
| `ui9-price`, `ui9-price-dear` | 32 x 18, margins 8, repeat 16 | a card's price; `-dear` (a red rim, the number in red) when the party cannot afford it |
| `ui9-scroll-track`, `ui9-scroll-thumb` | 8 x 24 and 6 x 16, margins 4 top and bottom | the list's scrollbar; both stretch down |

Spirit, movement and action on this screen are the game's own point dots (`ui-dot-yellow`, `ui-movement-dot`, `ui-dot-red`), a row each, labelled SPI, MOV and ACT.
