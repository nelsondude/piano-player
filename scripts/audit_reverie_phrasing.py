"""Audit audible section contrast and phrase rubato across existing final renders.

Read-only with respect to composition and audio. No perceptual similarity claim.
"""
import json
from pathlib import Path
import numpy as np
import soundfile as sf


def inspect(score_path):
    piece = json.loads(score_path.read_text())
    audio, sr = sf.read(score_path.with_suffix('.wav'), always_2d=True, dtype='float32')
    sections = {}
    for bar in piece['bars']:
        block = audio[round(bar['start']*sr):round(bar['end']*sr)]
        sections.setdefault(bar['section'], []).append(float(np.mean(block.astype('float64')**2)))
    levels = {name: float(10*np.log10(max(np.mean(values),1e-12))) for name,values in sections.items()}
    width = piece['meter']['numerator'] * 4 // piece['meter']['denominator']
    tempos = np.array([t['bpm'] for t in piece['tempo_map']])
    releases = [e['time'] for e in piece['pedals'] if e['value']==0]
    breaths=[]
    for i,bar in enumerate(piece['bars']):
        if i % 2 == 1 and piece['bars'][i-1]['phrase']==bar['phrase']:
            span=tempos[(i-1)*width:(i+1)*width]
            breaths.append(float(span[-1]/max(span)))
    return dict(seed=piece['seed'],meter=piece['meter'],
                section_rms_db=levels,
                climax_above_opening_db=levels['apex']-levels['question'],
                climax_above_return_db=levels['apex']-levels['changed_return'],
                phrase_last_pulse_to_peak_tempo_ratio=breaths,
                max_pedal_release_gap_seconds=float(max(np.diff([0]+releases))),
                max_bar_seconds=max(b['end']-b['start'] for b in piece['bars']))


def main():
    paths=sorted(Path('renders/reverie').glob('*/piece-*.json'))
    rows=[inspect(p) for p in paths if '.report.' not in p.name]
    assert len(rows)==30
    result=dict(scope='Actual RMS over written score sections, not peak normalization. '
                      'This verifies audible contrast and notated-clock breathing; it does not grade emotional quality.',
                renders=rows)
    Path('docs/audit/reverie-phrasing.json').write_text(json.dumps(result,indent=2))
    for meter in (3,4,12):
        group=[r for r in rows if r['meter']['numerator']==meter]
        for field in ('climax_above_opening_db','climax_above_return_db'):
            print(meter,field,round(min(r[field] for r in group),2),round(max(r[field] for r in group),2))
    print('Phrase cadence tempo ratios',min(v for r in rows for v in r['phrase_last_pulse_to_peak_tempo_ratio']),
          max(v for r in rows for v in r['phrase_last_pulse_to_peak_tempo_ratio']))


if __name__=='__main__':main()
