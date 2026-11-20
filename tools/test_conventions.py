"""Tests for the conventions checker: it must pass what is right and catch what is wrong (the characters, walks, weapons and the bow).

    python3 -m unittest discover -s tools -p 'test_*.py'

A check that cannot fail protects nothing, so each rule is shown a good frame and a broken one.
"""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import conventions as cv  # noqa: E402


def bases():
    return {c['id']: c for c in cv.load_bases()['characters']}


class OriginalsFollowTheRules(unittest.TestCase):
    """The rules were measured from the six originals, so they must pass every one."""

    def test_each_original_passes(self):
        for name in ('cleric', 'fighter', 'mage', 'skeleton', 'zombie', 'knight'):
            self.assertEqual(cv.check_base(name, bases()[name]['frames']), [], name)

    def test_generated_bases_pass(self):
        for name in ('human', 'slim', 'ninja', 'dog', 'rat'):
            airborne = getattr(cv.creator_of(name), 'airborne', set())
            self.assertEqual(cv.check_base(name, bases()[name]['frames'], airborne=airborne), [], name)


class FloatersHaveTheirOwnGroundRules(unittest.TestCase):
    """A floater hangs below the ground line and bobs in a band; a person's feet-on-row-27 rule does not apply to it."""

    def frame(self, low, height=26):
        rows = ['.' * 32 for _ in range(32)]
        for y in range(low - height + 1, low + 1):
            rows[y] = '.' + 'O' * 10 + 'a' * 9 + 'O' * 10 + '..'
        return rows

    def ground_problems(self, low, kind):
        return [p for p in cv.check_frame(self.frame(low), 'charging', kind) if 'lowest row' in p or 'feet' in p]

    def test_a_floater_may_hang_below_the_ground_line(self):
        self.assertEqual(self.ground_problems(30, 'floater'), [])
        self.assertTrue(self.ground_problems(30, 'humanoid'))

    def test_a_floater_does_not_rest_on_the_ground_line(self):
        self.assertTrue(self.ground_problems(27, 'floater'))

    def test_the_hover_may_bob_only_so_far(self):
        ok = {'walkingSE': [self.frame(29), self.frame(31)]}
        self.assertEqual(cv.check_hover('x', ok), [])
        far = {'walkingSE': [self.frame(28, 20), self.frame(31, 20), self.frame(27, 20)]}
        self.assertTrue(cv.check_hover('x', far))

    @unittest.skipUnless('spirit' in bases(), 'the spirit base is not built here')
    def test_the_spirit_passes_as_a_floater(self):
        self.assertEqual(cv.kind_of('spirit'), 'floater')
        self.assertEqual(cv.check_base('spirit', bases()['spirit']['frames']), [])


class BreakingARuleIsCaught(unittest.TestCase):
    def setUp(self):
        self.frames = copy.deepcopy(bases()['knight']['frames'])

    def problems(self):
        return cv.check_base('knight', self.frames)

    def test_feet_off_the_ground(self):
        self.frames['chargingSE'][0] = ['.' * 32] * 3 + self.frames['chargingSE'][0][:-3]
        self.assertTrue(any('feet are on row' in p for p in self.problems()))

    def test_touching_the_edge(self):
        row = list(self.frames['chargingSE'][0][10])
        row[0] = 'O'
        self.frames['chargingSE'][0][10] = ''.join(row)
        self.assertTrue(any('keep inside columns' in p for p in self.problems()))

    def test_missing_outline(self):
        # swap every outline pixel of one frame for a body colour
        self.frames['chargingSE'][0] = [line.replace('O', 'a') for line in self.frames['chargingSE'][0]]
        self.assertTrue(any('not outlined' in p for p in self.problems()))

    def test_too_light(self):
        lines = self.frames['attackSE'][0]
        self.frames['attackSE'][0] = [l if y > 20 else '.' * 32 for y, l in enumerate(lines)]
        self.assertTrue(any('too light' in p or 'painted pixels' in p for p in self.problems()))

    def test_too_tall_for_the_pose(self):
        # a slump that stands as tall as a standing figure
        self.frames['weakSE'][0] = self.frames['chargingSE'][0]
        self.assertTrue(any('rows tall' in p and 'weakSE' in p for p in self.problems()))

    def test_not_leaning_into_the_attack(self):
        # the strike frame leaning back as far as the wind-up does
        self.frames['attackSE'][2] = self.frames['attackSE'][0]
        self.assertTrue(any('leans' in p and 'attackSE frame 3' in p for p in self.problems()))

    def test_lean_message_says_which_way(self):
        self.frames['attackSE'][2] = self.frames['attackSE'][0]
        message = next(p for p in self.problems() if 'attackSE frame 3' in p and 'leans' in p)
        self.assertIn('lean further into it', message)

    def test_off_centre(self):
        self.frames['chargingSE'][0] = [('.' * 6 + l)[:32] for l in self.frames['chargingSE'][0]]
        self.assertTrue(any('off centre' in p for p in self.problems()))


