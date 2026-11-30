"""The character screen UI kit (make_ui_kit.py): the nine-slices and their margins, the stat squares, the carousel pieces."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from buildcache import assets_of  # noqa: E402

STATES = ['default', 'hover', 'pressed', 'disabled']


class UiKit(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.a = {a['id']: a for a in assets_of('ui-kit')}

    def test_every_piece_is_there(self):
        want = {f'ui9-button-{s}' for s in STATES} | {f'ui9-hire-{s}' for s in STATES} | {'ui9-portrait'} \
            | {f'icon-stat-{s}' for s in ('str', 'dex', 'def', 'spi', 'dev', 'spd')} \
            | {f'ui-carousel-{d}-{s}' for d in ('left', 'right') for s in STATES} | {f'ui-chevron-{d}-{s}' for d in ('left', 'right') for s in ('default', 'hover', 'disabled')} \
            | {'ui-dot-page-on', 'ui-dot-page-off'} \
            | {f'ui9-card-{s}' for s in ('normal', 'hover', 'selected', 'dimmed')} | {'ui-icon-frame', 'ui-sale-ribbon', 'ui9-chip', 'ui-arrow-up', 'ui-arrow-down', 'ui-lock',
                                                                                       'ui9-price', 'ui9-price-dear', 'ui9-scroll-track', 'ui9-scroll-thumb'}
        self.assertEqual(set(self.a), want)
        for a in self.a.values():
            self.assertEqual((a['category'], a['place'], a['folder'], len(a['frames'])), ('UI', 'none', 'ui-kit', 1), a['id'])

    def test_the_nine_slices_match_the_existing_ui(self):
        """The button is the button's own size (48 high, 40 wide caps, 64 to repeat); the portrait frame has the panel's 40 corners."""
        import make_buttons as mb
        import make_panel as mp
        for s in STATES:
            b = self.a[f'ui9-button-{s}']
            self.assertEqual((b['w'], b['h']), (2 * mb.CAP + mb.MID, mb.H))
            m = b['nine_slice']['margins']
            self.assertEqual((m['left'], m['right']), (mb.CAP, mb.CAP))
            self.assertEqual(b['w'] - m['left'] - m['right'], b['nine_slice']['repeat'])
            self.assertGreater(b['h'] - m['top'] - m['bottom'], 0)
            h = self.a[f'ui9-hire-{s}']
            self.assertEqual(h['w'], b['w'])
            self.assertEqual(h['h'], b['h'] + h['nine_slice']['above'])
        p = self.a['ui9-portrait']
        self.assertEqual(set(p['nine_slice']['margins'].values()), {mp.CW})
        self.assertEqual(p['w'] - 2 * mp.CW, mp.TILE)

    def test_the_states_differ(self):
        for kind in ('button', 'hire'):
            self.assertEqual(len({tuple(self.a[f'ui9-{kind}-{s}']['frames'][0]) for s in STATES}), 4, kind)

    def test_the_hire_button_is_gold_not_green(self):
        rows = self.a['ui9-hire-default']['frames'][0]
        body = ''.join(r[44:100] for r in rows[20:40])
        gold = sum(body.count(c) for c in 'tdba')
        green = sum(body.count(c) for c in 'zABs')
        self.assertGreater(gold, 5 * green)

    def test_stat_icons_are_small_squares(self):
        for s in ('str', 'dex', 'def', 'spi', 'dev', 'spd'):
            a = self.a[f'icon-stat-{s}']
            self.assertEqual((a['w'], a['h']), (24, 24), s)
            rows = a['frames'][0]
            self.assertTrue(all(c != '.' for r in rows[1:-1] for c in r[2:-2]), s)       # a filled square, not a loose glyph

    def test_the_shop_pieces(self):
        """The cards are nine-slices that differ by state; every nine-slice's texture is its margins plus at least one repeat."""
        self.assertEqual(len({tuple(self.a[f'ui9-card-{s}']['frames'][0]) for s in ('normal', 'hover', 'selected', 'dimmed')}), 4)
        for a in self.a.values():
            n = a.get('nine_slice')
            if n:
                m = n['margins']
                self.assertGreaterEqual(a['w'] - m['left'] - m['right'], 1, a['id'])
                self.assertGreaterEqual(a['h'] - m['top'] - m['bottom'], 1, a['id'])
        self.assertEqual((self.a['ui-icon-frame']['w'], self.a['ui-icon-frame']['h']), (40, 40))

    def test_only_palette_roles(self):
        import extract_poses as ep
        roles = {c for c, *_ in ep.ROLES} | {'.'}
        for a in self.a.values():
            self.assertTrue(set(''.join(a['frames'][0])) <= roles, a['id'])

    def test_it_goes_to_the_game(self):
        import game_export
        self.assertIn(('sprites/assets/ui-kit', '*.png'), {(e['from'], e['pattern']) for e in game_export.EXPORT['png_folders']})
        self.assertIn('sprites/assets/ui-kit/ui-kit.json', {e['from'] for e in game_export.EXPORT['raw_files']})

    def test_it_is_the_same_every_time(self):
        import make_ui_kit as m
        self.assertEqual([x['frames'] for x in m.build_assets()], [x['frames'] for x in m.build_assets()])


if __name__ == '__main__':
    unittest.main()
