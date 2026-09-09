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

from .styles import choose_style, bar_tempo
from .customization import normalize, texture_event
from .ideas import accompaniment_pattern, create_theme, realize_phrase
from .impact import phrase_operation, register_shift, support_event
from .tonality import SCALES, LABELS, resolve_mode
from .blueprints import BLUEPRINTS, resolve_blueprint, section_plan


MINOR = (0, 2, 3, 5, 7, 8, 10)
NAMES = ("i", "ii°", "III", "iv", "V", "VI", "VII")
_CANONICAL_SECTIONS = ("question", "partial_answer", "opening_out", "retreat",
                       "development", "apex", "release", "changed_return", "coda")
# These forms only vary the pre-development route.  Every route still earns a
# single apex, then resolves through release, changed return, and coda.
_ARRANGEMENTS = {
    "arch": _CANONICAL_SECTIONS,
    "echo": ("question", "partial_answer", "retreat", "opening_out",
             "development", "apex", "release", "changed_return", "coda"),
    "surge": ("question", "opening_out", "partial_answer", "retreat",
              "development", "apex", "release", "changed_return", "coda"),
}
_FORM_WEIGHT_BIAS = {
    "arch": {},
    "echo": {"retreat": 3, "opening_out": -1, "partial_answer": 1},
    "surge": {"opening_out": 3, "partial_answer": -1, "retreat": 1},
}


def _arrangement_for_seed(seed: int) -> str:
    """Return a bounded, repeatable form choice without a short seed cycle."""
    chooser = random.Random(f"arrangement:{seed}")
    return chooser.choices(("arch", "echo", "surge"), weights=(4, 2, 1), k=1)[0]


@dataclass(frozen=True)
class _Harmony:
    degree: int
    seventh: bool = False

    def root(self, tonic: int, scale=MINOR) -> int:
        return (tonic + scale[self.degree]) % 12

    def label(self, scale=MINOR) -> str:
        mode = next(name for name, intervals in SCALES.items() if intervals == scale)
        return LABELS[mode][self.degree] + ("7" if self.seventh else "")


def _normalise_tonic(tonic: int | None, rng: random.Random) -> int:
    if tonic is None:
        return rng.choice((0, 2, 3, 5, 7, 8, 9, 10))
    if not isinstance(tonic, int):
        raise TypeError("tonic must be a MIDI note or pitch class")
    return tonic % 12


def _chord_pcs(harmony: _Harmony, tonic: int, scale=MINOR) -> tuple[int, ...]:
    third = (harmony.degree + 2) % 7
    fifth = (harmony.degree + 4) % 7
    tones = [scale[harmony.degree], scale[third], scale[fifth]]
    if harmony.degree == 4 and scale == MINOR:  # harmonic minor dominant
        tones[1] = 11
    if harmony.seventh:
        tones.append((tones[0] + 10) % 12)
    return tuple((tonic + tone) % 12 for tone in tones)


def _nearest(pc: int, target: int, low: int, high: int) -> int:
    return min((note for note in range(low, high + 1) if note % 12 == pc),
               key=lambda note: abs(note - target))


def _allocate_story(bars: int, variant: int, style=None, arrangement: str = "arch") -> list[tuple[str, int]]:
    """Allocate the narrative before selecting a single note or chord.

    The minimum form is deliberately complete at 16 bars.  Extra bars expand
    the rising-stakes development before the lone apex, rather than merely
    repeating an accompaniment pattern.
    """
    if arrangement not in _ARRANGEMENTS:
        raise ValueError(f"unknown arrangement {arrangement!r}")
    names = _ARRANGEMENTS[arrangement]
    minimum_by_section = dict(zip(_CANONICAL_SECTIONS, (2, 2, 2, 1, 2, 1, 2, 2, 2)))
    minimum = [minimum_by_section[name] for name in names]
    # The apex is structurally one bar in every length.  Its surrounding
    # development, not a prolonged loud plateau, earns the moment.
    weights = ((3, 2, 3, 2, 10, 0, 3, 3, 2),
               (2, 3, 3, 2, 11, 0, 3, 2, 2),
               (3, 2, 2, 2, 9, 0, 3, 3, 2))[variant]
    if style is not None:
        weights = style.weights
    weights_by_section = dict(zip(_CANONICAL_SECTIONS, weights))
    weights = [max(0, weights_by_section[name] + _FORM_WEIGHT_BIAS[arrangement].get(name, 0))
               for name in names]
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
    if bars >= 18 and bars % 2 == 0:
        # Allocate complete two-bar units, with the one-bar apex completing
        # the development's final four-bar sentence (3 + 1).
        targets = allocation[:]
        allocation = [3 if name == "development" else 1 if name == "apex" else 2
                      for name in names]
        while sum(allocation) < bars:
            candidates = [i for i, name in enumerate(names) if name != "apex"]
            index = max(candidates, key=lambda i: targets[i] - allocation[i])
            allocation[index] += 2
        development = names.index("development")
        if allocation[development] % 4 != 3:
            allocation[development] -= 2
            candidates = [i for i, name in enumerate(names)
                          if name not in ("development", "apex")]
            index = max(candidates, key=lambda i: targets[i] - allocation[i])
            allocation[index] += 2
    if bars >= 32:
        # Even the restrained character needs two complete developmental
        # sentences before its three-bar cadential approach to the apex.
        development = names.index('development')
        while allocation[development] < 11:
            donor = max((i for i, name in enumerate(names)
                         if name not in ('development', 'apex')), key=lambda i: allocation[i])
            allocation[donor] -= 2
            allocation[development] += 2
    return list(zip(names, allocation))


