"""Small immutable values used at the score/performance boundary.

The generator currently exposes a JSON-shaped ``dict`` for compatibility with
the player and its audit scripts.  These values provide a typed seam for new
code without requiring the whole piece to become one large object graph:
constructors validate local invariants and ``to_dict``/``from_dict`` preserve
the existing wire shape.

Only values with a clear unit or bounded range live here.  Musical policy
(phrase roles, harmony, voicing, and form) remains in its existing modules.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from numbers import Real
from types import MappingProxyType
from typing import Any, Self


def _number(value: object, *, name: str, minimum: float | None = None,
            maximum: float | None = None, integer: bool = False) -> float | int:
    """Validate a finite numeric domain value without accepting booleans."""
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError(f"{name} must be a number")
    result = int(value) if integer else float(value)
    if not (result == result and abs(result) != float("inf")):
        raise ValueError(f"{name} must be finite")
    if minimum is not None and result < minimum:
        raise ValueError(f"{name} must be at least {minimum}")
    if maximum is not None and result > maximum:
        raise ValueError(f"{name} must be at most {maximum}")
    if integer and float(value) != result:
        raise TypeError(f"{name} must be an integer")
    return result


@dataclass(frozen=True, slots=True, order=True)
class Beat:
    """A non-negative position in nominal quarter-note score time."""

    value: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "value", _number(self.value, name="beat", minimum=0.0))

    def __float__(self) -> float:
        return self.value


@dataclass(frozen=True, slots=True, order=True)
class BeatDuration:
    """A non-negative span in nominal quarter-note score time."""

    value: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "value", _number(self.value, name="beat duration", minimum=0.0))

    def __float__(self) -> float:
        return self.value


@dataclass(frozen=True, slots=True, order=True)
class Seconds:
    """A non-negative position in performed wall-clock time."""

    value: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "value", _number(self.value, name="seconds", minimum=0.0))

    def __float__(self) -> float:
        return self.value


@dataclass(frozen=True, slots=True, order=True)
class SecondsDuration:
    """A non-negative performed-time span."""

    value: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "value", _number(self.value, name="seconds duration", minimum=0.0))

    def __float__(self) -> float:
        return self.value


@dataclass(frozen=True, slots=True, order=True)
class TempoBpm:
    """A positive quarter-note tempo."""

    value: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "value", _number(self.value, name="tempo", minimum=1e-9))

    def __float__(self) -> float:
        return self.value


@dataclass(frozen=True, slots=True, order=True)
class MidiPitch:
    """A MIDI note number in the protocol's seven-bit range."""

    value: int

    def __post_init__(self) -> None:
        object.__setattr__(self, "value", _number(self.value, name="pitch", minimum=0,
                                                   maximum=127, integer=True))

    def __int__(self) -> int:
        return self.value


@dataclass(frozen=True, slots=True, order=True)
class MidiVelocity:
    """A MIDI attack velocity in the protocol's seven-bit range."""

    value: int

    def __post_init__(self) -> None:
        object.__setattr__(self, "value", _number(self.value, name="velocity", minimum=0,
                                                   maximum=127, integer=True))

    def __int__(self) -> int:
        return self.value


@dataclass(frozen=True, slots=True)
class PerformedNote:
    """One performed note, retaining its score-grid attack for inspection.

    ``duration`` is performed seconds, matching the current public JSON
    schema.  A future score-space realization can use ``ScoreNote``-like
    intents separately rather than overloading this field with two units.
    Unknown note fields are retained in ``metadata`` so incremental migration
    does not discard melodic gesture, voice, or audit annotations.
    """

    pitch: MidiPitch
    velocity: MidiVelocity
    beat: Beat
    duration: SecondsDuration
    start: Seconds
    grid_time: Seconds
    role: str
    bar: int
    metadata: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=True)

    def __post_init__(self) -> None:
        if not isinstance(self.pitch, MidiPitch):
            object.__setattr__(self, "pitch", MidiPitch(self.pitch))
        if not isinstance(self.velocity, MidiVelocity):
            object.__setattr__(self, "velocity", MidiVelocity(self.velocity))
        if not isinstance(self.beat, Beat):
            object.__setattr__(self, "beat", Beat(self.beat))
        if not isinstance(self.duration, SecondsDuration):
            object.__setattr__(self, "duration", SecondsDuration(self.duration))
        if not isinstance(self.start, Seconds):
            object.__setattr__(self, "start", Seconds(self.start))
        if not isinstance(self.grid_time, Seconds):
            object.__setattr__(self, "grid_time", Seconds(self.grid_time))
        if not isinstance(self.role, str) or not self.role:
            raise TypeError("role must be a non-empty string")
        object.__setattr__(self, "bar", _number(self.bar, name="bar", minimum=0, integer=True))
        # Prevent a caller from mutating a note through a nested metadata dict.
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> Self:
        """Build from the current note JSON shape, retaining extension keys."""
        required = {"pitch", "velocity", "beat", "duration", "start", "grid_time", "role", "bar"}
        missing = required.difference(value)
        if missing:
            raise KeyError(f"note is missing fields: {', '.join(sorted(missing))}")
        return cls(
            pitch=MidiPitch(value["pitch"]), velocity=MidiVelocity(value["velocity"]),
            beat=Beat(value["beat"]), duration=SecondsDuration(value["duration"]),
            start=Seconds(value["start"]), grid_time=Seconds(value["grid_time"]),
            role=value["role"], bar=value["bar"],
            metadata={key: item for key, item in value.items() if key not in required},
        )

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable dict equivalent to the legacy record."""
        result = dict(self.metadata)
        result.update({
            "pitch": int(self.pitch), "velocity": int(self.velocity),
            "beat": float(self.beat), "duration": float(self.duration),
            "start": float(self.start), "grid_time": float(self.grid_time),
            "role": self.role, "bar": self.bar,
        })
        return result


@dataclass(frozen=True, slots=True)
class PedalEvent:
    """A sustain pedal control change in performed time."""

    time: Seconds
    value: int

    def __post_init__(self) -> None:
        if not isinstance(self.time, Seconds):
            object.__setattr__(self, "time", Seconds(self.time))
        object.__setattr__(self, "value", _number(self.value, name="pedal value",
                                                   minimum=0, maximum=127, integer=True))

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> Self:
        return cls(time=value["time"], value=value["value"])

    def to_dict(self) -> dict[str, Any]:
        return {"time": float(self.time), "value": self.value}


__all__ = [
    "Beat", "BeatDuration", "MidiPitch", "MidiVelocity", "PedalEvent",
    "PerformedNote", "Seconds", "SecondsDuration", "TempoBpm",
]
