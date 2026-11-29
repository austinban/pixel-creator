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

Spirit, movement and action on this screen are the game's own point dots (`ui-dot-yellow`, `ui-movement-dot`, `ui-dot-red`), a row each, labelled SPI, MOV and ACT.
