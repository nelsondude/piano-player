"""Original tonal grammars; no reference assets enter the composer.

Mode is orthogonal to performance character and form. Isolated randomness
keeps a resolved automatic choice identical to its explicit reproduction.
"""
import random

SCALES = {
    'minor': (0, 2, 3, 5, 7, 8, 10),
    'major': (0, 2, 4, 5, 7, 9, 11),
    'dorian': (0, 2, 3, 5, 7, 9, 10),
    'mixolydian': (0, 2, 4, 5, 7, 9, 10),
}
LABELS = {
    'minor': ('i', 'ii°', 'III', 'iv', 'V', 'VI', 'VII'),
    'major': ('I', 'ii', 'iii', 'IV', 'V', 'vi', 'vii°'),
    'dorian': ('i', 'ii', 'III', 'IV', 'v', 'vi°', 'VII'),
    'mixolydian': ('I', 'ii', 'iii°', 'IV', 'v', 'vi', 'VII'),
}


def resolve_mode(seed, mode, style):
    if mode is None:
        return 'major' if style == 'reverie' else 'minor'
    if mode == 'auto':
        # Equal broad mood families, split the modal family between two colours.
        return random.Random(f'tonality-v1:{seed}').choices(
            tuple(SCALES), weights=(2, 2, 1, 1), k=1)[0]
    if mode not in SCALES:
        raise ValueError('Unknown mode; choose auto, minor, major, dorian or mixolydian')
    return mode
