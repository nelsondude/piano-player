"""Deterministic planning for a varied sequence of piano pieces.

The planner deliberately has no mutable playback state.  Supplying the index
and the last rendered score makes a smooth session reproducible while allowing
the caller to recover cleanly after an interrupted render.
"""

from __future__ import annotations

import hashlib
import random
from typing import Any

from .styles import STYLES


# These lengths leave room for the composer's complete 16-bar form while
# letting each character occupy a natural span.
_AUTO_LENGTHS = {
    "reverie": (40, 48, 56),
    "spacious": (32, 40, 48),
    "lyrical": (40, 48, 56),
    "flowing": (48, 56, 64, 72),
    "driving": (64, 72, 80, 88, 96),
    "unfolding": (48, 56, 64),
}

# A new minor tonic moves by a closely related fifth or mediant.  The labels
# are provenance for render metadata rather than music-theory claims about the
# generated harmony.
_KEY_MOVES = (
    (3, "upward_mediant"),
    (-3, "downward_mediant"),
    (5, "subdominant"),
    (7, "dominant"),
)


class SessionPlanner:
    """Plan a session without relying on the simple seed/style/key cycles.

    ``bars=None`` opts into character-appropriate lengths.  Passing a bar
    count pins every planned piece to that count.  ``style`` may be a style
    name; ``None`` and ``"auto"`` select styles that differ from the preceding
    one.
    """

    def __init__(self, seed: int, bars: int | None = None, style: str | None = None,
                 journey: str = "shuffle", mode: str = "auto") -> None:
        if not isinstance(seed, int):
            raise TypeError("seed must be an integer")
        if bars is not None and bars < 16:
            raise ValueError("bars must be at least 16")
        if style not in (None, "auto") and style not in STYLES:
            raise ValueError(f"Unknown style {style!r}; choose " + ", ".join(STYLES))
        from .journey import POLICIES
        if journey not in POLICIES:
            raise ValueError(f'Unknown journey: {journey}')
        from .tonality import SCALES
        if mode not in ('auto', *SCALES):
            raise ValueError(f'Unknown mode: {mode}')
        self.journey = journey
        self.mode = mode
        self.seed = seed
        self.bars = bars
        self.style = style

    def _rng(self, index: int) -> random.Random:
        if not isinstance(index, int):
            raise TypeError("index must be an integer")
        if index < 0:
            raise ValueError("index must be non-negative")
        payload = f"{self.seed}:{index}".encode()
        return random.Random(int.from_bytes(hashlib.blake2b(payload, digest_size=16).digest()))

    def next_piece(
        self, index: int, previous_tonic: int | None, previous_style: str | None, previous: dict | None = None
    ) -> dict[str, Any]:
        """Return ``style``, ``bars``, ``tonic``, and planning provenance.

        In legacy shuffle, a first piece keeps ``tonic=None`` so composition can select its own
        seeded opening key.  Subsequent pieces receive a related tonic that is
        guaranteed to differ from the previous rendered tonic. Smooth journeys
        use the full previous score, including mode and recent journey context.
        """
        rng = self._rng(index)
        explicit_style = self.style not in (None, "auto")
        if explicit_style:
            style = self.style
        else:
            candidates = [name for name in STYLES if name != previous_style]
            style = rng.choice(candidates)

        if self.journey == 'smooth' and previous is not None and not explicit_style:
            # Avoid a random jump between the fastest and slowest characters.
            import math
            unit = 1.5 if previous.get('meter', {}).get('denominator') == 8 else 1
            pace = .8 + .4 * previous.get('customization', {}).get('pace', .5)
            old_bpm = previous.get('bpm', 80) / unit / pace
            candidates = [name for name in STYLES if name != previous_style]
            distances = {name: abs(math.log((sum(STYLES[name].bpm)/2)/old_bpm)) for name in candidates}
            best = min(distances.values())
            candidates = [name for name in candidates if distances[name] <= best + .18]
            style = rng.choice(candidates)
        bars = self.bars if self.bars is not None else rng.choice(_AUTO_LENGTHS[style])
        tonic: int | None = None
        relation = "composer_selected_opening_key"
        if previous_tonic is not None:
            if not isinstance(previous_tonic, int):
                raise TypeError("previous_tonic must be a MIDI note or pitch class")
            previous_tonic %= 12
            offset, relation = rng.choice(_KEY_MOVES)
            tonic = (previous_tonic + offset) % 12

        tonal = None
        if self.journey == 'smooth':
            from .journey import choose
            tonal = choose(self.seed, index, previous,
                           fixed_mode=None if self.mode == 'auto' else self.mode)
            tonic = tonal['tonic']
            relation = tonal['relation']
        return {
            "mode": tonal['mode'] if tonal else self.mode,
            "journey": tonal,
            "style": style,
            "bars": bars,
            "tonic": tonic,
            "metadata": {
                "session_index": index,
                "planner_seed": self.seed,
                "style_source": "explicit" if explicit_style else "automatic",
                "length_source": "fixed" if self.bars is not None else "style_range",
                "key_relation": relation,
            },
        }
