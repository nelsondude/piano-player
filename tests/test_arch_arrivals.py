"""Realized arch regressions including downstream texture and meter policies."""
import unittest
from piano_player.composition import compose

class ArchArrivalTests(unittest.TestCase):
    def pieces(self):
        for style in ('reverie','spacious','lyrical','flowing','driving','unfolding'):
            for meter in ('4/4','3/4','12/8'):
                for texture in (0,.5,1):
                    yield compose(1562092948,48,style=style,mode='mixolydian',meter=meter,
                                  coherence=1,customization={'texture':texture})

    def test_retreat_retains_a_quiet_foreground(self):
        for p in self.pieces():
            bars={i for i,b in enumerate(p['bars']) if b['section']=='retreat'}
            lead=[n for n in p['notes'] if n['bar'] in bars and n['role']=='motif']
            self.assertTrue(lead,(p['character'],p['meter']))
            self.assertLessEqual(len(lead),2*len(bars))
            self.assertLess(max(n['velocity'] for n in lead),80)

    def test_crest_arrives_without_texture_refilling_or_added_dissonance(self):
        for p in self.pieces():
            i=next(i for i,b in enumerate(p['bars']) if b['section']=='apex')
            self.assertEqual(p['bars'][i]['root'],p['tonic'])
            ns=[n for n in p['notes'] if n['bar']==i]
            lead=[n for n in ns if n['role']=='motif']
            self.assertEqual(len(lead),1)
            self.assertEqual(lead[0]['pitch']%12,p['tonic'])
            self.assertFalse(any(n['role']=='appoggiatura' for n in ns))
            self.assertLessEqual(sum(n['role'].startswith('accompaniment') or n['role']=='flowing-pulse' for n in ns),3)
            previous=[n for n in p['notes'] if n['bar']==i-1 and n['role']=='motif']
            self.assertLessEqual(abs(lead[0]['pitch']-previous[-1]['pitch']),7)
