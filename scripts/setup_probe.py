from pathlib import Path
import pedalboard
p=pedalboard.load_plugin('/Library/Audio/Plug-Ins/VST3/Kontakt 8.vst3')
print('Opening Kontakt editor',flush=True)
p.show_editor()
Path('.local').mkdir(exist_ok=True)
Path('.local/noire.state').write_bytes(p.raw_state)
print('Saved state',len(p.raw_state),flush=True)
