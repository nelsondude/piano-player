"""Regression for the audible repeated endings in PP-87dfcd15cb55815491f8c4a4."""
import unittest
from piano_player.composition import compose


def reported_piece():
    return compose(1483618022,56,tonic=0,style='reverie',coherence=1.,
                   customization=dict(expression=1.,pace=1.,texture=.29654309640522875,touch=.9229738280747473),
                   meter='6/8',blueprint='auto',mode='mixolydian')


def opening_phrases(p):
    return [[n for n in p['notes'] if n['role']=='motif' and i <= n['bar'] < i+2]
            for i in range(0,8,2)]


class PhraseEndingTests(unittest.TestCase):
    def test_reported_opening_has_recognizable_heads_but_distinct_endings(self):
        phrases=opening_phrases(reported_piece())
        heads=[tuple(n['pitch'] for n in ns[:3]) for ns in phrases]
        tails=[tuple(n['pitch'] for n in ns[-3:]) for ns in phrases]
        self.assertEqual(len(set(heads)),1)
        self.assertGreaterEqual(len(set(tails)),3,
            'Changing accompaniment does not fix four copies of the melodic ending')
        self.assertTrue(all(a!=b for a,b in zip(tails,tails[1:])))
        self.assertGreaterEqual(len({ns[-1]['pitch'] for ns in phrases}),2)
        self.assertEqual(phrases[0][-1]['pitch'],76)

    def test_ending_variation_does_not_erase_planned_development(self):
        from scripts.audit_theme_identity import audit_piece
        p=compose(9,32,style='spacious',coherence=0)
        self.assertTrue(audit_piece(p)['passed'])

if __name__=='__main__':unittest.main()
