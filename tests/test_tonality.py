import copy
import unittest
from collections import Counter
from unittest.mock import Mock

from piano_player.composition import compose
from piano_player.tonality import SCALES, resolve_mode
from scripts.audit_tonality import inspect


class TonalityTests(unittest.TestCase):
    def test_seeded_auto_matches_explicit_notes_and_clock(self):
        counts=Counter()
        for seed in range(60):
            auto=compose(seed,24,mode='auto',style='flowing')
            mode=auto['mode']
            counts[mode]+=1
            explicit=compose(seed,24,mode=mode,style='flowing')
            explicit['tonality']['policy']='auto'
            self.assertEqual(auto,explicit)
            self.assertEqual(auto,compose(seed,24,mode='auto',style='flowing'))
        self.assertEqual(set(counts),set(SCALES))
        self.assertTrue(all(n>=5 for n in counts.values()),counts)

    def test_modes_change_emitted_notes_without_destroying_theme(self):
        pieces=[compose(2401,48,tonic=0,style='flowing',mode=m) for m in SCALES]
        self.assertEqual(len({tuple(n['pitch'] for n in p['notes']) for p in pieces}),len(SCALES))
        self.assertTrue(all(p['theme']==pieces[0]['theme'] for p in pieces))
        for p in pieces:
            self.assertTrue(inspect(p)['passed'],inspect(p))

    def test_tonal_audit_rejects_false_metadata_and_broken_cadence(self):
        p=compose(2401,48,tonic=0,style='flowing',mode='dorian')
        wrong=copy.deepcopy(p)
        wrong['mode']='major'
        self.assertFalse(inspect(wrong)['passed'])
        wrong=copy.deepcopy(p)
        for n in wrong['notes']:
            if n['bar']==46 and n['role']=='bass': n['pitch']+=1
        self.assertFalse(inspect(wrong)['checks']['cadence_bass_sounds'])
        wrong=copy.deepcopy(p)
        for n in wrong['notes']:
            if n['pitch']%12==9:n['pitch']-=1
        self.assertFalse(inspect(wrong)['checks']['characteristic_colour_sounds'])

    def test_automatic_composer_and_explicit_legacy_policy(self):
        self.assertTrue(all('tonality' in compose(s,16) for s in range(8)))
        for style in ('flowing','reverie'):
            old=compose(42,24,style=style)
            explicit=compose(42,24,style=style,mode='major' if style=='reverie' else 'minor')
            # Explicit mode opts into the audible tonic-quality voicing.
            self.assertEqual(old['theme'],explicit['theme'])
            self.assertEqual(old['tempo_map'],explicit['tempo_map'])
        with self.assertRaises(ValueError):compose(42,mode='phryggian')

    def test_real_desktop_continuation_keeps_auto_tonality(self):
        from piano_player.desktop import DesktopEngine
        engine=DesktopEngine.__new__(DesktopEngine)
        engine.compose=compose
        engine.diagnose=Mock()
        settings=('auto', .7, {'expression':'auto'}, '12/8', 'auto')
        previous=planner=None
        modes=set()
        for index in range(60):
            piece,planner,actual_index,actual_settings=engine._piece(
                settings,seed=100+index,planner=planner,index=index,previous=previous)
            self.assertEqual(piece['tonality']['policy'],'auto')
            self.assertEqual(piece['mode'],resolve_mode(100+index,'auto',piece['character']))
            self.assertEqual(actual_index,index)
            self.assertEqual(actual_settings,settings)
            modes.add(piece['mode'])
            previous=piece
        self.assertEqual(modes,set(SCALES))
