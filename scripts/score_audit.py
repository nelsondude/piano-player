"""Score evidence for musical range; not a substitute for listening."""
import json
from pathlib import Path
import numpy as np
from piano_player.styles import STYLES

records = []
for style in STYLES:
    path = Path('renders/styles') / style / 'piece-310.json'
    piece = json.loads(path.read_text())
    sections = []
    for arc in piece['story']['arc']:
        name = arc['section']
        bar_ids = [i for i,b in enumerate(piece['bars']) if b['section'] == name]
        notes = [n for n in piece['notes'] if n['bar'] in bar_ids]
        lead = [n for n in notes if n['role'] == 'motif']
        bars = [piece['bars'][i] for i in bar_ids]
        duration = bars[-1]['end'] - bars[0]['start']
        gaps = np.diff([n['start'] for n in lead])
        sections.append({'section':name,'seconds':duration,
                         'notes_per_second':len(notes)/duration,
                         'lead_notes':len(lead),
                         'mean_lead_velocity':float(np.mean([n['velocity'] for n in lead])) if lead else None,
                         'max_lead_onset_gap':float(max(gaps)) if len(gaps) else None,
                         'register': [min(n['pitch'] for n in notes),max(n['pitch'] for n in notes)] if notes else None,
                         'chords':[b['chord'] for b in bars]})
    records.append({'style':style,'seed':piece['seed'],'sections':sections})
Path('docs/audit/score-range.json').write_text(json.dumps(records,indent=2))
print(json.dumps(records,indent=2))
