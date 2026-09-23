"""Private phrase-intent planning before concrete note realization.

This stage chooses phrase operations and their relative events, plus the
bounded secondary gestures used by the bar-level realizer.  It does not know
about seconds, MIDI timing, voicing, or note pitch allocation.
"""

from __future__ import annotations

from collections.abc import Mapping, MutableMapping, Sequence
from dataclasses import dataclass
import random
from types import MappingProxyType
from typing import Any

from .ideas import effective_recall, episode_continuation, realize_phrase
from .impact import phrase_operation
from ._composition_pipeline import _chord_pcs


@dataclass(frozen=True)
class PhraseRealizationPlan:
    """Immutable phrase events and selected gesture intents."""

    plan: tuple[Mapping[str, Any], ...]
    opening_phrase: str
    phrase_events: Mapping[int, tuple[Mapping[str, Any], ...]]
    inner_answer_bars: tuple[int, ...]
    suspension_bar: int | None
    suspension_pc: int | None
    suspension_resolution_pc: int | None
    final_neighbor: bool


_OPERATION_FOR_STORY = {
    "question": "question",
    "answer": "answer",
    "extension": "sequence",
    "echo": "fragment",
    "arrival": "fragment",
    "fragment": "fragment",
    "diminution": "diminution",
    "release": "augmentation",
    "return-fragment": "return",
    "resolution": "return",
}