class TheWalk(unittest.TestCase):
    def setUp(self):
        self.frames = copy.deepcopy(bases()['knight']['frames'])

    def problems(self):
        return [p for p in cv.check_walk('knight', self.frames)]

    def test_a_head_that_swings_forward_and_back_is_caught(self):
        # every other frame shoved three columns over, the way a rocking walk moves the head
        self.frames['walkingSE'] = [[('.' * 3 + l)[:32] for l in f] if i % 2 else f for i, f in enumerate(self.frames['walkingSE'])]
        self.assertTrue(any('the head moves' in p for p in self.problems()))

    def test_a_walk_with_no_bob_is_caught(self):
        self.frames['walkingSE'] = [self.frames['walkingSE'][0]] * 8
        found = self.problems()
        self.assertTrue(any('bobs' in p for p in found))
        self.assertTrue(any('feet slide only' in p for p in found))

    def test_feet_swinging_through_the_air_are_caught(self):
        raised = [f[2:] + ['.' * 32] * 2 for f in self.frames['walkingSE'][:4]]      # moved up two rows
        self.frames['walkingSE'] = raised + self.frames['walkingSE'][4:]
        self.assertTrue(any('leave the ground' in p for p in self.problems()))

    def test_feet_that_jump_back_and_forth_are_a_stutter(self):
        # every other frame, the bottom three rows (the feet) shoved three columns over
        def jitter(lines):
            low = max(y for y, l in enumerate(lines) if l.strip('.'))
            return [(('.' * 3 + l)[:32] if y > low - 3 else l) for y, l in enumerate(lines)]
        self.frames['walkingNE'] = [jitter(f) if i % 2 else f for i, f in enumerate(self.frames['walkingNE'])]
        self.assertTrue(any('the walk stutters' in p for p in cv.check_walk('knight', self.frames)))

    def test_the_originals_do_not_stutter(self):
        for name in ('cleric', 'fighter', 'mage', 'skeleton', 'zombie', 'knight'):
            self.assertEqual([p for p in cv.check_walk(name, bases()[name]['frames']) if 'stutters' in p], [], name)

    def test_a_bob_that_does_not_repeat_is_caught(self):
        frames = self.frames['walkingSE']
        self.frames['walkingSE'] = frames[:4] + [['.' * 32] * 4 + f[:-4] for f in frames[4:]]
        self.assertTrue(any('repeat every 4 frames' in p for p in self.problems()))


class Builds(unittest.TestCase):
    def test_slim_is_a_declared_choice_that_allows_less_weight_than_standard(self):
        self.assertLess(cv.BUILDS['slim'], cv.BUILDS['standard'])
        self.assertEqual(set(cv.BASE_BUILDS.values()) - set(cv.BUILDS), set())

    def test_only_the_slim_build_gets_the_allowance(self):
        frames = {'chargingSE': [bases()['knight']['frames']['chargingSE'][0]]}
        mass = len(cv.painted(frames['chargingSE'][0]))
        saved = cv.MASS['charging']
        try:
            # make this frame weigh 86% of the lightest original: under the standard 92%, over the slim 80%
            cv.MASS['charging'] = (mass / 0.86, mass / 0.86 * 1.4)
            standard = [p for p in cv.check_movement('knight', frames) if 'too light' in p]
            slim = [p for p in cv.check_movement('slim', frames) if 'too light' in p]
        finally:
            cv.MASS['charging'] = saved
        self.assertTrue(standard)
        self.assertEqual(slim, [])


