"""Turn the clues into a forecast and a range, using the standard library only."""

import json
from pathlib import Path

from .series import NAMES, known

DATA = Path(__file__).parent / "data"


def load(path=DATA / "model.json"):
    m = json.loads(Path(path).read_text())
    if tuple(m["names"]) != NAMES:
        raise ValueError("the stored model doesn't match this version of the clues")
    return m


def step(model, ahead, now, x):
    """(forecast, low, high). The range held 80% of past errors at this distance."""
    w = model["weeks"][str(ahead)]
    mid = now + w["start"] + sum(a * b for a, b in zip(w["weights"], x, strict=True))
    return mid, mid + w["low"], mid + w["high"]


def forecast(model, data, key, week=None):
    """[(weeks ahead, forecast, low, high, same week last year)] from the latest price or from `week`."""
    if key not in data:
        raise ValueError(f"no prices for {key[0]} at {key[1]}")
    week = max(data[key]) if week is None else week
    out = []
    for h in sorted(map(int, model["weeks"])):
        k = known(data, key, week, h)
        if k is None:
            raise ValueError(f"{key[0]} at {key[1]} needs a price that week and at least a year of history")
        now, x = k
        out.append((h, *step(model, h, now, x), now + x[NAMES.index("last_year")]))
    return out
