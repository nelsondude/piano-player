"""Behavioural tests for the bounded musical idea bank."""

import unittest

from piano_player.ideas import accompaniment_pattern, create_theme, realize_phrase


class IdeaBankTests(unittest.TestCase):
    def test_seeded_theme_is_repeatable_and_varied(self):
        self.assertEqual(create_theme(41), create_theme(41))
        signatures = {
            (tuple(theme["degrees"]), tuple(theme["beats"]), tuple(theme["durations"]))
            for theme in (create_theme(seed) for seed in range(100))
        }
        self.assertEqual(len(signatures), 100)

    def test_theme_grammar_keeps_a_compact_repeated_head_and_breaths(self):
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
            # The answer repeats the head's contour even when transposed.
            # The answer is either a two-note reiteration or a three-note
            # reiteration of the opening contour.
            two_note_answer = degrees[1] - degrees[0] == degrees[3] - degrees[2]
            three_note_answer = (
                [degrees[1] - degrees[0], degrees[2] - degrees[1]]
                == [degrees[4] - degrees[3], degrees[5] - degrees[4]]
            )
            self.assertTrue(two_note_answer or three_note_answer)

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
            head_length = 3 if (
                [degrees[1] - degrees[0], degrees[2] - degrees[1]]
                == [degrees[4] - degrees[3], degrees[5] - degrees[4]]
            ) else 2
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
