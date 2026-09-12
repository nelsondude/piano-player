import unittest
from piano_player.composition import compose, _chord_pcs, _Harmony
from piano_player.reverie import MAJOR
from piano_player.validate import meter_checks


class ReverieTests(unittest.TestCase):
    def test_major_harmony_and_cadence_are_real_pitches(self):
        self.assertEqual(_chord_pcs(_Harmony(0), 0, MAJOR), (0, 4, 7))
        self.assertEqual(_chord_pcs(_Harmony(5), 0, MAJOR), (9, 0, 4))
        self.assertEqual(_chord_pcs(_Harmony(4, True), 0, MAJOR), (7, 11, 2, 5))
        for seed in range(20):
            p = compose(seed, 48, tonic=0, style='reverie')
            self.assertEqual(p['mode'], 'major')
            self.assertEqual(p['bars'][-1]['chord'], 'I')
            self.assertEqual(next(n['pitch'] % 12 for n in p['notes'] if n['role'] == 'resolution'), 0)

    def test_phrase_breath_returns_to_pulse_and_swells_are_audible_in_velocity(self):
        for seed in range(20):
            p = compose(seed,48,style='reverie')
            opening = [b for b in p['bars'] if b['section'] == 'question']
            first = p['tempo_map'][:8]
            self.assertLess(first[-1]['bpm'], max(t['bpm'] for t in first) * .91)  # Natural: 9.35–12.65% ordinary release, varied by phrase
            self.assertGreater(first[-1]['bpm'], first[0]['bpm'] * .65)
            lead = [n for n in p['notes'] if n['role'] == 'motif']
            mean = lambda section: sum(n['velocity'] for n in lead if p['bars'][n['bar']]['section'] == section) / sum(p['bars'][n['bar']]['section'] == section for n in lead)
            self.assertGreater(mean('development') - mean('question'), 8)
            self.assertGreater(mean('development') - mean('changed_return'), 5)
            self.assertTrue(opening)

    def test_true_waltz_chords_and_playable_voicings(self):
        for seed in range(20):
            p = compose(seed,48,style='reverie',meter='3/4')
            self.assertTrue(all(meter_checks(p).values()))
            support = [n for n in p['notes'] if n['bar'] == 0 and n['role'] == 'accompaniment-waltz']
            self.assertEqual({n['beat'] for n in support}, {1, 2})
            self.assertGreaterEqual(len(support), 4)
            self.assertTrue(any(n['role'] == 'melody-harmony' for n in p['notes']))
            for n in p['notes']:
                if n['role'] == 'melody-harmony':
                    sounding = [m for m in p['notes'] if m['role'] == 'motif'
                                and m['start'] <= n['start'] < m['start'] + m['duration']]
                    self.assertTrue(sounding)
                    self.assertTrue(all(0 < m['pitch'] - n['pitch'] <= 16 for m in sounding))

    def test_all_meter_control_endpoints_are_finite_and_do_not_overlap_keys(self):
        for meter in ('4/4','3/4','12/8'):
            for texture in (0,.5,1):
                for seed in range(10):
                    p = compose(seed,32,style='reverie',meter=meter,customization={'texture':texture})
                    self.assertTrue(all(meter_checks(p).values()), (meter,texture,seed))
                    active = {}
                    for n in p['notes']:
                        self.assertGreater(n['duration'],0)
                        self.assertGreaterEqual(n['start'] + 1e-6, active.get(n['pitch'],0))
                        active[n['pitch']] = n['start'] + n['duration']

    def test_clarity_limits_pedal_accumulation_and_support_attack_density(self):
        for meter in ('4/4', '3/4', '12/8'):
            for seed in range(2100,2110):
                p = compose(seed,48,style='reverie',meter=meter)
                for bar in p['bars'][1:]:
                    self.assertTrue(any(e['value']==0 and bar['start']-.15 <= e['time'] < bar['start']
                                        for e in p['pedals']), (meter,seed,bar))
                for i,bar in enumerate(p['bars']):
                    support = {n['beat'] for n in p['notes'] if n['bar']==i and n['role'].startswith('accompaniment')}
                    # At most eighth-note motion in the declared meter (six in
                    # 3/4, eight in 4/4, twelve compound eighths in 12/8).
                    limit = {'3/4': 6, '4/4': 8, '12/8': 12}[meter]
                    self.assertLessEqual(len(support), limit, (meter,seed,i,len(support)))

    def test_gentle_wave_keeps_melody_moving_through_the_handoff(self):
        for meter in ('4/4','3/4','12/8'):
            for seed in range(2100,2110):
                p=compose(seed,48,style='reverie',meter=meter)
                self.assertEqual(p['story']['intensity']['kind'],'gentle-wave')
                i=next(i for i,b in enumerate(p['bars']) if b['section']=='release')
                for ids in (range(i-2,i),range(i,i+2)):
                    self.assertGreater(len([n for n in p['notes'] if n['bar'] in ids and n['role']=='motif']),1)
                self.assertEqual(p['bars'][-1]['chord'],'I')

    def test_meter_conversion_does_not_turn_a_melodic_line_into_note_clusters(self):
        for meter in ('3/4','12/8'):
            for seed in range(2100,2110):
                p=compose(seed,48,style='reverie',meter=meter)
                lead=[n for n in p['notes'] if n['role']=='motif']
                self.assertEqual(len(lead),len({n['beat'] for n in lead}), (meter,seed))
