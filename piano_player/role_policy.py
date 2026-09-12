"""Declarative section and phrase-role policy.

This module is the small vocabulary shared by planning, realization and
performance code.  It describes *what a section means* (its relation,
activity and protection rules) without selecting chords, gestures, patterns or
notes.  Harmonic material therefore remains owned by :mod:`harmony`, and form
allocation remains owned by :mod:`form` (see ADR 0001 and ADR 0002).

The values intentionally remain string-compatible with the score metadata that
is already emitted by the generator.  Callers can migrate from scattered
string predicates incrementally while serialized scores remain unchanged.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType


class Section(str, Enum):
    """Public section labels used by the composition and performance plans."""

    QUESTION = "question"
    PARTIAL_ANSWER = "partial_answer"
    OPENING_OUT = "opening_out"
    RETREAT = "retreat"
    DEVELOPMENT = "development"
    RELEASE = "release"
    CHANGED_RETURN = "changed_return"
    CODA = "coda"

    # Kept as a recognized label for archived/intermediate plans.  Current
    # arches intentionally do not allocate an apex bar (see ADR 0001).
    APEX = "apex"


class PhraseRole(str, Enum):
    """Roles in the bounded harmonic phrase grammar."""

    DEPARTURE = "departure"
    CONTINUATION = "continuation"
    EXTENSION = "extension"
    ARRIVAL = "arrival"
    PREPARE = "prepare"


class SectionRelation(str, Enum):
    """The cross-module musical relationship exposed in bar metadata."""

    QUESTION = "question"
    ANSWER = "answer"
    BREATH = "breath"
    RELEASE = "release"
    RETURN = "return"
    CADENCE = "cadence"


class SectionActivity(str, Enum):
    """Coarse activity class used by accompaniment and gesture selectors."""

    HOME = "home"
    MOBILE = "mobile"
    BREATH = "breath"
    RELEASE = "release"
    CADENCE = "cadence"


@dataclass(frozen=True)
class SectionPolicy:
    """Stable semantics for one section label.

    ``relation`` is the public relation for fixed-role sections.  For
    ``opening_out`` and ``development`` the harmonic phrase role supplies the
    relation, so it is ``None`` in their policy.  Cadence and motif operation
    are intents consumed by their owning planners; this module does not enact
    them.
    """

    section: Section
    relation: SectionRelation | None
    activity: SectionActivity
    motif_operation: str
    default_cadence: str
    base_density: int
    protected: bool = False
    canonical: bool = True


# This graph is deliberately finite.  It describes valid phrase-role
# progression, not a random chord graph; chord selection stays in harmony.py.
PHRASE_ROLE_GRAPH: Mapping[PhraseRole, tuple[PhraseRole, ...]] = MappingProxyType({
    PhraseRole.DEPARTURE: (PhraseRole.CONTINUATION, PhraseRole.ARRIVAL),
    PhraseRole.CONTINUATION: (PhraseRole.EXTENSION, PhraseRole.ARRIVAL),
    PhraseRole.EXTENSION: (PhraseRole.ARRIVAL,),
    PhraseRole.ARRIVAL: (PhraseRole.PREPARE,),
    PhraseRole.PREPARE: (),
})


SECTION_POLICIES: Mapping[Section, SectionPolicy] = MappingProxyType({
    Section.QUESTION: SectionPolicy(
        Section.QUESTION, SectionRelation.QUESTION, SectionActivity.HOME,
        "question", "open", 1),
    Section.PARTIAL_ANSWER: SectionPolicy(
        Section.PARTIAL_ANSWER, SectionRelation.ANSWER, SectionActivity.HOME,
        "answer", "imperfect", 2),
    Section.OPENING_OUT: SectionPolicy(
        Section.OPENING_OUT, None, SectionActivity.MOBILE,
        "extension", "half", 2),
    Section.RETREAT: SectionPolicy(
        Section.RETREAT, SectionRelation.BREATH, SectionActivity.BREATH,
        "echo", "breath", 0, protected=True),
    Section.DEVELOPMENT: SectionPolicy(
        Section.DEVELOPMENT, None, SectionActivity.MOBILE,
        "fragment", "dominant", 3),
    Section.RELEASE: SectionPolicy(
        Section.RELEASE, SectionRelation.RELEASE, SectionActivity.RELEASE,
        "release", "deceptive", 2),
    Section.CHANGED_RETURN: SectionPolicy(
        Section.CHANGED_RETURN, SectionRelation.RETURN, SectionActivity.HOME,
        "return-fragment", "plagal", 1),
    Section.CODA: SectionPolicy(
        Section.CODA, SectionRelation.CADENCE, SectionActivity.CADENCE,
        "resolution", "authentic", 0, protected=True),
    Section.APEX: SectionPolicy(
        Section.APEX, None, SectionActivity.CADENCE,
        "resolution", "authentic", 0, protected=True, canonical=False),
})


CANONICAL_SECTIONS: tuple[Section, ...] = (
    Section.QUESTION,
    Section.PARTIAL_ANSWER,
    Section.OPENING_OUT,
    Section.RETREAT,
    Section.DEVELOPMENT,
    Section.RELEASE,
    Section.CHANGED_RETURN,
    Section.CODA,
)

MOBILE_SECTIONS: frozenset[Section] = frozenset({
    Section.OPENING_OUT,
    Section.DEVELOPMENT,
})

PROTECTED_SECTIONS: frozenset[Section] = frozenset({
    Section.RETREAT,
    Section.APEX,
    Section.CODA,
})


def section_policy(section: str | Section) -> SectionPolicy:
    """Return the policy for a score label, with a useful error for drift."""

    try:
        return SECTION_POLICIES[Section(section)]
    except (KeyError, ValueError) as exc:
        raise ValueError(f"unknown section label {section!r}") from exc


def relation_for(section: str | Section,
                 phrase_role: str | PhraseRole | None = None) -> str:
    """Resolve the relation attached to a section/phrase pair.

    Mobile sections expose their harmonic role directly.  Fixed-role sections
    use the relation table above; the optional role is accepted for a uniform
    call site and is intentionally ignored for those fixed-role sections.
    """

    policy = section_policy(section)
    if policy.section in MOBILE_SECTIONS:
        if phrase_role is None:
            raise ValueError(f"{policy.section.value} requires a phrase role")
        try:
            return PhraseRole(phrase_role).value
        except ValueError as exc:
            raise ValueError(f"unknown phrase role {phrase_role!r}") from exc
    if policy.relation is not None:
        return policy.relation.value
    if phrase_role is None:
        raise ValueError(f"{policy.section.value} requires a phrase role")
    try:
        return PhraseRole(phrase_role).value
    except ValueError as exc:
        raise ValueError(f"unknown phrase role {phrase_role!r}") from exc


def is_mobile(section: str | Section) -> bool:
    """Whether a section permits changing harmonic/foreground material."""

    return section_policy(section).section in MOBILE_SECTIONS


def is_protected_bar(section: str | Section, *, local: int | None = None,
                     length: int | None = None, local_arrival: bool = False,
                     crest_window: bool = False) -> bool:
    """Return whether a bar should retain sparse/protected support.

    The final bar of a normal development passage is protected unless it is
    part of the phrase-spanning crest.  Explicit arrivals are protected in all
    sections.  This captures the repeated predicates in arrangement and
    pattern planning while leaving each module's actual realization policy
    intact.
    """

    policy = section_policy(section)
    if policy.protected or local_arrival:
        return True
    if policy.section is Section.DEVELOPMENT and length is not None and local is not None:
        return local == length - 1 and not crest_window
    return False


def can_follow(previous: str | PhraseRole, following: str | PhraseRole) -> bool:
    """Check one edge in the bounded phrase-role graph."""

    try:
        previous_role = PhraseRole(previous)
        following_role = PhraseRole(following)
    except ValueError:
        return False
    return following_role in PHRASE_ROLE_GRAPH[previous_role]


def canonical_section_values() -> tuple[str, ...]:
    """Return serialized labels in the stable public section order."""

    return tuple(section.value for section in CANONICAL_SECTIONS)


__all__ = [
    "CANONICAL_SECTIONS",
    "MOBILE_SECTIONS",
    "PHRASE_ROLE_GRAPH",
    "PROTECTED_SECTIONS",
    "PhraseRole",
    "Section",
    "SectionActivity",
    "SectionPolicy",
    "SectionRelation",
    "SECTION_POLICIES",
    "can_follow",
    "canonical_section_values",
    "is_mobile",
    "is_protected_bar",
    "relation_for",
    "section_policy",
]
