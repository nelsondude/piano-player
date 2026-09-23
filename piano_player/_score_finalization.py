"""Private score-finalization stages.

The generator has two different clocks while it is being built.  Notes are
first created on the generator's score clock and are then remapped by the
meter performer.  Keeping the two cleanup boundaries explicit is important:

``finalize_generated_notes`` runs before meter remapping, while
``finalize_performed_score`` runs after remapping, voicing, and expression.
Both functions mutate the score dictionaries already used by the generator
and return them for convenient pipeline composition.

This module is intentionally private.  It is a migration seam for the
post-processing currently embedded in :mod:`composition` and :mod:`voicing`;
the public score format remains JSON-serializable dictionaries for now.
"""

from __future__ import annotations

from collections.abc import Iterable, MutableMapping, MutableSequence
from typing import Any


# These are written melodic events that should not be shortened by the
# physical left-hand span guard.  The set mirrors the post-meter guard's
# existing contract, including ``melody-harmony`` as an explicit foreground
# colour and ``melodic-figure`` as a lead role.
LEFT_HAND_EXEMPT_ROLES = frozenset(
    {
        "motif",
        "melody-harmony",
        "appoggiatura",
        "resolution",
        "inner-answer",
        "counter-melody",
        "suspension-preparation",
        "suspension",
        "suspension-resolution",
        "final-neighbor",
        "melodic-figure",
    }
)

_OVERLAP_MELODIC_ROLES = frozenset(
    {
        "inner-answer",
        "counter-melody",
        "suspension-preparation",
        "suspension",
        "suspension-resolution",
        "final-neighbor",
    }
)


def _overlap_priority(note: MutableMapping[str, Any]) -> tuple[bool, bool, bool, Any]:
    """Return the existing musical importance ordering for a key clash."""

    return (
        note["role"] == "resolution",
        note["role"] == "motif",
        note["role"] in _OVERLAP_MELODIC_ROLES,
        note["velocity"],
    )


def resolve_same_key_overlaps(
    notes: Iterable[MutableMapping[str, Any]],
) -> list[MutableMapping[str, Any]]:
    """Resolve overlapping attacks on one MIDI key without moving attacks.

    Chronology is established by ``start`` and then ``pitch``.  If the next
    attack leaves enough room, the previous key is released 12 ms before it.
    If both attacks are effectively simultaneous, only the more important
    event survives according to the generator's existing priority policy.

    Note dictionaries are mutated in place, matching the legacy composition
    pass.  A new list is returned so callers can assign it directly.
    """

    ordered = sorted(notes, key=lambda note: (note["start"], note["pitch"], note["role"]))
    active: dict[int, MutableMapping[str, Any]] = {}
    discarded: set[int] = set()

    for note in ordered:
        previous = active.get(note["pitch"])
        if previous is not None and previous["start"] + previous["duration"] > note["start"]:
            release = note["start"] - 0.012
            if release > previous["start"] + 0.001:
                previous["duration"] = round(release - previous["start"], 6)
            elif _overlap_priority(note) > _overlap_priority(previous):
                discarded.add(id(previous))
            else:
                discarded.add(id(note))
                continue
        active[note["pitch"]] = note

    return [note for note in ordered if id(note) not in discarded]


def release_wide_left_hand_spans(
    piece: MutableMapping[str, Any],
    *,
    exempt_roles: Iterable[str] = LEFT_HAND_EXEMPT_ROLES,
) -> MutableMapping[str, Any]:
    """Shorten overlapping non-melodic keys before a leap wider than a tenth.

    MIDI key duration represents finger-down time; sustain pedal state carries
    the resonance.  A held support note is therefore released just before a
    wide subsequent support attack while preserving its pedal-held sound.
    The operation is in place and returns ``piece``.
    """

    exempt = frozenset(exempt_roles)
    held: list[MutableMapping[str, Any]] = []
    notes = piece["notes"]
    for note in sorted(notes, key=lambda value: (value["start"], value["pitch"])):
        if note["role"] in exempt:
            continue
        held = [old for old in held if old["start"] + old["duration"] > note["start"]]
        for old in held:
            if abs(old["pitch"] - note["pitch"]) > 16:
                available = note["start"] - old["start"]
                if available > 0.001:
                    old["duration"] = round(
                        max(0.001, available - min(0.035, available / 2)),
                        6,
                    )
        held.append(note)
    return piece


def protect_optional_support(piece: MutableMapping[str, Any]) -> MutableMapping[str, Any]:
    """Apply the sustain-aware optional-voice protection policy.

    The implementation remains owned by :mod:`voicing` during this migration
    so existing callers and tests retain one source of musical policy.  The
    local import is deliberate: it keeps this private orchestration module
    safe if the voicing implementation later delegates primitives back here.
    """

    from .voicing import protect_melody

    return protect_melody(piece)


def finalize_generated_notes(
    notes: MutableSequence[MutableMapping[str, Any]],
) -> MutableSequence[MutableMapping[str, Any]]:
    """Run cleanup that must happen before the meter remaps score time."""

    notes[:] = resolve_same_key_overlaps(notes)
    return notes


def finalize_performed_score(piece: MutableMapping[str, Any]) -> MutableMapping[str, Any]:
    """Run cleanup that must happen on performed, meter-remapped time.

    The order intentionally matches the current composition return path:
    sustain-aware optional-support cleanup first, physical left-hand span
    release second.
    """

    protect_optional_support(piece)
    return release_wide_left_hand_spans(piece)

