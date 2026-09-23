"""Joint performance/audio checks; these do not grade artistic quality."""
from pathlib import Path
import hashlib
import numpy as np
import soundfile as sf



def meter_checks(piece):
    """Verify score beats independently of expressive wall-clock timing."""
    bars, tempo = piece['bars'], piece['tempo_map']
    signature = piece.get('meter', {})
    supported = signature in ({'numerator': 4, 'denominator': 4}, {'numerator': 3, 'denominator': 4}, {'numerator': 12, 'denominator': 8}, {'numerator': 6, 'denominator': 8})
    width = int(signature['numerator'] * 4 / signature['denominator']) if supported else 4
    clock = np.concatenate(([0.0], np.cumsum([60 / t['bpm'] for t in tempo])))
    complete = len(tempo) == len(bars) * width and all(t['beat'] == i for i, t in enumerate(tempo))
    boundaries = complete and all(
        abs(bar['start'] - clock[i * width]) < .002 and
        abs(bar['end'] - clock[(i + 1) * width]) < .002
        for i, bar in enumerate(bars))
    positions = all(0 <= n['beat'] < len(bars) * width and int(n['beat'] // width) == n['bar']
                    for n in piece['notes'])
    lead = [n for n in piece['notes'] if n['role'] in ('motif', 'resolution')]
    subdivisions = all(abs(n['beat'] * 8 - round(n['beat'] * 8)) < .001 for n in lead)
    # Each role has a notated rhythmic vocabulary. Triplets are a deliberate
    # subdivision of the quarter-note pulse, not an unannounced meter change.
    duple_roles = {'tonal-support', 'melody-harmony', 'motif', 'resolution', 'bass', 'flowing-pulse',
                   'accompaniment-ripple', 'accompaniment-rocking', 'accompaniment-tolling', 'accompaniment-broken',
                   'accompaniment-pendulum', 'accompaniment-eighths',
                   'accompaniment-driving', 'accompaniment-waltz', 'accompaniment-compound', 'inner-answer', 'counter-melody', 'suspension-preparation',
                   'suspension', 'suspension-resolution', 'appoggiatura', 'final-neighbor', 'melodic-figure'}
    from .patterns import PATTERNS
    duple_roles.update('accompaniment-' + name for name in PATTERNS)
    def notated(note):
        division = (2 if signature.get('denominator') == 8 else
                    3 if note['role'] == 'accompaniment-triplets' else 8)
        known = note['role'] in duple_roles or note['role'] == 'accompaniment-triplets'
        return known and abs(note['beat'] * division - round(note['beat'] * division)) < .001
    score_times = np.interp([n['beat'] for n in piece['notes']], np.arange(len(clock)), clock)
    follows = all(abs(n['grid_time'] - t) < .002 and abs(n['start'] - t) < .09
                  for n, t in zip(piece['notes'], score_times))
    bass_on_pulse = all(abs(n['beat'] % width) < .001 for n in piece['notes'] if n['role'] == 'bass')
    return {'declared_meter_matches_score': supported and complete and boundaries,
            ('four_beats_per_bar' if width == 4 else 'declared_beats_per_bar'): complete and boundaries,
            'notes_in_assigned_bars': positions, 'regular_melody_subdivisions': subdivisions,
            'intentional_subdivisions': all(notated(n) for n in piece['notes']),
            'performance_follows_score_clock': follows, 'bass_marks_downbeats': bass_on_pulse}



def validate(piece, audio_path):
    notes = piece['notes']
    velocity = np.array([n['velocity'] for n in notes])
    micro = np.array([n['start']-n['grid_time'] for n in notes])
    energies, means = [], []
    for i, bar in enumerate(piece['bars']):
        lead = [n['velocity'] for n in notes if n['bar']==i and n['role']=='motif']
        if lead:
            energies.append(bar['energy'])
            means.append(np.mean(lead))
    correlation = float(np.corrcoef(energies, means)[0,1]) if len(means)>2 else 0
    audio, sr = sf.read(audio_path, dtype='float32', always_2d=True)
    if not np.isfinite(audio).all():
        raise RuntimeError('Non-finite audio')
    frames = len(audio)
    peak = float(np.max(np.abs(audio))) if frames else 0.0
    sum_sq = float(np.sum(audio.astype('float64') ** 2))
    samples = audio.size

    # Keep the historic one-second diagnostic, but use finer bins to check that
    # sound occurs where the performance actually schedules notes. This permits
    # composed breaths and long rests while detecting missing rendered passages.
    second_frames = sr
    windows = []
    for start in range(0, frames, second_frames):
        block = audio[start:start + second_frames]
        windows.append(float(np.sqrt(np.mean(block.astype('float64') ** 2))))
    active = sum(rms > 1e-5 for rms in windows)

    bin_seconds = 0.1
    bin_frames = max(1, round(sr * bin_seconds))
    bin_rms = []
    for start in range(0, frames, bin_frames):
        block = audio[start:start + bin_frames]
        bin_rms.append(float(np.sqrt(np.mean(block.astype('float64') ** 2))))
    bin_rms = np.asarray(bin_rms)
    overall_rms = float(np.sqrt(sum_sq / max(samples, 1)))
    audible_threshold = max(1e-5, overall_rms * 0.02)

    def onset_level(note):
        first = max(0, int(note['start'] / bin_seconds))
        # A one-second region accommodates slow piano attacks and note offsets,
        # without requiring sound throughout the note or its planned rests.
        last = min(len(bin_rms), first + max(1, round(1.0 / bin_seconds)))
        return float(np.max(bin_rms[first:last])) if first < last else 0.0

    ordered_notes = sorted(notes, key=lambda note: note['start'])
    onset_levels = np.asarray([onset_level(note) for note in ordered_notes])
    onset_audible = onset_levels > audible_threshold
    note_sections = np.array_split(onset_audible, min(4, len(onset_audible))) if len(onset_audible) else []
    section_coverage = [float(np.mean(section)) for section in note_sections if len(section)]
    note_region_coverage = bool(section_coverage) and min(section_coverage) >= 0.5
    prompt_first_onset = bool(len(onset_audible)) and bool(onset_audible[0])

    final_event = max(
        [piece['duration']]
        + [note['start'] + note['duration'] for note in notes]
        + [pedal['time'] for pedal in piece['pedals']]
    )
    expected_seconds = final_event + 8.0
    expected_duration = abs(frames / sr - expected_seconds) <= 0.05

    audio_energies, score_energies = [], []
    for i, bar in enumerate(piece['bars']):
        levels = [onset_levels[j] for j, note in enumerate(ordered_notes) if note['bar'] == i]
        if levels:
            audio_energies.append(float(np.mean(levels)))
            score_energies.append(bar['energy'])
    audio_correlation = (
        float(np.corrcoef(score_energies, audio_energies)[0, 1])
        if len(audio_energies) > 2 and np.std(audio_energies) > 0 and np.std(score_energies) > 0
        else 0.0
    )
    checks = {
        'nontrivial_duration': frames/sr>=30,
        'non_silent': note_region_coverage and sum_sq/max(samples,1)>1e-9,
        'expected_duration': expected_duration,
        'prompt_first_onset': prompt_first_onset,
        'note_region_coverage': note_region_coverage,
        'no_clipping': peak<0.999,
        'velocity_variety': int(np.ptp(velocity))>=20 and float(np.std(velocity))>=5,
        'structure_drives_dynamics': np.isfinite(correlation) and correlation>0.5,
        'bounded_microtiming': float(np.max(np.abs(micro)))<0.09,
        'present_microtiming': float(np.std(micro))>0.003,
        'pedal_changes': len(piece['pedals'])>=10 and {p['value'] for p in piece['pedals']} >= {0,127},
        'pitch_movement': len({n['pitch'] for n in notes})>=12,
        # A restrained modal/rocking score can use fewer than four roots.
        # Require actual movement before the final cadence; a tonic plateau
        # with only a closing dominant is not a developed harmonic plan.
        'harmonic_movement': len({b['root'] for b in piece['bars'][:-2]}) >= 2,
    }
    if 'meter' in piece:
        checks.update(meter_checks(piece))
    return {'passed':all(checks.values()), 'checks':{k:bool(v) for k,v in checks.items()},
            'audio':{'seconds':frames/sr,'peak':peak,'rms':overall_rms,
                     'active_seconds':active,'rms_per_second':windows,
                     'expected_seconds':expected_seconds,
                     'audible_note_fraction':float(np.mean(onset_audible)) if len(onset_audible) else 0.0,
                     'note_section_coverage':section_coverage,
                     'sha256':hashlib.sha256(Path(audio_path).read_bytes()).hexdigest()},
            'performance':{'notes':len(notes),'unique_pitches':len({n['pitch'] for n in notes}),
                'velocity_range':[int(velocity.min()),int(velocity.max())],
                'velocity_std':float(np.std(velocity)),'energy_velocity_correlation':correlation,
                'microtiming_std_ms':float(np.std(micro)*1000),
                'microtiming_max_ms':float(np.max(np.abs(micro))*1000),
                'pedal_events':len(piece['pedals']),
                'audio_energy_correlation':audio_correlation}}
