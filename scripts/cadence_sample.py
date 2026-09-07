"""Keep the musical arrival in the audition, rather than cutting at the peak."""
import json
from pathlib import Path
import numpy as np
import soundfile as sf

stem=Path('renders/styles/driving/piece-310')
piece=json.loads(stem.with_suffix('.json').read_text())
audio,sr=sf.read(stem.with_suffix('.wav'),dtype='float32',always_2d=True)
start=next(b['start'] for b in piece['bars'] if b['section']=='development')
end=max(b['end'] for b in piece['bars'] if b['section']=='release')
clip=audio[round(start*sr):round(end*sr)]
assert len(clip)>30*sr and np.isfinite(clip).all() and 1e-5<float(np.sqrt(np.mean(clip**2))) and np.max(np.abs(clip))<.999
out=Path('renders/listening/driving-development-and-arrival.wav')
out.parent.mkdir(parents=True,exist_ok=True)
sf.write(out,clip,sr,subtype='FLOAT')
print({'path':str(out),'seconds':len(clip)/sr,'local_arrivals':[round(b['start']-start,2) for b in piece['bars'] if b['cadence']=='local-tonic'],'final_arrival':round(next(b['start'] for b in piece['bars'] if b['section']=='release')-start,2)})
