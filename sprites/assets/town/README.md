# The Town

The Town the party visits, made by `tools/make_town.py` in pixel-creator. It comes in two forms, built from one layout so they match:

- **`town-view.png`**: a 512 x 256 picture (twice as wide as tall, transparent background), the bazaar's companion. Use it wherever a still is enough (a menu, a loading card, the map pin's hover).
- **`town.json`**: the same town as data, for building it **live** in the game, with the townsfolk walking about.

The new pieces the live town needs, which the game did not have, are here as sheets. Everything else it uses is art the game already syncs: the building kit (its chimneys included: `chimney-ne` on `bld-extras`), the low structures, the trees, the ground and the characters.

## The new pieces

Each piece is drawn in the low structures' format (see `low-structures/README.md`): the ground's projection, one picture covering the footprint, **anchored at the middle of the footprint on the ground**. Sheets are frames side by side. `town-pieces.json` has every number.

| File | Footprint | Frames | What it is to a unit |
|---|---|---|---|
| `town-well.png` | 1 x 1 | 1 | blocks |
| `town-lamp.png` | 1 x 1 | 4 at 6 fps, looping (the flame flickers) | blocks, gives light |
| `town-bench-x.png`, `town-bench-y.png` | 1 x 1 | 1 | half-height cover |
| `town-signpost.png` | 1 x 1 | 1 | blocks |
| `town-barrels.png` | 1 x 1 | 1 | blocks, full-height cover |
| `town-flowers-a.png`, `town-flowers-b.png` | 1 x 1 | 1 | flat: walk over it, draw it with the ground |
| `town-bunting-x.png` (2 x 1), `town-bunting-y.png` (1 x 2) | 2 cells | 4 at 4 fps, looping (the flags sway) | the poles block; the cells between them do not |
| `town-smoke.png` | none (16 x 40) | 8 at 6 fps, looping | decoration: anchor its bottom middle on a chimney's top |

## What `town.json` holds

The town's cells are `(x, z)` in the game's terms (pixel-creator calls the second one `y`).

| Key | What it is |
|---|---|
| `size` | `[width, depth]` of the grid in cells |
| `rows` | `rows[z][x]`: `1` is a ground cell at height 1, `.` is no ground. The town is one level; its shape is irregular, so many cells are `.` |
| `surfaces` | `surfaces[z][x]`: `s` is cobbles (the street and the square), `g` is grass |
| `buildings` | the game's own building definitions, the ones `BuildingPieces.generate` reads: `{kind, x, z, w, d, storeys` or `levels, material, roof, ridge, door, door_at, brace, belfry, weather, seed}` |
| `kit_pieces` | the same buildings already laid out as kit pieces `[x, z, level, id]`, **chimneys included** (the definitions have no chimneys) |
| `pieces` | `{piece, cell, size}`: a low structure (`low-*`) or a new `town-*` piece. `cell` is the footprint's back corner (smallest x and z) |
| `trees` | `{tree, cell}`: an id from `trees.json` |
| `smoke` | `[x, z, level]`: a chimney top. Put `town-smoke`'s anchor on the middle of that cell, `level` levels up |
| `people` | `{base, facing, flip, path}`: a character set, the sprite it stands in, whether to mirror it, and a route of cells to walk, there and back |

## Making it live in the game

This works with what the game already has: `BattleGrid`, `BuildingRenderer`, `PieceKit`, `UnitSpriteSet`, `GridPathfinder` and `ArtScale`. It needs one new scene and no new rendering system.

### 1. How the files get to the game

The game's sync brings this folder across: the `town-*.png` sheets and `town-view.png` go to `assets/sprites/town/` (`tools/game_export.py`, `EXPORT`), and `town.json` and `town-pieces.json` beside them (`raw_files`). Run `python3 tools/sync_sprites.py` in the game after this repo's commit is in; the sync reads a commit, not the working tree.

### 2. The ground

