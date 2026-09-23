"""Musical contracts for order, register, rhythm and independent cycles."""
import unittest
from piano_player.foreground import (select_idea, phrase_events, arpeggio_voicing,
                                     ARP_SHAPES, travel_offset)
from piano_player.composition import compose
from piano_player.customization import normalize


def theme(**changes):
    result=select_idea({},9,'arpeggios','3/4','rising')
    result['foreground_idea'].update(order=(0,1,2,3),travel='stationary',
                                    rhythm='even',cycle='continuous',strand='none')
    result['foreground_idea'].update(changes)
    return result


class ArpeggioPatternTests(unittest.TestCase):
    def test_four_note_cycle_continues_across_six_note_bars(self):
        events=phrase_events(theme(),8)
        self.assertEqual([e['foreground_rank'] for e in events], [0,1,2,3]*3)
        self.assertEqual(events[6]['foreground_step'],2)
        reset=phrase_events(theme(cycle='bar'),8)
        self.assertEqual(reset[6]['foreground_step'],0)

    def test_rhythm_keeps_every_note_and_adds_landing_or_breath(self):
        for rhythm in ('landing','breath'):
            events=phrase_events(theme(rhythm=rhythm),8)
            self.assertEqual([e['foreground_rank'] for e in events[:8]],list(range(4))*2)
            self.assertAlmostEqual(events[4]['beat']-events[3]['beat'],4/3)
            self.assertAlmostEqual(events[3]['native_duration'],.9 if rhythm=='landing' else .42)

    def test_register_moves_whole_cells_without_wrapping_notes(self):
        events=phrase_events(theme(travel='climb'),16)
        ranks=[e['foreground_rank'] for e in events]
        self.assertEqual(ranks[:12],[0,1,2,3,1,2,3,4,2,3,4,5])
        for travel in ('stationary','climb','descend','expand'):
            self.assertLessEqual(max(travel_offset(travel,i) for i in range(100)),2)

    def test_bar_reset_does_not_reset_register_travel(self):
        events=phrase_events(theme(cycle='bar',travel='climb'),8)
        self.assertEqual(events[6]['foreground_step'],0)
        self.assertEqual(events[6]['foreground_rank'],2)

    def test_emphasized_strand_changes_accents_without_changing_order(self):
        plain=phrase_events(theme(),8)
        for strand,rank in (('upper',3),('inner',1)):
            accented=phrase_events(theme(strand=strand),8)
            self.assertEqual([e['foreground_rank'] for e in plain],
                             [e['foreground_rank'] for e in accented])
            for a,b in zip(plain,accented):
                self.assertEqual(b['accent']-a['accent'],5 if a['foreground_rank']==rank else 0)

    def test_extensions_follow_harmony_and_whole_ladder_stays_in_range(self):
        triad=arpeggio_voicing((0,4,7),65)
        seventh=arpeggio_voicing((0,4,7,11),65)
        self.assertEqual([p%12 for p in seventh[:4]],[0,4,7,11])
        self.assertEqual({p%12 for p in triad},{0,4,7})
        self.assertNotIn(11,[p%12 for p in arpeggio_voicing((0,4,7,11),65,color=False)])
        for inversion in range(3):
            for target in (48,65,85):
                notes=arpeggio_voicing((0,4,7,11),target,inversion)
                self.assertEqual(list(notes),sorted(set(notes)))
                self.assertGreaterEqual(min(notes),55)
                self.assertLessEqual(max(notes),94)

    def test_auto_covers_all_shapes_and_is_deterministic(self):
        shapes=set()
        for seed in range(150):
            a=select_idea({},seed,'arpeggios','3/4')
            self.assertEqual(a,select_idea({},seed,'arpeggios','3/4'))
            shapes.add(a['foreground_idea']['shape'])
        self.assertEqual(shapes,set(ARP_SHAPES))
        self.assertEqual(normalize()['arpeggio_shape'],'auto')
        with self.assertRaises(ValueError): normalize({'arpeggio_shape':'unknown'})

    def test_held_top_survives_as_finger_hold_above_moving_notes(self):
        for seed in range(30):
            candidate=select_idea({},seed,'arpeggios','3/4','anchored')
            if candidate['foreground_idea']['contour']=='held-top': break
        piece=compose(seed,32,meter='3/4',customization={'right_hand':'arpeggios','arpeggio_shape':'anchored','texture':0})
        notes=[n for n in piece['notes'] if n['bar']==0 and n['role']=='motif']
        held=notes[0]
        self.assertTrue(held['foreground_held'])
        moving=[n for n in notes[1:] if n['start']<held['start']+held['duration']-.05]
        self.assertGreaterEqual(len(moving),2)
        self.assertTrue(all(n['pitch']<held['pitch'] for n in moving))

    def test_actual_scores_use_planned_sevenths(self):
        heard=0
        colors=0
        for seed in range(8):
            piece=compose(seed,32,mode='major',customization={'right_hand':'arpeggios','arpeggio_shape':'wave'})
            for n in piece['notes']:
                pcs=piece['bars'][n['bar']]['harmonic_pitch_classes']
                if n.get('foreground_family')=='arpeggios':
                    if n['pitch']%12 not in pcs:
                        self.assertIn(piece['bars'][n['bar']]['section'],
                                      ('opening_out','development','episode-b','episode-c','changed_return'))
                        colors+=1
                    heard+=len(pcs)>3 and n['pitch']%12 in pcs[3:]
        self.assertGreater(heard,0)
        self.assertGreater(colors,0)
