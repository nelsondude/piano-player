"""Extract inspectable opening/build/return excerpts from real Noire renders."""
import json
from pathlib import Path
import numpy as np
import soundfile as sf
from piano_player.styles import STYLES

out = Path('renders/listening')
out.mkdir(parents=True, exist_ok=True)
manifest = []
for style in STYLES:
    stem = Path('renders/styles') / style / 'piece-310'
    piece = json.loads(stem.with_suffix('.json').read_text())
    audio, sr = sf.read(stem.with_suffix('.wav'), dtype='float32', always_2d=True)
    for name, section in [('opening','question'), ('build','development'), ('return','changed_return')]:
        bars = [b for b in piece['bars'] if b['section'] == section]
        start = bars[0]['start']
        if name == 'build':
            start = max(start, bars[-1]['end'] - 30)
        end = min(len(audio)/sr, start+30)
        block = audio[round(start*sr):round(end*sr)].copy()
        fade = min(round(.03*sr), len(block)//2)
        block[:fade] *= np.linspace(0,1,fade)[:,None]
        block[-fade:] *= np.linspace(1,0,fade)[:,None]
        path = out / f'{style}-{name}.wav'
        sf.write(path, block, sr, subtype='FLOAT')
        peak = float(np.max(np.abs(block)))
        rms = float(np.sqrt(np.mean(block**2)))
        assert len(block) > 10*sr and 1e-5 < rms and peak < .999
        manifest.append({'style':style,'section':name,'source':str(stem.with_suffix('.wav')),
                         'start':start,'end':end,'path':str(path),'peak':peak,'rms':rms})
(out/'manifest.json').write_text(json.dumps(manifest,indent=2))
print(f'{len(manifest)} excerpts created and checked; no loudness normalization applied.')
