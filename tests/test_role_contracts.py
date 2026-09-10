"""Feedback regressions at the composed-score and complete-plan seams."""
import unittest
from itertools import groupby
from piano_player.composition import compose, _allocate_story

class RoleContractTests(unittest.TestCase):
    def test_be89_answer_and_retreat_do_not_form_tonic_plateaus(self):
        p=compose(2044138302,96,tonic=9,style='driving',blueprint='developmental_arch',mode='dorian',meter='12/8',coherence=1)
        for role,maximum in (('partial_answer',8),('retreat',4)):
            bs=[b for b in p['bars'] if b['section']==role]
            self.assertLessEqual(len(bs),maximum)
            self.assertGreater(len({b['chord'] for b in bs}),1)
            self.assertLessEqual(max(len(list(v)) for _,v in groupby(b['chord'] for b in bs)),4)
        # Count through the seam too; two individually legal tonic holds must
        # not quietly combine into the original 24-bar plateau.
        bs=[b for b in p['bars'] if b['section'] in ('partial_answer','retreat')]
        self.assertLessEqual(max(len(list(v)) for _,v in groupby(b['chord'] for b in bs)),4)
        self.assertEqual(len(p['bars']),96)

    def test_form_does_not_dump_freed_time_into_one_unbounded_role(self):
        limits={'question':8,'partial_answer':8,'retreat':4,'opening_out':16,
                'development':35,'apex':1,'release':12,'changed_return':8,'coda':7}
        from piano_player.styles import STYLES
        for style in STYLES.values():
            for bars in (16,24,32,48,49,72,88,96,99):
                for arrangement in ('arch','echo','surge'):
                    allocation=_allocate_story(bars,0,style,arrangement)
                    self.assertEqual(sum(n for _,n in allocation),bars)
                    for role,n in allocation:self.assertLessEqual(n,limits[role])

    def test_final_validation_rejects_stable_answer_plateau(self):
        from dataclasses import replace
        from piano_player.composition import _story_plan
        from piano_player.styles import STYLES
        from piano_player.harmony import plan_harmony, validate_plan, Harmony, _cadence
        form = _story_plan(96, 0, STYLES['driving'], 'echo')
        for item in form: item['blueprint_section'] = item['section']
        result = plan_harmony(form, mode='dorian', blueprint='developmental_arch',
                              seed=2044138302, coherence=1, character='driving')
        chords = tuple(Harmony(0) if form[i]['section']=='partial_answer' else chord
                       for i, chord in enumerate(result.chords))
        phrases = tuple(replace(p, chords=chords[p.start:p.start+p.length],
                                cadence=_cadence(chords[max(0,p.start+p.length-2):p.start+p.length], 'dorian'))
                        for p in result.phrases)
        with self.assertRaisesRegex(ValueError, 'plateau'):
            validate_plan(replace(result, chords=chords, phrases=phrases),
                          mode='dorian', blueprint='developmental_arch')

    def test_answer_motion_survives_two_and_four_bar_theme_constraints(self):
        for style in ('driving', 'spacious'):
            for mode in ('minor','major','dorian','mixolydian'):
                p=compose(2044138302,96,tonic=9,style=style,mode=mode,coherence=1)
                answer=[b for b in p['bars'] if b['section']=='partial_answer']
                self.assertGreater(len({b['chord'] for b in answer}),1)
                self.assertEqual(answer[0]['root'],p['tonic'])
                self.assertEqual(answer[-1]['root'],p['tonic'])

    def test_unsupported_arch_duration_fails_explicitly(self):
        with self.assertRaisesRegex(ValueError,'single developmental arch'):
            compose(1,100,blueprint='developmental_arch')
        # Longer requests are still supported by extensible forms.
        self.assertEqual(len(compose(1,100,blueprint='refrain')['bars']),100)

    def test_long_development_has_extension_without_restarting_departure(self):
        p=compose(2044138302,96,tonic=9,style='driving',coherence=1)
        roles=[b['harmonic_role'] for b in p['bars'] if b['section']=='development']
        compressed=[role for role,_ in groupby(roles)]
        self.assertEqual(compressed,['departure','continuation','extension','arrival','prepare'])

    def test_long_arch_foreground_tracks_structural_energy(self):
        from scripts.audit_blueprints import safety_checks
        for style in ('spacious','unfolding'):
            piece=compose(2401,96,style=style,mode='dorian',tonic=9,
                          coherence=1,customization={k:1 for k in ('pace','texture','touch','expression')})
            self.assertTrue(safety_checks(piece)['structure_drives_dynamics'])
