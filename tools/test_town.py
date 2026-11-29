"""The Town (make_town.py): the new pieces, the picture and the layout the game builds the live town from."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from buildcache import assets_of  # noqa: E402

NEW = ['town-well', 'town-lamp', 'town-bench-x', 'town-bench-y', 'town-signpost', 'town-barrels', 'town-flowers-a', 'town-flowers-b', 'town-bunting-x', 'town-bunting-y', 'town-smoke']


class Town(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        import make_town
        cls.mt = make_town
        cls.assets = {a['id']: a for a in assets_of('town')}
        cls.layout = make_town.Layout().to_json()

    def test_the_new_pieces_and_the_picture(self):
        self.assertEqual(sorted(self.assets), sorted(NEW + ['town-view']))
        for pid in NEW:
            a = self.assets[pid]
            self.assertEqual((a['category'], a['folder']), ('Town', 'town'), pid)
            for f in a['frames']:
                self.assertEqual((len(f), {len(r) for r in f}), (a['h'], {a['w']}), pid)
        view = self.assets['town-view']
        self.assertEqual((view['w'], view['h'], len(view['frames'])), (512, 256, 1))

    def test_pieces_are_in_the_low_structures_format(self):
        """One cell is a 32 x 16 diamond: a picture is 16 * (fx + fy) + 12 wide, anchored on the middle of its footprint (its centre column)."""
        for pid in NEW:
            a = self.assets[pid]
            if pid == 'town-smoke':
                self.assertEqual((a['anchor']['x'], a['anchor']['y']), (a['w'] // 2, a['h'] - 1))
                continue
            fx, fy = a['footprint']['size']
            self.assertEqual(a['w'], 16 * (fx + fy) + 12, pid)
            self.assertEqual(a['anchor']['x'], a['w'] // 2, pid)

    def test_animations_loop_and_change(self):
        for pid, n, fps in (('town-lamp', 4, 6), ('town-bunting-x', 4, 4), ('town-bunting-y', 4, 4), ('town-smoke', 8, 6)):
            a = self.assets[pid]
            self.assertEqual((a['kind'], len(a['frames']), a['fps']), ('animation', n, fps), pid)
            self.assertGreater(len({tuple(f) for f in a['frames']}), 1, pid)

    def test_every_id_the_layout_uses_exists_and_goes_to_the_game(self):
        import json
        import game_export
        root = Path(__file__).resolve().parent.parent
        kit = json.loads((root / 'sprites' / 'assets' / 'buildings' / 'buildings.json').read_text())['pieces']
        low = {a['id'] for a in assets_of('low-structures')}
        trees = {a['id'] for a in assets_of('trees')}
        self.assertFalse({p[3] for p in self.layout['kit_pieces']} - set(kit))
        for p in self.layout['pieces']:
            self.assertTrue(p['piece'] in low or p['piece'] in NEW, p['piece'])        # nothing from a family the game does not take (the destructibles)
        self.assertFalse({t['tree'] for t in self.layout['trees']} - trees)
        folders = {(e['from'], e['pattern']) for e in game_export.EXPORT['png_folders']}
        self.assertIn(('sprites/assets/town', 'town-*.png'), folders)
        self.assertIn('sprites/assets/low-structures', {f for f, _ in folders})
        raw = {e['from'] for e in game_export.EXPORT['raw_files']}
        self.assertTrue({'sprites/assets/town/town.json', 'sprites/assets/town/town-pieces.json'} <= raw)

    def test_buildings_are_the_games_own_definitions(self):
        keys = {'kind', 'x', 'z', 'w', 'd', 'material', 'seed'}
        kinds = {b['kind'] for b in self.layout['buildings']}
        self.assertEqual(kinds, {'house', 'tower'})
        for b in self.layout['buildings']:
            self.assertTrue(keys <= set(b), b)
            self.assertIn('storeys' if b['kind'] == 'house' else 'levels', b)
        self.assertGreaterEqual(len(self.layout['buildings']), 8)
        self.assertTrue(any(b['kind'] == 'tower' and b.get('belfry') for b in self.layout['buildings']), 'the chapel has its bell tower')
        chimneys = [p for p in self.layout['kit_pieces'] if p[3].startswith('chimney')]
        self.assertEqual(len(chimneys), len(self.layout['smoke']))

    def test_the_ground_is_one_piece(self):
        rows = self.layout['rows']
        cells = {(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == '1'}
        seen, todo = set(), [next(iter(sorted(cells)))]
        while todo:
            c = todo.pop()
            if c in seen:
                continue
            seen.add(c)
            todo += [(c[0] + dx, c[1] + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (c[0] + dx, c[1] + dy) in cells]
        self.assertEqual(seen, cells)
        for y, r in enumerate(self.layout['surfaces']):
            for x, c in enumerate(r):
                self.assertEqual(c != '.', (x, y) in cells)

    def test_people_walk_on_the_paving_and_never_through_a_piece(self):
        paved = {(x, y) for y, r in enumerate(self.layout['surfaces']) for x, c in enumerate(r) if c == 's'}
        under = {(p['cell'][0] + i, p['cell'][1] + j) for p in self.layout['pieces'] for i in range(p['size'][0]) for j in range(p['size'][1])}
        self.assertGreaterEqual(len(self.layout['people']), 8)
        for person in self.layout['people']:
            path = [tuple(c) for c in person['path']]
            self.assertTrue(set(path) <= paved, person['base'])
            self.assertFalse(set(path) & under, person['base'])
            for a, b in zip(path, path[1:]):
                self.assertEqual(abs(a[0] - b[0]) + abs(a[1] - b[1]), 1, person['base'])     # one step at a time

    def test_the_registry_lists_every_townsperson_as_an_input(self):
        import registry
        unit = next(u for u in registry.UNITS if u.name == 'town')
        self.assertEqual({Path(p).name for p in unit.inputs if Path(p).name != 'ground.png'}, {b for b, _ in self.mt.FOLK})

    def test_it_is_the_same_every_time(self):
        self.assertEqual(self.mt.Layout().to_json(), self.layout)


if __name__ == '__main__':
    unittest.main()