def _story_plan(bars: int, variant: int, style=None, arrangement: str = "arch") -> list[dict[str, Any]]:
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
    for section, length in _allocate_story(bars, variant, style, arrangement):
        start_tension, end_tension, energy, cadence, operation, density = shapes[section]
        phrase_size = min(length, style.phrase_bars if style else 2)
        for local in range(length):
            position = local / max(1, length - 1)
            tension = start_tension + (end_tension - start_tension) * position
            local_arrival = section == "development" and local % 4 == 3 and local < length - 2
            if local_arrival:
                tension = max(0.2, tension - 0.12)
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
            plan.append({"bar": bar, "section": section, "arrangement": arrangement, "local": local,
                         "length": length, "tension": round(tension, 3),
                         "energy": round(energy + (tension - start_tension) * 0.18, 3),
                         "density": density, "phrase": phrase,
                         "phrase_end": phrase_end, "cadence": "local-tonic" if local_arrival else cadence if phrase_end else "continue",
                         "local_arrival": local_arrival,
                         "motif_operation": operation, "inversion": inversion,
                         "density": bar_density})
            bar += 1
    return plan


def _alternative_story_plan(blueprint: str, bars: int, style) -> list[dict[str, Any]]:
    """Adapt a blueprint's public form to the existing realization grammar."""
    shapes = {
        "question": (0.18, 0.34, 0.28, "open", "question", 1),
        "opening_out": (0.32, 0.58, 0.52, "half", "extension", 2),
        "development": (0.34, 0.72, 0.66, "dominant", "fragment", 3),
        "changed_return": (0.42, 0.24, 0.34, "plagal", "return-fragment", 1),
        "coda": (0.24, 0.08, 0.16, "authentic", "resolution", 0),
    }
    plan = []
    bar = 0
    specs = section_plan(blueprint, bars)
    for section_index, spec in enumerate(specs):
        section, length = spec["section"], spec["length"]
        start, end, energy, cadence, operation, density = shapes[section]
        phrase_size = min(length, style.phrase_bars)
        for local in range(length):
            position = local / max(1, length - 1)
            tension = start + (end - start) * position
            register = 0
            if blueprint == "refrain" and spec["recurrence"] == "A":
                density = 1 + min(1, section_index // 3)
                tension = (.20, .28, .24)[min(2, section_index // 2)]
            elif blueprint == "ground":
                progress = bar / max(1, bars - 1)
                density = 1 + min(2, int(progress * 4)) if progress < .72 else max(0, int((1 - progress) * 5))
                tension = .24 + .42 * math.sin(math.pi * min(1, progress / .82))
                energy = .25 + .42 * math.sin(math.pi * min(1, progress / .82))
                register = 0 if progress < .28 else 7 if progress < .58 else 12 if progress < .76 else -5
            phrase = f"{spec['blueprint_section']}-{local // phrase_size + 1}"
            phrase_end = local % phrase_size == phrase_size - 1 or local == length - 1
            plan.append({"bar": bar, "section": section, "blueprint_section": spec["blueprint_section"],
                         "recurrence_class": spec["recurrence"], "arrangement": blueprint,
                         "local": local, "length": length, "tension": round(tension, 3),
                         "energy": round(energy, 3), "density": density, "phrase": phrase,
                         "phrase_end": phrase_end, "cadence": cadence if phrase_end else "continue",
                         "local_arrival": False, "motif_operation": operation, "inversion": "root",
                         "blueprint_register": register if blueprint == "ground" else 0})
            bar += 1
    return plan


def _harmony_for_plan(item: dict[str, Any], variant: int) -> _Harmony:
    """Harmonic motion follows the narrative, with tonic pedal points."""
    section, local, length = item["section"], item["local"], item["length"]
    # Preserve the function of compressed phrases: sampling only the endpoints
    # of an i...V...i expansion would erase all motion in a two-bar form.
    if section == "opening_out" and length == 2:
        return (_Harmony(3), _Harmony(4, True))[local]
    if section == "retreat" and length == 1:
        return _Harmony(5)  # a brief deceptive breath in the compressed form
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
        # Four-bar sentences get a small V–i arrival, then renew the climb.
        # Reserve only the final two development bars for the main dominant.
        if local >= length - 2:
            return _Harmony(4, True)
        if local % 4 == 3:
            return _Harmony(0)
        if local % 4 == 2 and local + 1 < length - 2:
            return _Harmony(4, True)
        ascent = ((_Harmony(0), _Harmony(3)), (_Harmony(5), _Harmony(3)),
                  (_Harmony(2), _Harmony(3)))
        return ascent[(local // 4 + variant) % len(ascent)][local % 2]
    if section == "apex":
        return _Harmony(4, True)  # the unresolved leading tone is the summit
    if section == "coda":
        return _Harmony(4, True) if local == length - 2 else _Harmony(0)
    pattern = patterns[section][variant]
    return pattern[min(len(pattern) - 1, round(local * (len(pattern) - 1) / max(1, length - 1)))]


def _form(bars: int, variant: int) -> list[str]:
    """Compatibility helper exposing the story sections."""
    return [item["section"] for item in _story_plan(bars, variant)]


def _harmony_for_bar(index: int, section: str, variant: int) -> _Harmony:
    """Compatibility helper for callers that inspect an isolated section."""
    item = {"section": section, "local": index, "length": max(index + 1, 4)}
    return _harmony_for_plan(item, variant)


def _develop_sentences(plan, harmonies, profile, bpm):
    """Grow four-bar sentences by changing one structural dimension at a time.

    Each sentence contains its own harmonic journey. Between sentences, keep
    the hook, harmony cycle, accompaniment rhythm, register and nominal tempo
    fixed except for the selected axis. The final three bars are a separate
    cadential transition into the one-bar apex.
    """
    development = [item for item in plan if item['section'] == 'development']
    full = len(development) // 4
    register, stride, harmony_variant = 0, 3, 0
    pulse = bar_tempo(profile, bpm, 'development', 0, len(development), .34)
    axes = ('accompaniment', 'register', 'harmony', 'pacing')
    for unit in range(full):
        axis = 'establish' if unit == 0 else axes[(unit - 1) % len(axes)]
        if axis == 'accompaniment':
            stride = 2 if stride == 3 else 1 if stride == 2 else 2
        elif axis == 'register':
            register = 12 if register == 0 else 0
        elif axis == 'harmony':
            harmony_variant = 1 - harmony_variant
        elif axis == 'pacing':
            pulse *= 1.08
        cycle = (0 if harmony_variant == 0 else 5, 5, 3, 0)
        for offset, item in enumerate(development[unit * 4:(unit + 1) * 4]):
            item.update(development_unit=unit, development_change=axis,
                        development_register=register, development_stride=stride,
                        development_bpm=pulse)
            harmonies[item['bar']] = _Harmony(cycle[offset])


def _release_wide_left_hand_spans(piece: dict[str, Any]) -> dict[str, Any]:
    """Recheck physical left-hand releases after meter remaps score time."""
    melodic = {"motif", "melody-harmony", "appoggiatura", "resolution", "inner-answer",
               "suspension-preparation", "suspension", "suspension-resolution",
               "final-neighbor"}
    held: list[dict[str, Any]] = []
    for note in sorted(piece["notes"], key=lambda value: (value["start"], value["pitch"])):
        if note["role"] in melodic:
            continue
        held = [old for old in held if old["start"] + old["duration"] > note["start"]]
        for old in held:
            if abs(old["pitch"] - note["pitch"]) > 16:
                available = note["start"] - old["start"]
                if available > .001:
                    old["duration"] = round(max(.001, available - min(.035, available / 2)), 6)
        held.append(note)
    return piece


def compose(seed: int, bars: int = 48, tonic: int | None = None, style: str | None = None,
            coherence: float = 0.7, customization: dict | None = None, meter: str = "4/4",
            blueprint: str | None = None, mode: str | None = None) -> dict[str, Any]:
    """Compose a seeded, tonally coherent piano story as JSON-serializable data."""
    if not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    if bars < 16:
        raise ValueError("bars must be at least 16")
    if isinstance(coherence, bool) or not isinstance(coherence, (int, float)) or not math.isfinite(coherence) or not 0 <= coherence <= 1:
        raise ValueError("coherence must be a finite number between 0 and 1")
    from .meter import normalize_meter, realize_meter
    normalize_meter(meter)
    customization = normalize(customization)
    pace = .8 + .4 * customization["pace"]
    rng = random.Random(seed)
    tonic_pc = _normalise_tonic(tonic, rng)
    variant = rng.randrange(3)
    profile = choose_style(seed, style)
    character = profile.name
    blueprint_name = resolve_blueprint(seed, blueprint)
    arrangement = _arrangement_for_seed(seed)
    bpm = rng.randint(*profile.bpm)
    theme = create_theme(seed)
    from . import reverie
    is_reverie = character == "reverie"
    mode_policy = 'auto' if mode is None and style in (None, 'auto') else mode
    resolved_mode = resolve_mode(seed, mode_policy, character)
    scale = SCALES[resolved_mode]
    if is_reverie:
        theme = reverie.theme(seed, theme)
    plan = (_story_plan(bars, variant, profile, arrangement)
            if blueprint_name == "developmental_arch"
            else _alternative_story_plan(blueprint_name, bars, profile))
    if blueprint_name == "developmental_arch":
        for item in plan:
            item["blueprint_section"] = item["section"]
            item["recurrence_class"] = None
    harmonies = [_harmony_for_plan(item, variant) for item in plan]
    if is_reverie:
        for item in plan:
            if item['section'] == 'apex':
                harmonies[item['bar']] = _Harmony(0)
                item['cadence'] = 'authentic'
    phrase_groups: dict[str, list[dict[str, Any]]] = {}
    for item in plan:
        phrase_groups.setdefault(item["phrase"], []).append(item)
    opening = next(iter(phrase_groups.values()))
    # A short form must leave room to hear the complete theme again.
    release = next((group for group in phrase_groups.values() if group[0]["section"] == "release"), opening)
    home = next((group for group in phrase_groups.values() if group[0]["section"] == "changed_return"), opening)
    source_bars = min(len(opening), len(release), len(home))
    # Establish the hook on tonic support so its repeated contour survives
    # harmonization. Answers share its opening and land on tonic support.
    for item in opening[:source_bars]:
        harmonies[item['bar']] = _Harmony(0)
    for group in phrase_groups.values():
        if group[0]['section'] == 'partial_answer':
            harmonies[group[0]['bar']] = _Harmony(0)
            harmonies[group[-1]['bar']] = _Harmony(0)
    source_harmonies = harmonies[:source_bars]
    # Recall whole phrases, including their harmonic setting. Protect the
    # final dominant and intermediate V–i arrivals from this choice.
    recalls: set[str] = set()
    development_recalled = False
    for phrase, group in phrase_groups.items():
        first = group[0]
        section, local = first["section"], first["local"]
        eligible = (blueprint_name == "developmental_arch" and section == "development" and local % 4 == 0
                    and local + source_bars <= first["length"] - 2)
        threshold = random.Random(f"recall:{seed}:{phrase}").uniform(0.45, 0.95)
        if eligible and not development_recalled:
            threshold = 0.15
        if blueprint_name == "developmental_arch" and section == "release" and local == 0:
            eligible = True
            if not development_recalled:
                threshold = 0.15
        if section == "changed_return" and local == 0:
            eligible, threshold = True, 0.0
        if blueprint_name == "refrain" and first.get("recurrence_class") == "A" and first is not opening[0]:
            eligible, threshold = True, 0.0
        if eligible and coherence >= threshold:
            recalls.add(phrase)
            if section == "development":
                development_recalled = True
            for offset, item in enumerate(group[:source_bars]):
                protected = ((section == "development" and item["local"] % 4 >= 2)
                             or (blueprint_name == "developmental_arch" and section == "changed_return"
                                 and item["local"] == item["length"] - 1))
                if not protected:
                    harmonies[item["bar"]] = source_harmonies[offset]
    if blueprint_name != "ground":
        _develop_sentences(plan, harmonies, profile, bpm)
    else:
        ground = (_Harmony(0), _Harmony(5), _Harmony(3), _Harmony(4, True))
        for item in plan:
            harmonies[item["bar"]] = ground[item["bar"] % 4]
        harmonies[-2] = _Harmony(4, True)
        harmonies[-1] = _Harmony(0)
    if resolved_mode in ('dorian', 'mixolydian'):
        # The characteristic major IV / flat VII replaces the tonal dominant.
        # Avoid the unstable diminished chord as a long modal resting place.
        for i, harmony in enumerate(harmonies):
            degree = harmony.degree
            if resolved_mode == 'dorian' and degree == 3:
                degree = 6
            elif degree == 4:
                degree = 3 if resolved_mode == 'dorian' else 6
            elif resolved_mode == 'dorian' and degree == 5:
                degree = 1
            elif resolved_mode == 'mixolydian' and degree == 2:
                degree = 5
            harmonies[i] = _Harmony(degree)
            if plan[i]['cadence'] in ('authentic', 'dominant', 'half'):
                plan[i]['cadence'] = 'modal-arrival'
    total_source_beats = source_bars * 4
    total_beats = bars * 4

    # Shared rubato rises with stakes, broadens at planned phrase ends, and
    # relaxes after the apex.  It is never independent note-level noise.
    tempo: list[float] = []
    for beat in range(total_beats + 1):
        bar, within = divmod(beat, 4)
        item = plan[min(bar, bars - 1)]
        cadence_drag = -3.0 * profile.rubato if item["phrase_end"] and within >= 3 else 0.0
        arrival = 1.4 * profile.rubato * math.sin(math.pi * within / 4.0)
        planned = item.get("development_bpm")
        if planned is None:
            planned = bar_tempo(profile,bpm,item["section"],item["local"],item["length"],item["tension"])
        tempo.append(max(36.0, planned * reverie.breath(item, within) if is_reverie else planned + arrival + cadence_drag) * pace)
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
        # Touch alters the attack and dynamic arc, not the audio gain.
        if is_reverie:
            velocity += reverie.shading(plan[bar], beat % 4)
        velocity += round((customization["touch"] - .5) * 16 * (.6 + .8 * plan[bar]["tension"]))
        notes.append({"pitch": pitch, "velocity": int(max(26, min(104, velocity))),
                      "start": round(start, 6), "duration": round(duration, 6),
                      "beat": round(beat, 4), "grid_time": round(grid, 6),
                      "role": role, "bar": bar})

    operation_for_story = {
        "question": "question", "answer": "answer", "extension": "sequence",
        "silence": "fragment", "fragment": "fragment", "diminution": "diminution",
        "release": "augmentation", "return-fragment": "return", "resolution": "return",
    }
    phrase_events: dict[int, list[dict[str, Any]]] = {}
    canonical_pitches: list[int] = []
    for phrase, group in phrase_groups.items():
        first, last = group[0], group[-1]
        operation = phrase_operation(first["section"], first["local"] // profile.phrase_bars,
                                     operation_for_story[first["motif_operation"]])
        recalled = phrase in recalls
        if recalled or "development_unit" in first:
            operation = "question"
        # Short sections take the beginning of a phrase.  In particular, the
        # apex states only the recognizable head: squeezing the entire two-bar
        # theme into one bar turns the crest into an unrelated, crowded solo.
        span = total_source_beats
        # The retreat is actual listening space, rather than a thin restatement.
        events = [] if first["section"] == "retreat" else realize_phrase(
            theme, operation, span_beats=span,
            cadence="resolve" if not recalled and last["cadence"] in ("authentic", "plagal") else "open")
        if first["section"] == "coda":
            events = events[:2] if first["local"] == 0 else []
        if first["section"] == "apex" and not is_reverie:
            operation = "crest-head"
            events = realize_phrase(theme, "fragment", span_beats=total_source_beats)
        if is_reverie and first['section'] == 'apex':
            operation = 'arrival'
            events = [{'beat': 0., 'degree': 0, 'duration': len(group) * 4 - .15, 'accent': 4}]
        events = [event for event in events if float(event["beat"]) < len(group) * 4]
        if first['section'] == 'partial_answer' and events:
            # A shortened two-bar extension still gets an unhurried arrival;
            # do not compress the hook just to fit the tail into that ending.
            arrival = len(group) * 4 - 2
            events = [event for event in events if float(event['beat']) < arrival]
            events.append({'beat': float(arrival), 'degree': 0, 'duration': 1.65, 'accent': 2})
        for event in events:
            event["duration"] = min(float(event["duration"]), len(group) * 4 - float(event["beat"]))
        for item in group:
            item["recall"] = recalled
            item["theme_id"] = theme["id"]
            item["theme_operation"] = operation
            item["phrase_span_beats"] = span
        phrase_start = first["bar"] * 4.0
        for event_index, event in enumerate(events):
            absolute_beat = phrase_start + float(event["beat"])
            target_bar = min(bars - 1, int(absolute_beat // 4))
            phrase_events.setdefault(target_bar, []).append({**event, "phrase": phrase,
                "operation": operation, "recall": recalled, "event_index": event_index,
                "event_count": len(events), "absolute_beat": absolute_beat})

    if is_reverie and blueprint_name == "developmental_arch":
        # A short dominant preparation leads into the sustained tonic crest.
        last_build = next(item for item in reversed(plan) if item['section'] == 'development')
        bar = last_build['bar']
        last_build['inversion'] = 'root'
        phrase_events[bar] = [dict(beat=beat, degree=degree, duration=duration, accent=accent,
                                  phrase=last_build['phrase'], operation='cadential-approach',
                                  recall=False, event_index=i, event_count=2, absolute_beat=bar*4+beat)
                             for i,(beat,degree,duration,accent) in enumerate(((0.,4,2.65,2),(3.,6,.8,-1)))]

    # Sparse secondary gestures are selected after the melody is fixed.  They
    # never alter motif events, so a literal phrase recall remains literal.
    answer_candidates: list[int] = []
    for bar, item in enumerate(plan):
        if "development_unit" in item or item["section"] not in ("development", "release", "changed_return"):
            continue
        events = sorted(phrase_events.get(bar, []), key=lambda event: float(event["absolute_beat"]))
        if not events or item["recall"]:
            continue
        local_end = (bar + 1) * 4.0
        last = events[-1]
        rest = local_end - (float(last["absolute_beat"]) + float(last["duration"]))
        if rest >= 1.35 and random.Random(f"inner-answer:{seed}:{bar}").random() < .34:
            answer_candidates.append(bar)
    # Two replies are enough to establish a second voice without turning it
    # into continuous counterpoint.  Do not place them in adjacent bars.
    inner_answer_bars: list[int] = []
    for bar in answer_candidates:
        if len(inner_answer_bars) == 2:
            break
        if not inner_answer_bars or bar - inner_answer_bars[-1] > 1:
            inner_answer_bars.append(bar)

    suspension_bar: int | None = None
    suspension_pc: int | None = None
    suspension_resolution_pc: int | None = None
    suspension_candidates = [
        bar for bar, item in enumerate(plan)
        if bar > 0
        and ((item.get("local_arrival") and not item["recall"])
             or (item["section"] == "release" and item["local"] == 0))
        and harmonies[bar - 1].degree == 4 and harmonies[bar].degree == 0
    ]
    if suspension_candidates:
        suspension_bar = suspension_candidates[random.Random(f"suspension:{seed}").randrange(
            len(suspension_candidates))]
        before = _chord_pcs(harmonies[suspension_bar - 1], tonic_pc, scale)
        arrival = _chord_pcs(harmonies[suspension_bar], tonic_pc, scale)
        pairs = [(held, resolved) for held in before for resolved in arrival
                 if (held - resolved) % 12 in (1, 2)]
        if pairs:
            suspension_pc, suspension_resolution_pc = min(
                pairs, key=lambda pair: (pair[0] - tonic_pc) % 12)
        else:
            suspension_bar = None

    final_neighbor = random.Random(f"final-neighbor:{seed}").random() < .62
    metadata: list[dict[str, Any]] = []
    pedals: list[dict[str, float | int]] = [{"time": 0.0, "value": 0}]
    previous_harmony: _Harmony | None = None
    tonic_anchor = _nearest(tonic_pc, 70, 65, 76)

    for bar, (item, harmony) in enumerate(zip(plan, harmonies)):
        start_beat, end_beat = bar * 4.0, (bar + 1) * 4.0
        pcs, root_pc = _chord_pcs(harmony, tonic_pc, scale), harmony.root(tonic_pc, scale)
        devices = []
        if bar in inner_answer_bars:
            devices.append("inner-answer")
        if suspension_bar is not None and bar == suspension_bar - 1:
            devices.append("suspension-preparation")
        if bar == suspension_bar:
            devices.append("prepared-suspension")
        if final_neighbor and bar == bars - 1:
            devices.append("final-neighbor")
        metadata.append({"root": root_pc, "chord": harmony.label(scale), "section": item["section"],
                         "blueprint_section": item["blueprint_section"],
                         "recurrence_class": item.get("recurrence_class"),
                         "energy": item["energy"], "start": round(score_time(start_beat), 6),
                         "end": round(score_time(end_beat), 6), "tension": item["tension"],
                         "phrase": item["phrase"], "cadence": item["cadence"],
                         "motif_operation": item["motif_operation"], "density": item["density"],
                         "inversion": item["inversion"], "tempo_bpm": round(tempo[bar*4],3),
                         "theme_id": item["theme_id"], "theme_operation": item["theme_operation"],
                         "phrase_span_beats": item["phrase_span_beats"], "recall": item["recall"],
                         "arrangement": (arrangement if blueprint_name == "developmental_arch" else blueprint_name),
                         "devices": devices,
                         **{key: value for key, value in item.items()
                            if key.startswith("development_") or key.startswith("blueprint_")}})

        # Pedal changes with harmony, not a mechanical bar clock.  Pedal points
        # intentionally carry across repeated i bars; actual chord changes clear.
        attack = score_time(start_beat)
        if previous_harmony is None:
            pedals.append({"time": round(attack + 0.115, 6), "value": 127})
        elif harmony != previous_harmony or (item["density"] >= 3 and item["local"] % 2 == 0):
            pedals.append({"time": round(max(0.0, attack - 0.09), 6), "value": 0})
            pedals.append({"time": round(attack + 0.115, 6), "value": 127})
        previous_harmony = harmony

        density, tension = item["density"], item["tension"]
        texture_density = density
        if profile.name == "spacious":
            texture_density = min(1, density)
        elif profile.name == "driving" and item["section"] in ("development", "apex"):
            texture_density = min(4, density + 1)
        bass_pc = pcs[1] if item["inversion"] == "first" else pcs[2] if item["inversion"] == "second" else root_pc
        root_low = _nearest(bass_pc, 40 + (bar % 2) * 2, 29, 52)
        sparse_phrase_start = item["local"] % profile.phrase_bars == 0
        # Retreat removes the melody and patterned accompaniment, but every
        # bar retains a quiet bass downbeat.  Emitting it only in the first
        # retreat bar made longer forms sound as though playback had stopped.
        if (profile.name != "spacious" or item["section"] == "retreat"
                or blueprint_name == "ground" or sparse_phrase_start
                or item["phrase_end"] or (mode_policy is not None and bar >= bars - 2)):
            bass_length = 3.65 if (bar + 1 < bars and harmonies[min(bar + 1, bars - 1)] == harmony) else 2.45
            add(root_low, start_beat, bass_length, int(39 + tension * 28), "bass", bar,
                -0.014 if item["phrase_end"] else -0.006)

        if mode_policy is not None:
            # A quiet opening third identifies tonic quality even in sparse or
            # pentatonic themes. Modal IV's third makes the Dorian sixth heard.
            if bar == 0:
                for interval in (7, 12 + scale[2]):
                    add(root_low + interval, start_beat + .5, 1.4,
                        int(35 + tension * 20), 'tonal-support', bar)
            elif resolved_mode == 'dorian' and harmony.degree == 3:
                colour = _nearest((tonic_pc + 9) % 12, root_low + 12, root_low, root_low + 16)
                add(colour, start_beat + .5, 1.4, int(35 + tension * 20),
                    'tonal-support', bar)

        # Each style chooses one grammar per story region.  Spacious pieces
        # only articulate at four-bar phrase starts; fast styles earn their
        # pulse through the development rather than covering the whole work.
        pattern_name = (profile.development_pattern if item["section"] == "development"
                        else profile.apex_pattern if item["section"] == "apex"
                        else profile.opening_pattern)
        if is_reverie:
            pattern_name = reverie.pattern(item, seed)
        pattern_active = texture_density > 0 and item["section"] != "coda"
        if profile.name == "spacious":
            pattern_active = pattern_active and sparse_phrase_start
        if pattern_active:
            voicing = (pcs[0], pcs[1], pcs[2], pcs[0])
            role = "flowing-pulse" if profile.name == "flowing" and pattern_name == "eighths" else f"accompaniment-{pattern_name}"
            for pattern_index, event in enumerate(accompaniment_pattern(pattern_name)):
                base_support = (pattern_index % item['development_stride'] == 0
                                if 'development_unit' in item else
                                support_event(profile, item["section"], item["local"], item["length"],
                                              pattern_index, float(event["beat"])))
                if blueprint_name == "ground":
                    spacing = {0: 999, 1: 3, 2: 2}.get(item["density"], 1)
                    base_support = pattern_index % spacing == 0
                if not texture_event(base_support, customization["texture"], item["section"],
                                     item["local"], item["length"], pattern_index, float(event["beat"])):
                    continue
                pc = voicing[int(event["tone_index"])]
                register = int(event["register"])
                target = 52 + register * 6 + (int(event["tone_index"]) % 2) * 2
                if item["section"] in ("question", "partial_answer", "opening_out"):
                    target = min(target, tonic_anchor + register_shift(profile, item["section"],
                                 item["local"], item["length"]) - 5)
                velocity = int(39 + tension * 22 + int(event["accent"]) + profile.velocity_bias)
                # A simultaneous bass and upper support must fit one hand.
                # Later arpeggio notes can travel after the bass key releases.
                pitch = (_nearest(pc, root_low + 12, max(29, root_low), min(68, root_low + 16))
                         if float(event["beat"]) == 0 else _nearest(pc, target, 43, 68))
                if 'development_unit' in item:
                    # Reserve both melodic octaves throughout the development.
                    # Otherwise raising the melody can silently restore a
                    # colliding accompaniment attack: two changes, not one.
                    reserved = set(canonical_pitches) | {p + 12 for p in canonical_pitches}
                    low, high = ((max(29, root_low), min(68, root_low + 16))
                                 if float(event['beat']) == 0 else (36, 68))
                    candidates = [p for p in range(low, high + 1)
                                  if p % 12 == pc and p not in reserved and p != root_low]
                    if not candidates:
                        candidates = [p for p in range(low, high + 1)
                                      if p % 12 in pcs and p not in reserved and p != root_low]
                    pitch = min(candidates, key=lambda p: abs(p - pitch))
                add(pitch, start_beat + float(event["beat"]),
                    float(event["duration"]), velocity, role, bar,
                    (pattern_index % 3 - 1) * 0.004)

        for event in phrase_events.get(bar, []):
            phrase_beat = float(event["absolute_beat"]) - start_beat
            degree = int(event["degree"])
            desired = tonic_anchor + 12 * (degree // 7) + scale[degree % 7]
            desired += register_shift(profile, item["section"], item["local"], item["length"])
            desired += item.get("blueprint_register", 0)
            pc = (tonic_pc + scale[degree % 7]) % 12
            # Preserve harmonic theme tones; adapt only dissonant strong arrivals.
            if pc not in pcs and (int(event["event_index"]) == 0 or abs(phrase_beat) < 0.06):
                pc = min(pcs, key=lambda candidate: abs(_nearest(candidate, desired, 48, 96) - desired))
            upper_melody = 96 if item["section"] == "apex" or blueprint_name == "ground" else 84
            pitch = _nearest(pc, desired, 48, upper_melody)
            if event["phrase"] == opening[0]["phrase"]:
                canonical_pitches.append(pitch)
            elif 'development_unit' in item:
                pitch = canonical_pitches[int(event['event_index'])] + item['development_register']
            elif item['section'] == 'partial_answer'  and int(event['event_index']) < theme['hook_length']:
                pitch = canonical_pitches[int(event['event_index'])]
            elif event["recall"]:
                # Preserve the actual sounding phrase, not just its source
                # degrees: per-note chord snapping or octave folding would
                # otherwise erase its contour. Dynamics and rubato still grow.
                pitch = canonical_pitches[int(event["event_index"])]
            if is_reverie and event['operation'] in ('arrival', 'cadential-approach'):
                arrival_pitch = _nearest(tonic_pc, tonic_anchor + register_shift(profile, 'apex', 0, 1), 48, 84)
                pitch = arrival_pitch if event['operation'] == 'arrival' else arrival_pitch - (5 if degree == 4 else (12 - scale[6]))
            phase = int(event["event_index"]) / max(1, int(event["event_count"]) - 1)
            phrase_shading = 4 * math.sin(math.pi * phase) - 3 * phase
            velocity = int(46 + tension * 40 + int(event["accent"]) + profile.velocity_bias + phrase_shading)
            micro = -0.022 if int(event["event_index"]) == 0 else (int(event["event_index"]) % 3 - 1) * 0.006
            add(pitch, float(event["absolute_beat"]), float(event["duration"]), velocity,
                "motif", bar, micro)

        if bar in inner_answer_bars:
            events = sorted(phrase_events[bar], key=lambda event: float(event["absolute_beat"]))
            last = events[-1]
            answer_beat = max(start_beat + 2.5,
                              float(last["absolute_beat"]) + float(last["duration"]) + .18)
            answer_beat = math.ceil(answer_beat * 4) / 4
            upper = _nearest(pcs[2], 64, 55, 69)
            lower = _nearest(pcs[1], upper - 3, 53, 67)
            add(upper, answer_beat, .28, int(39 + tension * 24), "inner-answer", bar, .008)
            add(lower, answer_beat + .5, .44, int(37 + tension * 22), "inner-answer", bar, .014)

        if suspension_bar is not None and bar == suspension_bar:
            preparation_beat = start_beat - .75
            moments = (score_time(preparation_beat) + .006,
                       score_time(start_beat) + .006,
                       score_time(start_beat + .5) + .012)
            sounding = [[note["pitch"] for note in notes
                         if note["role"] in ("motif", "appoggiatura", "resolution")
                         and note["start"] <= moment < note["start"] + note["duration"]]
                        for moment in moments]
            gesture_ends = (score_time(preparation_beat + .68) + .006,
                            score_time(start_beat + .42) + .006,
                            score_time(start_beat + 1.24) + .012)
            occupied = [[note['pitch'] for note in notes
                         if note['role'] in ('motif', 'appoggiatura', 'resolution')
                         and note['start'] < end and note['start'] + note['duration'] > moment]
                        for moment, end in zip(moments, gesture_ends)]
            descent = (int(suspension_pc) - int(suspension_resolution_pc)) % 12
            candidates = [(held, held - descent) for held in range(58, 91)
                          if held % 12 == int(suspension_pc)
                          and 56 <= held - descent <= 90]
            feasible = [pair for pair in candidates
                        if all(abs(pair[0] - pitch) <= 16 for pitches in sounding[:2] for pitch in pitches)
                        and all(abs(pair[1] - pitch) <= 16 for pitch in sounding[2])
                        and all(pair[0] != pitch for pitches in sounding[:2] for pitch in pitches)
                        and all(pair[1] != pitch for pitch in sounding[2])]
            feasible = [pair for pair in feasible
                        if pair[0] not in occupied[0] and pair[0] not in occupied[1]
                        and pair[1] not in occupied[2]]
            if feasible:
                held, resolved = min(
                    feasible,
                    key=lambda pair: (sum(abs(pair[0] - pitch) for pitches in sounding[:2]
                                          for pitch in pitches)
                                      + sum(abs(pair[1] - pitch) for pitch in sounding[2]),
                                      abs(pair[0] - 66)),
                )
                add(held, preparation_beat, .68, int(41 + plan[bar - 1]["tension"] * 25),
                    "suspension-preparation", bar - 1, .006)
                add(held, start_beat, .42, int(44 + tension * 25), "suspension", bar, .006)
                add(resolved, start_beat + .5, .74, int(40 + tension * 23),
                    "suspension-resolution", bar, .012)
            else:
                metadata[-2]["devices"].remove("suspension-preparation")
                metadata[-1]["devices"].remove("prepared-suspension")

        if item.get("local_arrival") and not item["recall"] and "development_unit" not in item:
            # Give the harmonic arrival an audible melodic landing as well.
            add(_nearest(tonic_pc, 72, 60, 84), start_beat, 1.7,
                int(46 + tension * 40 + profile.velocity_bias), "motif", bar, -0.018)

        # A non-chord appoggiatura at the crest resolves down inside the apex.
        if item["section"] == "apex" and not is_reverie:
            target = _nearest((tonic_pc + 7) % 12, 78, 70, 89)
            add(target + (scale[5] - 7), start_beat + 2.75, 0.20, int(53 + tension * 35), "appoggiatura", bar, -0.006)
            add(target, start_beat + 3.0, 0.9, int(56 + tension * 35), "motif", bar, 0.008)
        if bar == bars - 1:
            if final_neighbor:
                add(_nearest((tonic_pc + 2) % 12, 74, 66, 82), start_beat + 1.75,
                    .16, 43, "final-neighbor", bar, .004)
            add(_nearest(tonic_pc, 72, 66, 84), start_beat + 2.0, 2.0, 47, "resolution", bar, -0.006)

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
                melodic_roles = {"inner-answer", "suspension-preparation", "suspension",
                                 "suspension-resolution", "final-neighbor"}
                priority = lambda value: (value["role"] == "resolution",
                                          value["role"] == "motif",
                                          value["role"] in melodic_roles,
                                          value["velocity"])
                if priority(note) > priority(previous):
                    discarded.add(id(previous))
                else:
                    discarded.add(id(note))
                    continue
        active[note["pitch"]] = note
    notes = [note for note in notes if id(note) not in discarded]
    # MIDI key duration describes fingers, not the resonance carried by CC64.
    # Release earlier left-hand keys before a leap beyond a generous tenth;
    # the already-down pedal continues their sound without impossible stretches.
    left_hand = []
    for note in notes:
        if note["role"] in ("motif", "appoggiatura", "resolution", "inner-answer",
                             "suspension-preparation", "suspension",
                             "suspension-resolution", "final-neighbor"):
            continue
        left_hand = [held for held in left_hand
                     if held["start"] + held["duration"] > note["start"]]
        for held in left_hand:
            if abs(held["pitch"] - note["pitch"]) > 16:
                available = note["start"] - held["start"]
                if available > 0.001:
                    held["duration"] = round(max(0.001, available - min(0.035, available / 2)), 6)
        left_hand.append(note)
    pedals.sort(key=lambda event: (event["time"], event["value"]))
    summaries = {
        "arch": ("An intimate unfinished question gathers confidence, opens outward, withdraws into silence, "
                 "then climbs through fragments to one dominant apex before a released, altered return and tonic coda."),
        "echo": ("An intimate question finds a partial answer, withdraws into listening space, then opens outward "
                 "and climbs through fragments to one dominant apex before release, return, and tonic coda."),
        "surge": ("An intimate question opens outward early, receives its partial answer after the surge, then retreats "
                  "before climbing through fragments to one dominant apex, release, return, and tonic coda."),
    }
    summary = (summaries[arrangement] if blueprint_name == "developmental_arch" else
               "A familiar refrain returns between two contrasting episodes, then closes quietly." if blueprint_name == "refrain" else
               "A four-bar harmonic ground persists while register and density accumulate, then fall away.")
    if resolved_mode in ('dorian', 'mixolydian'):
        summary = summary.replace('dominant apex', 'modal crest')
    piece = {"seed": seed, "bpm": bpm * pace, "tonic": tonic_pc, "character": character,
            "blueprint": blueprint_name,
            "arrangement": (arrangement if blueprint_name == "developmental_arch" else blueprint_name),
            "coherence": coherence, "customization": customization,
            "theme": theme, "meter": {"numerator": 4, "denominator": 4},
            "tempo_map": [{"beat": i, "bpm": round(value,4)} for i,value in enumerate(tempo[:-1])],
            "duration": round(end_time, 6),
            "notes": notes, "pedals": pedals, "bars": metadata,
            "story": {"summary": summary, "character": character,
                      "arrangement": (arrangement if blueprint_name == "developmental_arch" else blueprint_name),
                      "blueprint": blueprint_name, "blueprint_spec": dict(BLUEPRINTS[blueprint_name]),
                      "theme_id": theme["id"], "plan": plan,
                      "arc": [{"section": section, "bars": length}
                              for section, length in _allocate_story(bars, variant, profile, arrangement)]
                              if blueprint_name == "developmental_arch" else
                              [{"section": spec["blueprint_section"], "bars": spec["length"]}
                               for spec in section_plan(blueprint_name, bars)]}}

    if mode_policy is not None:
        piece['mode'] = resolved_mode
        piece['tonality'] = {'policy': mode_policy, 'resolved': resolved_mode,
                             'version': 1, 'scale': list(scale),
                             'cadence': 'IV–i' if resolved_mode == 'dorian' else
                             'VII–I' if resolved_mode == 'mixolydian' else 'V7–tonic'}
    from .expression import apply_expression

    if is_reverie:
        piece["mode"] = resolved_mode
        if blueprint_name == "developmental_arch":
            piece['story']['summary'] = ('A warm question develops through repeated phrases and local arrivals; '
                                         f"a {'modal' if resolved_mode in ('dorian', 'mixolydian') else 'dominant'} preparation resolves to a sustained tonic climax, "
                                         'followed by a quieter return and closing cadence.')
        for item, harmony in zip(plan, harmonies):
            item["harmony_degree"] = harmony.degree
        realized = reverie.voice(realize_meter(piece, meter))
        return _release_wide_left_hand_spans(apply_expression(realized))
    realized = realize_meter(piece, meter)
    return _release_wide_left_hand_spans(apply_expression(realized))
