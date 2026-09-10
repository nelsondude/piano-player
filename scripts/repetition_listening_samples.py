"""Render revised counterparts of saved baselines and matched Noire excerpts.

Baseline scores must already exist in renders/repetition/before. This script
never regenerates them with the revised composer. Audio remains private.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import soundfile as sf

from piano_player.composition import compose
from piano_player.render import Renderer, DEFAULT_STATE
from piano_player.validate import validate
from scripts.audit_repetition import measure


def main():
    root = Path('renders/repetition')
    after = root / 'after'
    after.mkdir(parents=True, exist_ok=True)
    state_before = hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest()
    saved_state = json.loads((root / 'state-baseline.json').read_text())['sha256']
    assert saved_state == state_before, 'Noire state changed since the baseline'
    renderer = Renderer()
    records = []
    for path in sorted((root / 'before').glob('*.json')):
        if path.name.endswith('.report.json'):
            continue
        original = json.loads(path.read_text())
        meter = original['meter']
        revised = compose(original['seed'], len(original['bars']),
                          style=original['character'], blueprint=original['blueprint'],
                          meter=f"{meter['numerator']}/{meter['denominator']}",
                          coherence=original['coherence'], customization=original['customization'])
        stem = after / path.stem
        stem.with_suffix('.json').write_text(json.dumps(revised, indent=2))
        provenance = renderer.render(revised, stem.with_suffix('.wav'))
        report = validate(revised, stem.with_suffix('.wav'))
        report['render'] = provenance
        stem.with_suffix('.report.json').write_text(json.dumps(report, indent=2))
        assert report['passed'], (path.stem, report['checks'])
        # Include the approach and release, not only the busy center. Both
        # versions retain the same bar allocation, so boundaries are matched.
        development = [i for i,b in enumerate(original['bars']) if b['section'] == 'development']
        first, last = max(0, development[0] - 2), min(len(original['bars']) - 1, development[-1] + 3)
        excerpts = {}
        for name, piece, wav in [('before', original, path.with_suffix('.wav')),
                                 ('after', revised, stem.with_suffix('.wav'))]:
            audio, sr = sf.read(wav, dtype='float32', always_2d=True)
            start, end = piece['bars'][first]['start'], piece['bars'][last]['end']
            clip = audio[round(start*sr):round(end*sr)].copy()
            fade = min(round(.03 * sr), len(clip) // 2)
            clip[:fade] *= np.linspace(0, 1, fade)[:, None]
            clip[-fade:] *= np.linspace(1, 0, fade)[:, None]
            destination = root / name / f'{path.stem}-development.wav'
            sf.write(destination, clip, sr, subtype='FLOAT')
            excerpts[name] = dict(path=str(destination), start_seconds=start, end_seconds=end,
                                  rms=float(np.sqrt(np.mean(clip**2))))
        records.append(dict(name=path.stem, before=measure(original), after=measure(revised),
                            before_score_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                            after_score_sha256=hashlib.sha256(stem.with_suffix('.json').read_bytes()).hexdigest(),
                            audio=report['audio'], checks=report['checks'], excerpts=excerpts))
        print(path.stem, 'PASS', flush=True)
    assert hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest() == state_before
    Path('docs/audit/repetition-listening.json').write_text(json.dumps(
        dict(state_sha256=state_before, loudness='Original expressive dynamics, no normalization',
             records=records), indent=2) + '\n')


if __name__ == '__main__':
    main()
