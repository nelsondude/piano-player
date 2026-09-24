"""Optional subsets for the desktop's per-piece Auto controls."""

import random

from .blueprints import BLUEPRINTS
from .foreground import ARP_SHAPES, CHORD_SHAPE_LABELS
from .meter import METERS
from .styles import STYLES
from .tonality import SCALES

OPTIONS = {
    'style': tuple(STYLES),
    'mode': tuple(SCALES),
    'blueprint': tuple(BLUEPRINTS),
    'meter': tuple(METERS),
    'right_hand': ('melody', 'arpeggios', 'chords', 'pedal'),
    'arpeggio_shape': tuple(ARP_SHAPES),
    'chord_shape': tuple(key for key in CHORD_SHAPE_LABELS if key != 'auto'),
    'expression': ('0', '0.5', '1'),
}
DEFAULTS = {key: values for key, values in OPTIONS.items()}
DEFAULTS['blueprint'] = ('developmental_arch', 'refrain')


def normalize(value):
    if value is None:
        return {}
    if not isinstance(value, dict) or set(value) - OPTIONS.keys():
        raise ValueError('Unknown Auto control')
    result = {}
    for key, selected in value.items():
        if (not isinstance(selected, (list, tuple)) or not selected or
                any(not isinstance(item, str) or item not in OPTIONS[key] for item in selected) or
                len(set(selected)) != len(selected)):
            raise ValueError(f'Invalid Auto choices for {key}')
        result[key] = tuple(item for item in OPTIONS[key] if item in selected)
    return result


def choose(key, preference, options, seed):
    """Keep established Auto behavior unless the user has changed its pool."""
    if preference != 'auto' or key not in options or options[key] == DEFAULTS[key]:
        return preference
    selected = options[key]
    weights = {
        'style': {}, 'mode': {}, 'blueprint': {'developmental_arch': 4, 'refrain': 2, 'ground': 1},
        'meter': {'4/4': 4, '3/4': 2, '12/8': 1, '6/8': 1},
        'right_hand': {'melody': 4, 'arpeggios': 3, 'chords': 2, 'pedal': 1},
        'expression': {'0': 1, '0.5': 6, '1': 2},
    }.get(key, {})
    result = random.Random(f'auto-subset-v1:{key}:{seed}').choices(
        selected, weights=[weights.get(item, 1) for item in selected], k=1)[0]
    return float(result) if key == 'expression' else result
