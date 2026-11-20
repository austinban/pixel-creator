"""Tests for the corrupted twins (tools/make_corrupted_twins.py): a twin is the same picture in the same place, only corrupted.

    python3 -m unittest discover -s tools -p 'test_twins.py'
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from buildcache import assets_of  # noqa: E402
import make_corrupted_twins as mt  # noqa: E402
import extract_poses as ep  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SAME = ('w', 'h', 'cols', 'rows', 'fps', 'anchor', 'kind', 'place', 'footprint', 'walkable', 'levels', 'top_cover', 'cover', 'connector', 'cell_levels', 'walkable_cells', 'run', 'blocks')


class Twins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs = [(rec, opts) for _, rec, opts in mt.sources()]
        cls.twins = {a['id']: a for a in assets_of('corrupted-twins')}
        cls.known = {c for c, *_ in ep.ROLES}

    def test_there_is_a_twin_for_every_source_and_nothing_else(self):
        self.assertEqual(set(self.twins), {r['id'] + '-corrupted' for r, _ in self.pairs})
        self.assertGreater(len(self.twins), 200)

    def test_a_twin_id_is_new_and_names_its_original(self):
        every = {a['id'] for u in ('rocks', 'stairs', 'scaffold-stairs', 'ruins', 'low-structures', 'graveyard', 'bridges', 'water-props', 'trees', 'buildings', 'building-decks',
                                   'corrupted-terrain', 'fungi') for a in assets_of(u)}
        for rec, _ in self.pairs:
            tid = rec['id'] + '-corrupted'
            self.assertNotIn(tid, every)
            self.assertEqual(self.twins[tid]['twin_of'], rec['id'])

    def test_a_twin_keeps_size_anchor_footprint_and_every_rule_of_its_original(self):
        for rec, _ in self.pairs:
            t = self.twins[rec['id'] + '-corrupted']
            for key in SAME:
                self.assertEqual(t.get(key), rec.get(key), f"{rec['id']}: {key}")
            self.assertEqual(len(t['frames']), len(rec['frames']))

    def test_a_twin_paints_every_pixel_its_original_paints_and_stays_inside_the_frame(self):
        for rec, opts in self.pairs:
            t = self.twins[rec['id'] + '-corrupted']
            for fa, fb in zip(rec['frames'], t['frames']):
                self.assertEqual((len(fa), len(fa[0])), (len(fb), len(fb[0])), rec['id'])
                for ra, rb in zip(fa, fb):
                    for a, b in zip(ra, rb):
                        if a != '.':
                            self.assertNotEqual(b, '.', rec['id'])

    def test_a_piece_that_is_stood_on_or_joined_to_another_keeps_exactly_its_silhouette(self):
        for rec, opts in self.pairs:
            if not opts.get('flat'):
                continue
            t = self.twins[rec['id'] + '-corrupted']
            for fa, fb in zip(rec['frames'], t['frames']):
                for ra, rb in zip(fa, fb):
                    for a, b in zip(ra, rb):
                        self.assertEqual(a == '.', b == '.', rec['id'])
        walkable = [r for r, o in self.pairs if r.get('walkable')]
        self.assertTrue(walkable)
        self.assertTrue(all(o.get('flat') for r, o in self.pairs if r.get('walkable')))

    def test_a_twin_only_grows_at_the_top_edge_and_only_a_little(self):
        """Caps on a blocker rise into the empty rows above the picture; nothing is added low down or in quantity."""
        for rec, opts in self.pairs:
            if opts.get('flat'):
                continue
            t = self.twins[rec['id'] + '-corrupted']
            for fa, fb in zip(rec['frames'], t['frames']):
                ys = [y for y, r in enumerate(fa) if any(c != '.' for c in r)]
                top, bottom = min(ys), max(ys)
                area = sum(c != '.' for r in fa for c in r)
                added = [(x, y) for y, r in enumerate(fb) for x, c in enumerate(r) if c != '.' and fa[y][x] == '.']
                self.assertLess(len(added), 0.12 * area + 30, rec['id'])
                for x, y in added:
                    self.assertLess(y, top + 0.8 * (bottom - top + 1), f"{rec['id']}: grew low at {x},{y}")

    def test_a_twin_really_changed_and_uses_only_palette_roles(self):
        for rec, _ in self.pairs:
            t = self.twins[rec['id'] + '-corrupted']
            self.assertLessEqual(set(''.join(''.join(f) for f in t['frames'])) - {'.'}, self.known, rec['id'])
            self.assertNotEqual(t['frames'], rec['frames'], rec['id'] + ' is identical to its original')

    def test_the_marks_are_the_same_on_every_frame_of_an_animation(self):
        # the lanterns' frames differ only in their own glow: growth is hashed from the position, so a pixel that is the same in two source frames is the same in the twin
        for rec, _ in self.pairs:
            if len(rec['frames']) < 2 or rec['kind'] != 'animation':
                continue
            t = self.twins[rec['id'] + '-corrupted']
            same = diff = 0
            for k in range(len(rec['frames']) - 1):
                for ya, yb, za, zb in zip(rec['frames'][k], rec['frames'][k + 1], t['frames'][k], t['frames'][k + 1]):
                    for a, b, c, d in zip(ya, yb, za, zb):
                        if a == b:
                            same += 1
                            diff += c != d
            self.assertLess(diff, same * 0.01, rec['id'])

    def test_it_is_deterministic(self):
        rec, opts = self.pairs[10]
        self.assertEqual(mt.twin_of(rec, **opts)['frames'], mt.twin_of(rec, **opts)['frames'])

    def test_the_ground_sheets_missing_cells_are_drawn_where_the_original_is_painted(self):
        ground = mt.GROUND
        if not ground.exists():
            self.skipTest('ground.png is not committed and is not here')
        extras = mt.ground_extras()
        self.assertIn((0, 1), extras)
        self.assertIn((1, 1), extras)
        self.assertGreater(len(extras), 20)


if __name__ == '__main__':
    unittest.main()
