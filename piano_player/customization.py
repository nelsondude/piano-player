"""Small, bounded musical controls shared by CLI and desktop cache keys."""
import math

DEFAULTS = {"pace": .5, "texture": .5, "touch": .5, "expression": .5,
            "right_hand": "melody", "arpeggio_shape": "auto", "chord_shape": "auto"}


def normalize(value=None):
    if value is None:
        return dict(DEFAULTS)
    if isinstance(value, dict) and 'pattern_focus' in value:
        value = dict(value)
        previous = value.pop('pattern_focus')
        value.setdefault('right_hand', previous)
    if not isinstance(value, dict) or set(value) - DEFAULTS.keys():
        raise ValueError("Unknown customization control")
    result = dict(DEFAULTS)
    for key, number in value.items():
        if key == "arpeggio_shape":
            from .foreground import SHAPE_LABELS
            if not isinstance(number,str) or number not in SHAPE_LABELS:
                raise ValueError("Unknown arpeggio shape")
            result[key] = number
            continue
        if key == "chord_shape":
            from .foreground import CHORD_SHAPE_LABELS
            if not isinstance(number, str) or number not in CHORD_SHAPE_LABELS:
                raise ValueError("Unknown chord shape")
            result[key] = number
            continue
        if key == "right_hand":
            if number not in ("auto", "melody", "arpeggios", "chords", "pedal"):
                raise ValueError("Right-hand idea must be auto, melody, arpeggios, chords or pedal")
            result[key] = number
            continue
        if key == "expression" and number == "auto":
            result[key] = "auto"
            continue
        if (isinstance(number, bool) or not isinstance(number, (int, float))
                or not math.isfinite(number) or not 0 <= number <= 1):
            raise ValueError(f"{key.capitalize()} must be a finite number between 0 and 1")
        result[key] = float(number)
    return result


def texture_event(base, amount, section, local, length, index, beat):
    # Keep real rests, the coda, and the breath immediately before the apex.
    if section in ("retreat", "apex", "coda") or (section == "development" and local == length - 1):
        return base and amount > 0
    if amount == .5:
        return base
    if amount < .5:
        # Repeat a thinning mask across bars, so support has a rhythmic identity.
        rank = (0.15, .75, .4, .9, .25, .6, .5, .85)[index % 8]
        return base and rank < amount * 2
    # Additional existing-pattern events enter at half-bar anchors first.
    # Early phrases remain restrained; only the development/apex can fill out.
    if base:
        return True
    if section in ("question", "partial_answer", "opening_out") and beat < 2:
        return False
    rank = .25 if beat % 2 == 0 else .6 if beat % 1 == 0 else .9
    return rank <= (amount - .5) * 2