def plan_phrase_realization(
    *,
    plan: Sequence[MutableMapping[str, Any]],
    phrase_groups: Mapping[str, Sequence[MutableMapping[str, Any]]],
    theme: Mapping[str, Any],
    profile: Any,
    recalls: set[str] | frozenset[str],
    harmonies: Sequence[Any],
    tonic_pc: int,
    scale: Sequence[int],
    total_source_beats: int,
    bars: int,
    seed: int,
) -> PhraseRealizationPlan:
    """Resolve phrase operations, event placement, and optional gestures.

    The supplied bar dictionaries receive the same phrase metadata as the
    legacy loop.  Once that metadata is attached, returned events are copied
    into mapping-protected dictionaries so later realization can only read the
    plan.
    """

    phrase_events: dict[int, list[dict[str, Any]]] = {}
    for phrase, group in phrase_groups.items():
        first, last = group[0], group[-1]
        operation = phrase_operation(
            first["section"],
            first["local"] // profile.phrase_bars,
            _OPERATION_FOR_STORY[first["motif_operation"]],
        )
        planned_recall = phrase in recalls
        continuing_episode = first["section"] == "opening_out" and "episode_variant" in first
        recalled = effective_recall(first, planned_recall)
        if recalled:
            operation = "question"
        elif "melody_unit" in first:
            operation = "question" if first.get("melody_literal") else "continuation"
        development_variant = int(first.get("melody_variant", 0))
        span = total_source_beats
        if theme.get('foreground_idea', {}).get('family', 'melody') != 'melody':
            from .foreground import phrase_events as foreground_events
            if continuing_episode:
                operation = 'episode-continuation'
            events = foreground_events(theme, len(group)*4, operation,
                                       first.get('episode_variant', development_variant))
        else:
            events = realize_phrase(
                theme,
                operation,
                span_beats=span,
                cadence="resolve" if not recalled and last["cadence"] in ("authentic", "plagal") else "open",
                variant=development_variant,
            )
            if continuing_episode:
                events = episode_continuation(theme, operation, first["episode_variant"], span_beats=span)
                operation = "episode-continuation"
        if first["section"] == "coda":
            events = events[:2] if first["local"] == 0 else []
            events = [{key:value for key,value in event.items()
                       if not key.startswith(('foreground_', 'native_'))} for event in events]
        if first["section"] == "retreat":
            operation = "quiet-echo"
            events = [{"beat": 0.0, "degree": theme["degrees"][0], "duration": 2.4, "accent": -3}]
            if len(group) > 1:
                events.append({"beat": (len(group) - 1) * 4.0, "degree": 0, "duration": 2.8, "accent": -5})
        events = [event for event in events if float(event["beat"]) < len(group) * 4]
        if first["section"] == "partial_answer" and events:
            arrival = len(group) * 4 - 2
            events = [event for event in events if float(event["beat"]) < arrival]
            if theme.get("phrase_shape") not in ("call-response", None):
                events = [dict(event, duration=min(float(event["duration"]), 1.1)) for event in events]
            events.append({"beat": float(arrival), "degree": 0, "duration": 1.65, "accent": 2})
        width = {'4/4':4., '3/4':3., '6/8':3., '12/8':6.}[
            theme.get('foreground_idea', {}).get('meter', '4/4')]
        pedal_resolutions = []
        previous_pedal_pc = None
        for index, event in enumerate(events):
            end = (float(events[index+1]['beat']) if 'foreground_family' in event and not event.get('foreground_held') and index+1 < len(events)
                   else len(group)*4)
            event["duration"] = min(float(event["duration"]), end-float(event["beat"]))
            if 'native_duration' in event:
                meter = theme['foreground_idea']['meter']
                width = {'4/4':4., '3/4':3., '6/8':3., '12/8':6.}[meter]
                event['native_duration'] = min(event['native_duration'],event['duration']*width/4)
            if event.get('foreground_family') == 'pedal':
                start_bar = first['bar'] + int(event['beat']//4)
                end_bar = min(bars, start_bar + 2, first['bar']+len(group))
                chords = [set(_chord_pcs(harmonies[b],tonic_pc,scale)[:3])
                          for b in range(start_bar,end_bar)]
                preferred = (tonic_pc + scale[event['degree']%7])%12
                # Prepare the held key in the first harmony. Common tones
                # carry across both bars; a controlled suspension may resolve
                # down by step after the second harmony arrives.
                candidates = set(chords[0]) if chords else {preferred}
                prepared = sorted(candidates, key=lambda pc: (
                    -sum(pc in chord for chord in chords),
                    pc == previous_pedal_pc,
                    min((pc-preferred)%12,(preferred-pc)%12), pc))
                pc = prepared[0]
                if (len(chords) > 1 and first['section'] in ('opening_out',
                        'development', 'changed_return')):
                    suspensions = [(tone, resolution) for tone in candidates
                                   for resolution in chords[1]
                                   if tone not in chords[1]
                                   and (tone-resolution)%12 in (1,2)]
                    if suspensions:
                        pc, resolution = min(suspensions, key=lambda pair: (
                            pair[0] == previous_pedal_pc,
                            (pair[0]-pair[1])%12,
                            min((pair[0]-preferred)%12,(preferred-pair[0])%12)))
                        release = float(event['beat']) + 5.92
                        if release < len(group)*4:
                            event['duration'] = min(float(event['duration']),
                                                    release-float(event['beat']))
                            event['native_duration'] = event['duration']*width/4
                            pedal_resolutions.append(dict(beat=float(event['beat'])+6.,
                                degree=event['degree'],duration=.72,accent=-2,
                                foreground_family='pedal',foreground_pc=resolution,
                                foreground_resolution_from=pc,
                                native_local=width*.5,native_duration=.72*width/4))
                event['foreground_pc'] = pc
                previous_pedal_pc = pc
        events.extend(pedal_resolutions)
        events.sort(key=lambda event: float(event['beat']))
        for item in group:
            item["recall"] = recalled
            item["theme_id"] = theme["id"]
            item["theme_operation"] = operation
            item["phrase_span_beats"] = span
        phrase_start = first["bar"] * 4.0
        for event_index, event in enumerate(events):
            absolute_beat = phrase_start + float(event["beat"])
            target_bar = min(bars - 1, int(absolute_beat // 4))
            phrase_events.setdefault(target_bar, []).append(
                {
                    **event,
                    "phrase": phrase,
                    "operation": operation,
                    "recall": recalled,
                    "event_index": event_index,
                    "event_count": len(events),
                    "absolute_beat": absolute_beat,
                }
            )

    patterned = theme.get('foreground_idea', {}).get('family', 'melody') != 'melody'
    answer_candidates: list[int] = []
    for bar, item in enumerate(plan):
        if patterned or "melody_unit" in item or item["section"] not in ("development", "release", "changed_return"):
            continue
        events = sorted(phrase_events.get(bar, []), key=lambda event: float(event["absolute_beat"]))
        if not events or item["recall"]:
            continue
        local_end = (bar + 1) * 4.0
        last = events[-1]
        rest = local_end - (float(last["absolute_beat"]) + float(last["duration"]))
        if rest >= 1.35 and random.Random(f"inner-answer:{seed}:{bar}").random() < .34:
            answer_candidates.append(bar)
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
        bar
        for bar, item in enumerate(plan)
        if bar > 0
        and ((item.get("local_arrival") and not item["recall"])
             or (item["section"] == "release" and item["local"] == 0))
        and harmonies[bar - 1].degree == 4 and harmonies[bar].degree == 0
    ]
    if suspension_candidates and not patterned:
        suspension_bar = suspension_candidates[random.Random(f"suspension:{seed}").randrange(
            len(suspension_candidates)
        )]
        before = _chord_pcs(harmonies[suspension_bar - 1], tonic_pc, scale)
        arrival = _chord_pcs(harmonies[suspension_bar], tonic_pc, scale)
        pairs = [(held, resolved) for held in before for resolved in arrival
                 if (held - resolved) % 12 in (1, 2)]
        if pairs:
            suspension_pc, suspension_resolution_pc = min(
                pairs, key=lambda pair: (pair[0] - tonic_pc) % 12
            )
        else:
            suspension_bar = None

    frozen_events = MappingProxyType(
        {
            bar: tuple(MappingProxyType(dict(event)) for event in events)
            for bar, events in phrase_events.items()
        }
    )
    return PhraseRealizationPlan(
        plan=tuple(MappingProxyType(dict(item)) for item in plan),
        opening_phrase=next(iter(phrase_groups), ""),
        phrase_events=frozen_events,
        inner_answer_bars=tuple(inner_answer_bars),
        suspension_bar=suspension_bar,
        suspension_pc=suspension_pc,
        suspension_resolution_pc=suspension_resolution_pc,
        final_neighbor=random.Random(f"final-neighbor:{seed}").random() < .62,
    )
