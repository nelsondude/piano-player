"""Verify actual right-hand ideas, not labels or optional filler counts."""
import unittest
from collections import defaultdict

from piano_player.composition import compose
from piano_player.styles import STYLES
from piano_player.foreground import CHORD_SHAPE_LABELS
from scripts.audit_blueprints import safety_checks
from scripts.audit_melodic_vocabulary import foreground_clashes

METERS = {'4/4':4, '3/4':3, '6/8':3, '12/8':6}


class ForegroundIdeaTests(unittest.TestCase):
    def test_arpeggio_shapes_survive_as_sounded_notes(self):
        from piano_player.foreground import ARP_SHAPES
        heard=set()
        for shape in ARP_SHAPES:
            for seed in (0,9,17):
                piece=compose(seed,32,style='flowing',meter='3/4',
                              customization={'right_hand':'arpeggios','arpeggio_shape':shape})
                idea=piece['theme']['foreground_idea']
                self.assertEqual(idea['shape'],shape)
                heard.add(idea['contour'])
                lead=[n for n in piece['notes'] if n['bar']==0 and n['role']=='motif']
                self.assertGreaterEqual(len(lead),4)
                # Relative sounded directions must retain the planned ranks.
                for a,b in zip(lead,lead[1:]):
                    self.assertEqual((b['pitch']>a['pitch'])-(b['pitch']<a['pitch']),
                        (b['foreground_rank']>a['foreground_rank'])-(b['foreground_rank']<a['foreground_rank']))
        self.assertGreaterEqual(len(heard),12)

    def test_arpeggio_is_the_melody_in_every_character_and_meter(self):
        for style in STYLES:
            for meter,width in METERS.items():
                with self.subTest(style=style,meter=meter):
                    piece=compose(17,32,style=style,meter=meter,
                                  customization={'right_hand':'arpeggios','texture':0})
                    for bar in range(2):
                        lead=[n for n in piece['notes'] if n['bar']==bar and n['role']=='motif']
                        self.assertEqual([n['beat']-bar*width for n in lead],
                                         [i*.5 for i in range(width*2)])
                        self.assertGreaterEqual(len({n['pitch'] for n in lead}),3)
                        self.assertTrue(all(n['pitch']%12 in piece['bars'][bar]['harmonic_pitch_classes']
                                            for n in lead))
                    self.assertFalse(any(n['role'].startswith('accompaniment') for n in piece['notes']))
                    self.assertTrue(all(safety_checks(piece).values()))

    def test_voiced_chords_have_a_moving_top_line_and_real_right_hand_groups(self):
        for style in STYLES:
            for meter in METERS:
                piece=compose(17,32,style=style,meter=meter,
                              customization={'right_hand':'chords','texture':0})
                groups=defaultdict(list)
                for note in piece['notes']:
                    if note['bar']==0 and note.get('foreground_family')=='chords':
                        groups[note['beat']].append(note)
                self.assertGreaterEqual(len(groups),2)
                tops=[]
                for notes in groups.values():
                    self.assertGreaterEqual(len(notes),3,(style,meter,notes))
                    lead=next(n for n in notes if n['role']=='motif')
                    self.assertEqual(lead['pitch'],max(n['pitch'] for n in notes))
                    self.assertLessEqual(max(n['pitch'] for n in notes)-min(n['pitch'] for n in notes),16)
                    tops.append(lead['pitch'])
                self.assertGreater(len(set(tops)),1)
            self.assertFalse(foreground_clashes(piece))

    def test_chord_shapes_have_distinct_sounded_attacks_and_safe_reach(self):
        signatures=set()
        for shape in CHORD_SHAPE_LABELS:
            if shape == 'auto':continue
            piece=compose(0,32,style='lyrical',meter='4/4',
                          customization={'right_hand':'chords','chord_shape':shape,'texture':0})
            notes=[n for n in piece['notes'] if n['bar']==0
                   and n.get('foreground_family')=='chords' and n['beat']<1]
            self.assertEqual(len(notes),3,(shape,notes))
            lead=next(n for n in notes if n['role']=='motif')
            self.assertEqual(lead['pitch'],max(n['pitch'] for n in notes))
            signatures.add(tuple((n['beat'],round(n['start']-n['grid_time'],3),
                                  n['pitch']-lead['pitch']) for n in sorted(notes,key=lambda n:n['pitch'])))
            self.assertTrue(all(safety_checks(piece).values()),shape)
            self.assertFalse(foreground_clashes(piece),shape)
        self.assertEqual(len(signatures),len(CHORD_SHAPE_LABELS)-1)

    def test_chord_extensions_and_contextual_rolls_are_sounded(self):
        piece=compose(0,48,style='lyrical',meter='4/4',
                      customization={'right_hand':'chords','chord_shape':'auto'})
        colors=[n for n in piece['notes'] if n.get('foreground_family')=='chords'
                and n['pitch']%12 not in piece['bars'][n['bar']]['harmonic_pitch_classes']]
        self.assertTrue(colors)
        self.assertTrue(all(piece['bars'][n['bar']]['section'] in
                            ('opening_out','development','episode-b','episode-c','changed_return')
                            for n in colors))
        rolls=[n for n in piece['notes'] if n.get('foreground_shape','').startswith('roll')]
        self.assertTrue(rolls)
        self.assertTrue(any(piece['bars'][n['bar']]['section']=='development' for n in rolls))
        idea=piece['theme']['foreground_idea']
        development={n['foreground_shape'] for n in piece['notes']
                     if n.get('foreground_family')=='chords'
                     and piece['bars'][n['bar']]['section']=='development'}
        self.assertIn(idea['chord_shape_contrast'],development)
        self.assertIn(idea['chord_shape'],{n['foreground_shape'] for n in piece['notes']
            if n.get('foreground_family')=='chords' and piece['bars'][n['bar']]['section']=='question'})
        for bar in range(len(piece['bars'])):
            lead=[n for n in piece['notes'] if n['bar']==bar and n['role']=='motif'
                  and n.get('foreground_family')=='chords']
            for a,b in zip(lead,lead[1:]):
                self.assertEqual((b['pitch']>a['pitch'])-(b['pitch']<a['pitch']),
                                 (b['foreground_rank']>a['foreground_rank'])-
                                 (b['foreground_rank']<a['foreground_rank']))

    def test_auto_chord_palette_reaches_each_shape_across_pieces(self):
        from piano_player.foreground import select_idea
        selected={select_idea({},seed,'chords','4/4')['foreground_idea']['chord_shape']
                  for seed in range(60)}
        self.assertEqual(selected,set(CHORD_SHAPE_LABELS)-{'auto'})

    def test_pedal_tone_is_physically_held_over_changing_harmony(self):
        for style in STYLES:
            for meter in METERS:
                piece=compose(3,32,style=style,meter=meter,customization={'right_hand':'pedal'})
                crossings=[]
                for note in piece['notes']:
                    if note.get('foreground_family')!='pedal':continue
                    crossings.extend(bar for i,bar in enumerate(piece['bars'][1:],1)
                        if note['start'] < bar['start'] < note['start']+note['duration']-.05
                        and bar['chord']!=piece['bars'][i-1]['chord'])
                self.assertTrue(crossings,(style,meter))
                self.assertTrue(all(safety_checks(piece).values()),(style,meter))

    def test_held_top_note_prepares_and_resolves_selected_suspensions(self):
        piece=compose(0,48,style='lyrical',meter='4/4',
                      customization={'right_hand':'pedal'})
        resolutions=[n for n in piece['notes'] if 'foreground_resolution_from' in n]
        self.assertTrue(resolutions)
        for n in resolutions:
            prepared=[p for p in piece['notes'] if p.get('foreground_family')=='pedal'
                      and p['pitch']%12==n['foreground_resolution_from']
                      and p['start']<n['start'] and p['bar'] in (n['bar']-2,n['bar']-1)]
            self.assertTrue(prepared,n)
            self.assertIn(prepared[-1]['pitch']-n['pitch'],(1,2))
            self.assertGreater(prepared[-1]['duration'],piece['bars'][n['bar']]['start']-prepared[-1]['start'])

    def test_auto_chooses_every_family_for_every_character_and_is_repeatable(self):
        for style in STYLES:
            heard=set()
            for seed in range(40):
                from piano_player._composition_pipeline import CompositionRequest, resolve_composition
                plan=resolve_composition(CompositionRequest(seed,32,style=style,
                                        customization={'right_hand':'auto'}))
                heard.add(plan.theme['foreground_idea']['family'])
            self.assertEqual(heard,{'melody','arpeggios','chords','pedal'})
        for family in ('auto','melody','arpeggios','chords','pedal'):
            self.assertEqual(compose(7,16,customization={'right_hand':family}),
                             compose(7,16,customization={'right_hand':family}))

    def test_new_families_keep_cadences_and_develop_the_idea(self):
        for family in ('arpeggios','chords','pedal'):
            piece=compose(17,48,style='reverie',meter='3/4',customization={'right_hand':family})
            self.assertTrue(safety_checks(piece)['final_cadence'])
            bars=defaultdict(list)
            for n in piece['notes']:
                if n['role']=='motif' and n.get('foreground_family')==family:
                    bars[n['bar']].append(n['pitch'])
            if family == 'pedal':
                harmonies = {b['chord'] for b in piece['bars'] for n in piece['notes']
                             if n.get('foreground_family') == 'pedal'
                             and n['start'] < b['end'] and n['start']+n['duration'] > b['start']}
                self.assertGreater(len(harmonies),2)
            else:
                self.assertGreater(len(set(tuple(p) for p in bars.values())),2)
            self.assertTrue(any(piece['bars'][b]['section']=='changed_return' for b in bars))