class The3DPreview(unittest.TestCase):
    def test_a_preview_is_drawn_from_every_view(self):
        import preview3d
        creature = cv.creator_of('human')
        parts, decals = creature.place(preview3d.pick_pose(creature))
        for view in preview3d.VIEWS:
            tile = preview3d.render_view(parts, decals, creature.ramps, preview3d.VIEWS[view], size=120)
            self.assertEqual(tile.size, (120, 120))
            alpha = tile.getchannel('A')
            filled = sum(1 for v in alpha.getdata() if v > 0)
            self.assertGreater(filled, 1500, view)             # something is there
            self.assertLess(filled, 120 * 120 * 0.8, view)      # and it is a figure, not a wall of colour

    def test_a_creator_can_make_a_preview_without_making_sprites(self):
        import preview3d
        for name in ('human', 'dog'):
            sheet = preview3d.render_sheet(cv.creator_of(name), preview3d.pick_pose(cv.creator_of(name)), ['face', 'SE'], size=100)
            self.assertEqual(sheet.size, (200, 118))


class RampsAndWeapons(unittest.TestCase):
    def test_ramp_must_go_light_to_dark(self):
        self.assertTrue(cv.check_ramps({'fur': ('f', 'e', 'a', 'b')}, 'x'))          # dark to light
        self.assertEqual(cv.check_ramps({'fur': ('b', 'a', 'e', 'f')}, 'x'), [])

    def test_ramp_needs_four_palette_roles(self):
        self.assertTrue(cv.check_ramps({'fur': ('b', 'a', 'e')}, 'x'))
        self.assertTrue(cv.check_ramps({'fur': ('b', 'a', 'e', '#')}, 'x'))

    def test_weapon_strips_are_the_right_size_and_share_a_swing(self):
        folder = cv.ROOT / 'sprites' / 'weapons'
        if folder.is_dir():
            self.assertEqual(cv.check_weapons(folder), [])

    def test_a_weapon_strip_of_the_wrong_size_is_caught(self):
        import tempfile

        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            Image.new('RGBA', (128, 32), (255, 0, 0, 255)).save(Path(d) / 'axe-attackNE.png')
            Image.new('RGBA', (192, 48), (255, 0, 0, 255)).save(Path(d) / 'axe-attackSE.png')
            self.assertTrue(any('a strip is' in p for p in cv.check_weapons(d)))


class TheHeldWeapon(unittest.TestCase):
    def test_a_humans_hand_is_on_the_weapon(self):
        folder = cv.ROOT / 'sprites' / 'weapons'
        if folder.is_dir():
            self.assertEqual(cv.check_hand_path(cv.creator_of('human'), folder), [])

    def test_a_hand_in_the_wrong_place_is_caught(self):
        folder = cv.ROOT / 'sprites' / 'weapons'
        if not folder.is_dir():
            self.skipTest('no weapon strips')
        human = copy.deepcopy(cv.creator_of('human'))
        human.poses['attackSE'] = copy.deepcopy(human.poses['attackSE'])
        human.poses['attackSE'][2]['hands']['L'] = (-5.0, -5.0)      # behind the body instead of striking
        self.assertTrue(any('attackSE frame 3' in p for p in cv.check_hand_path(human, folder)))


