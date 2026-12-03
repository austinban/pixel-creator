# The tavern's stone platform

The dais the recruits stand on in the tavern while the party chooses who to hire (`tools/make_tavern_platform.py`, category **Tavern**), drawn in the ground's projection.
`tavern-platform.png` is one picture in the low structures' format (`../low-structures/README.md`): its footprint is 8 x 8 cells (the corners cut off by the octagon), and it is
drawn with its anchor on the ground point of the middle of the footprint. `tavern-platform.json` has the numbers.

- **The slab**: an octagon of old flagstones one level high on a lower lip of stone, moss creeping in from the rim and hanging over the coursed sides. Its top is flat at
  `top_level` (1): `cell_levels` lists every cell a character can stand on and how many levels up.
- **The dais**: a small octagon of paler dressed stone at the front of the slab's middle, a third of a level higher, a round stone with a cream ring inlaid in its top. The recruit
  in focus stands on it at `focus.at` (footprint coordinates; it is the corner of four cells, so place the character at that exact point, not a cell's middle) and `focus.level`.

To stand a character on it: its feet go on the ground point of the cell's middle (or of `focus.at`), raised `level * 16` pixels.
