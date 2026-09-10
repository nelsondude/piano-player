import unittest
from itertools import groupby
from piano_player.composition import compose
from piano_player.blueprints import section_plan

class EpisodeArcTests(unittest.TestCase):
    def test_pp358_returns_before_episode_restarts(self):
        p=compose(1298439781,96,tonic=7,style='driving',blueprint='refrain',mode='dorian',meter='12/8',coherence=1)
        b=[x for x in p['bars'] if x['blueprint_section']=='episode-b']
        self.assertLessEqual(len(b),24)
        self.assertLess(b[-1]['end']-b[0]['start'],50)
        roles=[r for r,_ in groupby(x['harmonic_role'] for x in b)]
        self.assertEqual(roles[0],'departure')
        self.assertEqual(roles[-1],'prepare')
        self.assertEqual(roles.count('departure'),1)
        first=[x['chord'] for x in b[:4]]
        continuation=[x['chord'] for x in b if x['harmonic_role']=='continuation']
        rate=lambda xs:sum(a!=b for a,b in zip(xs,xs[1:]))/len(xs)
        self.assertGreater(rate(continuation),rate(first))

    def test_long_rondos_use_complete_bounded_episodes(self):
        for bars in (24,32,48,49,64,72,88,96,161,256):
            form=section_plan('refrain',bars)
            self.assertEqual(sum(s['length'] for s in form),bars)
            self.assertEqual(form[-1]['length'],4+bars%4)
            for s in form[:-1]:
                self.assertEqual(s['length']%4,0)
                if s['recurrence']!='A':self.assertLessEqual(s['length'],24)
            self.assertTrue(all(s['recurrence']=='A' for s in form[:-1:2]))

    def test_episode_plan_rejects_unearned_extension(self):
        from piano_player.episodes import episode_arc
        for length in (0,25,40):
            with self.assertRaises(ValueError):episode_arc(length)
        for length in (8,12,16,20,24):
            arc=episode_arc(length)
            self.assertEqual(arc.roles[-1],'prepare')
            self.assertNotIn('departure',arc.roles[2:])

    def test_later_development_episode_starts_its_own_variation_schedule(self):
        p=compose(1298439781,96,style='driving',blueprint='refrain',mode='dorian')
        for key in ('episode-c','episode-e'):
            b=next(b for b in p['bars'] if b['blueprint_section']==key)
            self.assertEqual(b['melody_unit'],0)
            self.assertEqual(b['melody_variant'],0)
            self.assertEqual(b['variation_axis'],'establish')

    def test_structure_view_covers_every_additional_episode_and_return(self):
        from piano_player.desktop import piece_sections
        p=compose(1298439781,96,style='driving',blueprint='refrain',mode='dorian')
        spans=piece_sections(p)
        self.assertEqual([s['key'] for s in spans],['refrain-a1','episode-b','refrain-a2',
            'episode-c','refrain-a3','episode-d','refrain-a4','episode-e','refrain-a5','coda'])
        self.assertEqual(spans[-1]['last_bar'],96)
        self.assertTrue(all(a['end']==b['start'] for a,b in zip(spans,spans[1:])))
