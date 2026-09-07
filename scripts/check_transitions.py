"""Inspect a real rendered transition and save it for listening."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import soundfile as sf
from piano_player.playback import join_tail

first,second=map(Path,sys.argv[1:3])
a,sr=sf.read(first,dtype='float32',always_2d=True)
b,sr2=sf.read(second,dtype='float32',always_2d=True)
assert sr==sr2
n=8*sr
joined=join_tail(a[-n:],b)
excerpt=np.concatenate([a[-n-12*sr:-n],joined[:20*sr]])
out=first.parent/'transition.wav'
sf.write(out,excerpt,sr,subtype='FLOAT')
report={'seconds':len(excerpt)/sr,'peak':float(np.max(np.abs(excerpt))),
        'boundary_sample_delta':float(np.max(np.abs(excerpt[12*sr]-excerpt[12*sr-1]))),
        'rms_per_second':[float(np.sqrt(np.mean(x*x))) for x in np.array_split(excerpt,32)]}
assert report['peak']<.999
assert max(report['rms_per_second'][10:15])>1e-5
out.with_suffix('.report.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
