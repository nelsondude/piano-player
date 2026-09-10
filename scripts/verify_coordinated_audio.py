"""Render archived feedback comparisons and all character/form combinations in Noire."""
import hashlib
import json
from pathlib import Path

import pedalboard.midi_utils  # Resolve before Kontakt starts worker threads.
from piano_player.composition import compose
from piano_player.render import Renderer, DEFAULT_STATE
from piano_player.styles import STYLES
from piano_player.validate import validate
from scripts.audit_voicing import support_clashes


def main():
    root = Path('renders/coordinated')
    root.mkdir(parents=True, exist_ok=True)
    cases = []
    for ref in ('29f1d38f6915630618bac75b', '3b68984f34aafcdb75709209'):
        original = json.loads((root / f'{ref}-before.json').read_text())
        meter = original['meter']
        revised = compose(original['seed'], len(original['bars']),
                          style=original['character'], blueprint=original['blueprint'],
                          meter=f"{meter['numerator']}/{meter['denominator']}",
                          mode=original['mode'], tonic=original['tonic'],
                          coherence=original['coherence'], customization=original['customization'])
        cases.extend([(f'{ref}-before', original, False), (f'{ref}-after', revised, True)])
    for i, style in enumerate(STYLES):
        for j, form in enumerate(('developmental_arch', 'refrain', 'ground')):
            k = i * 3 + j
            amount = (0., .5, 1.)[i % 3]
            piece = compose(5100 + k, (16, 48, 49, 96)[k % 4], style=style,
                            blueprint=form, meter=('4/4', '3/4', '12/8')[(i+j) % 3],
                            mode=('minor', 'major', 'dorian', 'mixolydian')[k % 4],
                            tonic=(k * 5) % 12, coherence=amount,
                            customization={key: amount for key in ('pace', 'texture', 'touch', 'expression')})
            cases.append((f'{style}-{form}', piece, True))
    state_hash = hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest()
    renderer = Renderer()
    records = []
    for name, piece, revised in cases:
        score_path = root / f'{name}.json'
        score_path.write_text(json.dumps(piece, indent=2))
        provenance = renderer.render(piece, root / f'{name}.wav')
        report = validate(piece, root / f'{name}.wav')
        clashes = len(support_clashes(piece))
        records.append(dict(name=name, revised=revised, bars=len(piece['bars']),
                            character=piece['character'], blueprint=piece['blueprint'],
                            mode=piece['mode'], meter=piece['meter'],
                            score_sha256=hashlib.sha256(score_path.read_bytes()).hexdigest(),
                            support_semitone_clashes=clashes, render=provenance, **report))
        Path('docs/audit/coordinated-audio.json').write_text(json.dumps(
            dict(state_sha256=state_hash, records=records), indent=2) + '\n')
        print(name, 'PASS' if report['passed'] else report['checks'], 'clashes', clashes, flush=True)
        assert report['passed'], name
        if revised:
            assert clashes == 0, name
    assert hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest() == state_hash


if __name__ == '__main__':
    main()
