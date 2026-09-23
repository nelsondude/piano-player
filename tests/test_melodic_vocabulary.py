import copy
from collections import Counter
from dataclasses import FrozenInstanceError, replace
import unittest
from unittest.mock import patch

from piano_player.arrangement import GESTURES, plan_arrangement
from piano_player.composition import compose
from piano_player.voicing import sustained_ends
from scripts.audit_blueprints import safety_checks, blueprint_checks
from scripts.audit_voicing import support_clashes
from scripts.audit_melodic_vocabulary import foreground_clashes


class MelodicVocabularyTests(unittest.TestCase):
    def test_plan_is_immutable_complete_and_does_not_mutate_inputs(self):
        captured = []
        def inspect(form, harmony, **kwargs):
            before = copy.deepcopy(form)
            plan = plan_arrangement(form, harmony, **kwargs)
            self.assertEqual(before, form)
            self.assertEqual(len(plan.bar_phrases), len(harmony.chords))
            self.assertEqual([i for p in plan.phrases for i in range(p.start,p.start+p.length)],
                             list(range(len(form))))
            with self.assertRaises(FrozenInstanceError):
                plan.home = 'other'
            captured.append(plan)
            return plan
        with patch('piano_player.arrangement.plan_arrangement', side_effect=inspect):
            compose(310,48,style='flowing')
        self.assertTrue(captured)

    def test_harmony_and_thematic_anchors_survive_realization(self):
        for style in ('flowing','reverie','lyrical','driving'):
            with patch('piano_player.melodic_vocabulary.realize_vocabulary', side_effect=lambda p,*_:p):
                before = compose(5,32,style=style)
            after = compose(5,32,style=style)
            anchors = lambda p:[n for n in p['notes'] if n['role'] in ('motif','resolution')]
            self.assertEqual(anchors(before),anchors(after))
            self.assertEqual([(b['root'],b['chord']) for b in before['bars']],
                             [(b['root'],b['chord']) for b in after['bars']])

    def test_every_recipe_emits_real_foreground_in_each_meter(self):
        for gesture, recipe in GESTURES.items():
            for meter in ('4/4','3/4','12/8'):
                def force(*args,**kwargs):
                    plan=plan_arrangement(*args,**kwargs)
                    return replace(plan,phrases=tuple(replace(p,gesture=gesture)
                        if p.gesture else p for p in plan.phrases))
                with patch('piano_player.arrangement.plan_arrangement',side_effect=force):
                    p=compose(5,48,style='lyrical',meter=meter)
                emitted=[n for n in p['notes'] if n.get('melodic_gesture')==gesture]
                self.assertTrue(emitted,(gesture,meter))
                self.assertTrue(all(safety_checks(p).values()),(gesture,meter))
                self.assertFalse(support_clashes(p),(gesture,meter))
                self.assertFalse(foreground_clashes(p),(gesture,meter))
                if recipe.chord_voices:
                    self.assertTrue(any(n['voice']=='chord-partner' for n in emitted),(gesture,meter))
                if recipe.contour:
                    self.assertTrue(any(n['voice']=='figuration' for n in emitted),(gesture,meter))

    def test_natural_palette_is_audible_and_not_controlled_by_lh_texture(self):
        seen=Counter()
        for seed in range(12):
            for style in ('flowing','lyrical','reverie','spacious'):
                p=compose(seed,32,style=style,customization={'texture':0})
                seen.update(n['melodic_gesture'] for n in p['notes'] if 'melodic_gesture' in n)
        self.assertEqual(set(seen),set(GESTURES))
        self.assertTrue(all(count>2 for count in seen.values()))

    def test_chromatic_notes_resolve_and_clear_sustain(self):
        count=0
        for seed in range(20):
            p=compose(seed,32,style='lyrical')
            ends=sustained_ends(p)
            for i,n in enumerate(p['notes']):
                if not n.get('chromatic'):continue
                targets=[m for m in p['notes'] if m['role']=='motif' and
                         abs(m['beat']-n['beat']-.5)<1e-5 and m['pitch']==n['pitch']+1]
                self.assertTrue(targets)
                self.assertLess(ends[i],targets[0]['start'])
                count+=1
        self.assertGreater(count,0)

    def test_refrain_plan_recovers_gesture_and_arrivals_remain_exposed(self):
        p=compose(310,48,style='flowing',blueprint='refrain')
        plan=p['story']['arrangement_plan']
        for phrase in plan['phrases']:
            bar=p['bars'][phrase['start']]
            if bar.get('recurrence_class')=='A':
                self.assertEqual(phrase['gesture'],plan['home'])
            if phrase['gesture'] is None:
                self.assertFalse(any('melodic_gesture' in n and
                    phrase['start']<=n['bar']<phrase['start']+phrase['length'] for n in p['notes']))

    def test_cross_bar_foreground_cannot_catch_a_semitone_on_repedal(self):
        for seed in (0,3,9,11,21):
            for expression in (0,.5,1):
                p=compose(seed,32,style='flowing',customization={'expression':expression})
                self.assertFalse(foreground_clashes(p),(seed,expression))

    def test_literal_recall_and_infeasible_foreground_keep_their_contracts(self):
        for meter in ('3/4','12/8'):
            short=compose(0,16,style='flowing',meter=meter,blueprint='refrain')
            self.assertTrue(blueprint_checks(short)['refrain_support_reset'])
        for seed in range(8):
            p=compose(seed,32,style='flowing')
            for i,b in enumerate(p['bars']):
                if b.get('recall') and b.get('melodic_gesture') and not b.get('crest_window'):
                    self.assertEqual(b['melodic_gesture'],p['story']['arrangement_plan']['home'])
                if b.get('hand_coordination')=='right-active-left-half-density':
                    self.assertTrue(any(n['bar']==i and n.get('voice') in ('figuration','countermelody') for n in p['notes']))
