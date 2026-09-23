"""Bounded, mode-native harmonic behavior vocabulary.

The planner chooses one behavior for a complete score.  The recipes below are
small role-level sentences: they are intentionally related across departure,
development, answer, and return instead of being independent random walks.
"""
from dataclasses import dataclass
from functools import lru_cache
import random


BEHAVIORS = ("question", "rocking", "descending", "hovering")


@dataclass(frozen=True)
class _ModeBehavior:
    """Mode-specific role material used internally by :mod:`harmony`."""

    roles: tuple[tuple[str, tuple[int, ...]], ...]

    def recipe(self, role: str) -> tuple[int, ...]:
        for name, degrees in self.roles:
            if name == role:
                return degrees
        raise KeyError(role)


@lru_cache(maxsize=None)
def _mode_recipes(mode: str, behavior: str) -> _ModeBehavior:
    """Return the explicitly authored sentences for one mode and behavior.

    Degree indices are scale degrees, so the same contour has different chord
    quality and modal colour in each mode.  The approach degree is mode-native
    and is used only where a phrase deliberately prepares an arrival.
    """
    # ``-1`` marks the mode's approach degree.  Every mode gets its own
    # vocabulary: minor favours VI/III, major IV/vi, Dorian i/IV/VII, and
    # Mixolydian I/IV/VII.  This keeps modal colour distinct even when the
    # role arc is the same.
    table = {
        "minor": {
            "question": ((0, 0, 3, -1), (0, 5, 3, 0), (0, 5, 3, 0), (0, 0, 3, 0),
                         (0, 5, 3, 0), (5, 2, 3, -1), (3, 0, 5, 0), (5, 3, -1, 0), (0, 5, 3, -1)),
            "rocking": ((5, 0, 5, 3), (5, 0, 3, 0), (5, 0, 5, 0), (5, 0, 3, 0),
                        (5, 0, 5, 3), (5, 0, 5, 0), (3, 0, 3, 0), (3, -1, 3, 0), (0, 5, 3, -1)),
            "descending": ((0, 2, 5, 0), (0, 2, 3, 0), (3, 2, 0, 0), (0, 2, 5, 0),
                            (0, 2, 3, 0), (2, 3, 0, -1), (3, 2, 0, 5), (5, 3, 2, 0), (3, 2, -1, -1)),
            "hovering": ((0, 0, 3, 3), (0, 0, 5, 0), (0, 0, 5, 0), (0, 0, 5, 0),
                          (0, 2, 3, 3), (0, 0, 5, 5), (3, 3, 5, 5), (5, 5, 0, 0), (0, 3, -1, -1)),
        },
        "major": {
            "question": ((0, 0, 3, -1), (0, 5, 3, 0), (0, 5, 3, 0), (0, 0, 3, 0),
                         (0, 5, 3, 0), (5, 1, 3, -1), (3, 0, 5, 0), (5, 3, -1, 0), (0, 5, 3, -1)),
            "rocking": ((5, 0, 5, 3), (5, 0, 3, 0), (5, 0, 5, 0), (5, 0, 3, 0),
                        (5, 0, 5, 3), (5, 0, 5, 0), (3, 0, 3, 0), (3, -1, 3, 0), (0, 5, 3, -1)),
            "descending": ((0, 4, 5, 2), (0, 4, 3, 0), (3, 4, 0, 0), (0, 4, 5, 2),
                            (0, 1, 3, 0), (1, 3, 0, -1), (3, 1, 0, 5), (5, 3, 1, 0), (3, 1, -1, -1)),
            "hovering": ((0, 0, 3, 3), (0, 0, 5, 0), (0, 0, 5, 0), (0, 0, 5, 0),
                          (0, 2, 3, 3), (0, 0, 5, 5), (3, 3, 5, 5), (5, 5, 0, 0), (0, 3, -1, -1)),
        },
        "lydian": {
            "question": ((0,0,1,0), (0,5,1,0), (0,2,1,0), (0,0,1,0),
                         (0,5,1,0), (5,2,1,1), (1,0,5,0), (5,1,1,0), (0,5,1,1)),
            "rocking": ((0,1,0,1), (0,1,5,0), (1,0,1,0), (0,1,0,0),
                        (0,1,0,1), (5,1,5,0), (1,0,1,0), (5,1,1,0), (0,5,1,1)),
            "descending": ((0,6,5,0), (0,6,1,0), (5,2,1,0), (0,2,5,0),
                            (0,2,1,0), (2,5,0,1), (5,2,0,1), (5,1,2,0), (2,5,1,1)),
            "hovering": ((0,0,1,1), (0,0,5,0), (0,0,1,0), (0,0,1,0),
                          (0,2,1,1), (0,0,5,5), (1,1,5,5), (5,1,0,0), (0,5,1,1)),
        },
        "dorian": {
            "question": ((0, 0, 3, 3), (0, 4, 3, 0), (0, 4, 3, 0), (0, 0, 3, 0),
                         (0, 4, 3, 0), (4, 1, 3, 3), (3, 0, 4, 0), (4, 3, 3, 0), (0, 4, 3, 3)),
            "rocking": ((3, 0, 3, 6), (3, 0, 6, 0), (3, 0, 3, 0), (3, 0, 6, 0),
                        (3, 0, 3, 6), (3, 0, 3, 0), (3, 0, 3, 0), (3, 3, 3, 0), (0, 4, 3, 3)),
            "descending": ((0, 6, 3, 0), (0, 6, 3, 0), (3, 6, 0, 0), (0, 6, 3, 0),
                            (0, 1, 3, 0), (1, 3, 0, 3), (3, 1, 0, 4), (4, 3, 1, 0), (3, 1, 4, 3)),
            "hovering": ((0, 0, 4, 4), (0, 0, 4, 0), (0, 0, 4, 0), (0, 0, 4, 0),
                          (0, 2, 4, 4), (0, 0, 4, 4), (4, 4, 3, 3), (4, 4, 0, 0), (0, 3, 3, 3)),
        },
        "mixolydian": {
            "question": ((0, 0, 3, 6), (0, 6, 3, 0), (0, 6, 3, 0), (0, 0, 3, 0),
                         (0, 6, 3, 0), (6, 4, 3, 6), (3, 0, 4, 0), (6, 3, 6, 0), (0, 6, 3, 6)),
            "rocking": ((3, 0, 3, 6), (3, 0, 3, 0), (3, 0, 3, 0), (3, 0, 3, 0),
                        (3, 0, 3, 6), (3, 0, 3, 0), (3, 0, 3, 0), (3, 6, 3, 0), (0, 6, 3, 6)),
            "descending": ((0, 4, 5, 0), (0, 4, 3, 0), (3, 4, 0, 0), (0, 4, 3, 0),
                            (0, 5, 3, 0), (6, 3, 0, 6), (3, 6, 0, 5), (6, 3, 6, 0), (3, 6, 5, 6)),
            "hovering": ((0, 0, 3, 3), (0, 0, 6, 0), (0, 0, 6, 0), (0, 0, 6, 0),
                          (0, 4, 3, 3), (0, 0, 6, 6), (3, 3, 6, 6), (6, 6, 0, 0), (0, 3, 5, 6)),
        },
    }
    if mode not in table or behavior not in table[mode]:
        raise ValueError(f"unknown harmonic behavior {behavior!r}")
    approach = {"minor": 4, "major": 4, "dorian": 3, "mixolydian": 6, "lydian": 1}[mode]
    names = ("question", "answer", "release", "return", "departure",
             "continuation", "extension", "arrival", "prepare")
    roles = tuple((name, tuple(approach if degree == -1 else degree
                               for degree in values))
                  for name, values in zip(names, table[mode][behavior]))
    return _ModeBehavior(roles)


