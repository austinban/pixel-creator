# The Bazaar

The Bazaar the party visits, as a real place (`tools/make_bazaar_hall.py`, category **Bazaar**), in two forms from one seeded layout so they match: `bazaar-view.png`, a
512 x 256 picture, and `bazaar.json`, the same Bazaar as data for building it live in the game with the customers walking about. (The old one-picture shop is `../bazaar-shop.png`.)

Three rooms side by side, an armoury in stone, the shop with its counter and shopkeeper, and a goods room, each a 4 x 4 floor of the kit's plank decks (`bld-flat-roof-plank`, frame 0,
its walkable top half a level up) with two straight back walls of the building kit's wall cubes, three levels high, its front open. They stand on one piece of ground built as the
battle maps have it, grass and a cobbled path in front, each column on a block of the ground sheet's dirt.

## The new pieces

In the low structures' format (`../low-structures/README.md`): one picture covering the footprint, anchored at the middle of the footprint on the floor it stands on. Inside a room
that floor is the deck: lift the piece half a level (8 pixels). `bazaar-pieces.json` has every number.

| File | Footprint | What it is to a unit |
|---|---|---|
| `bazaar-counter-3x1.png` | 3 x 1 | blocks |
| `bazaar-shelf-x.png`, `bazaar-shelf-y.png` | 1 x 1 | blocks; its back to -y or -x, to stand against a wall |
| `bazaar-rack.png` | 1 x 1 | blocks |
| `bazaar-table.png` | 1 x 1 | blocks |
| `bazaar-jars.png`, `bazaar-sacks.png` | 1 x 1 | half cover |
| `bazaar-rug-2x2.png` | 2 x 2 | flat, walkable |

## What `bazaar.json` holds

Cells are `(x, z)` in the game's terms.

| Key | What it is |
|---|---|
| `rows` | `rows[z][x]`: `1` a ground cell at height 1, `.` none |
| `floor` | `floor[z][x]`: `d` a room's floor (the deck on it), `w` a wall cell, `s` the cobbled path, `g` grass |
| `deck`, `deck_top_levels` | the deck piece on every `d` cell, and how high its walkable top is |
| `wall` | the rooms' walls as kit pieces `[x, z, level, id]` (`../buildings/buildings.json`) |
| `pieces` | `{piece, cell, size, on}`: a low structure, a Town piece (`town-barrels`, `town-lamp`) or a new one; `on` is `deck` or `ground` |
| `people` | `{base, facing, flip, path}`: the shopkeeper (`keeper: true`, he stays put) and the customers, each with a route of cells to walk there and back |

## Making it live in the game

As the Town (`../town/README.md`): a `BattleGrid` from `rows` (cobbles on `s`, grass on `g`), the deck on every `d` cell as a kit piece at level 0 with its cells walkable half a level
up, every `wall` entry as a raw kit piece (blocked), the pieces through `PieceKit` and these JSON files (lifted on the deck), and the people as the Town's townsfolk walking their
routes, on the deck inside a room and on the ground outside.
