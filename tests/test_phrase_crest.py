"""No false ending: test the complete emitted phrase and its continuation."""
import unittest
from piano_player.composition import compose
from piano_player.form import allocate_arch
from piano_player.styles import STYLES

class PhraseCrestTests(unittest.TestCase):
    def test_arch_has_complete_development_without_a_separate_apex(self):
        for style in STYLES.values():
            for bars in range(16,100):
                for arrangement in ('arch','echo','surge'):
                    spans=allocate_arch(bars,0,style,arrangement)
                    self.assertEqual(sum(n for _,n in spans),bars)
                    self.assertNotIn('apex',dict(spans))
                    if bars>=32 or bars%2==0 and bars>=18:
                        self.assertEqual(dict(spans)['development']%4,0)

    def test_peak_continues_a_moving_phrase_in_every_character_and_meter(self):
        for style in STYLES:
            for meter in ('4/4','3/4','12/8'):
                for mode in ('minor','major','dorian','mixolydian'):
                    p=compose(1562092948,48,style=style,mode=mode,meter=meter,coherence=1,
                              customization={'texture':1,'expression':1})
                    self.assertNotIn('apex',{b['section'] for b in p['bars']})
                    curve=p['story']['intensity']
                    self.assertLessEqual(curve['last_bar']-curve['first_bar']+1,8)
                    boundary=next(i for i,b in enumerate(p['bars']) if b['section']=='release')
                    before=[n for n in p['notes'] if n['role']=='motif' and boundary-2<=n['bar']<boundary]
                    after=[n for n in p['notes'] if n['role']=='motif' and boundary<=n['bar']<boundary+2]
                    self.assertGreater(len(before),1)
                    self.assertGreater(len(after),1)
                    self.assertLessEqual(abs(after[0]['pitch']-before[-1]['pitch']),12)
                    self.assertEqual(p['bars'][boundary-1]['accompaniment_pattern'],p['bars'][boundary]['accompaniment_pattern'])
                    self.assertNotEqual(p['bars'][boundary-1]['root'],p['tonic'])
                    width=p['meter']['numerator']*4/p['meter']['denominator']
                    self.assertFalse(any(n['pitch']%12==p['tonic'] and n['duration']>.8*(p['bars'][n['bar']]['end']-p['bars'][n['bar']]['start']) for n in before))
                    phrase=next(x for x in p['performance']['phrases'] if x['end_beat']==boundary*width)
                    self.assertFalse(phrase['important'])
                    self.assertLess(phrase['release_actual_percent'],10)

    def test_recent_long_piece_handoffs_do_not_pause_or_jump_register(self):
        for seed,bars,tonic,mode,meter in ((2057449953,64,6,'dorian','4/4'),
                                          (1710817893,88,7,'major','3/4'),
                                          (587731898,80,11,'dorian','3/4')):
            p=compose(seed,bars,tonic=tonic,style='driving',mode=mode,meter=meter,
                      coherence=1,customization={'pace':1,'expression':1,
                                                'texture':.29654309640522875,'touch':.9229738280747473})
            boundary=next(i for i,b in enumerate(p['bars']) if b['section']=='release')
            before=[n for n in p['notes'] if n['role']=='motif' and n['bar']<boundary][-1]
            after=next(n for n in p['notes'] if n['role']=='motif' and n['bar']>=boundary)
            self.assertLessEqual(abs(after['pitch']-before['pitch']),7)
            pulse=60/p['bars'][boundary]['tempo_bpm']
            self.assertLess(after['start']-before['start']-before['duration'],pulse*.5)
