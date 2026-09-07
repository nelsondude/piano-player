"""Measure reference excerpts and generated audio with the same transparent features.

These are acoustic measurements, not listening reviews or full-song form analyses.
No reference notes/melodies are imported into composition.
"""
import argparse,json,subprocess,urllib.request
from pathlib import Path
import numpy as np
import librosa

SELECTION={'una-mattina':1440762058,'icarus':1771634886,'breathtaker':1711648947,'autumn-days':1837729612,'space':1847485518,'divenire':1452504877,'no6-sol':1876833928,'idea-15':1698924085,'arrival':1361734298,'butterflies':1544555656,'experience':1696817959,'melting':1779763620,'fireflies':1579486965,'breathing':1826476897}
ROOT=Path('.local/reference-audio')


def features(path):
    # ffmpeg provides consistent decoding across AAC/WAV sources.
    raw=subprocess.run(['ffmpeg','-v','error','-i',str(path),'-ac','1','-ar','22050','-f','f32le','pipe:1'],capture_output=True,check=True).stdout
    y=np.frombuffer(raw,dtype=np.float32)
    sr=22050; hop=256
    env=librosa.onset.onset_strength(y=y,sr=sr,hop_length=hop)
    times=librosa.onset.onset_detect(onset_envelope=env,sr=sr,hop_length=hop,units='time',delta=.08,wait=3)
    # Give competing beat hypotheses; never equate a single autocorrelation peak
    # with perceived quarter-note tempo (half/double-time ambiguity).
    ac=librosa.autocorrelate(env,max_size=round(sr/hop*2.0))
    candidates=[]
    for i in range(1,len(ac)-1):
        bpm=60*sr/(hop*i)
        if 45<=bpm<=200 and ac[i]>ac[i-1] and ac[i]>=ac[i+1]:
            candidates.append((float(ac[i]),float(bpm)))
    candidates=sorted(candidates,reverse=True)[:5]
    strongest=max((v for v,_ in candidates),default=1)
    rms=librosa.feature.rms(y=y,frame_length=2048,hop_length=hop)[0]
    db=20*np.log10(np.maximum(rms,1e-8))
    active=db>np.max(db)-35
    intervals=np.diff(times)
    windows=[]
    for start in np.arange(0,len(y)/sr,10):
        block=y[int(start*sr):int((start+10)*sr)]
        onset_count=int(np.sum((times>=start)&(times<start+10)))
        windows.append({'start':float(start),'rms':float(np.sqrt(np.mean(block**2))),
                        'onsets_per_second':onset_count/(len(block)/sr)})
    return {'duration':len(y)/sr,'detected_onsets':len(times),'onsets_per_second':len(times)/(len(y)/sr),
            'median_onset_interval':float(np.median(intervals)) if len(intervals) else None,
            'onset_interval_p10':float(np.percentile(intervals,10)) if len(intervals) else None,
            'onset_interval_p90':float(np.percentile(intervals,90)) if len(intervals) else None,
            'onset_interval_cv':float(np.std(intervals)/np.mean(intervals)) if len(intervals) else None,
            'pulse_candidates':[{'bpm':b,'relative_strength':v/strongest} for v,b in candidates],
            'rms_dynamic_spread_db':float(np.percentile(db[active],90)-np.percentile(db[active],10)),
            'windows':windows}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--generated',nargs='*');args=parser.parse_args()
    if args.generated:
        result={str(p):features(p) for p in args.generated}
        print(json.dumps(result,indent=2));return
    evidence=[]
    for slug,track_id in SELECTION.items():
        catalog=json.loads((ROOT/f'{slug}.catalog.json').read_text())
        selected=next(x for x in catalog['results'] if x['trackId']==track_id)
        path=ROOT/f'{slug}.m4a'
        if not path.exists():
            urllib.request.urlretrieve(selected['previewUrl'],path)
        measured=features(path)
        record={'id':slug,'track_id':track_id,'title':selected['trackName'],'artist':selected['artistName'],
                'album':selected['collectionName'],'full_track_seconds':selected['trackTimeMillis']/1000,
                'source_url':selected['trackViewUrl'],'scope':'store preview excerpt, not whole recording',
                'measurements':measured}
        evidence.append(record)
        Path('docs/audit/reference-excerpts.json').write_text(json.dumps(evidence,indent=2))
        print(slug,round(measured['duration'],1),round(measured['onsets_per_second'],2),
              [(round(x['bpm']),round(x['relative_strength'],2)) for x in measured['pulse_candidates']],flush=True)
if __name__=='__main__':main()
