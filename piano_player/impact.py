"""Small, deterministic policies for giving the form room to grow.

The functions deliberately describe only choices that a score generator can
apply.  They do not create notes, alter velocity, or turn every later bar into
an increase in activity.
"""

from __future__ import annotations


_STYLES = frozenset(("reverie", "spacious", "lyrical", "flowing", "driving", "unfolding"))
_OPENING = frozenset(("question", "partial_answer", "opening_out"))


def _style_name(style: object) -> str:
    """Accept a profile name or the existing immutable ``Style`` object."""
    name = style if isinstance(style, str) else getattr(style, "name", None)
    if name not in _STYLES:
        raise ValueError("unknown style: {!r}".format(name))
    return name


def _progress(local: int, length: int) -> float:
    if length <= 1:
        return 0.0
    return max(0.0, min(1.0, local / (length - 1)))


def phrase_operation(section: str, phrase_index: int, default_operation: str) -> str:
    """Choose a developmental transformation while periodically restating its head."""
    if section != "development":
        return default_operation
    # A statement every four phrases keeps the initial gesture recognizable;
    # the intervening operations change its contour and direction.
    return ("statement", "fragment", "sequence", "inversion")[phrase_index % 4]


def support_event(
    style: object,
    section: str,
    local: int,
    length: int,
    event_index: int,
    event_beat: float,
) -> bool:
    """Whether one accompaniment event earns space in the current bar.

    This policy thins the opening and the final development bar, then permits
    a modest rebound in release rather than sustaining a peak texture.
    """
    name = _style_name(style)
    if name == "reverie":
        if section in ("retreat", "coda"):
            return False
        if section == "development" and local == length - 1:
            return event_index == 0
        return event_index % (2 if section in _OPENING or section in ("release", "changed_return") else 1) == 0
    if section == "retreat" or section == "coda":
        return False
    if section in _OPENING:
        # Keep the first gesture audible; fast profiles may answer it once.
        return event_index == 0 or (name in ("flowing", "driving") and event_beat >= 2.0 and event_index % 2 == 0)
    if section == "development":
        progress = _progress(local, length)
        if local >= max(0, length - 1):  # breath immediately before the crest
            return event_index == 0 and event_beat < 1.0
        # Development gains events in stages.  It never becomes an unbroken fill.
        stride = 3 if progress < 0.34 else 2 if progress < 0.72 else 1
        if name == "spacious":
            stride += 1
        elif name == "driving" and progress >= 0.34:
            stride = max(1, stride - 1)
        return event_index % stride == 0
    if section == "apex":
        # Register and touch carry the climax.  Limit support to a few harmonic
        # anchors so it cannot compete with the melodic crest as a second solo.
        return event_index % 4 == 0
    if section == "release":
        # Re-enter after the apex, but leave alternate events as harmonic air.
        return event_index % (2 if name in ("spacious", "unfolding") else 3) == 0
    return event_index % 2 == 0


def register_shift(style: object, section: str, local: int, length: int) -> int:
    """Return the desired semitone offset for the profile's register arc."""
    name = _style_name(style)
    if name == "reverie":
        return {"question": 3, "partial_answer": 3, "opening_out": 5, "retreat": 0, "development": 5, "apex": 10, "release": 3, "changed_return": 3, "coda": 0}.get(section, 0)
    progress = _progress(local, length)
    fixed = {
        "spacious": {"question": -8, "partial_answer": -7, "opening_out": -5,
                      "retreat": -9, "apex": 8, "release": 0, "changed_return": 1, "coda": -4},
        "lyrical": {"question": 1, "partial_answer": 3, "opening_out": 4,
                     "retreat": -2, "apex": 8, "release": 3, "changed_return": 4, "coda": 0},
        "flowing": {"question": -5, "partial_answer": -4, "opening_out": -2,
                     "retreat": -5, "apex": 8, "release": 1, "changed_return": 2, "coda": -3},
        "driving": {"question": -6, "partial_answer": -4, "opening_out": -2,
                     "retreat": -6, "apex": 9, "release": 0, "changed_return": 1, "coda": -4},
        "unfolding": {"question": -10, "partial_answer": -9, "opening_out": -7,
                      "retreat": -10, "apex": 11, "release": 2, "changed_return": 3, "coda": -5},
    }
    if section != "development":
        return fixed[name].get(section, 0)
    start, end = {
        "spacious": (-4, 3),       # restraint gives way to illumination
        "lyrical": (3, 6),         # the line sings from the beginning
        "flowing": (-1, 6),        # one graduated expansion
        "driving": (-2, 7),        # clear staged rises, below
        "unfolding": (-6, 8),      # slow, unusually wide expansion
    }[name]
    if name == "driving":
        return (-2, 2, 5, 7)[min(3, int(progress * 4))]
    return round(start + (end - start) * progress)
