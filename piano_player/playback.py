"""Join released piano tails to new openings without reshaping note attacks."""
import numpy as np


def join_tail(tail, following):
    following = following.copy()
    n = min(len(tail), len(following))
    if n:
        following[:n] += tail[:n] * np.linspace(1, 0, n, dtype='float32')[:, None]
    if not np.isfinite(following).all() or np.max(np.abs(following),initial=0) >= .999:
        raise RuntimeError('Transition would clip; lower --gain and rerun.')
    return following
