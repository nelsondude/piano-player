"""Progression regressions checked through the public composed-score seam."""
import unittest
from itertools import groupby
from piano_player.composition import compose

class HarmonicPlanTests(unittest.TestCase):
    def test_pp85_mobile_episodes_have_phrases_not_stretched_chords(self):
        p = compose(1585678374, 88, tonic=8, style='driving', blueprint='refrain',
                    mode='dorian', meter='12/8', coherence=1)
        for section in ('episode-b', 'episode-c'):
            bars = [b for b in p['bars'] if b['blueprint_section'] == section]
            runs = [len(list(g)) for _,g in groupby(b['chord'] for b in bars)]
            self.assertLessEqual(max(runs), 4)
            cycles = [tuple(b['chord'] for b in bars[i:i+4]) for i in range(0,len(bars),4)]
            self.assertGreaterEqual(len(set(cycles)), 3)
            self.assertTrue(any(a==b for a,b in zip(cycles,cycles[1:])))
        episode = [b for b in p['bars'] if b['blueprint_section']=='episode-b']
        self.assertGreater(len({b['episode_variant'] for b in episode}), 1)

    def test_planner_is_pure_frozen_and_validates_coverage(self):
        from copy import deepcopy
        from dataclasses import FrozenInstanceError, replace
        from piano_player.composition import _alternative_story_plan
        from piano_player.styles import choose_style
        from piano_player.harmony import plan_harmony, validate_plan, Harmony
        form = _alternative_story_plan('refrain',88,choose_style(1,'driving'))
        before = deepcopy(form)
        args = dict(mode='dorian',blueprint='refrain',seed=1,coherence=1,character='driving')
        result = plan_harmony(form, **args)
        self.assertEqual(form,before)
        self.assertEqual(result,plan_harmony(form,**args))
        with self.assertRaises(FrozenInstanceError):
            result.phrases[0].length=99
        with self.assertRaises(TypeError):
            result.chords[0]=Harmony(2)
        for broken in (replace(result,chords=result.chords[:-1]),
                       replace(result,phrases=result.phrases[1:]),
                       replace(result,chords=(Harmony(2),)+result.chords[1:])):
            with self.assertRaises(ValueError):
                validate_plan(broken,mode='dorian',blueprint='refrain')

    def test_phrase_grammar_covers_modes_and_odd_forms_without_collapsing(self):
        from piano_player.composition import _alternative_story_plan
        from piano_player.styles import choose_style
        from piano_player.harmony import plan_harmony
        for mode in ('minor','major','dorian','mixolydian'):
            for length in (16,17,24,32,49,88,96,161):
                for seed in range(4):
                    with self.subTest(mode=mode,length=length,seed=seed):
                        form=_alternative_story_plan('refrain',length,choose_style(seed,'driving'))
                        result=plan_harmony(form,mode=mode,blueprint='refrain',seed=seed,
                                            coherence=1,character='driving')
                        self.assertEqual(len(result.chords),length)
                        for section in ('episode-b','episode-c'):
                            phrases=[p for p in result.phrases if p.section==section and p.length==4]
                            if len(phrases)>=8:
                                self.assertGreaterEqual(len({p.chords for p in phrases}),3)
                                self.assertEqual(phrases[-1].role,'prepare')
                            self.assertTrue(all((p.start-phrases[0].start)%4==0 for p in phrases))

    def test_pp85_emitted_bass_and_cadences_match_harmonic_plan(self):
        p=compose(1585678374,88,tonic=8,style='driving',blueprint='refrain',
                  mode='dorian',meter='12/8',coherence=1)
        for i,bar in enumerate(p['bars']):
            bass=[n for n in p['notes'] if n['bar']==i and n['role']=='bass']
            self.assertTrue(bass)
            self.assertEqual(bass[0]['pitch']%12,bar['root'])
            if bar['cadence']=='modal-arrival':
                self.assertEqual(bar['chord'],'i')
                self.assertEqual(p['bars'][i-1]['chord'],'IV')
                self.assertEqual((i-bar['harmonic_phrase'])%4,3)

    def test_sparse_foreground_survives_optional_voice_removal(self):
        from scripts.audit_blueprints import safety_checks
        piece=compose(2401,96,style='spacious',blueprint='developmental_arch',
                      mode='dorian',tonic=9,coherence=1,
                      customization={k:1 for k in ('pace','texture','touch','expression')})
        self.assertTrue(safety_checks(piece)['melody_foreground'])
