"""Full owned-plugin renders and exact baseline comparisons for phrase variety."""
import argparse
import hashlib
import json
from pathlib import Path

from piano_player.composition import compose
from piano_player.render import Renderer, export_midi
from piano_player.validate import validate
from scripts.audit_voicing import support_clashes
from scripts.audit_coordinated_variation import audit_piece as familiarity_audit


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--checkpoint', action='store_true')
    parser.add_argument('--count', type=int, default=10)
    parser.add_argument('--current-score', type=Path)
    args = parser.parse_args()
    root = Path('renders/phrase-variety')
    dest = root / ('current-settings' if args.current_score else 'checkpoint' if args.checkpoint else 'final')
    dest.mkdir(parents=True, exist_ok=True)
    jobs = []
    styles = ('spacious','lyrical','flowing','driving','unfolding','reverie')
    if args.current_score:
        before = json.loads(args.current_score.read_text())
        jobs.append(('current-before',before))
        current_meter = f"{before['meter']['numerator']}/{before['meter']['denominator']}"
        for offset in range(6):
            meter = current_meter if offset == 0 else ('4/4','3/4','12/8')[offset % 3]
            jobs.append((f'current-after-{offset}',compose(before['seed']+offset,len(before['bars']),
                tonic=before['tonic'],style=before['character'],mode=before.get('mode'),
                blueprint=before['blueprint'],coherence=before['coherence'],
                customization=before['customization'],meter=meter)))
    elif args.checkpoint:
        for style in ('spacious','flowing','driving'):
            before = json.loads((root/'before'/f'{style}-4-4.json').read_text())
            jobs += [(f'{style}-before',before), (f'{style}-after',compose(before['seed'],48,style=style,mode='auto'))]
    else:
        for i, style in enumerate(styles):
            for offset in range(args.count):
                meter = ('4/4','3/4','12/8')[offset % 3]
                blueprint = ('developmental_arch','refrain','ground')[offset // 3 % 3]
                jobs.append((f'{style}-{offset}', compose(9200+i+offset*6,48,style=style,
                    meter=meter, blueprint=blueprint, mode=('minor','major','dorian','mixolydian')[offset % 4],
                    coherence=(0,.7,1)[offset % 3], customization={'texture':(0,.5,1)[offset//3%3]})))
        # Preserve paired exact seeds/meters/modes alongside the broader gate.
        for path in sorted((root/'before').glob('*.json')):
            before = json.loads(path.read_text())
            meter = f"{before['meter']['numerator']}/{before['meter']['denominator']}"
            jobs += [(f'{path.stem}-before', before), (f'{path.stem}-after',
                compose(before['seed'],48,style=before['character'],meter=meter,mode='auto'))]
    renderer = Renderer()
    records = []
    for name, piece in jobs:
        path = dest / f'{name}.wav'
        path.with_suffix('.json').write_text(json.dumps(piece))
        export_midi(piece, path.with_suffix('.mid'))
        provenance = renderer.render(piece,path)
        report = validate(piece,path)
        report['render'] = provenance
        path.with_suffix('.report.json').write_text(json.dumps(report,indent=2))
        records.append(dict(name=name,path=str(path),passed=report['passed'],checks=report['checks'],
            peak=report['audio']['peak'],seconds=report['audio']['seconds'],
            score_sha256=hashlib.sha256(json.dumps(piece,sort_keys=True).encode()).hexdigest(),
            state_sha256=provenance['state_sha256'],audio_sha256=report['audio']['sha256'],
            support_clashes=len(support_clashes(piece)),familiarity_failures=familiarity_audit(piece)['failures']))
        (dest/'audit.json').write_text(json.dumps(records,indent=2))
        print(name,report['passed'],round(report['audio']['peak'],3),flush=True)
        if not report['passed'] or records[-1]['support_clashes'] or records[-1]['familiarity_failures']:
            raise RuntimeError(records[-1])
    if not args.checkpoint:
        Path('docs/audit/phrase-pattern-current-audio.json' if args.current_score else 'docs/audit/phrase-pattern-audio.json').write_text(json.dumps(records,indent=2))
    print(f'{len(records)} full plugin renders passed.',flush=True)


if __name__ == '__main__':
    main()
