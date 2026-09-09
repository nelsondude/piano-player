"""Measure current performed clocks and velocities; never infer tempo from note density."""
import hashlib
import json
from pathlib import Path

import numpy as np
import soundfile as sf

from piano_player.composition import compose
from piano_player.styles import STYLES
from piano_player.blueprints import BLUEPRINTS


def measure(piece):
    width = piece['meter']['numerator'] * 4 // piece['meter']['denominator']
    tempos = np.array([t['bpm'] for t in piece['tempo_map']])
    clock = np.r_[0., np.cumsum(60 / tempos)]
    # Check the emitted clock against note grids, independently of stored bar labels.
    error = max(abs(n['grid_time'] - np.interp(n['beat'], np.arange(len(clock)), clock))
                for n in piece['notes'])
    assert error < .0001, error
    groups = {}
    for i, bar in enumerate(piece['bars']):
        groups.setdefault(bar['phrase'], []).append(i)
    endings = []
    for ids in groups.values():
        if piece['bars'][ids[0]]['section'] == 'coda':
            continue
        span = tempos[ids[0]*width:(ids[-1]+1)*width]
        endings.append(100 * (1 - span[-1] / max(span)))
    lead = [n['velocity'] for n in piece['notes'] if n['role'] == 'motif']
    bar_bpm = [width * 60 / (b['end'] - b['start']) for b in piece['bars']]
    return dict(median_phrase_end_slowdown_percent=float(np.median(endings)),
                phrase_end_slowdown_p10_p90_percent=np.percentile(endings, [10,90]).tolist(),
                bar_tempo_p10_p90_ratio=float(np.percentile(bar_bpm,90)/np.percentile(bar_bpm,10)),
                lead_velocity_p10_p90=np.percentile(lead,[10,90]).tolist(),
                max_note_grid_error_seconds=float(error))


def main():
    rows = []
    for seed in (41, 2102, 2401):
        for blueprint in BLUEPRINTS:
            for style in STYLES:
                for meter in ('4/4', '3/4', '12/8'):
                    p = compose(seed, style=style, meter=meter, blueprint=blueprint)
                    rows.append(dict(seed=seed, blueprint=blueprint, style=style, meter=meter, **measure(p)))
    audio_rows = []
    for path in sorted(Path('renders/expression').glob('*/*/piece-2401.json')):
        p = json.loads(path.read_text())
        style = p['character']
        meter = f"{p['meter']['numerator']}/{p['meter']['denominator']}"
        current = compose(2401, style=style, meter=meter, blueprint='developmental_arch')
        assert p == current
        assert p['tempo_map'] == current['tempo_map']
        assert measure(p) == measure(current)
        wav = path.with_suffix('.wav')
        report = json.loads(path.with_suffix('.report.json').read_text())
        assert report['passed']
        sha = hashlib.sha256(wav.read_bytes()).hexdigest()
        assert sha == report['audio']['sha256']
        audio, sr = sf.read(wav, always_2d=True)
        assert np.max(np.abs(audio)) < .999
        levels = {}
        for section in {b['section'] for b in p['bars']}:
            blocks = [audio[round(b['start']*sr):round(b['end']*sr)] for b in p['bars'] if b['section']==section]
            samples = np.concatenate(blocks)
            levels[section] = float(10*np.log10(max(1e-12,np.mean(samples**2))))
        assert levels['question'] > -70
        audio_rows.append(dict(style=style, meter=meter, path=str(wav), sha256=sha,
                               render=report['render'], section_rms_db=levels,
                               climax_above_opening_db=levels['apex']-levels['question'], **measure(p)))
    assert len(audio_rows) == 6
    refs = json.loads(Path('docs/audit/reverie-reference-comparison.json').read_text())['sources'][:2]
    references = []
    for ref in refs:
        assert hashlib.sha256(Path(ref['path']).read_bytes()).hexdigest() == ref['sha256']
        references.append(dict(title=ref['title'], source_url=ref['source_url'], sha256=ref['sha256'],
                               prior_active_rms_spread_db=ref['measurements']['rms_dynamic_spread_db'],
                               tempo_measurement='Unavailable: no verified score-aligned beat annotations.'))
    result = dict(scope='162 current scores; six fresh full Noire renders; clocks and expression metrics verified against current generation and saved WAV hashes. '
                  'Slowdown compares final quarter-note interval BPM to phrase maximum, excluding coda. '
                  'Bar tempo is the harmonic mean over each bar. Velocity is MIDI, not dB. '
                  'Audio RMS includes density, register, pedal and instrument response; it does not isolate touch. '
                  'Reference RMS values are prior measurements with source hashes rechecked, not new beat tracking.',
                  scores=rows, audio=audio_rows, references=references)
    Path('docs/audit/expression.json').write_text(json.dumps(result, indent=2)+'\n')
    for style in STYLES:
        for meter in ('4/4','3/4','12/8'):
            group = [r for r in rows if r['style']==style and r['meter']==meter]
            print(style, meter, 'median end slowdown', round(float(np.median([r['median_phrase_end_slowdown_percent'] for r in group])),2),
                  'bar p90/p10', round(float(np.median([r['bar_tempo_p10_p90_ratio'] for r in group])),3))
    print('Audio climax/opening dB:', [(r['style'],round(r['climax_above_opening_db'],2)) for r in audio_rows])
    print('Reference RMS spreads:', [(r['title'],round(r['prior_active_rms_spread_db'],2)) for r in references])


if __name__ == '__main__':
    main()
