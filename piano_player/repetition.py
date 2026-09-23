"""Phrase-role variation policy, independent of harmony and note realization.

Exact return is a valid choice. Mobile roles admit increasingly changed tails;
coherence increases literal recall probability without imposing a rotation.
The caller invokes this only when the other structural layer is familiar.
"""
import random


def choose_variant(seed, section, unit, role, coherence):
    if role in ('arrival', 'prepare'):
        choices, weights = (0, 1, 2, 3), (4, 3, 1, 2)
    elif role == 'extension':
        choices, weights = (0, 1, 2, 3, 4, 5), (1+coherence*3, 2, 2, 1, 3, 2)
    else:
        choices, weights = (0, 1, 2, 3, 4), (2+coherence*4, 3, 2, 2, 2)
    return random.Random(f'varied-repetition-v1:{seed}:{section}:{unit}').choices(
        choices, weights=weights)[0]


def strategy(variant):
    return ('exact' if variant == 0 else 'subtle' if variant < 4 else
            'developed' if variant == 4 else 'transformed')


def development_axis(seed, unit, role, previous):
    """Choose one changing layer from the phrase's function, with no fixed loop."""
    if unit == 0:
        return 'establish'
    if role in ('arrival', 'prepare'):
        choices, weights = ('melody', 'accompaniment', 'hold'), (4, 2, 3)
    else:
        choices, weights = ('melody', 'accompaniment', 'register', 'pacing', 'hold'), (6, 3, 1, 1, 1)
    weights = [w*.35 if choice == previous and choice != 'melody' else w
               for choice,w in zip(choices,weights)]
    return random.Random(f'development-axis-v1:{seed}:{unit}:{role}').choices(choices,weights=weights)[0]
