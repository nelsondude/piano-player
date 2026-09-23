import unittest
from piano_player.composition import compose
from piano_player.customization import normalize
from piano_player.styles import STYLES


class CustomizationTests(unittest.TestCase):
    def test_earlier_pattern_preference_migrates_without_changing_an_explicit_new_choice(self):
        self.assertEqual(normalize({'pattern_focus':'arpeggios'})['right_hand'],'arpeggios')
        self.assertEqual(normalize({'pattern_focus':'arpeggios','right_hand':'auto'})['right_hand'],'auto')

    def test_invalid_controls_fail_early(self):
        for value in ([], 1, {'unknown': .2}, {'pace': True}, {'touch': float('nan')}, {'texture': -1},
                      {'right_hand': 'unknown'}, {'chord_shape':'unknown'}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                compose(710, customization=value)

    def test_neutral_is_default_and_settings_are_reproducible(self):
        for style in STYLES:
            self.assertEqual(compose(710, style=style), compose(710, style=style, customization=normalize()))
            settings = {'pace': .2, 'texture': .8, 'touch': .3}
            self.assertEqual(compose(711, style=style, customization=settings), compose(711, style=style, customization=settings))

    def test_pace_changes_duration_without_changing_notes_or_harmony(self):
        for style in STYLES:
            slow, quick = [compose(710, style=style, customization={'pace': value}) for value in (0, 1)]
            self.assertAlmostEqual(slow['duration'] / quick['duration'], 1.5, places=5)
            signature = lambda p: [(n['pitch'], n['beat'], n['velocity'], n['role']) for n in p['notes']]
            self.assertEqual(signature(slow), signature(quick))
            self.assertEqual([b['chord'] for b in slow['bars']], [b['chord'] for b in quick['bars']])

    def test_texture_preserves_theme_and_rests_and_adds_support(self):
        for style in STYLES:
            for seed in range(710, 720):
                pieces = [compose(seed, style=style, customization={'texture': value}) for value in (0, .5, 1)]
                support = lambda p: [n for n in p['notes'] if n['role'].startswith(('accompaniment', 'flowing-pulse'))]
                counts = [len(support(p)) for p in pieces]
                self.assertEqual(counts[0], 0)
                self.assertLess(counts[0], counts[1])
                self.assertLess(counts[1], counts[2])
                lead = lambda p: [(n['pitch'], n['beat']) for n in p['notes'] if n['role'] in ('motif', 'resolution')]
                self.assertEqual(lead(pieces[0]), lead(pieces[2]))
                self.assertTrue(all(pieces[2]['bars'][n['bar']]['section'] not in ('retreat', 'coda') for n in support(pieces[2])))

    def test_touch_changes_attacks_preserving_score_and_dynamic_arc(self):
        for style in STYLES:
            gentle, emphatic = [compose(710, style=style, customization={'touch': value}) for value in (0, 1)]
            signature = lambda p: [(n['pitch'], n['beat'], n['role']) for n in p['notes']]
            self.assertEqual(signature(gentle), signature(emphatic))
            self.assertTrue(all(a['velocity'] < b['velocity'] for a, b in zip(gentle['notes'], emphatic['notes'])))
            for piece in (gentle, emphatic):
                average = lambda section: sum(n['velocity'] for n in piece['notes'] if piece['bars'][n['bar']]['section'] == section and n['role'] == 'motif') / sum(piece['bars'][n['bar']]['section'] == section and n['role'] == 'motif' for n in piece['notes'])
                self.assertGreater(average('development'), average('question') + 8)
                self.assertLess(average('coda'), average('development') - 8)