class WeaponIcons(unittest.TestCase):
    """Every weapon has a 32 x 32 display icon, tied to it by name, and an icon is never left without its weapon."""

    def test_each_icon_is_a_painted_32_square_inside_the_cell(self):
        import make_weapon_icons as wi
        for a in wi.build_icon_assets():
            rows = a['frames'][0]
            self.assertEqual((len(rows), {len(r) for r in rows}), (32, {32}), a['id'])
            painted = [(x, y) for y, r in enumerate(rows) for x, ch in enumerate(r) if ch != '.']
            self.assertGreater(len(painted), 80, a['id'])
            self.assertTrue(all(0 <= x < 32 and 0 <= y < 32 for x, y in painted), a['id'])
            self.assertIn('O', ''.join(rows), f"{a['id']} has no outline")

    def test_a_weapon_without_an_icon_and_an_icon_without_a_weapon_are_both_caught(self):
        import make_weapon_icons as wi
        strips = [{'id': f'weapon-axe-{f}', 'weapon': 'Axe', 'category': 'Weapons'} for f in ('ne', 'se')]
        icon = {'id': 'icon-weapon-axe', 'icon_for': 'axe'}
        self.assertEqual(wi.link_icons(strips + [icon]), [])
        self.assertEqual({a['icon'] for a in strips}, {'icon-weapon-axe'})
        self.assertTrue(any('has no display icon' in p for p in wi.link_icons([dict(a) for a in strips])))
        self.assertTrue(any('no such weapon' in p for p in wi.link_icons([icon])))

    def test_every_weapon_in_the_built_assets_has_its_icon(self):
        import json
        path = cv.ROOT / 'assets' / 'data.js'
        if not path.exists():
            self.skipTest('assets are not built')
        text = path.read_text()
        data = json.loads(text[text.index('{'):text.rindex('}') + 1])
        by_id = {a['id']: a for a in data['assets']}
        weapons = [a for a in data['assets'] if a.get('weapon')]
        self.assertTrue(weapons)
        for a in weapons:
            self.assertIn(a.get('icon'), by_id, f"{a['id']} has no display icon")
            self.assertEqual(by_id[a['icon']]['icon_for'], a['id'][len('weapon-'):-3], a['id'])


if __name__ == '__main__':
    unittest.main()


class EyesAreTallSlits(unittest.TestCase):
    """Every person's open eyes are tall vertical slits, not dots."""

    def test_every_person_has_tall_eyes(self):
        for name in cv.CREATORS:
            creator = cv.creator_of(name)
            if getattr(creator, 'kind', 'humanoid') == 'humanoid':
                self.assertEqual(cv.check_eyes(creator, name), [], name)

    def test_dot_eyes_are_caught(self):
        class Dotty:
            kind = 'humanoid'
            tall_eyes = False
        self.assertTrue(cv.check_eyes(Dotty(), 'dotty'))

    def test_other_creatures_are_not_asked(self):
        class Beast:
            kind = 'creature'
        self.assertEqual(cv.check_eyes(Beast(), 'beast'), [])


class EveryPersonHasTheBow(unittest.TestCase):
    """The bow animation is standard: a generated person without it is caught."""

    def test_generated_people_have_it(self):
        for name, ch in ((c['id'], c) for c in cv.load_bases()['characters']):
            self.assertEqual(cv.check_bow(name, ch['frames']), [], name)

    def test_missing_bow_is_caught(self):
        frames = {k: v for k, v in bases()['slim']['frames'].items() if not k.startswith('bow')}
        self.assertTrue(cv.check_bow('slim', frames))

    def test_exempt_and_original_characters_are_not_asked(self):
        self.assertEqual(cv.check_bow('undead', {}), [])
        self.assertEqual(cv.check_bow('knight', {}), [])
        self.assertEqual(cv.check_bow('rat', {}), [])


class TheBlightShepherd(unittest.TestCase):
    """The Blight Shepherd is a registered person: a kneeler, with a generator that makes the whole set inside the conventions."""

    def test_it_is_registered_as_a_kneeling_person(self):
        self.assertIn('blight-shepherd', cv.CREATORS)
        self.assertIn('blight-shepherd', cv.KNEELERS)
        self.assertEqual(cv.kind_of('blight-shepherd'), 'humanoid')

    def test_its_ramps_and_eyes_are_valid_and_its_crook_is_part_of_the_body(self):
        creature = cv.creator_of('blight-shepherd')
        self.assertEqual(cv.check_ramps(creature.ramps, 'blight-shepherd'), [])
        self.assertEqual(cv.check_eyes(creature, 'blight-shepherd'), [])
        self.assertEqual(len(creature.poses['walkingNE']), 8)
        self.assertEqual(len(creature.poses['attackSE']), 4)
