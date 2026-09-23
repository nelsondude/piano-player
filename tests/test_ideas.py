"""Behavioural tests for the bounded musical idea bank."""

import unittest

from piano_player.ideas import accompaniment_pattern, create_theme, phrase_variant, realize_phrase


class IdeaBankTests(unittest.TestCase):
    def test_seeded_theme_is_repeatable_and_varied(self):
        self.assertEqual(create_theme(41), create_theme(41))
        signatures = {
            (tuple(theme["degrees"]), tuple(theme["beats"]), tuple(theme["durations"]))
            for theme in (create_theme(seed) for seed in range(100))
        }
        self.assertEqual(len(signatures), 100)

    def test_theme_grammar_keeps_a_compact_head_varied_continuations_and_breaths(self):
        continuation_lengths = set()
        for seed in range(100):
            theme = create_theme(seed)
            degrees, beats, durations = theme["degrees"], theme["beats"], theme["durations"]
            self.assertEqual(theme["span_beats"], 8.0)
            self.assertTrue(5 <= len(degrees) <= 10)
            self.assertEqual(len(degrees), len(beats))
            self.assertEqual(len(beats), len(durations))
            self.assertLessEqual(max(degrees) - min(degrees), 9)
            self.assertLessEqual(sum(abs(later - earlier) > 2
                                     for earlier, later in zip(degrees, degrees[1:])), 1)
            self.assertTrue(all(b < 8 for b in beats))
            self.assertTrue(all(d > 0 for d in durations))
            self.assertTrue(any(durations[i] < beats[i + 1] - beats[i] for i in range(len(beats) - 1)))
            self.assertEqual(theme['hook_length'], 3)
            self.assertTrue(all(a < b for a, b in zip(beats, beats[1:])))
            self.assertEqual(degrees[-1], 0)
            self.assertEqual(beats[-1], 6)
            continuation_lengths.add(len(degrees) - theme['hook_length'])
        self.assertGreaterEqual(len(continuation_lengths), 3)

    def test_phrase_operations_are_safe_and_answer_can_resolve(self):
        theme = create_theme(83)
        statement = realize_phrase(theme, "statement")
        answer = realize_phrase(theme, "answer", cadence="answer")
        self.assertEqual(
            [event["degree"] - statement[0]["degree"] for event in statement[:3]],
            [event["degree"] - answer[0]["degree"] for event in answer[:3]],
        )
        self.assertEqual(answer[-1]["degree"], 0)
        for operation in ("statement", "answer", "sequence", "inversion", "fragment", "augmentation", "diminution", "return"):
            events = realize_phrase(theme, operation, span_beats=5.5)
            self.assertGreater(len(events), 0)
            self.assertEqual(len({event["beat"] for event in events}), len(events))
            for event in events:
                self.assertGreater(event["duration"], 0)
                self.assertGreaterEqual(event["beat"], 0)
                self.assertLessEqual(event["beat"] + event["duration"], 5.5)
                self.assertTrue(-8 <= event["accent"] <= 8)
        self.assertLess(len(realize_phrase(theme, "augmentation")), len(statement))
        self.assertGreater(len(realize_phrase(theme, "diminution")), len(statement))

    def test_fragment_is_the_theme_head_and_diminution_follows_its_contour(self):
        for seed in range(100):
            theme = create_theme(seed)
            degrees = theme["degrees"]
            head_length = theme['hook_length']
            fragment = realize_phrase(theme, "fragment")
            self.assertEqual([event["degree"] for event in fragment], degrees[:head_length])
            diminution = realize_phrase(theme, "diminution")
            # The inserted neighbor heads toward the following structural note.
            if len(degrees) > 1:
                self.assertEqual(
                    diminution[1]["degree"] - diminution[0]["degree"],
                    1 if degrees[1] >= degrees[0] else -1,
                )

    def test_return_recalls_the_head_but_changes_the_answer(self):
        for seed in range(50):
            theme = create_theme(seed)
            head = realize_phrase(theme, "fragment")
            returning = realize_phrase(theme, "return", cadence="closed")
            self.assertEqual([n["degree"] for n in head],
                             [n["degree"] for n in returning[:len(head)]])
            self.assertNotEqual([n["degree"] for n in returning], theme["degrees"])

    def test_continuation_family_keeps_head_and_changes_tail_shape(self):
        for seed in range(50):
            theme = create_theme(seed)
            head = tuple(theme["degrees"][:theme["hook_length"]])
            variants = [phrase_variant(theme, variant) for variant in range(4)]
            self.assertTrue(all(tuple(event["degree"] for event in events[:3]) == head
                                for events in variants))
            tails = {(tuple(event["beat"] for event in events[3:]),
                      tuple(event["degree"] for event in events[3:]),
                      tuple(event["duration"] for event in events[3:]))
                     for events in variants}
            self.assertEqual(len(tails), 4)
            # Preserve a complete recognizable phrase. A variant edits only
            # one pitch/onset/articulation; moving an onset may also shorten
            # the preceding note to prevent an overlap.
            base = variants[0]
            self.assertEqual(base, realize_phrase(theme, 'question'))
            for events in variants[1:]:
                self.assertEqual(len(events), len(base))
                self.assertEqual(events[:theme['hook_length']], base[:theme['hook_length']])
                self.assertLessEqual(sum(a['degree'] != b['degree'] for a, b in zip(base, events)), 1)
                self.assertLessEqual(sum(a['beat'] != b['beat'] for a, b in zip(base, events)), 1)
                self.assertLessEqual(sum(a != b for a, b in zip(base, events)), 2)
            for events in variants:
                self.assertEqual(len({event["beat"] for event in events}), len(events))
                self.assertTrue(all(0 <= event["beat"] + event["duration"] <= 8
                                    for event in events))
            self.assertEqual(phrase_variant(theme, 2), phrase_variant(theme, 8))

    def test_accompaniment_patterns_have_distinct_useful_densities(self):
        names = ("tolling", "broken", "pendulum", "eighths", "triplets", "driving")
        patterns = {name: accompaniment_pattern(name) for name in names}
        self.assertLess(len(patterns["tolling"]), len(patterns["broken"]))
        self.assertEqual(len(patterns["eighths"]), 8)
        self.assertEqual(len(patterns["triplets"]), 12)
        self.assertEqual(len(patterns["driving"]), 8)
        for events in patterns.values():
            self.assertEqual(len({event["beat"] for event in events}), len(events))
            for event in events:
                self.assertIn(event["tone_index"], range(4))
                self.assertIn(event["register"], (0, 1))
                self.assertGreater(event["duration"], 0)
                self.assertLessEqual(event["beat"] + event["duration"], 4)
                self.assertTrue(-8 <= event["accent"] <= 8)


if __name__ == "__main__":
    unittest.main()
