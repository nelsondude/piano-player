"""Focused contract tests for the shared section-role policy seam."""

import unittest

from piano_player.role_policy import (
    CANONICAL_SECTIONS,
    PHRASE_ROLE_GRAPH,
    PROTECTED_SECTIONS,
    SECTION_POLICIES,
    PhraseRole,
    Section,
    SectionActivity,
    SectionRelation,
    can_follow,
    canonical_section_values,
    is_mobile,
    is_protected_bar,
    relation_for,
    section_policy,
)


class RolePolicyTests(unittest.TestCase):
    def test_canonical_sections_have_one_complete_policy(self):
        self.assertEqual(canonical_section_values(), (
            "question", "partial_answer", "opening_out", "retreat",
            "development", "release", "changed_return", "coda",
        ))
        self.assertEqual(tuple(SECTION_POLICIES[s].section for s in CANONICAL_SECTIONS),
                         CANONICAL_SECTIONS)
        self.assertTrue(all(SECTION_POLICIES[s].canonical for s in CANONICAL_SECTIONS))
        self.assertFalse(SECTION_POLICIES[Section.APEX].canonical)

    def test_policy_values_are_string_compatible_and_semantic(self):
        question = section_policy("question")
        self.assertEqual(question.relation, SectionRelation.QUESTION)
        self.assertEqual(question.activity, SectionActivity.HOME)
        self.assertEqual(question.motif_operation, "question")
        self.assertEqual(section_policy(Section.CODA).default_cadence, "authentic")
        self.assertEqual(section_policy("retreat").base_density, 0)

    def test_phrase_role_graph_is_finite_and_has_no_implicit_cycles(self):
        self.assertEqual(PHRASE_ROLE_GRAPH[PhraseRole.DEPARTURE],
                         (PhraseRole.CONTINUATION, PhraseRole.ARRIVAL))
        self.assertEqual(PHRASE_ROLE_GRAPH[PhraseRole.PREPARE], ())
        self.assertTrue(can_follow("departure", "continuation"))
        self.assertTrue(can_follow("continuation", PhraseRole.EXTENSION))
        self.assertFalse(can_follow("arrival", "departure"))
        self.assertFalse(can_follow("prepare", "prepare"))
        self.assertFalse(can_follow("unknown", "arrival"))

    def test_relation_uses_fixed_section_mapping_and_mobile_phrase_roles(self):
        self.assertEqual(relation_for("question"), "question")
        self.assertEqual(relation_for("partial_answer"), "answer")
        self.assertEqual(relation_for("retreat"), "breath")
        self.assertEqual(relation_for("release"), "release")
        self.assertEqual(relation_for("changed_return"), "return")
        self.assertEqual(relation_for("coda"), "cadence")
        self.assertEqual(relation_for("development", "extension"), "extension")
        with self.assertRaisesRegex(ValueError, "requires a phrase role"):
            relation_for("development")
        with self.assertRaisesRegex(ValueError, "unknown phrase role"):
            relation_for("development", "bogus")

    def test_activity_and_protection_predicates_capture_shared_rules(self):
        self.assertTrue(is_mobile("opening_out"))
        self.assertTrue(is_mobile(Section.DEVELOPMENT))
        self.assertFalse(is_mobile("changed_return"))
        self.assertEqual(PROTECTED_SECTIONS, frozenset({
            Section.RETREAT, Section.APEX, Section.CODA,
        }))

        for section in ("retreat", "apex", "coda"):
            self.assertTrue(is_protected_bar(section))
        self.assertTrue(is_protected_bar("development", local=3, length=4))
        self.assertFalse(is_protected_bar("development", local=3, length=4,
                                          crest_window=True))
        self.assertTrue(is_protected_bar("development", local_arrival=True))
        self.assertFalse(is_protected_bar("development", local=1, length=4))
        self.assertFalse(is_protected_bar("question", local_arrival=False))

    def test_unknown_section_labels_fail_at_the_policy_seam(self):
        with self.assertRaisesRegex(ValueError, "unknown section label"):
            section_policy("bridge")
        with self.assertRaisesRegex(ValueError, "unknown section label"):
            is_mobile("bridge")


if __name__ == "__main__":
    unittest.main()
