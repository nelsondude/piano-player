from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from piano_player.render import Renderer
import soundfile as sf
import numpy as np
notes=[]
for i,(pitch,vel) in enumerate([(48,42),(60,52),(63,62),(67,72),(72,80),(67,65),(62,55),(60,42)]):
    notes.append(dict(pitch=pitch,velocity=vel,start=i*1.25,duration=1.1))
piece=dict(notes=notes,pedals=[dict(time=0,value=0),dict(time=.1,value=127),dict(time=4.8,value=0),dict(time=5.1,value=127),dict(time=10,value=0)],duration=12)
r=Renderer()
print('State loaded. Rendering.',flush=True)
print(r.render(piece,'renders/probe.wav'),flush=True)
a,sr=sf.read('renders/probe.wav')
print(dict(seconds=len(a)/sr,peak=float(np.max(np.abs(a))),rms=float(np.sqrt(np.mean(a*a)))),flush=True)
