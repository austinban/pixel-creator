"""The Bazaar as a real place (make_bazaar_hall.py): the new pieces, the picture and the layout the game builds it live from."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from buildcache import assets_of  # noqa: E402

NEW = ['bazaar-counter-3x1', 'bazaar-shelf-x', 'bazaar-shelf-y', 'bazaar-rack', 'bazaar-table', 'bazaar-jars', 'bazaar-sacks', 'bazaar-rug-2x2']


class BazaarHall(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        import make_bazaar_hall
        cls.m = make_bazaar_hall
        cls.assets = {a['id']: a for a in assets_of('bazaar-hall')}
        cls.layout = make_bazaar_hall.Layout().to_json()

    def test_the_pieces_and_the_picture(self):
        self.assertEqual(sorted(self.assets), sorted(NEW + ['bazaar-view']))
        view = self.assets['bazaar-view']
        self.assertEqual((view['w'], view['h']), (512, 256))
        for pid in NEW:
            a = self.assets[pid]
            fx, fy = a['footprint']['size']
            self.assertEqual(a['w'], 16 * (fx + fy) + 12, pid)                  # the low structures' format
            self.assertEqual(a['anchor']['x'], a['w'] // 2, pid)

    def test_three_rooms_with_straight_walls(self):
        self.assertEqual(len(self.m.Layout().rooms), 3)
        for room in self.m.Layout().rooms:
            wx, wy = room['corner']
            self.assertEqual(room['walls'], {(wx + i, wy) for i in range(self.m.ROOM + 1)} | {(wx, wy + j) for j in range(self.m.ROOM + 1)})
        floor = {(x, y) for y, r in enumerate(self.layout['floor']) for x, c in enumerate(r) if c == 'd'}
        self.assertEqual(len(floor), 3 * self.m.ROOM ** 2)

    def test_every_id_exists_and_goes_to_the_game(self):
        import json
        import game_export
        root = Path(__file__).resolve().parent.parent
        kit = json.loads((root / 'sprites' / 'assets' / 'buildings' / 'buildings.json').read_text())['pieces']
        self.assertFalse({p[3] for p in self.layout['wall']} - set(kit))
        known = {a['id'] for a in assets_of('low-structures')} | {a['id'] for a in assets_of('town')} | set(NEW)
        for p in self.layout['pieces']:
            self.assertIn(p['piece'], known)
        self.assertEqual(self.layout['deck'], 'bld-flat-roof-plank')
        self.assertIn(('sprites/assets/bazaar-hall', 'bazaar-*.png'), {(e['from'], e['pattern']) for e in game_export.EXPORT['png_folders']})
        self.assertTrue({'sprites/assets/bazaar-hall/bazaar.json', 'sprites/assets/bazaar-hall/bazaar-pieces.json'} <= {e['from'] for e in game_export.EXPORT['raw_files']})

    def test_people_walk_the_floor_and_the_ground_and_never_through_a_piece(self):
        walkable = {(x, y) for y, r in enumerate(self.layout['floor']) for x, c in enumerate(r) if c in 'dsg'}
        blocked = {(p['cell'][0] + i, p['cell'][1] + j) for p in self.layout['pieces'] if p['piece'] != 'bazaar-rug-2x2'
                   for i in range(p['size'][0]) for j in range(p['size'][1])}
        keepers = [f for f in self.layout['people'] if f.get('keeper')]
        self.assertEqual(len(keepers), 1)
        self.assertGreaterEqual(len(self.layout['people']), 5)
        for f in self.layout['people']:
            path = [tuple(c) for c in f['path']]
            self.assertTrue(set(path) <= walkable, f['base'])
            self.assertFalse(set(path) & blocked, f['base'])
            for a, b in zip(path, path[1:]):
                self.assertEqual(abs(a[0] - b[0]) + abs(a[1] - b[1]), 1, f['base'])

    def test_the_registry_lists_every_person_as_an_input(self):
        import registry
        unit = next(u for u in registry.UNITS if u.name == 'bazaar-hall')
        want = {b for b, _ in self.m.FOLK} | {self.m.KEEPER[0]}
        self.assertEqual({Path(p).name for p in unit.inputs if Path(p).name != 'ground.png'}, want)

    def test_it_is_the_same_every_time(self):
        self.assertEqual(self.m.Layout().to_json(), self.layout)


if __name__ == '__main__':
    unittest.main()
