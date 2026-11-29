# Menu buttons: Party and Map

Two round icon buttons (and the Party one's pulsing alert loop) for the game's menu, each a **48 x 48** brass medallion with the icon embossed on a dark glass face (`tools/make_menu_buttons.py`, category **UI**). Palette roles only, lit from the upper left.

| File | Icon |
|---|---|
| `ui-menu-party.png` | three heroes, the front one in brick red |
| `ui-menu-map.png` | a folded chart with a lake, a hill, a dotted route and a red X |

Each file is **three 48 x 48 cells side by side**, left to right: **default** (dark glass, gold icon), **hovered** (glass lit blue, icon brighter) and **active** (cyan ring, icon cyan-white and pressed one pixel down: the chosen menu, and while pressed). `menu-buttons.json` has the cell size, the state order and where the icon sits. The button has no label; the game draws its own.

## Level ups pending (Party)

`ui-menu-party-alert.png` is the Party button's own loop for when a hero has a level up waiting: **8 frames at 8 fps**, laid out in a row of the sheet like any animation (`menu-buttons.json` has `alert`). One slow pulse: the rim goes from brass to bright cream and gold, the glass shifts from indigo through plum to magenta, the inner ring and the icon's halo go from amber to yellow, and a gold up-arrow badge at the top right bobs a pixel. Play it **instead of the default cell** while level ups are pending; while the pointer is on the button or it is the chosen menu, use the **hovered** or **active** cell of `ui-menu-party.png` (the badge is not in those, so draw it yourself or keep playing the loop if you want it shown then).

## Using one

- Draw at whole pixels with nearest-neighbour scaling (`imageSmoothingEnabled = false`), at the same scale as the rest of the UI.
- Cut the cell by state: `sx = stateIndex * 48`, `sw = sh = 48`. The corners of the cell are empty, so it hit-tests as a circle of about 47 pixels across.
- Give the hit area a circle, not the square cell.

## Adding another

A new menu icon (inventory, settings...) is one more function in `ICONS` in `tools/make_menu_buttons.py` that draws 24 x 24 layered codes, and its code letters in `TREAT`; then `python3 tools/make_assets.py --png-dir sprites/assets` rebuilds this folder.
