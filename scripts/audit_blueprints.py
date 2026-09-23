"""Emitted-score evidence; structural variety is not an artistic-quality verdict.

Run: uv run python -m scripts.audit_blueprints --output docs/audit/blueprints.json
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np
from piano_player.validate import meter_checks

LEAD = {'motif', 'appoggiatura', 'resolution', 'melodic-figure'}
SECONDARY = {'melody-harmony', 'inner-answer', 'counter-melody', 'suspension-preparation',
             'suspension', 'suspension-resolution', 'final-neighbor'}


def safety_checks(piece):
    notes, bars, pedals = piece['notes'], piece['bars'], piece['pedals']
    checks = dict(meter_checks(piece))
    ordered = sorted(notes, key=lambda n: (n['start'], n['pitch'], n['role']))
    checks['ordered_notes'] = notes == ordered
    checks['bounded_notes'] = all(29 <= n['pitch'] <= 96 and 0 < n['duration'] and
        0 <= n['start'] and n['start'] + n['duration'] <= piece['duration'] + .001
        and 1 <= n['velocity'] <= 127 for n in notes)
    active, collisions, left, left_ok, right_ok = {}, True, [], True, True
    for note in ordered:
        collisions &= active.get(note['pitch'], 0) <= note['start'] + 2e-6
        active[note['pitch']] = note['start'] + note['duration']
        if note['role'] not in LEAD | SECONDARY:
            left = [n for n in left if n['start'] + n['duration'] > note['start'] + 1e-6]
            left_ok &= all(abs(n['pitch'] - note['pitch']) <= 16 for n in left)
            left.append(note)
        if note['role'] in SECONDARY:
            sounding = [n for n in notes if n['role'] in LEAD and
                        n['start'] <= note['start'] + 1e-6 < n['start'] + n['duration'] - 1e-6]
            right_ok &= all(abs(n['pitch'] - note['pitch']) <= 16 for n in sounding)
    checks.update(no_pitch_collisions=collisions, left_hand_span=left_ok, right_hand_span=right_ok)
    checks['pedal_bounds_and_release'] = bool(pedals) and pedals[-1]['value'] == 0 and all(
        0 <= p['time'] <= piece['duration'] and p['value'] in (0, 127) for p in pedals)
    checks['pedal_clears_harmony'] = all(any(p['value'] == 0 and 0 < bar['start'] - p['time'] < .12 for p in pedals)
        for previous, bar in zip(bars, bars[1:]) if (bar['root'], bar['chord']) != (previous['root'], previous['chord']))
    resolution = [n for n in notes if n['role'] == 'resolution']
    mode = piece.get('mode', 'minor')
    penultimate, home = {'minor': ('V7', 'i'), 'major': ('V7', 'I'),
                         'dorian': ('IV', 'i'), 'mixolydian': ('VII', 'I'), 'lydian': ('II', 'I')}[mode]
    checks['final_cadence'] = (bars[-2]['chord'] == penultimate and bars[-1]['chord'] == home
        and len(resolution) == 1 and resolution[0]['pitch'] % 12 == piece['tonic'])
    velocity = np.array([n['velocity'] for n in notes])
    checks['velocity_variety'] = bool(len(velocity) and np.ptp(velocity) >= 20 and np.std(velocity) >= 5)
    energy, lead_means, foreground = [], [], []
    for i, bar in enumerate(bars):
        lead = [n['velocity'] for n in notes if n['bar'] == i and n['role'] == 'motif']
        support = [n['velocity'] for n in notes if n['bar'] == i and n['role'] not in LEAD | SECONDARY]
        if lead:
            energy.append(bar['energy']); lead_means.append(np.mean(lead))
            if support:
                foreground.append(np.mean(lead) >= np.mean(support))
    correlation = np.corrcoef(energy, lead_means)[0, 1] if len(energy) > 2 and np.std(energy) > 0 and np.std(lead_means) > 0 else 0
    checks['structure_drives_dynamics'] = bool(np.isfinite(correlation) and correlation > .5)
    checks['melody_foreground'] = bool(foreground and all(foreground))
    return {k: bool(v) for k, v in checks.items()}


def audit_piece(piece):
    checks = safety_checks(piece) | blueprint_checks(piece)
    return {'passed': all(checks.values()), 'checks': checks, 'metrics': structural_metrics(piece)}



def blueprint_checks(piece):
    """Contracts inspect sounded motifs/activity as well as declared harmony."""
    name = piece.get('blueprint', 'developmental_arch')
    bars, notes = piece['bars'], piece['notes']
    labels = [b.get('blueprint_section', b['section']) for b in bars]
    width = piece['meter']['numerator'] * 4 / piece['meter']['denominator']
    def phrase(start, length=2):
        return [(round(n['beat'] - start * width, 4), n['pitch'])
                for n in sorted(notes, key=lambda n: n['beat'])
                if start <= n['bar'] < start + length and n['role'] == 'motif']
    if name == 'developmental_arch':
        if piece.get('story',{}).get('intensity'):
            # Derive the moving seam from emitted sections, not a label that
            # could be attached to an otherwise unchanged one-note ending.
            development = [i for i,b in enumerate(bars) if b['section']=='development']
            release = [i for i,b in enumerate(bars) if b['section']=='release']
            crest = [n['velocity'] for n in notes if n['bar'] in development[-4:] and n['role']=='motif']
            returning = [n['velocity'] for n in notes if bars[n['bar']]['section']=='changed_return' and n['role']=='motif']
            motion = all(len([n for n in notes if n['bar'] in span and n['role']=='motif'])>1
                         for span in (development[-2:],release[:2]))
            gentle = piece['story']['intensity']['kind']=='gentle-wave'
            levels = [n['velocity'] for n in notes if n['role']=='motif']
            audible_shape = np.ptp(levels)>=15 if gentle and levels else bool(crest and returning) and bool(np.mean(crest)>np.mean(returning))
            return {'arch_sounded_crest_then_return': bool(audible_shape),
                    'arch_continuous_development': not any(b['section']=='apex' for b in bars) and motion,
                    'arch_open_handoff': bool(development) and bars[development[-1]]['root']!=piece['tonic'],
                    'arch_return_after_crest': bool(development) and any(b['section']=='changed_return' for b in bars[development[-1]+1:])}
        apex = [i for i,b in enumerate(bars) if b['section'] == 'apex']
        apex_lead = [n['velocity'] for n in notes if n['bar'] in apex and n['role'] in LEAD]
        returning = [n['velocity'] for n in notes if bars[n['bar']]['section'] == 'changed_return' and n['role'] in LEAD]
        return {'arch_sounded_crest_then_return': bool(apex_lead) and bool(returning) and bool(np.mean(apex_lead) > np.mean(returning)),
                'arch_single_apex': len(apex) == 1,
                'arch_return_after_apex': bool(apex) and any(b['section'] == 'changed_return' for b in bars[apex[0] + 1:])}
    checks = {'no_developmental_apex': all(b['section'] != 'apex' for b in bars)}
    if name == 'refrain':
        blocks = [x for i,x in enumerate(labels) if i == 0 or labels[i-1] != x]
        refrains = blocks[:-1:2]
        episodes = blocks[1:-1:2]
        checks['refrain_form'] = (len(refrains) >= 3 and len(episodes) == len(refrains)-1
            and blocks[-1] == 'coda' and all(x == f'refrain-a{i+1}' for i,x in enumerate(refrains))
            and all(x.startswith('episode-') for x in episodes) and len(set(blocks))==len(blocks))
        starts = [labels.index(label) for label in refrains]
        span = labels.count('refrain-a1')
        checks['refrain_sounded_return'] = len(starts) >= 3 and all(labels.count(label) == span for label in refrains) and bool(phrase(0, span)) and all(phrase(i, span) == phrase(0, span) for i in starts)
        def support(start):
            # Bass octave alternation and hand-span cleanup can alter voicing.
            # The return must recover the same pulse grid and harmonic palette.
            ns = [n for n in notes if start <= n['bar'] < start + 2 and n['role'] not in LEAD | SECONDARY]
            return ({round(n['beat'] - start * width, 4) for n in ns},
                    {n['pitch'] % 12 for n in ns}, {n['role'] for n in ns})
        def same_support(left, right):
            onsets_a, palette_a, roles_a = left
            onsets_b, palette_b, roles_b = right
            difference = onsets_a ^ onsets_b
            # Varied returns retain the bass pulse, harmonic palette and
            # gesture family. Each two-bar idea may omit one weak attack or
            # displace it by an eighth; two returns can choose different ones,
            # in addition to the existing one-attack safe exit suppression.
            anchors_a = {beat for beat in onsets_a if abs(beat % width) < .001}
            anchors_b = {beat for beat in onsets_b if abs(beat % width) < .001}
            overlap = 2 * len(onsets_a & onsets_b) / max(1, len(onsets_a) + len(onsets_b))
            bounded_variation = (len(difference) <= 5 and overlap >= .5
                                 and anchors_a == anchors_b and bool(anchors_a)
                                 and all(abs(beat * 2 - round(beat * 2)) < .001 for beat in difference))
            return bool(onsets_a and onsets_b) and palette_a == palette_b and roles_a == roles_b and bounded_variation
        checks['refrain_support_reset'] = len(starts) >= 3 and all(
            same_support(support(starts[1]), support(i)) for i in starts[2:])
        # A return must recover the actual opening support. A mode-native
        # opening can establish its theme over VI or IV before finding tonic.
        # Compare emitted bass too, so changing a label cannot pass this gate.
        opening_bass = {n['pitch'] % 12 for n in notes if n['bar'] == 0 and n['role'] == 'bass'}
        checks['refrain_source_arrivals'] = len(starts) >= 3 and bool(opening_bass) and all(
            (bars[i]['root'], bars[i]['chord']) == (bars[0]['root'], bars[0]['chord'])
            and {n['pitch'] % 12 for n in notes if n['bar'] == i and n['role'] == 'bass'} == opening_bass
            for i in starts[1:])
        checks['refrain_harmonic_reset'] = len(starts) >= 3 and all(
            [(b['root'], b['chord']) for b in bars[i:i+2]] == [(b['root'],b['chord']) for b in bars[:2]] for i in starts)
    elif name == 'ground':
        cycle = {'major': ['I', 'vi', 'IV', 'V7'], 'minor': ['i', 'VI', 'iv', 'V7'],
                 'dorian': ['i', 'ii', 'VII', 'IV'], 'mixolydian': ['I', 'vi', 'IV', 'VII'], 'lydian': ['I', 'II', 'vi', 'I']}[piece.get('mode', 'minor')]
        checks['ground_harmonic_cycle'] = all(b['chord'] == cycle[i % 4] for i,b in enumerate(bars[:-2]))
        last = sum(n['bar'] >= len(bars) - 4 for n in notes)
        middle = max(sum(i <= n['bar'] < i + 4 for n in notes) for i in range(4, len(bars)-4, 4))
        checks['ground_emitted_subtraction'] = last < middle
        registers = [[n['pitch'] for n in notes if n['role'] in ('motif', 'resolution') and lo * len(bars) <= n['bar'] < hi * len(bars)] for lo,hi in ((0, .28), (.4, .76), (.8, 1))]
        checks['ground_emitted_register_trajectory'] = all(registers) and np.mean(registers[1]) > max(np.mean(registers[0]), np.mean(registers[2]))
        checks['ground_sounded_bass_cycle'] = all(any(n['role'] == 'bass' and n['bar'] == i and n['pitch'] % 12 == bar['root'] for n in notes) for i,bar in enumerate(bars))
        def support_count(start):
            return sum(start <= n['bar'] < start + 4 and n['role'] not in LEAD | SECONDARY for n in notes)
        if any(n['role'].startswith('accompaniment') or n['role'] == 'flowing-pulse' for n in notes):
            checks['ground_support_subtraction'] = support_count(len(bars)-4) < max(support_count(i) for i in range(4, len(bars)-4, 4))
    else:
        checks['known_blueprint'] = False
    return {k: bool(v) for k,v in checks.items()}


def structural_metrics(piece):
    bars, notes = piece['bars'], piece['notes']
    width = piece['meter']['numerator'] * 4 / piece['meter']['denominator']
    signatures = []
    for i in range(len(bars)):
        signatures.append(tuple((round(n['beat'] - i * width, 4), n['pitch']) for n in sorted(notes, key=lambda n: n['beat'])
                                if n['bar'] == i and n['role'] == 'motif'))
    blocks = []
    for i, bar in enumerate(bars):
        section = bar.get('blueprint_section', bar['section'])
        if not blocks or blocks[-1]['section'] != section:
            blocks.append({'section': section, 'start_bar': i, 'bars': 0})
        blocks[-1]['bars'] += 1
    for block in blocks:
        ids = range(block['start_bar'], block['start_bar'] + block['bars'])
        ns = [n for n in notes if n['bar'] in ids]
        lead = [n for n in ns if n['role'] == 'motif']
        block.update(note_count=len(ns), support_attacks=sum(n['role'] not in LEAD | SECONDARY for n in ns),
                     lead_register_mean=round(float(np.mean([n['pitch'] for n in lead])), 3) if lead else None,
                     lead_velocity_mean=round(float(np.mean([n['velocity'] for n in lead])), 3) if lead else None)
    return {'support_subtraction_applicable': any(n['role'].startswith('accompaniment') or n['role'] == 'flowing-pulse' for n in notes),
            'support_subtraction_applicability_note': 'Only bass remains when texture suppresses accompaniment; total-note subtraction remains mandatory.',
            'blocks': blocks, 'harmony': [b['chord'] for b in bars],
            'harmonic_changes': sum(a['chord'] != b['chord'] for a, b in zip(bars, bars[1:])),
            'exact_melody_bar_recurrences': [[a, b] for a in range(len(bars)) for b in range(a + 1, len(bars))
                                            if signatures[a] and signatures[a] == signatures[b]],
            'support_roles': dict(Counter(n['role'] for n in notes if n['role'] not in LEAD | SECONDARY)),
            'score_sha256': hashlib.sha256(json.dumps(piece, sort_keys=True, separators=(',', ':')).encode()).hexdigest()}


def main():
    from piano_player.composition import compose
    from piano_player.styles import STYLES
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--seeds', nargs='+', type=int, default=[0, 310, 741])
    parser.add_argument('--bars', type=int, default=48)
    parser.add_argument('--extended', action='store_true', help='Also audit new blueprints at odd lengths and paired control extremes with explicit tonic overrides')
    args = parser.parse_args()
    records = []
    for name in ('developmental_arch', 'refrain', 'ground'):
        for style in STYLES:
            for meter in ('4/4', '3/4', '12/8'):
                for seed in args.seeds:
                    piece = compose(seed, args.bars, style=style, meter=meter, blueprint=name)
                    checks = safety_checks(piece) | blueprint_checks(piece)
                    records.append({'blueprint': name, 'style': style, 'meter': meter, 'seed': seed,
                                    'passed': all(checks.values()), 'checks': checks, 'structure': structural_metrics(piece) if seed == args.seeds[0] and meter == '4/4' else None})
    if args.extended:
        for name in ('refrain', 'ground'):
            for style in STYLES:
                for meter in ('4/4', '3/4', '12/8'):
                    for bars in (17, 48, 49):
                        for seed in args.seeds:
                            for extreme in (0, 1):
                                controls = {key: extreme for key in ('texture', 'touch', 'pace')}
                                piece = compose(seed, bars, style=style, meter=meter, blueprint=name,
                                                tonic=seed % 12, coherence=extreme, customization=controls)
                                checks = safety_checks(piece) | blueprint_checks(piece)
                                records.append({'blueprint': name, 'style': style, 'meter': meter, 'seed': seed,
                                                'bars': bars, 'tonic': seed % 12, 'controls': extreme,
                                                'passed': all(checks.values()), 'checks': checks})
    failures = [{k: r[k] for k in ('blueprint', 'style', 'meter', 'seed', 'bars', 'controls') if k in r}
                | {'failed': [k for k,v in r['checks'].items() if not v]} for r in records if not r['passed']]
    summary = {name: {'cases': sum(r['blueprint'] == name for r in records),
                      'passed': sum(r['blueprint'] == name and r['passed'] for r in records)}
               for name in ('developmental_arch', 'refrain', 'ground')}
    report = {'passed': all(r['passed'] for r in records), 'cases': len(records), 'summary': summary,
              'parameters': {'seeds': args.seeds, 'bars': args.bars, 'extended': args.extended},
              'interpretation': 'Score evidence only; artistic improvement requires blinded listening. The documented legacy alternate-meter migration only shortens overlapping support key durations; all other musical fields remain unchanged.',
              'foreground_proxy': 'Mean motif MIDI velocity is at least mean support velocity in each active bar; this is not an audibility guarantee.',
              'conditional_check': 'Ground support subtraction applies only when accompaniment or flowing-pulse layers are emitted; total-note subtraction and register trajectory always apply.',
              'failures': failures, 'representative_scores': [r for r in records if r.get('structure')]}
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ('passed', 'cases', 'summary', 'failures')}, indent=2))
    raise SystemExit(0 if report['passed'] else 1)


if __name__ == '__main__':
    main()
