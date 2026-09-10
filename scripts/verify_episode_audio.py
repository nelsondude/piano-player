"""Compare PP358's archive, changed form alone, and the final episode arc."""
import importlib.util
import json
import sys
from pathlib import Path
from unittest.mock import patch
from scripts.verify_harmonic_audio import regenerate, main as render_cases


def main():
    root=Path('renders/episode-arcs')
    original=json.loads((root/'358-before.json').read_text())
    # This private snapshot preserves the actual starting implementation.
    # The control changes form only, using the previous harmonic planner.
    path=root/'baseline-engine/piano_player/harmony.py'
    spec=importlib.util.spec_from_file_location('piano_player._episode_baseline',path)
    baseline=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=baseline
    spec.loader.exec_module(baseline)
    with patch('piano_player.composition.plan_harmony',baseline.plan_harmony):
        shorter=regenerate(original)
    revised=regenerate(original)
    render_cases(root,[('358-before',original,False),('358-form-only',shorter,True),('358-after',revised,True)])

if __name__=='__main__':
    main()