def choose_behavior(seed, mode, recent=(), requested=None):
    """Choose one stable behavior ID for a whole score.

    ``recent`` contains prior IDs from the listening session.  It is a soft
    finite-history constraint: when every ID is recent, the deterministic
    chooser still returns a valid behavior rather than failing composition.
    ``requested`` is useful for explicit reproduction and tests.
    """
    if mode not in ("minor", "major", "dorian", "mixolydian", "lydian"):
        raise ValueError("unsupported harmonic mode")
    if requested is not None:
        if requested not in BEHAVIORS:
            raise ValueError(f"unknown harmonic behavior {requested!r}")
        return requested
    recent_ids = {value for value in recent if value in BEHAVIORS}
    candidates = tuple(value for value in BEHAVIORS if value not in recent_ids)
    chooser = random.Random(f"harmonic-behavior-v1:{seed}:{mode}")
    if candidates:
        return chooser.choice(candidates)
    # A bounded history can contain every family.  Pick the least recently
    # used ID, with a deterministic seed tie-break, so the latest behavior is
    # still avoided across a full four-piece cycle.
    last_seen = {value: -1 for value in BEHAVIORS}
    for index, value in enumerate(recent):
        if value in last_seen:
            last_seen[value] = index
    oldest = min(last_seen.values())
    oldest_ids = tuple(value for value in BEHAVIORS if last_seen[value] == oldest)
    return chooser.choice(oldest_ids)


def recipe(mode: str, behavior: str, role: str) -> tuple[int, ...]:
    """Return a four-bar mode-native role recipe for the harmonic planner."""
    return _mode_recipes(mode, behavior).recipe(role)


def presentation(mode: str, behavior: str) -> tuple[int, ...]:
    """Two sustained chords for a slow statement, distinct from a departure.

    Minor establishes i/iv before brighter continuation material. Keeping this
    choice at the harmonic-planning seam covers every theme and character.
    Other modes retain their established presentation palettes: minor feedback
    is not evidence that their intentional major/modal contrast is unwanted.
    """
    if mode == 'minor':
        pair = (3,0) if behavior in ('rocking','descending') else (0,3)
    else:
        pair = recipe(mode,behavior,'departure')[:2]
    return (pair[0],pair[0],pair[1],pair[1])
