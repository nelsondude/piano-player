"""One owner for score-beat to performed-second conversion.

The current composer stores one tempo entry per quarter-note beat.  This
module also accepts sparse, piecewise-constant tempo points, which lets future
realizers share the same clock without reconstructing cumulative sums.  The
implementation is intentionally dependency-free and deterministic; callers
can still serialize the points as the existing ``{"beat", "bpm"}`` records.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from numbers import Real
from typing import Any, Self

from .score import Beat, BeatDuration, Seconds, SecondsDuration, TempoBpm


def _value(value: float | Real | Beat | BeatDuration | Seconds | SecondsDuration | TempoBpm,
           *, name: str) -> float:
    if isinstance(value, (Beat, BeatDuration, Seconds, SecondsDuration, TempoBpm)):
        return float(value)
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError(f"{name} must be numeric")
    value = float(value)
    if not (value == value and abs(value) != float("inf")):
        raise ValueError(f"{name} must be finite")
    return value


def _beat_value(value: float | Beat, *, name: str) -> float:
    if isinstance(value, Beat):
        return value.value
    if isinstance(value, (BeatDuration, Seconds, SecondsDuration, TempoBpm)):
        raise TypeError(f"{name} must be a score beat, not {type(value).__name__}")
    return _value(value, name=name)


def _seconds_value(value: float | Seconds, *, name: str) -> float:
    if isinstance(value, Seconds):
        return value.value
    if isinstance(value, (Beat, BeatDuration, SecondsDuration, TempoBpm)):
        raise TypeError(f"{name} must be performed seconds, not {type(value).__name__}")
    return _value(value, name=name)


def _beat_duration_value(value: float | BeatDuration, *, name: str) -> float:
    if isinstance(value, BeatDuration):
        return value.value
    if isinstance(value, (Beat, Seconds, SecondsDuration, TempoBpm)):
        raise TypeError(f"{name} must be a beat duration, not {type(value).__name__}")
    return _value(value, name=name)


@dataclass(frozen=True, slots=True, order=True)
class TempoPoint:
    """A constant tempo beginning at a score beat."""

    beat: Beat
    bpm: TempoBpm

    def __post_init__(self) -> None:
        if not isinstance(self.beat, Beat):
            object.__setattr__(self, "beat", Beat(self.beat))
        if not isinstance(self.bpm, TempoBpm):
            object.__setattr__(self, "bpm", TempoBpm(self.bpm))

    @classmethod
    def from_dict(cls, value: Mapping[str, Any], *, default_beat: float | None = None) -> Self:
        # Legacy tests occasionally use a one-field tempo record.  The
        # explicit fallback is only for that adapter; the model itself stays
        # strict and always contains a beat.
        beat = value.get("beat", default_beat)
        if beat is None:
            raise KeyError("tempo point is missing beat")
        return cls(Beat(beat), TempoBpm(value["bpm"]))

    def to_dict(self) -> dict[str, float]:
        return {"beat": float(self.beat), "bpm": float(self.bpm)}


@dataclass(frozen=True, slots=True)
class ScoreClock:
    """Piecewise-constant tempo clock with reversible beat/time queries.

    ``end_beat`` is explicit because a tempo point describes the beginning of
    a segment, not its end.  With the current one-point-per-beat map it is
    normally the last point plus one quarter-note.
    """

    points: tuple[TempoPoint, ...]
    end_beat: Beat
    _ends: tuple[float, ...] = field(default=(), init=False, repr=False, compare=False)
    _elapsed: tuple[float, ...] = field(default=(), init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        points = tuple(self.points)
        if not points:
            raise ValueError("score clock requires at least one tempo point")
        if any(not isinstance(point, TempoPoint) for point in points):
            raise TypeError("score clock points must be TempoPoint values")
        if points[0].beat.value != 0:
            raise ValueError("score clock must start at beat 0")
        if any(left.beat >= right.beat for left, right in zip(points, points[1:])):
            raise ValueError("tempo point beats must be strictly increasing")
        end = self.end_beat if isinstance(self.end_beat, Beat) else Beat(self.end_beat)
        if end.value <= points[-1].beat.value:
            raise ValueError("clock end must be after the final tempo point")
        ends = tuple([point.beat.value for point in points[1:]] + [end.value])
        elapsed = [0.0]
        for point, segment_end in zip(points, ends):
            elapsed.append(elapsed[-1] + (segment_end - point.beat.value) * 60.0 / point.bpm.value)
        object.__setattr__(self, "points", points)
        object.__setattr__(self, "end_beat", end)
        object.__setattr__(self, "_ends", ends)
        object.__setattr__(self, "_elapsed", tuple(elapsed))

    @classmethod
    def from_tempo_map(cls, tempo_map: Iterable[Mapping[str, Any] | TempoPoint], *,
                       end_beat: float | Beat | None = None,
                       resolution: float = 1.0) -> Self:
        records = list(tempo_map)
        if not records:
            raise ValueError("tempo map cannot be empty")
        points = tuple(
            record if isinstance(record, TempoPoint)
            else TempoPoint.from_dict(record, default_beat=float(index))
            for index, record in enumerate(records)
        )
        if isinstance(resolution, bool) or not isinstance(resolution, Real) or float(resolution) <= 0:
            raise ValueError("resolution must be positive")
        if end_beat is None:
            resolved_end = Beat(points[-1].beat.value + float(resolution))
        elif isinstance(end_beat, Beat):
            resolved_end = end_beat
        else:
            resolved_end = Beat(end_beat)
        return cls(points, resolved_end)

    @classmethod
    def from_piece(cls, piece: Mapping[str, Any]) -> Self:
        """Adapt a legacy piece record to its complete score clock."""
        tempo_map = piece["tempo_map"]
        return cls.from_tempo_map(tempo_map, end_beat=len(tempo_map))

    @property
    def duration(self) -> Seconds:
        return Seconds(self._elapsed[-1])

    def to_tempo_map(self) -> list[dict[str, float]]:
        """Serialize points using the legacy piece JSON representation."""
        return [point.to_dict() for point in self.points]

    def tempo_at(self, beat: float | Beat) -> TempoBpm:
        value = self._clamp_beat(_beat_value(beat, name="beat"))
        index = bisect_right(tuple(point.beat.value for point in self.points), value) - 1
        return self.points[max(0, index)].bpm

    def seconds_at(self, beat: float | Beat) -> Seconds:
        """Return performed time at a score beat, clamped to the clock span."""
        value = self._clamp_beat(_beat_value(beat, name="beat"))
        index = bisect_right(self._ends, value)
        # _ends contains segment ends, so an exact boundary belongs to the
        # preceding segment and produces the same cumulative time either way.
        index = min(index, len(self.points) - 1)
        segment_start = self.points[index].beat.value
        return Seconds(self._elapsed[index] + (value - segment_start) * 60.0 / self.points[index].bpm.value)

    def beat_at(self, seconds: float | Seconds) -> Beat:
        """Return score beat at performed time, clamped to the clock span."""
        value = max(0.0, min(self.duration.value, _seconds_value(seconds, name="seconds")))
        index = bisect_right(self._elapsed, value) - 1
        index = min(max(0, index), len(self.points) - 1)
        return Beat(self.points[index].beat.value +
                    (value - self._elapsed[index]) * self.points[index].bpm.value / 60.0)

    def duration_between(self, start: float | Beat, span: float | BeatDuration) -> Seconds:
        """Convert a score span to performed duration using this clock."""
        start_value = _beat_value(start, name="start beat")
        span_value = _beat_duration_value(span, name="beat duration")
        if span_value < 0:
            raise ValueError("beat duration must be non-negative")
        return Seconds(self.seconds_at(start_value + span_value).value - self.seconds_at(start_value).value)

    def remap_seconds_to(self, seconds: float | Seconds, target: "ScoreClock") -> Seconds:
        """Map performed time through score beat into another tempo clock."""
        if not isinstance(target, ScoreClock):
            raise TypeError("target must be a ScoreClock")
        return target.seconds_at(self.beat_at(seconds))

    def _clamp_beat(self, value: float) -> float:
        return max(0.0, min(self.end_beat.value, value))


__all__ = ["ScoreClock", "TempoPoint"]
