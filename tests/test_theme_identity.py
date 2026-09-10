"""Actual emitted-note regressions using the independently authored audit."""
import copy
import unittest
from piano_player.composition import compose
from piano_player.styles import STYLES
from scripts.audit_theme_identity import audit_piece


class ThemeIdentityTests(unittest.TestCase):
    def test_all_four_objectives_across_characters_and_coherence(self):
        for style in STYLES:
            for coherence in (0, .7, 1):
                for bars in (16, 32, 48, 96):
                    for seed in (0, 3, 9):
                        result = audit_piece(compose(seed, bars, style=style, coherence=coherence))
                        self.assertTrue(result['passed'], (style, coherence, bars, seed, result))

    def test_checker_rejects_broken_head_answer_and_literal_return(self):
        piece = compose(3, 48, style='driving')

        broken_head = copy.deepcopy(piece)
        opening = [n for n in broken_head['notes']
                   if n['role'] == 'motif' and broken_head['bars'][n['bar']]['section'] == 'question']
        first_phrase = broken_head['bars'][opening[0]['bar']]['phrase']
        opening = [n for n in opening if broken_head['bars'][n['bar']]['phrase'] == first_phrase]
        self.assertGreaterEqual(len(opening), 3)
        for note in opening[:3]:
            note['pitch'] = opening[0]['pitch']
        self.assertTrue(audit_piece(broken_head)['failures']['1'])

        broken_answer = copy.deepcopy(piece)
        answer = [n for n in broken_answer['notes']
                  if n['role'] == 'motif' and broken_answer['bars'][n['bar']]['section'] == 'partial_answer']
        answer_phrase = broken_answer['bars'][answer[0]['bar']]['phrase']
        answer = [n for n in answer if broken_answer['bars'][n['bar']]['phrase'] == answer_phrase]
        self.assertGreaterEqual(len(answer), 3)
        answer[1]['pitch'] += 1
        self.assertTrue(audit_piece(broken_answer)['failures']['2'])

        broken_return = copy.deepcopy(piece)
        returning = [n for n in broken_return['notes']
                     if n['role'] == 'motif' and broken_return['bars'][n['bar']]['section'] == 'changed_return']
        return_phrase = broken_return['bars'][returning[0]['bar']]['phrase']
        returning = [n for n in returning if broken_return['bars'][n['bar']]['phrase'] == return_phrase]
        self.assertGreaterEqual(len(returning), 2)
        returning[1]['pitch'] += 1
        self.assertTrue(audit_piece(broken_return)['failures']['4'])

    def test_opening_heads_are_recognizable_and_grammar_varies(self):
        continuation_modes = set()
        for style in STYLES:
            for seed in range(40):
                piece = compose(seed, 48, style=style)
                opening = [n for n in piece['notes']
                           if n['role'] == 'motif' and piece['bars'][n['bar']]['section'] == 'question']
                phrase = piece['bars'][opening[0]['bar']]['phrase']
                opening = [n for n in opening if piece['bars'][n['bar']]['phrase'] == phrase]
                self.assertGreaterEqual(len(opening), 3, (style, seed))
                head = opening[:3]
                continuation = opening[3:6]
                self.assertGreaterEqual(len(continuation), 2, (style, seed))
                head_ioi = tuple(round(b['beat'] - a['beat'], 4) for a, b in zip(head, head[1:]))
                next_ioi = tuple(round(b['beat'] - a['beat'], 4) for a, b in zip(continuation, continuation[1:]))
                head_intervals = tuple(b['pitch'] - a['pitch'] for a, b in zip(head, head[1:]))
                next_intervals = tuple(b['pitch'] - a['pitch'] for a, b in zip(continuation, continuation[1:]))
                if style != 'reverie':
                    continuation_modes.add('repeat' if len(continuation) == 3 and
                                           (next_ioi, next_intervals) == (head_ioi, head_intervals)
                                           else 'varied')
        self.assertEqual(continuation_modes, {'repeat', 'varied'})

    def test_development_changes_sounded_lines_across_forms_and_meters(self):
        for style in STYLES:
            for blueprint in ('developmental_arch', 'refrain', 'ground'):
                for meter in ('4/4', '3/4', '12/8'):
                    with self.subTest(style=style, blueprint=blueprint, meter=meter):
                        piece = compose(310, 96, style=style, blueprint=blueprint,
                                        meter=meter, coherence=1)
                        result = audit_piece(piece)
                        # A small change to either the emitted contour or its
                        # onset rhythm is enough. Deliberate exact statements
                        # may remain elsewhere in the body.
                        self.assertFalse(result['failures']['3'],
                                         (style, blueprint, meter, result))

    def test_checker_rejects_an_all_copy_development_loop(self):
        piece = compose(3, 96, style='driving')
        self.assertFalse(audit_piece(piece)['failures']['3'])
        development = [i for i, bar in enumerate(piece['bars']) if bar['section'] == 'development']
        groups = [development[index:index + 4] for index in range(0, len(development) - 3, 4)]
        motif_groups = []
        for group in groups:
            motif_groups.append([n for n in piece['notes']
                                 if n['role'] == 'motif' and n['bar'] in group])
        self.assertGreaterEqual(len(motif_groups), 2)
        reference = motif_groups[0]
        self.assertTrue(reference)
        common_count = min(len(notes) for notes in motif_groups)
        reference = reference[:common_count]
        for note in motif_groups[0][common_count:]:
            note['role'] = 'development-copy-ornament'
        for group_index, notes in enumerate(motif_groups[1:], 1):
            self.assertTrue(notes)
            for index, note in enumerate(notes[:common_count]):
                source = reference[index]
                note['beat'] = (groups[group_index][0] * 4.0 +
                                (source['beat'] - groups[0][0] * 4.0) % 16.0)
                note['pitch'] = source['pitch']
            for note in notes[common_count:]:
                note['role'] = 'development-copy-ornament'
        self.assertTrue(audit_piece(piece)['failures']['3'])

    def test_ten_seed_batch_has_distinct_scores_without_relying_on_performance_noise(self):
        for style in STYLES:
            signatures = set()
            for seed in range(1020, 1030):
                piece = compose(seed, 48, style=style)
                signatures.add(tuple((n['pitch'] - piece['tonic'], n['beat'], n['role'])
                                     for n in piece['notes']))
            self.assertEqual(len(signatures), 10, style)
