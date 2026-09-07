"""Story-first, deterministic solo-piano composition.

``beat`` is nominal score time in quarter notes.  ``grid_time`` is the time in
seconds produced by the piece-wide tempo map before a performer's small onset
displacement; ``start`` is the performed time.  The distinction makes rubato
inspectable without reducing it to independent jitter.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Any


MINOR = (0, 2, 3, 5, 7, 8, 10)
NAMES = ("i", "ii°", "III", "iv", "V", "VI", "VII")


@dataclass(frozen=True)
class _Harmony:
    degree: int
    seventh: bool = False

    def root(self, tonic: int) -> int:
        return (tonic + MINOR[self.degree]) % 12

    def label(self) -> str:
        return ("V" if self.degree == 4 else NAMES[self.degree]) + ("7" if self.seventh else "")


def _normalise_tonic(tonic: int | None, rng: random.Random) -> int:
    if tonic is None:
        return rng.choice((0, 2, 3, 5, 7, 8, 9, 10))
    if not isinstance(tonic, int):
        raise TypeError("tonic must be a MIDI note or pitch class")
    return tonic % 12


def _chord_pcs(harmony: _Harmony, tonic: int) -> tuple[int, ...]:
    third = (harmony.degree + 2) % 7
    fifth = (harmony.degree + 4) % 7
    tones = [MINOR[harmony.degree], MINOR[third], MINOR[fifth]]
    if harmony.degree == 4:  # raised leading tone in harmonic minor
        tones[1] = 11
    if harmony.seventh:
        tones.append((tones[0] + 10) % 12)
    return tuple((tonic + tone) % 12 for tone in tones)


def _nearest(pc: int, target: int, low: int, high: int) -> int:
    return min((note for note in range(low, high + 1) if note % 12 == pc),
               key=lambda note: abs(note - target))


def _allocate_story(bars: int, variant: int) -> list[tuple[str, int]]:
    """Allocate the narrative before selecting a single note or chord.

    The minimum form is deliberately complete at 16 bars.  Extra bars expand
    the rising-stakes development before the lone apex, rather than merely
    repeating an accompaniment pattern.
    """
    names = ("question", "partial_answer", "opening_out", "retreat",
             "development", "apex", "release", "changed_return", "coda")
    minimum = [2, 2, 2, 1, 3, 1, 2, 1, 2]
    # The apex is structurally one bar in every length.  Its surrounding
    # development, not a prolonged loud plateau, earns the moment.
    weights = ((3, 2, 3, 2, 10, 0, 3, 3, 2),
               (2, 3, 3, 2, 11, 0, 3, 2, 2),
               (3, 2, 2, 2, 9, 0, 3, 3, 2))[variant]
    remaining = bars - sum(minimum)
    allocation = minimum[:]
    if remaining:
        total = sum(weights)
        shares = [remaining * weight / total for weight in weights]
        whole = [int(value) for value in shares]
        for index, value in enumerate(whole):
            allocation[index] += value
        for _, index in sorted(((shares[i] - whole[i], i) for i in range(len(names))), reverse=True)[:remaining - sum(whole)]:
            allocation[index] += 1
    return list(zip(names, allocation))


def _story_plan(bars: int, variant: int) -> list[dict[str, Any]]:
    """Build the emotional arc and harmonic pacing for every bar."""
    shapes = {
        "question": (0.18, 0.34, 0.28, "open", "question", 1),
        "partial_answer": (0.30, 0.43, 0.40, "imperfect", "answer", 2),
        "opening_out": (0.40, 0.58, 0.55, "half", "extension", 2),
        "retreat": (0.38, 0.20, 0.24, "breath", "silence", 0),
        "development": (0.34, 0.78, 0.72, "dominant", "fragment", 3),
        "apex": (0.96, 0.96, 0.96, "suspension", "diminution", 4),
        "release": (0.62, 0.38, 0.44, "deceptive", "release", 2),
        "changed_return": (0.54, 0.31, 0.38, "plagal", "return-fragment", 1),
        "coda": (0.25, 0.10, 0.18, "authentic", "resolution", 0),
    }
    plan: list[dict[str, Any]] = []
    bar = 0
    for section, length in _allocate_story(bars, variant):
        start_tension, end_tension, energy, cadence, operation, density = shapes[section]
        phrase_size = 2 if length > 1 else 1
        for local in range(length):
            position = local / max(1, length - 1)
            tension = start_tension + (end_tension - start_tension) * position
            phrase = f"{section}-{local // phrase_size + 1}"
            phrase_end = local % phrase_size == phrase_size - 1 or local == length - 1
            bar_density = density
            if section == "development":
                # Four-bar developmental sentences: statement, answer, climb,
                # then an anticipatory thinning before the next sentence.
                bar_density = 1 if local % 4 == 3 else (2 if local < length // 3 else 3)
            inversion = "root"
            if section in ("partial_answer", "opening_out") and local % 3 == 1:
                inversion = "first"
            elif section == "development" and local % 4 == 2:
                inversion = "second"
            plan.append({"bar": bar, "section": section, "local": local,
                         "length": length, "tension": round(tension, 3),
                         "energy": round(energy + (tension - start_tension) * 0.18, 3),
                         "density": density, "phrase": phrase,
                         "phrase_end": phrase_end, "cadence": cadence if phrase_end else "continue",
                         "motif_operation": operation, "inversion": inversion,
                         "density": bar_density})
            bar += 1
    return plan


def _harmony_for_plan(item: dict[str, Any], variant: int) -> _Harmony:
    """Harmonic motion follows the narrative, with tonic pedal points."""
    section, local, length = item["section"], item["local"], item["length"]
    # Preserve the function of compressed phrases: sampling only the endpoints
    # of an i...V...i expansion would erase all motion in a two-bar form.
    if section == "opening_out" and length == 2:
        return (_Harmony(3), _Harmony(4, True))[local]
    if section == "release" and length == 2:
        return (_Harmony(0), _Harmony(5))[local]
    patterns = {
        "question": ((_Harmony(0), _Harmony(0), _Harmony(3), _Harmony(4, True)),
                     (_Harmony(0), _Harmony(5), _Harmony(3), _Harmony(4, True)),
                     (_Harmony(0), _Harmony(0), _Harmony(3), _Harmony(4, True))),
        "partial_answer": ((_Harmony(5), _Harmony(3), _Harmony(0), _Harmony(0)),
                           (_Harmony(5), _Harmony(3), _Harmony(0), _Harmony(0)),
                           (_Harmony(2), _Harmony(3), _Harmony(0), _Harmony(0))),
        "opening_out": ((_Harmony(0), _Harmony(2), _Harmony(5), _Harmony(3), _Harmony(4, True), _Harmony(0)),
                        (_Harmony(0), _Harmony(5), _Harmony(2), _Harmony(3), _Harmony(4, True), _Harmony(0)),
                        (_Harmony(0), _Harmony(3), _Harmony(5), _Harmony(2), _Harmony(4, True), _Harmony(0))),
        "retreat": ((_Harmony(0), _Harmony(0)), (_Harmony(5), _Harmony(0)), (_Harmony(0), _Harmony(0))),
        "release": ((_Harmony(0), _Harmony(5), _Harmony(2), _Harmony(3), _Harmony(0)),
                    (_Harmony(0), _Harmony(2), _Harmony(5), _Harmony(3), _Harmony(0)),
                    (_Harmony(0), _Harmony(5), _Harmony(3), _Harmony(2), _Harmony(0))),
        "changed_return": ((_Harmony(0), _Harmony(0), _Harmony(3), _Harmony(0)),
                           (_Harmony(0), _Harmony(5), _Harmony(3), _Harmony(0)),
                           (_Harmony(0), _Harmony(0), _Harmony(5), _Harmony(0))),
    }
    if section == "development":
        ascent = (_Harmony(0), _Harmony(3), _Harmony(5), _Harmony(1),
                  _Harmony(2), _Harmony(3), _Harmony(4, True), _Harmony(4, True))
        return ascent[min(len(ascent) - 1, round(local * (len(ascent) - 1) / max(1, length - 1)))]
    if section == "apex":
        return _Harmony(4, True)  # the unresolved leading tone is the summit
    if section == "coda":
        return _Harmony(0)
    pattern = patterns[section][variant]
    return pattern[min(len(pattern) - 1, round(local * (len(pattern) - 1) / max(1, length - 1)))]


def _form(bars: int, variant: int) -> list[str]:
    """Compatibility helper exposing the story sections."""
    return [item["section"] for item in _story_plan(bars, variant)]


def _harmony_for_bar(index: int, section: str, variant: int) -> _Harmony:
    """Compatibility helper for callers that inspect an isolated section."""
    item = {"section": section, "local": index, "length": max(index + 1, 4)}
    return _harmony_for_plan(item, variant)


def _melody_events(item: dict[str, Any], rhythm: list[float]) -> list[tuple[int, float, float]]:
    """Phrase-shaped material; omissions and longer values create breath."""
    operation, local = item["motif_operation"], item["local"]
    if operation == "question":
        return [(0, 0.0, 1.05), (2, rhythm[2], 0.7), (4, 2.55, 1.05)] if local % 2 == 0 else [(5, 0.6, 1.8)]
    if operation == "answer":
        return [(0, 0.0, 0.82), (2, rhythm[2], 0.62), (4, 2.1, 1.45)]
    if operation == "extension":
        return ([(0, 0.0, 0.62), (1, rhythm[1], 0.52), (3, 1.8, 0.6), (5, 2.65, 1.0)]
                if local % 2 == 0 else [(4, 0.35, 1.2), (6, 2.05, 1.35)])
    if operation == "silence":
        return [(0, 0.45, 1.8)] if local == 0 else []
    if operation == "fragment":
        if local % 4 == 3:
            return []
        if local % 2:
            return [(4, 0.62, 1.05), (6, 2.12, 1.35)]
        offset = (local % 3) * 0.08
        return [(0, offset, 0.36), (1, offset + 0.43, 0.31), (3, offset + 0.86, 0.38),
                (5, offset + 1.42, 0.45), (4, offset + 2.25, 0.7)]
    if operation == "diminution":
        return [(0, 0.0, 0.35), (1, 0.32, 0.3), (2, 0.68, 0.32), (3, 1.02, 0.3),
                (4, 1.42, 0.38), (5, 1.85, 0.34), (6, 2.32, 0.52), (7, 3.0, 0.8)]
    if operation == "release":
        return [(0, 0.0, 1.15), (3, 1.35, 0.88), (5, 2.45, 1.25)] if local % 2 == 0 else [(4, 0.55, 2.1)]
    if operation == "return-fragment":
        return [(0, 0.0, 1.25), (2, 1.55, 0.75), (4, 2.55, 1.15)] if local % 2 == 0 else []
    return [(0, 0.55, 2.4)] if local == 0 else []


def compose(seed: int, bars: int = 48, tonic: int | None = None) -> dict[str, Any]:
    """Compose a seeded, minor-key piano story as JSON-serializable data."""
    if not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    if bars < 16:
        raise ValueError("bars must be at least 16")
    rng = random.Random(seed)
    tonic_pc = _normalise_tonic(tonic, rng)
    variant = rng.randrange(3)
    # Most pieces move forward; the rarer lyrical and cinematic readings give
    # the seed family a useful range without making character a cosmetic label.
    character = ("flowing", "flowing", "flowing", "flowing", "flowing", "flowing",
                 "lyrical", "lyrical", "cinematic", "cinematic")[seed % 10]
    bpm_ranges = {"flowing": (72, 88), "lyrical": (68, 76), "cinematic": (80, 94)}
    low, high = bpm_ranges[character]
    bpm = rng.randint(low, high)
    plan = _story_plan(bars, variant)
    harmonies = [_harmony_for_plan(item, variant) for item in plan]
    total_beats = bars * 4

    # Shared rubato rises with stakes, broadens at planned phrase ends, and
    # relaxes after the apex.  It is never independent note-level noise.
    tempo: list[float] = []
    for beat in range(total_beats + 1):
        bar, within = divmod(beat, 4)
        item = plan[min(bar, bars - 1)]
        cadence_drag = -4.0 if item["phrase_end"] and within >= 3 else 0.0
        arrival = 1.6 * math.sin(math.pi * within / 4.0)
        tempo.append(max(42.0, bpm + item["tension"] * 11 + arrival + cadence_drag))
    cumulative = [0.0]
    for beat in range(total_beats):
        cumulative.append(cumulative[-1] + 60.0 / tempo[beat])

    def score_time(beat: float) -> float:
        beat = max(0.0, min(float(total_beats), beat))
        whole = int(beat)
        return cumulative[-1] if whole == total_beats else cumulative[whole] + (beat - whole) * 60.0 / tempo[whole]

    notes: list[dict[str, Any]] = []

    def add(pitch: int, beat: float, length: float, velocity: int, role: str, bar: int,
            micro: float = 0.0) -> None:
        pitch = max(29, min(96, int(pitch)))
        grid = score_time(beat)
        start = max(0.0, grid + micro)
        duration = max(0.04, score_time(min(total_beats, beat + length)) - grid)
        if start >= score_time(total_beats):
            return
        duration = min(duration, score_time(total_beats) - start)
        notes.append({"pitch": pitch, "velocity": int(max(26, min(104, velocity))),
                      "start": round(start, 6), "duration": round(duration, 6),
                      "beat": round(beat, 4), "grid_time": round(grid, 6),
                      "role": role, "bar": bar})

    motif = list(rng.choice(((0, 2, 4, 2, 0, -1, 1, 0), (0, 1, 3, 4, 2, 0, -2, 0),
                             (0, 2, 1, -1, 2, 4, 3, 0), (0, -2, 1, 3, 2, 0, 1, 0))))
    rhythm = list(rng.choice(((0.0, 0.68, 1.22, 1.82, 2.48, 3.0, 3.46, 3.82),
                              (0.0, 0.52, 1.32, 1.9, 2.62, 3.04, 3.5, 3.82),
                              (0.0, 0.75, 1.13, 1.75, 2.25, 2.93, 3.38, 3.78))))
    metadata: list[dict[str, Any]] = []
    pedals: list[dict[str, float | int]] = [{"time": 0.0, "value": 0}]
    previous_harmony: _Harmony | None = None
    previous_top = 70

    for bar, (item, harmony) in enumerate(zip(plan, harmonies)):
        start_beat, end_beat = bar * 4.0, (bar + 1) * 4.0
        pcs, root_pc = _chord_pcs(harmony, tonic_pc), harmony.root(tonic_pc)
        metadata.append({"root": root_pc, "chord": harmony.label(), "section": item["section"],
                         "energy": item["energy"], "start": round(score_time(start_beat), 6),
                         "end": round(score_time(end_beat), 6), "tension": item["tension"],
                         "phrase": item["phrase"], "cadence": item["cadence"],
                         "motif_operation": item["motif_operation"], "density": item["density"],
                         "inversion": item["inversion"]})

        # Pedal changes with harmony, not a mechanical bar clock.  Pedal points
        # intentionally carry across repeated i bars; actual chord changes clear.
        attack = score_time(start_beat)
        if previous_harmony is None:
            pedals.append({"time": round(attack + 0.115, 6), "value": 127})
        elif harmony != previous_harmony:
            pedals.append({"time": round(max(0.0, attack - 0.09), 6), "value": 0})
            pedals.append({"time": round(attack + 0.115, 6), "value": 127})
        previous_harmony = harmony

        density, tension = item["density"], item["tension"]
        texture_density = density
        if character == "lyrical" and item["section"] not in ("apex", "development"):
            texture_density = max(0, density - 1)
        elif character == "cinematic" and item["section"] in ("development", "apex"):
            texture_density = min(4, density + 1)
        bass_pc = pcs[1] if item["inversion"] == "first" else pcs[2] if item["inversion"] == "second" else root_pc
        root_low = _nearest(bass_pc, 40 + (bar % 2) * 2, 29, 52)
        if item["section"] != "retreat" or item["local"] == 0:
            bass_length = 3.65 if (bar + 1 < bars and harmonies[min(bar + 1, bars - 1)] == harmony) else 2.45
            add(root_low, start_beat, bass_length, int(39 + tension * 28), "bass", bar,
                -0.014 if item["phrase_end"] else -0.006)
        if texture_density >= 2 and item["section"] not in ("coda", "apex"):
            add(_nearest(pcs[-1], root_low + 12, 38, 58), start_beat + 2.25, 1.05,
                int(34 + tension * 22), "bass-answer", bar, 0.008)

        # The accompaniment follows density and the chosen piano character.
        if texture_density:
            if variant == 0:
                offsets = ((0.42, 1.25, 2.1, 3.05) if texture_density < 3 else (0.28, 0.82, 1.38, 1.98, 2.58, 3.16))
                for index, offset in enumerate(offsets):
                    pc = pcs[(index + bar) % len(pcs)]
                    add(_nearest(pc, 56 + (index % 3) * 3, 50, 73), start_beat + offset, 0.66,
                        int(31 + tension * 23), "dissolved-harmony", bar, (index % 3 - 1) * 0.006)
            elif variant == 1:
                offsets = (0.7, 2.3) if texture_density == 1 else (0.5, 1.45, 2.5, 3.35)
                for index, offset in enumerate(offsets):
                    pc = pcs[(index + 1) % len(pcs)]
                    add(_nearest(pc, 57 + (index % 2) * 5, 51, 73), start_beat + offset, 0.95,
                        int(34 + tension * 22), "inner-answer", bar, (-1 if index % 2 else 1) * 0.01)
            else:
                offsets = (1.05,) if texture_density == 1 else (0.85, 2.65)
                for index, offset in enumerate(offsets):
                    pc = pcs[(index + 1) % len(pcs)]
                    add(_nearest(pc, 56 + index * 5, 49, 70), start_beat + offset, 1.35,
                        int(33 + tension * 20), "tolling-harmony", bar, 0.013)

        # A low, original eighth-note figure carries only flowing development.
        # It drops out at each planned breath and remains quieter than melody.
        if (character == "flowing" and item["section"] == "development"
                and item["local"] % 4 != 3):
            pulse_shapes = ((0, 2, 1, 2), (0, 1, 2, 1), (0, 2, 0, 1))
            pulse = pulse_shapes[(seed // 10) % len(pulse_shapes)]
            for pulse_index, offset in enumerate((0.25, 0.75, 1.25, 1.75, 2.25, 2.75, 3.25, 3.75)):
                pc = pcs[pulse[pulse_index % len(pulse)] % len(pcs)]
                add(_nearest(pc, 51 + (pulse_index % 2) * 3, 43, 64), start_beat + offset, 0.31,
                    int(28 + tension * 13), "flowing-pulse", bar, (pulse_index % 2) * 0.004)

        events = _melody_events(item, rhythm)
        for event_index, (motif_index, offset, length) in enumerate(events):
            interval = motif[motif_index]
            # Contrast and return retain identity but change contour/register.
            if item["section"] in ("partial_answer", "changed_return"):
                interval = -interval
            desired = 70 + interval + (3 if item["section"] in ("development", "apex") else 0)
            if item["section"] in ("release", "changed_return", "coda"):
                desired -= 3
            pc = (tonic_pc + MINOR[(interval + 21) % 7]) % 12
            # The beginning of each melodic phrase is harmonically grounded.
            if event_index == 0 or abs(offset - 2.0) < 0.22:
                pc = min(pcs, key=lambda candidate: abs(_nearest(candidate, desired, 60, 89) - desired))
            pitch = _nearest(pc, desired if event_index else previous_top, 60, 89)
            previous_top = pitch
            shape = 1.0 - abs(event_index - (len(events) - 1) / 2) * 0.1
            velocity = int(43 + tension * 43 * shape + (4 if event_index == 0 else 0))
            micro = -0.022 if event_index == 0 else (event_index % 3 - 1) * 0.007
            add(pitch, start_beat + offset, length, velocity, "motif", bar, micro)

        # A non-chord appoggiatura at the crest resolves down inside the apex.
        if item["section"] == "apex":
            target = _nearest((tonic_pc + 7) % 12, 78, 70, 89)
            add(target + 1, start_beat + 2.7, 0.28, int(53 + tension * 35), "appoggiatura", bar, -0.006)
            add(target, start_beat + 3.0, 0.9, int(56 + tension * 35), "motif", bar, 0.008)
        if bar == bars - 1:
            add(_nearest(tonic_pc, 72, 66, 84), start_beat + 3.35, 0.65, 47, "resolution", bar, -0.006)

    end_time = score_time(total_beats)
    pedals.append({"time": round(max(0.0, end_time - 0.16), 6), "value": 0})
    notes.sort(key=lambda note: (note["start"], note["pitch"], note["role"]))
    # Resolve same-key clashes after chronology is known.  Do not move an attack:
    # truncate the earlier event, or retain only the musically more important one.
    active: dict[int, dict[str, Any]] = {}
    discarded: set[int] = set()
    for note in notes:
        previous = active.get(note["pitch"])
        if previous is not None and previous["start"] + previous["duration"] > note["start"]:
            release = note["start"] - 0.012
            if release > previous["start"] + 0.001:
                previous["duration"] = round(release - previous["start"], 6)
            else:
                priority = lambda value: (value["role"] == "resolution", value["role"] == "motif", value["velocity"])
                if priority(note) > priority(previous):
                    discarded.add(id(previous))
                else:
                    discarded.add(id(note))
                    continue
        active[note["pitch"]] = note
    notes = [note for note in notes if id(note) not in discarded]
    pedals.sort(key=lambda event: (event["time"], event["value"]))
    summary = ("An intimate unfinished question gathers confidence, opens outward, withdraws into silence, "
               "then climbs through fragments to one dominant apex before a released, altered return and tonic coda.")
    return {"seed": seed, "bpm": bpm, "tonic": tonic_pc, "character": character,
            "duration": round(end_time, 6),
            "notes": notes, "pedals": pedals, "bars": metadata,
            "story": {"summary": summary, "character": character, "plan": plan,
                      "arc": [{"section": section, "bars": length} for section, length in _allocate_story(bars, variant)]}}