Build a `BattleGrid` the way the battle maps do: one `GridTile` per `1` in `rows`, at height 1, with the surface from `surfaces` (`s` is the cobble/stone surface the market map uses, `g` is grass). Cells marked `.` have no tile. The shape is irregular, so the grid is sparse, which `BattleGrid` already handles (`has_cell`). Then let the usual ground builder turn it into columns. The picture's earth base is the same idea as the game's `COLUMN_SKIRT`.

### 3. The buildings

Pass `town.json`'s `buildings` straight to `BuildingRenderer.render(grid, buildings, parent, time, view_turn)`. The definitions use the game's own keys, so the houses, the chapel and the bell tower come out as `BuildingPieces` lays them out, turning with the view like any other building.

**Chimneys:** the definitions don't have chimneys. Either add `chimney-ne` pieces from `kit_pieces` (the entries whose id starts with `chimney`) as extra pieces, or teach `BuildingPieces` a `chimney` key. The smoke goes on those chimneys.

### 4. The pieces and the trees

- **Low structures:** place them exactly as `MarketMap.pieces()` does, `{"piece": id, "cell": Vector2i(x, z)}`, through `PieceKit`. They keep their walkable tops and cover.
- **The `town-*` pieces:** teach `PieceKit` to read `assets/sprites/town/town-pieces.json` next to `low-structures.json`. It has the same fields: footprint, anchor, `blocks` / `walkable`.
  - The animated ones (`fps > 0`) become an `AnimatedSprite3D` instead of a `Sprite3D`: frames sliced from the sheet, looping at `fps`, `pixel_size = ArtScale.PIXEL_SIZE`, billboarded like the other props.
  - The flower beds are flat: draw them on the ground, under everything.
- **Trees:** as the battle maps place them, from `trees.json`.
- **Smoke:** an `AnimatedSprite3D` per entry in `smoke`, its bottom middle on the chimney's top (`grid.world_position(cell)` raised `level * 16` art pixels with `ArtScale.pixels_to_height`), 8 frames at 6 fps, looping. Start each one on a different frame so they don't puff in step.

### 5. The people

The townsfolk aren't combat units, so give them a small node of their own (a `Townsperson`), not a `Unit`:

1. **Sprite:** an `AnimatedSprite3D` with the frames from `UnitSpriteSet.load_set("res://assets/sprites/<base>", <base>)`, the same as units, at `ArtScale.PIXEL_SIZE`, feet on the cell (row 27 of the 32 x 32 cell is the ground).
2. **Walking:** take `path`, and tween from `grid.world_position(cell)` to the next one at about 1.5 cells a second, playing `walking` in the facing of the step. Use the same rule as `UnitMotion._turn_between`:
   - a step to +x plays `walkingSE`,
   - to -z plays `walkingNE`,
   - to -x and +z play those two mirrored (`flip_h`).
3. **Pausing:** at each end of the path, stand for 1 to 4 seconds (random) in `charging` (the standing pose), then walk back.
4. **Wandering instead (optional):** once a person reaches the end, pick a new goal among the cobbled cells and ask `GridPathfinder.path_to` for the way. Only street and square cells with no blocking piece count as walkable, so people stay on the paving and walk round the stalls.
5. **Not bumping into each other:** keep a small dictionary of the cells people are standing on or stepping into. If the next cell is taken, wait half a second and try again, or turn round. It's a town, not a battle, so walking through each other now and then is fine too.
6. **Starting:** start everyone at a random point along their path and a random time into their pause, so they don't all set off together.

### 6. The scene

A `TownScene` (`Node3D`) that:
- loads `town.json`,
- builds the grid, buildings, pieces, trees, smoke and people as above,
- sits under the battle camera's fixed angle (the 30 degree pitch `ArtScale` assumes), framed on the middle of the street,
- puts the town UI over it: the bazaar, the rest and the shops.

`TimeOfDay` lights the buildings as on the battlefield. A dusk town with the lamps lit is a nice touch, since the lamps are marked `light`.

### Checking it

- The live town at its default view should match `town-view.png`, building for building.
- People should only walk on cobbles and never through a stall, the well or a lamp.
- Every animated piece should loop without a jump: frame 1 follows the last cleanly.
