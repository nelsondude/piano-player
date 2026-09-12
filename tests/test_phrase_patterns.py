"""Musical contracts for emitted patterns, not just catalogue name counts."""
import unittest
from unittest.mock import patch

from piano_player.composition import compose
from piano_player.ideas import PHRASE_SHAPES, create_theme, shape_theme
from piano_player.patterns import PATTERNS, pattern_events, plan_patterns, voice_pattern
from piano_player.validate import meter_checks
from piano_player.voicing import conflicting_support


class PhrasePatternTests(unittest.TestCase):
    def test_ordered_arpeggios_and_real_chords(self):
        for pcs in ((0,4,7),(0,3,7),(2,5,8),(7,11,2,5)):
            for name in PATTERNS:
                voice = voice_pattern(pcs,name)
                self.assertEqual(tuple(sorted(voice)),voice)
                self.assertLessEqual(voice[-1]-voice[0],16)
                self.assertTrue(all(p%12 in pcs for p in voice))
        for name, contour in (('triad-rise',[0,4,7,12]), ('triad-fall',[12,7,4,0]),
                              ('alberti',[0,7,4,7]), ('open-tenth',[0,7,16,7])):
            voice=voice_pattern((0,4,7),name)
            events=pattern_events(name,'4/4')[:4]
            pitches=[voice[e['tones'][0]]-voice[0] for e in events]
            self.assertEqual(pitches,contour)
        self.assertEqual(len(pattern_events('held-chord','4/4')[0]['tones']),3)
        self.assertTrue(any(len(e['tones'])==2 for e in pattern_events('bass-dyad','4/4')))

    def test_patterns_fit_native_meters_and_keep_distinct_attack_shapes(self):
        for meter,width in (('4/4',4),('3/4',3),('12/8',6)):
            signatures=set()
            for name in PATTERNS:
                for slow in (False,True):
                    events=pattern_events(name,meter,slow=slow)
                    self.assertEqual(len({e['beat'] for e in events}),len(events))
                    for e in events:
                        self.assertTrue(0<=e['beat']<width)
                        self.assertTrue(0<e['duration']<=width-e['beat'])
                        self.assertAlmostEqual(e['beat']*2,round(e['beat']*2))
                    signatures.add(tuple((e['beat'],e['tones']) for e in events))
            self.assertGreaterEqual(len(signatures),20)
        self.assertEqual([e['beat'] for e in pattern_events('waltz-chord','3/4')],[1,2])
        self.assertEqual([e['beat'] for e in pattern_events('triad-arch','12/8')],
                         [i*.5 for i in range(12)])

    def test_every_pattern_survives_realization_in_every_meter(self):
        for name in PATTERNS:
            for meter in ('4/4','3/4','12/8'):
                def force(plan,seed,style,m):
                    palette=plan_patterns(plan,seed,style,m)
                    for item in plan:
                        if item['accompaniment_pattern']:
                            item['accompaniment_pattern']=name
                            item['accompaniment_family']=PATTERNS[name].family
                    return palette
                with patch('piano_player.arrangement.plan_patterns',side_effect=force):
                    piece=compose(9251,32,style='flowing',meter=meter,mode='major')
                sounded=[n for n in piece['notes'] if n.get('accompaniment_pattern')==name]
                self.assertGreater(len(sounded),8,(name,meter))
                self.assertTrue(all(meter_checks(piece).values()),(name,meter))
                self.assertFalse(conflicting_support(piece),(name,meter))
                active={}
                for n in piece['notes']:
                    self.assertGreaterEqual(n['start']+1e-6,active.get(n['pitch'],0),(name,meter,n))
                    self.assertGreater(n['duration'],0)
                    active[n['pitch']]=n['start']+n['duration']

    def test_palette_varies_between_pieces_and_returns_recover_home(self):
        for style in ('spacious','lyrical','flowing','driving','unfolding','reverie'):
            homes=set()
            for seed in range(30):
                p=compose(seed,32,style=style,blueprint='refrain')
                home=p['story']['accompaniment_palette']['home']
                homes.add(home)
                for b in p['bars']:
                    if b['recurrence_class']=='A':
                        self.assertEqual(b['accompaniment_pattern'],home)
                for a,b in zip(p['bars'],p['bars'][1:]):
                    if a['blueprint_section']==b['blueprint_section'] and a['phrase']==b['phrase']:
                        if a['accompaniment_pattern'] and b['accompaniment_pattern']:
                            self.assertEqual(a['accompaniment_pattern'],b['accompaniment_pattern'])
            self.assertGreaterEqual(len(homes),5,style)

    def test_sparse_short_refrains_keep_dynamic_contrast(self):
        from scripts.audit_blueprints import safety_checks
        for mode in ('minor','major','dorian','mixolydian'):
            for meter in ('4/4','3/4','12/8'):
                p=compose(41,16,style='spacious',mode=mode,meter=meter,tonic=0,
                          blueprint='refrain',coherence=0,
                          customization={k:0 for k in ('texture','touch','pace','expression')})
                self.assertTrue(safety_checks(p)['velocity_variety'],(mode,meter))

    def test_opening_quality_survives_pattern_and_all_tonic_ranges(self):
        from scripts.audit_tonality import inspect
        p=compose(310,48,style='spacious',meter='3/4',mode='dorian',blueprint='ground',tonic=5)
        self.assertTrue(inspect(p)['checks']['opening_establishes_tonic_quality'])
        for tonic in range(12):
            for mode in ('major','minor'):
                p=compose(9400,16,style='flowing',tonic=tonic,mode=mode)
                self.assertTrue(all(meter_checks(p).values()))
                self.assertFalse(conflicting_support(p))

    def test_phrase_shapes_change_continuity_without_destroying_the_hook(self):
        shapes={}
        for seed in range(100):
            source=create_theme(seed)
            theme=shape_theme(source,seed,'flowing')
            shapes[theme['phrase_shape']]=theme
            self.assertEqual(theme['degrees'][:3],source['degrees'][:3])
            self.assertEqual(theme['beats'][:3],source['beats'][:3])
            self.assertEqual(theme['degrees'][-1],0)
            self.assertEqual(theme['beats'][-1],6)
            self.assertTrue(all(a<b for a,b in zip(theme['beats'],theme['beats'][1:])))
        self.assertEqual(set(shapes),set(PHRASE_SHAPES))
        stream=shapes['continuous-line']
        gaps=[b-a-d for a,b,d in zip(stream['beats'][2:],stream['beats'][3:],stream['durations'][2:])]
        self.assertLess(max(gaps),.13)
        self.assertGreater(max(shapes['sustained-song']['durations']),1.5)


if __name__=='__main__':
    unittest.main()
