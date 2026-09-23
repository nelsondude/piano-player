"""Private concrete realization of a resolved composition plan.

The planner and phrase-intent stages decide *what* should happen.  This module
owns the score clock, MIDI-note dictionaries, pedals, and final performed
score assembly.  It intentionally preserves the legacy JSON contract.
"""

from __future__ import annotations

import math
from typing import Any, Callable

from .styles import bar_tempo
from .customization import texture_event
from .ideas import accompaniment_pattern
from .impact import register_shift, support_event
from .blueprints import BLUEPRINTS
from ._composition_pipeline import _chord_pcs, _nearest, CompositionPlan
from ._phrase_realization import PhraseRealizationPlan
from ._score_finalization import finalize_generated_notes, protect_optional_support
from .score_clock import ScoreClock


MINOR = (0, 2, 3, 5, 7, 8, 10)


def realize_score(
    composition_plan: CompositionPlan,
    phrase_plan: PhraseRealizationPlan,
    *,
    coherence: float,
    recent_behaviors=(),
    release_adapter: Callable[[dict[str, Any]], dict[str, Any]],
) -> dict[str, Any]:
    """Turn immutable planning decisions into the legacy performed score."""

    from .meter import realize_meter
    from . import reverie

    seed = composition_plan.seed
    plan = [dict(item) for item in phrase_plan.plan]
    bars, meter = composition_plan.bars, composition_plan.meter
    pace = composition_plan.pace
    customization = dict(composition_plan.customization)
    tonic_pc = composition_plan.tonic_pc
    profile = composition_plan.profile
    character = composition_plan.character
    blueprint_name = composition_plan.blueprint_name
    arrangement = composition_plan.arrangement
    bpm = composition_plan.bpm
    theme = dict(composition_plan.theme)
    is_reverie = composition_plan.is_reverie
    mode_policy = composition_plan.mode_policy
    resolved_mode = composition_plan.resolved_mode
    scale = composition_plan.scale
    harmonic_plan = composition_plan.harmonic_plan
    harmonies = composition_plan.harmonies
    intensity_plan = composition_plan.intensity_plan
    arrangement_plan = composition_plan.arrangement_plan
    pattern_palette = dict(composition_plan.pattern_palette)
    total_beats = composition_plan.total_beats
    phrase_events = phrase_plan.phrase_events
    opening = phrase_plan.opening_phrase
    inner_answer_bars = phrase_plan.inner_answer_bars
    suspension_bar = phrase_plan.suspension_bar
    suspension_pc = phrase_plan.suspension_pc
    suspension_resolution_pc = phrase_plan.suspension_resolution_pc
    final_neighbor = phrase_plan.final_neighbor
    canonical_pitches: list[int] = []

    # Shared rubato rises with stakes, broadens at planned phrase ends, and
    # relaxes after the apex.  It is never independent note-level noise.
    tempo: list[float] = []
    for beat in range(total_beats + 1):
        bar, within = divmod(beat, 4)
        item = plan[min(bar, bars - 1)]
        cadence_drag = -3.0 * profile.rubato if item["phrase_end"] and within >= 3 else 0.0
        arrival = 1.4 * profile.rubato * (0.35, 1.0, -0.25, -1.1)[within]
        planned = item.get("development_bpm")
        if planned is None:
            planned = bar_tempo(profile,bpm,item["section"],item["local"],item["length"],item["tension"])
        tempo.append(max(36.0, planned * reverie.breath(item, within) if is_reverie else planned + arrival + cadence_drag) * pace)
    clock = ScoreClock.from_tempo_map(
        ({"beat": beat, "bpm": bpm} for beat, bpm in enumerate(tempo[:-1])),
        end_beat=total_beats,
    )

    def score_time(beat: float) -> float:
        return clock.seconds_at(beat).value

    notes: list[dict[str, Any]] = []

    def add(pitch: int, beat: float, length: float, velocity: int, role: str, bar: int,
            micro: float = 0.0, **attributes) -> None:
        pitch = max(29, min(96, int(pitch)))
        grid = score_time(beat)
        start = max(0.0, grid + micro)
        duration = max(0.04, score_time(min(total_beats, beat + length)) - grid)
        if start >= score_time(total_beats):
            return
        duration = min(duration, score_time(total_beats) - start)
        if (role == 'motif' and scale == MINOR and (pitch - tonic_pc) % 12 == 10
                and bar + 1 < bars and harmonies[bar + 1].degree == 4):
            # Lift the natural seventh before the pedal clears for a raised
            # leading-tone harmony; a held key would survive that pedal lift.
            duration = min(duration, max(.04, score_time((bar + 1) * 4) - .10 - start))
        # Touch alters the attack and dynamic arc, not the audio gain.
        if is_reverie:
            velocity += reverie.shading(plan[bar], beat % 4)
        velocity += round((customization["touch"] - .5) * 16 * (.6 + .8 * plan[bar]["tension"]))
        notes.append({"pitch": pitch, "velocity": int(max(26, min(104, velocity))),
                      "start": round(start, 6), "duration": round(duration, 6),
                      "beat": round(beat, 4), "grid_time": round(grid, 6),
                      "role": role, "bar": bar, **attributes})

    phrase_events = phrase_plan.phrase_events
    opening = phrase_plan.opening_phrase
    inner_answer_bars = phrase_plan.inner_answer_bars
    suspension_bar = phrase_plan.suspension_bar
    suspension_pc = phrase_plan.suspension_pc
    suspension_resolution_pc = phrase_plan.suspension_resolution_pc
    final_neighbor = phrase_plan.final_neighbor
    canonical_pitches: list[int] = []
    canonical_pitches: list[int] = []
    metadata: list[dict[str, Any]] = []
    pedals: list[dict[str, float | int]] = [{"time": 0.0, "value": 0}]
    previous_harmony: Any | None = None
    previous_bass: int | None = None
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
                         "harmonic_pitch_classes": list(pcs),
                         "harmonic_borrowed": harmony.borrowed_root is not None,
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
                            if key.startswith("accompaniment_") or key.startswith("harmonic_") or key.startswith("development_") or key.startswith("melody_") or key.startswith("episode_") or key.startswith("variation_")
                            or key.startswith("repetition_") or key.startswith("blueprint_") or key.startswith("crest_")}})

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
        bass_target = 40 + (bar % 2) * 2
        if previous_bass is not None and harmonic_plan.behavior in ('descending', 'hovering'):
            # Realize the planned line in nearby octaves. In particular C–B
            # must descend a semitone, not jump up eleven because of a fixed
            # per-bar register target. The instrument's low range stays bounded.
            bass_target = previous_bass
        root_low = _nearest(bass_pc, bass_target, 29, 52)
        previous_bass = root_low
        sparse_phrase_start = item["local"] % profile.phrase_bars == 0
        # Retreat keeps a quiet melodic echo and bass downbeat.  Emitting it only in the first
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
                for pc in (pcs[2], pcs[1]):
                    candidates = [p for p in range(root_low + 3, root_low + 17) if p % 12 == pc]
                    clear = [p for p in candidates if p >= 43]
                    colour = min(clear or candidates, key=lambda p: abs(p - root_low - 8))
                    add(colour, start_beat + .5, 1.4,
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
        pattern_active = (texture_density > 0 and item["section"] != "coda"
                          and not item.get("accompaniment_pattern"))
        if profile.name == "spacious":
            pattern_active = pattern_active and sparse_phrase_start
        if pattern_active:
            voicing = (pcs[0], pcs[1], pcs[2], pcs[0])
            role = "flowing-pulse" if profile.name == "flowing" and pattern_name == "eighths" else f"accompaniment-{pattern_name}"
            for pattern_index, event in enumerate(accompaniment_pattern(pattern_name)):
                base_support = (pattern_index % item['development_stride'] == 0
                                if item.get('development_support') else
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
                if item.get('development_support'):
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
                    if not candidates:
                        continue  # Optional support yields to the melody and hand span.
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
            if "melody_unit" in item:
                desired += item.get("melody_register", 0)
            if canonical_pitches and (('melody_unit' in item and blueprint_name != 'ground')
                                      or item['section'] == 'partial_answer'):
                # A retained head and its tail need the same realized register.
                # The section's nominal anchor can be an octave above the
                # opening after range folding; using it only for the tail
                # turns a one-note variation into an unrelated upper gesture.
                head_degree = theme['degrees'][0]
                anchor = canonical_pitches[0] - (12 * (head_degree // 7) + scale[head_degree % 7])
                desired = anchor + 12 * (degree // 7) + scale[degree % 7] + item.get('melody_register', 0)
            pc = (tonic_pc + scale[degree % 7]) % 12
            # Preserve harmonic theme tones; adapt only dissonant strong arrivals.
            if pc not in pcs and (int(event["event_index"]) == 0 or abs(phrase_beat) < 0.06):
                pc = min(pcs, key=lambda candidate: abs(_nearest(candidate, desired, 48, 96) - desired))
            upper_melody = 96 if item["section"] == "apex" or blueprint_name == "ground" else 84
            pitch = _nearest(pc, desired, 48, upper_melody)
            foreground = event.get('foreground_family')
            chord_shape = None
            chord_notes = None
            chord_offsets = (0., 0., 0.)
            if foreground in ('arpeggios', 'chords'):
                from .foreground import (arpeggio_voicing, chord_attacks, chord_roll_micros,
                                         chord_shape_for, color_tone, voiced_chord)
                target = (tonic_anchor - 7
                          + register_shift(profile,item['section'],item['local'],item['length'])
                          + item.get('blueprint_register',0) + item.get('melody_register',0))
                idea = theme['foreground_idea']
                color_pc = (color_tone(harmony, tonic_pc, scale, item['section'])
                            if idea.get('color', idea.get('chord_color', False)) else None)
                if foreground == 'arpeggios' and idea.get('version',1) >= 2:
                    voice = arpeggio_voicing(pcs,min(72,target),idea['inversion'],
                                             idea['color'],color_pc=color_pc)
                    rank = int(event['foreground_rank'])
                    pitch = voice[rank]
                elif foreground == 'chords' and idea.get('version',1) >= 2:
                    chord_shape = chord_shape_for(idea, item['section'], item['local'],
                                                  int(event['event_index']))
                    chord_notes = voiced_chord(pcs, min(76,target), idea['inversion'],
                                               int(event['foreground_rank']), chord_shape,
                                               color_pc)
                    native_width = {'4/4':4., '3/4':3., '6/8':3., '12/8':6.}[meter]
                    chord_offsets = chord_attacks(chord_shape, .5*4/native_width)
                    pitch = chord_notes[-1]
                else:
                    from .foreground import ordered_voicing
                    voice = ordered_voicing(pcs, min(76,target), idea['inversion'])
                    rank = int(event['foreground_rank'])
                    pitch = voice[rank if foreground == 'arpeggios' else 1 + rank % 3]
                pc = pitch % 12
            elif foreground == 'pedal':
                pedal_target = tonic_anchor+5
                if 'foreground_resolution_from' in event:
                    prepared = _nearest(event['foreground_resolution_from'],pedal_target,67,86)
                    pedal_target = prepared - (event['foreground_resolution_from']-event['foreground_pc'])%12
                pitch = _nearest(event['foreground_pc'], pedal_target,
                                 65 if 'foreground_resolution_from' in event else 67, 86)
                pc = pitch % 12
            if event["phrase"] == opening:
                canonical_pitches.append(pitch)
            elif foreground:
                # Pattern identity is its contour and timing. Restoring one
                # old chord top independently can put it below the newly
                # voiced partners or reverse the moving upper line.
                pass
            elif 'melody_unit' in item:
                event_index = int(event['event_index'])
                if blueprint_name == 'ground':
                    # Ground's own register trajectory is already encoded in
                    # the desired pitch (blueprint register plus style arc).
                    # Keep that trajectory while varying the continuation.
                    pass
                elif (event['operation'] == 'question'
                        and event_index < len(canonical_pitches)):
                    pitch = canonical_pitches[event_index] + item['melody_register']
                elif event_index < theme['hook_length'] and event_index < len(canonical_pitches):
                    # Continuations keep the recognizable head, while their
                    # tail remains free to follow the selected phrase shape.
                    pitch = canonical_pitches[event_index] + item['melody_register']
            elif item['section'] == 'partial_answer'  and int(event['event_index']) < theme['hook_length']:
                pitch = canonical_pitches[int(event['event_index'])]
            elif event["recall"]:
                # Preserve the actual sounding phrase, not just its source
                # degrees: per-note chord snapping or octave folding would
                # otherwise erase its contour. Dynamics and rubato still grow.
                pitch = canonical_pitches[int(event["event_index"])]
            if scale == MINOR and harmony.degree == 4:
                # Melody and accompaniment must agree on the dominant's
                # raised seventh, including heads restored from the theme.
                if (pitch - tonic_pc) % 12 == 10:
                    pitch += 1
                # A long terminal tone is an arrival, not a passing note.
                # Preserve brief tensions and literal recalls elsewhere.
                if (not event['recall'] and event['event_index'] == event['event_count'] - 1
                        and float(event['duration']) >= 1 and pitch % 12 not in pcs):
                    pitch = min((_nearest(tone, pitch, 48, upper_melody) for tone in pcs),
                                key=lambda candidate: abs(candidate - pitch))
            if event['operation'] == 'quiet-echo' and canonical_pitches:
                pitch = _nearest(pc, canonical_pitches[0] - 3, 48, 84)
            if (harmony.borrowed_root is not None and not event['recall']
                    and foreground is None
                    and int(event['event_index']) >= theme['hook_length']
                    and float(event['duration']) >= 1.0
                    and int(event['accent']) >= 0
                    and pitch % 12 not in pcs
                    and any((pitch - tone) % 12 in (1, 11) for tone in pcs)):
                # Keep sustained, accented melody tones clear over a borrowed
                # chord. Passing notes, foreground patterns, recalls, and the
                # recognizable hook retain their authored pitches.
                pitch = min((_nearest(tone, pitch, 48, upper_melody) for tone in pcs),
                            key=lambda candidate: abs(candidate - pitch))
            phase = int(event["event_index"]) / max(1, int(event["event_count"]) - 1)
            phrase_shading = 4 * math.sin(math.pi * phase) - 3 * phase
            # Structural energy contributes to the foreground level; tension
            # still supplies most of the climb within a long development.
            intensity = .7 * tension + .3 * item['energy'] if blueprint_name == 'developmental_arch' else tension
            dynamic_span = 46 if theme.get("phrase_shape") not in ("call-response", None) else 40
            velocity = int(46 + intensity * dynamic_span + int(event["accent"]) + profile.velocity_bias + phrase_shading)
            micro = -0.022 if int(event["event_index"]) == 0 else (int(event["event_index"]) % 3 - 1) * 0.006
            lead_delay = chord_offsets[-1] if chord_notes else 0.
            lead_micro = micro + (chord_roll_micros(chord_shape)[-1] if chord_shape else 0.)
            foreground_attributes = ({key:value for key,value in event.items()
                                      if key.startswith(('foreground_', 'native_'))} if foreground else {})
            if chord_notes:
                native_width = {'4/4':4., '3/4':3., '6/8':3., '12/8':6.}[meter]
                foreground_attributes['native_local'] += lead_delay*native_width/4
                foreground_attributes['native_duration'] = max(.08,
                    foreground_attributes['native_duration']-lead_delay*native_width/4)
            add(pitch, float(event["absolute_beat"])+lead_delay,
                max(.08,float(event["duration"])-lead_delay), velocity,
                "motif", bar, lead_micro,
                **foreground_attributes,
                **(dict(hand='right',voice='figuration' if foreground == 'arpeggios' else 'thematic',
                        **(dict(foreground_shape=chord_shape) if chord_shape else {}))
                   if foreground else {}))
            if foreground == 'chords':
                native_width = {'4/4':4., '3/4':3., '6/8':3., '12/8':6.}[meter]
                if chord_notes is None:
                    from .foreground import chord_partners
                    chord_notes = (*chord_partners(pitch, pcs), pitch)
                roll_micros = chord_roll_micros(chord_shape) if chord_shape else (0.,0.,0.)
                for voice_index, (partner, delay) in enumerate(zip(chord_notes[:2],chord_offsets[:2])):
                    add(partner, float(event['absolute_beat'])+delay,
                        max(.08,float(event['duration'])-delay),
                        velocity-9, 'melodic-figure', bar, micro+roll_micros[voice_index],
                        hand='right', voice='chord-partner', foreground_family='chords',
                        **(dict(foreground_shape=chord_shape) if chord_shape else {}),
                        native_local=event['native_local']+delay*native_width/4,
                        native_duration=max(.08,event['native_duration']-delay*native_width/4))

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

        if bar == bars - 1:
            ending_target = (next((n['pitch'] for n in reversed(notes) if n['role'] == 'motif'), 60)
                             if blueprint_name == 'ground' else 72)
            ending_low = 48 if blueprint_name == 'ground' else 66
            if final_neighbor:
                add(_nearest((tonic_pc + 2) % 12, ending_target + 2, ending_low, 82), start_beat + 1.75,
                    .16, 43, "final-neighbor", bar, .004)
            add(_nearest(tonic_pc, ending_target, ending_low, 84), start_beat + 2.0, 2.0, 47, "resolution", bar, -0.006)

    end_time = score_time(total_beats)
    pedals.append({"time": round(max(0.0, end_time - 0.16), 6), "value": 0})
    finalize_generated_notes(notes)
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
        "arch": ("An intimate unfinished question gathers confidence, opens outward, settles into a quiet thematic echo, "
                 "then climbs through fragments to a flowing expressive crest into an altered return and tonic coda."),
        "echo": ("An intimate question finds a partial answer, settles into a quiet thematic echo, then opens outward "
                 "and climbs through fragments to a flowing expressive crest, easing away into return and tonic coda."),
        "surge": ("An intimate question opens outward early, receives its partial answer after the surge, then retreats "
                  "before climbing through fragments to a flowing expressive crest, easing away into return and tonic coda."),
    }
    summary = (summaries[arrangement] if blueprint_name == "developmental_arch" else
               "A familiar refrain returns between two contrasting episodes, then closes quietly." if blueprint_name == "refrain" else
               "A four-bar harmonic ground persists while register and density accumulate, then fall away.")
    if resolved_mode in ('dorian', 'mixolydian'):
        summary = summary.replace('dominant apex', 'modal crest')
    piece = {"seed": seed, "bpm": bpm * pace, "tonic": tonic_pc, "character": character,
            "blueprint": blueprint_name,
            "harmonic_identity": {
                "version": harmonic_plan.version, "behavior": harmonic_plan.behavior,
                "mode": resolved_mode,
                "recent_behaviors": (list(recent_behaviors)[-3:] + [harmonic_plan.behavior])[-4:],
            },
            "arrangement": (arrangement if blueprint_name == "developmental_arch" else blueprint_name),
            "coherence": coherence, "customization": customization,
            "theme": theme, "meter": {"numerator": 4, "denominator": 4},
            "tempo_map": [{"beat": i, "bpm": round(value,4)} for i,value in enumerate(tempo[:-1])],
            "duration": round(end_time, 6),
            "notes": notes, "pedals": pedals, "bars": metadata,
            "story": {"summary": summary, "character": character,
                      "accompaniment_palette": pattern_palette,
                      "arrangement": (arrangement if blueprint_name == "developmental_arch" else blueprint_name),
                      "blueprint": blueprint_name, "blueprint_spec": dict(BLUEPRINTS[blueprint_name]),
                      "theme_id": theme["id"], "plan": plan, "intensity": intensity_plan,
                         "arc": [{"section": section, "bars": length}
                              for section, length in composition_plan.arc]}}

    if mode_policy is not None:
        piece['mode'] = resolved_mode
        piece['tonality'] = {'policy': mode_policy, 'resolved': resolved_mode,
                             'version': 1, 'scale': list(scale),
                             'cadence': 'IV–i' if resolved_mode == 'dorian' else
                             'VII–I' if resolved_mode == 'mixolydian' else
                             'II–I' if resolved_mode == 'lydian' else 'V7–tonic'}
    from .expression import apply_expression
    from .arrangement import realize_arrangement
    from .repetition_texture import vary_repeated_texture

    from .phrase_endings import vary_phrase_endings
    piece = realize_meter(piece, meter)
    if theme.get('foreground_idea', {}).get('family', 'melody') == 'melody':
        piece = vary_phrase_endings(piece)
    chord_material = [_chord_pcs(h, tonic_pc, scale) for h in harmonies]
    if is_reverie:
        piece["mode"] = resolved_mode
        if blueprint_name == "developmental_arch":
            piece['story']['summary'] = ('A warm question develops through repeated phrases and local arrivals; '
                                         'gentle phrase waves carry the melody through development, '
                                         'followed by a quieter return and closing cadence.')
        for item, harmony in zip(plan, harmonies):
            item["harmony_degree"] = harmony.degree
        voiced = reverie.voice(piece) if theme.get('foreground_idea', {}).get('family', 'melody') == 'melody' else piece
        realized = realize_arrangement(voiced, chord_material, arrangement_plan)
    else:
        realized = realize_arrangement(piece, chord_material, arrangement_plan)
    # Repetition observes feasible support; expression can change overlap, so
    # the final sustain guard still runs after the performance clock is applied.
    realized = vary_repeated_texture(protect_optional_support(realized))
    return release_adapter(protect_optional_support(apply_expression(realized)))
