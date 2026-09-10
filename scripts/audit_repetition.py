"""Descriptive recurrence audit; these measurements do not score musical quality.

Run with uv run python -m scripts.audit_repetition. Reads archived scores without
modifying them and compares a fixed fresh matrix. No instrument is loaded.
"""
from collections import Counter
import argparse
import json
from pathlib import Path

from piano_player.composition import compose
from piano_player.styles import STYLES


def measure(piece):
    meter = piece['meter']
    meter = f"{meter['numerator']}/{meter['denominator']}" if isinstance(meter, dict) else meter
    width = {'4/4': 4, '3/4': 3, '12/8': 6}[meter]
    groups = []
    for i, bar in enumerate(piece['bars']):
        if not groups or bar['phrase'] != piece['bars'][groups[-1][0]]['phrase']:
            groups.append([])
        groups[-1].append(i)

    def signatures(ids):
        notes = sorted((n for n in piece['notes'] if n['bar'] in ids and n['role'] == 'motif'),
                       key=lambda n: (n['beat'], n['pitch']))
        if not notes:
            return (), (), ()
        rhythm = tuple(round(n['beat'] - ids[0] * width, 4) for n in notes)
        pitches = tuple(n['pitch'] for n in notes)
        shape = tuple(p - pitches[0] for p in pitches)
        return (len(ids), rhythm, pitches), (len(ids), rhythm, shape), (len(ids), rhythm)

    phrases = []
    for ids in groups:
        exact, shape, rhythm = signatures(ids)
        if exact:
            phrases.append((exact, shape, rhythm))
    dev = [i for i, b in enumerate(piece['bars']) if b['section'] == 'development']
    # Only consecutive complete four-bar spans; excludes the cadential tail.
    spans = [dev[i:i+4] for i in range(0, len(dev)-3, 4)]
    spans = [s for s in spans if s[-1] - s[0] == 3]
    sigs = [signatures(s) for s in spans]
    pairs = list(zip(sigs, sigs[1:]))
    return dict(character=piece['character'], blueprint=piece['blueprint'], seed=piece['seed'],
                meter=meter, bars=len(piece['bars']), coherence=piece['coherence'],
                phrases=len(phrases), duplicate_exact_phrases=len(phrases)-len({s[0] for s in phrases}),
                duplicate_transposed_phrases=len(phrases)-len({s[1] for s in phrases}),
                duplicate_rhythms=len(phrases)-len({s[2] for s in phrases}),
                development_pairs=len(pairs),
                development_same_pitches=sum(bool(a[0]) and a[0] == b[0] for a,b in pairs),
                development_same_shape=sum(bool(a[1]) and a[1] == b[1] for a,b in pairs),
                development_same_rhythm=sum(bool(a[2]) and a[2] == b[2] for a,b in pairs))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('docs/audit/repetition-current.json'))
    args = parser.parse_args()
    fresh = [measure(compose(seed, bars=48, style=style, blueprint=blueprint, meter=meter))
             for style in STYLES for blueprint in ('developmental_arch', 'refrain', 'ground')
             for meter in ('4/4', '3/4', '12/8') for seed in (41, 310, 2401)]
    control = [measure(compose(41, bars=48, style=style, coherence=c))
               for style in STYLES for c in (0., .7, 1.)]
    archives = []
    skipped = []
    root = Path.home() / 'Library/Application Support/Piano Player/Pieces'
    for path in sorted(root.glob('*.json')):
        data = json.loads(path.read_text())
        if isinstance(data, dict) and 'piece' in data:
            if not {'meter', 'bars', 'blueprint', 'coherence'} <= data['piece'].keys():
                skipped.append(dict(id=path.stem, reason='Missing score structure needed for phrase comparison'))
                continue
            archives.append(dict(id=path.stem, **measure(data['piece'])))
    summary = {}
    for name, rows in [('fresh', fresh), ('archived', archives)]:
        summary[name] = {}
        for bp in ('developmental_arch', 'refrain', 'ground'):
            selected = [r for r in rows if r['blueprint'] == bp]
            counts = Counter()
            for row in selected:
                counts.update({k:v for k,v in row.items() if k.startswith(('duplicate_', 'development_')) or k == 'phrases'})
            summary[name][bp] = dict(pieces=len(selected), **counts)
    output = dict(method='Exact nominal onsets and pitches; transposed shape subtracts first pitch. '
                  'Includes phrase length, excludes silent phrases. Ignores dynamics, articulation, '
                  'pedal, accompaniment and expressive timing; not a boredom score. Archives are '
                  'an availability sample, not a preference-labelled sample.',
                  summary=summary, fresh=fresh, coherence_comparison=control, archived=archives,
                  skipped_archives=skipped)
    path = args.output
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(output, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
