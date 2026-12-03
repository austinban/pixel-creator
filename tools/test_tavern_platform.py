"""The tavern's stone platform (make_tavern_platform.py): its format, the cells to stand on and the dais for the recruit in focus."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from buildcache import assets_of  # noqa: E402


class TavernPlatform(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        import make_tavern_platform
        cls.m = make_tavern_platform
        cls.a = {a['id']: a for a in assets_of('tavern')}

    def test_one_piece_in_the_low_structures_format(self):
        self.assertEqual(sorted(self.a), ['tavern-platform'])
        a = self.a['tavern-platform']
        n = self.m.N
        self.assertEqual((a['category'], a['folder'], a['place']), ('Tavern', 'tavern', 'ground'))
        self.assertEqual(a['w'], 16 * (n + n) + 12)
        self.assertEqual(a['anchor']['x'], a['w'] // 2)
        self.assertEqual(a['footprint']['size'], [n, n])

    def test_the_slab_and_the_dais_can_be_stood_on(self):
        levels = self.a['tavern-platform']['cell_levels']
        self.assertGreaterEqual(sum(1 for v in levels.values() if v == self.m.TOP), 30)
        self.assertNotIn('0,0', levels)                                         # the corners are cut off
        focus = self.a['tavern-platform']['focus']
        self.assertGreater(focus['level'], self.m.TOP)
        fx, fy = focus['at']
        self.assertGreater(fx + fy, self.m.N)                                   # at the front half of the slab
        self.assertGreaterEqual(self.m.octagon_edge(fx, fy, self.m.N / 2 - self.m.INSET), focus['radius'] - 0.05)     # and the dais stays on the slab

    def test_it_goes_to_the_game(self):
        import game_export
        self.assertIn(('sprites/assets/tavern', 'tavern-*.png'), {(e['from'], e['pattern']) for e in game_export.EXPORT['png_folders']})
        self.assertIn('sprites/assets/tavern/tavern-platform.json', {e['from'] for e in game_export.EXPORT['raw_files']})

    def test_it_is_the_same_every_time(self):
        self.assertEqual(self.m.render()[0], self.m.render()[0])


if __name__ == '__main__':
    unittest.main()
