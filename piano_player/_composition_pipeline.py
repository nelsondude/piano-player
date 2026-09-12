"""Private planning pipeline for score generation.

This module owns the work that turns a public composition request into a
resolved musical plan.  It deliberately stops before note realization: the
consumer receives form, harmony, phrase coordination, intensity, and
arrangement decisions, while the performance loop remains in ``composition``
until that boundary can be extracted independently.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import groupby
import math
import random
from types import MappingProxyType
from collections.abc import Mapping
from typing import Any

from .styles import bar_tempo, choose_style
from .customization import normalize
from .ideas import create_theme, shape_theme
from .patterns import PATTERNS
from .tonality import SCALES, resolve_mode
from .harmony import Harmony, plan_harmony
from .form import allocate_arch
from .blueprints import resolve_blueprint, section_plan
from .meter import normalize_meter
from .crest import shape_arch


MINOR = (0, 2, 3, 5, 7, 8, 10)


@dataclass(frozen=True)
class CompositionRequest:
    """Raw public inputs passed to the planning phase."""

    seed: int
    bars: int = 48
    tonic: int | None = None
    style: str | None = None
    coherence: float = 0.7
    customization: dict | None = None
    meter: str = "4/4"
    blueprint: str | None = None
    mode: str | None = None
    harmonic_behavior: str | None = None
    recent_behaviors: tuple = ()


@dataclass(frozen=True)
class CompositionPlan:
    """Immutable result of request resolution and musical planning.

    ``plan`` is a tuple so a realization stage cannot accidentally append or
    reorder bars.  Its entries are copied to ordinary dictionaries only at
    the legacy score-serialization boundary in ``composition``.
    """

    seed: int
    bars: int
    variant: int
    meter: str
    tonic_pc: int
    pace: float
    profile: Any
    character: str
    blueprint_name: str
    arrangement: str
    bpm: int
    theme: Mapping[str, Any]
    is_reverie: bool
    mode_policy: str | None
    resolved_mode: str
    scale: tuple[int, ...]
    customization: Mapping[str, Any]
    plan: tuple[Mapping[str, Any], ...]
    harmonic_plan: Any
    harmonies: tuple[Any, ...]
    recalls: frozenset[str]
    source_bars: int
    intensity_plan: dict[str, Any] | None
    arrangement_plan: Any
    pattern_palette: Mapping[str, Any]
    arc: tuple[tuple[str, int], ...]
    total_source_beats: int
    total_beats: int


def _arrangement_for_seed(seed: int) -> str:
    """Return a bounded, repeatable form choice without a short seed cycle."""

    chooser = random.Random(f"arrangement:{seed}")
    return chooser.choices(("arch", "echo", "surge"), weights=(4, 2, 1), k=1)[0]


def _normalise_tonic(tonic: int | None, rng: random.Random) -> int:
    if tonic is None:
        return rng.choice((0, 2, 3, 5, 7, 8, 9, 10))
    if not isinstance(tonic, int):
        raise TypeError("tonic must be a MIDI note or pitch class")
    return tonic % 12


def _chord_pcs(harmony: Harmony, tonic: int, scale=MINOR) -> tuple[int, ...]:
    third = (harmony.degree + 2) % 7
    fifth = (harmony.degree + 4) % 7
    tones = [scale[harmony.degree], scale[third], scale[fifth]]
    if harmony.degree == 4 and scale == MINOR:
        tones[1] = 11
    if harmony.seventh:
        tones.append((tones[0] + 10) % 12)
    return tuple((tonic + tone) % 12 for tone in tones)


def _nearest(pc: int, target: int, low: int, high: int) -> int:
    return min(
        (note for note in range(low, high + 1) if note % 12 == pc),
        key=lambda note: abs(note - target),
    )


def _story_plan(bars: int, variant: int, style=None, arrangement: str = "arch") -> list[dict[str, Any]]:
    """Build the emotional arc and harmonic pacing for every bar."""

    shapes = {
        "question": (0.18, 0.34, 0.28, "open", "question", 1),
        "partial_answer": (0.30, 0.43, 0.40, "imperfect", "answer", 2),
        "opening_out": (0.40, 0.58, 0.55, "half", "extension", 2),
        "retreat": (0.38, 0.20, 0.24, "breath", "echo", 0),
        "development": (0.34, 0.78, 0.72, "dominant", "fragment", 3),
        "release": (0.62, 0.38, 0.44, "deceptive", "release", 2),
        "changed_return": (0.54, 0.31, 0.38, "plagal", "return-fragment", 1),
        "coda": (0.25, 0.10, 0.18, "authentic", "resolution", 0),
    }
    plan: list[dict[str, Any]] = []
    bar = 0
    for section, length in allocate_arch(bars, variant, style, arrangement):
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
                bar_density = 1 if local % 4 == 3 else (2 if local < length // 3 else 3)
            plan.append(
                {
                    "bar": bar,
                    "section": section,
                    "arrangement": arrangement,
                    "local": local,
                    "length": length,
                    "tension": round(tension, 3),
                    "energy": round(energy + (tension - start_tension) * 0.18, 3),
                    "density": density,
                    "phrase": phrase,
                    "phrase_end": phrase_end,
                    "cadence": "local-tonic" if local_arrival else cadence if phrase_end else "continue",
                    "local_arrival": local_arrival,
                    "motif_operation": operation,
                    "inversion": "root",
                    "density": bar_density,
                }
            )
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
                register_progress = (bar // 4) / max(1, (bars // 4) - 1)
                register = 0 if register_progress < .28 else 7 if register_progress < .58 else 12 if register_progress < .76 else -5
            phrase = f"{spec['blueprint_section']}-{local // phrase_size + 1}"
            phrase_end = local % phrase_size == phrase_size - 1 or local == length - 1
            plan.append(
                {
                    "bar": bar,
                    "section": section,
                    "blueprint_section": spec["blueprint_section"],
                    "recurrence_class": spec["recurrence"],
                    "arrangement": blueprint,
                    "local": local,
                    "length": length,
                    "tension": round(tension, 3),
                    "energy": round(energy, 3),
                    "density": density,
                    "phrase": phrase,
                    "phrase_end": phrase_end,
                    "cadence": cadence if phrase_end else "continue",
                    "local_arrival": False,
                    "motif_operation": operation,
                    "inversion": "root",
                    "blueprint_register": register if blueprint == "ground" else 0,
                }
            )
            bar += 1
    return plan


def _develop_sentences(plan, profile, bpm, ground: bool = False):
    """Grow four-bar sentences with a shared, bounded melodic policy."""

    for section, group in groupby(plan, key=lambda item: item["section"]):
        development = list(group)
        if section != "development":
            continue
        units = [list(items) for _, items in groupby(development, key=lambda item: item["harmonic_phrase"])]
        units = [unit for unit in units if len(unit) == 4]
        register, stride = 0, 3
        pulse = bar_tempo(profile, bpm, "development", 0, len(development), .34)
        axes = ("melody", "accompaniment", "melody", "melody", "register", "melody", "pacing")
        for unit, phrase_items in enumerate(units):
            axis = "establish" if unit == 0 else axes[(unit - 1) % len(axes)]
            if axis == "accompaniment":
                stride = 2 if stride == 3 else 1 if stride == 2 else 2
            elif axis == "register":
                register = 12 if register == 0 else 0
            elif axis == "pacing":
                pulse *= 1.08
            for item in phrase_items:
                updates = dict(
                    melody_unit=unit,
                    melody_register=0 if ground else register,
                    melody_variant=0,
                    melody_literal=True,
                    development_support=not ground,
                )
                if not ground:
                    updates.update(
                        development_unit=unit,
                        development_change=axis,
                        development_register=register,
                        development_stride=stride,
                        development_bpm=pulse,
                    )
                item.update(**updates)


def _coordinate_variation(plan, harmonies, blueprint):
    """Keep one layer familiar over each four-bar unit of a growing passage."""

    for section, group in groupby(plan, key=lambda item: item["section"]):
        passage = list(group)
        if section not in ("opening_out", "development"):
            continue
        previous_harmony = previous_register = None
        variant = 0
        units = [list(items) for _, items in groupby(passage, key=lambda item: item["harmonic_phrase"])]
        for unit_index, unit in enumerate(units):
            if len(unit) != 4:
                continue
            if section == "development" and "melody_unit" not in unit[0]:
                continue
            harmony = tuple(
                (harmonies[item["bar"]].degree, harmonies[item["bar"]].seventh, item["inversion"])
                for item in unit
            )
            register = tuple(
                item.get("blueprint_register", 0) if blueprint == "ground" else item.get("melody_register", 0)
                for item in unit
            )
            axis = "establish"
            if previous_harmony is not None:
                if harmony != previous_harmony:
                    axis = "harmony"
                elif register != previous_register:
                    axis = "register"
                elif section == "opening_out" or blueprint == "ground" or unit[0].get("development_change") == "melody":
                    axis = "melody"
                    variant = (variant + 1) % 4
                else:
                    axis = unit[0].get("development_change", "hold")
            for item in unit:
                item["variation_axis"] = axis
                item["variation_unit"] = unit_index
                if section == "opening_out":
                    item["episode_variant"] = variant
                else:
                    item["melody_variant"] = variant
                    item["melody_literal"] = variant == 0
            previous_harmony, previous_register = harmony, register


def _validate(request: CompositionRequest) -> None:
    if not isinstance(request.seed, int):
        raise TypeError("seed must be an integer")
    if request.bars < 16:
        raise ValueError("bars must be at least 16")
    if (
        isinstance(request.coherence, bool)
        or not isinstance(request.coherence, (int, float))
        or not math.isfinite(request.coherence)
        or not 0 <= request.coherence <= 1
    ):
        raise ValueError("coherence must be a finite number between 0 and 1")


def resolve_composition(request: CompositionRequest) -> CompositionPlan:
    """Validate and resolve all pre-realization musical decisions."""

    _validate(request)
    meter = normalize_meter(request.meter)
    customization = normalize(request.customization)
    pace = .8 + .4 * customization["pace"]
    rng = random.Random(request.seed)
    tonic_pc = _normalise_tonic(request.tonic, rng)
    variant = rng.randrange(3)
    profile = choose_style(request.seed, request.style)
    character = profile.name
    blueprint_name = resolve_blueprint(request.seed, request.blueprint)
    arrangement = _arrangement_for_seed(request.seed)
    bpm = rng.randint(*profile.bpm)
    theme = create_theme(request.seed)
    from . import reverie

    is_reverie = character == "reverie"
    mode_policy = "auto" if request.mode is None and request.style in (None, "auto") else request.mode
    resolved_mode = resolve_mode(request.seed, mode_policy, character)
    scale = SCALES[resolved_mode]
    if is_reverie:
        theme = reverie.theme(request.seed, theme)
    theme = shape_theme(theme, request.seed, character)
    plan = (
        _story_plan(request.bars, variant, profile, arrangement)
        if blueprint_name == "developmental_arch"
        else _alternative_story_plan(blueprint_name, request.bars, profile)
    )
    if blueprint_name == "developmental_arch":
        for item in plan:
            item["blueprint_section"] = item["section"]
            item["recurrence_class"] = None
    harmonic_plan = plan_harmony(
        plan,
        mode=resolved_mode,
        blueprint=blueprint_name,
        seed=request.seed,
        coherence=request.coherence,
        character=character,
        theme=MappingProxyType(dict(theme)),
        behavior=request.harmonic_behavior,
        recent_behaviors=request.recent_behaviors,
    )
    harmonies = harmonic_plan.chords
    recalls = harmonic_plan.recalls
    source_bars = harmonic_plan.source_bars
    for item, chord, bass_degree in zip(plan, harmonies, harmonic_plan.bass_degrees):
        interval = (bass_degree - chord.degree) % 7
        item["inversion"] = {0: "root", 2: "first", 4: "second"}[interval]
        item["harmonic_bass_degree"] = bass_degree
        item["harmonic_behavior"] = harmonic_plan.behavior
    phrase_groups: dict[str, list[dict[str, Any]]] = {}
    for item in plan:
        phrase_groups.setdefault(item["phrase"], []).append(item)
        item["cadence"] = "continue"
        item["local_arrival"] = False
    for phrase in harmonic_plan.phrases:
        for offset in range(phrase.length):
            item = plan[phrase.start + offset]
            item.update(
                harmonic_phrase=phrase.start,
                harmonic_role=phrase.role,
                harmonic_pattern=phrase.pattern,
                harmonic_length=phrase.length,
                harmonic_plan_version=harmonic_plan.version,
                harmonic_relation=phrase.relation,
            )
        last = plan[phrase.start + phrase.length - 1]
        last["cadence"] = phrase.cadence
        last["local_arrival"] = last["section"] == "development" and phrase.cadence == "local-tonic"
    _develop_sentences(plan, profile, bpm, ground=blueprint_name == "ground")
    _coordinate_variation(plan, harmonies, blueprint_name)
    intensity_plan = shape_arch(plan, character, request.coherence) if blueprint_name == "developmental_arch" else None
    # Resolve through the owning module at the seam. Besides keeping ownership
    # clear, this leaves the adapter replaceable in focused realization tests.
    from .arrangement import plan_arrangement
    arrangement_plan = plan_arrangement(plan, harmonic_plan, seed=request.seed, style=character, meter=meter)
    pattern_palette = dict(arrangement_plan.accompaniment_palette)
    for item, name in zip(plan, arrangement_plan.accompaniment):
        item.update(
            accompaniment_pattern=name,
            accompaniment_family=PATTERNS[name].family if name else "arrival",
            accompaniment_version=1,
        )
    # This metadata was historically attached immediately before realization;
    # assigning it here keeps the immutable plan complete for all consumers.
    if is_reverie:
        for item, harmony in zip(plan, harmonies):
            item["harmony_degree"] = harmony.degree
    arc = (
        tuple(allocate_arch(request.bars, variant, profile, arrangement))
        if blueprint_name == "developmental_arch"
        else tuple((spec["blueprint_section"], spec["length"])
                   for spec in section_plan(blueprint_name, request.bars))
    )
    total_source_beats = source_bars * 4
    total_beats = request.bars * 4
    return CompositionPlan(
        seed=request.seed,
        bars=request.bars,
        variant=variant,
        meter=meter,
        tonic_pc=tonic_pc,
        pace=pace,
        profile=profile,
        character=character,
        blueprint_name=blueprint_name,
        arrangement=arrangement,
        bpm=bpm,
        theme=theme,
        is_reverie=is_reverie,
        mode_policy=mode_policy,
        resolved_mode=resolved_mode,
        scale=tuple(scale),
        customization=MappingProxyType(dict(customization)),
        plan=tuple(MappingProxyType(dict(item)) for item in plan),
        harmonic_plan=harmonic_plan,
        harmonies=tuple(harmonies),
        recalls=frozenset(recalls),
        source_bars=source_bars,
        intensity_plan=intensity_plan,
        arrangement_plan=arrangement_plan,
        pattern_palette=MappingProxyType(dict(pattern_palette)),
        arc=arc,
        total_source_beats=total_source_beats,
        total_beats=total_beats,
    )


def _form(bars: int, variant: int) -> list[str]:
    """Compatibility helper exposing the story sections."""

    return [item["section"] for item in _story_plan(bars, variant)]
