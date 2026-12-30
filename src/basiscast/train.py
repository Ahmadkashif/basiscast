"""Choose settings on 2018 to 2020, then test on 2021 on, refitting each January on what was known."""

import json
from pathlib import Path

import numpy as np

from . import series

TUNE, TEST = range(2018, 2021), range(2021, 2027)
PENALTIES = (0.0, 1.0, 10.0, 100.0)
SPAN = (0.1, 0.9)
ROUNDS = 1000
LEAST_WEEKS = 250


def rows(data):
    """{weeks ahead: arrays}. One row per market and week with a real price at both ends."""
    out = {}
    keys = sorted(k for k, s in data.items() if len(s) >= LEAST_WEEKS)
    for h in series.WEEKS:
        part = [(i, w, now, *x, data[k][w + h]) for i, k in enumerate(keys) for w in sorted(data[k])
                if w + h in data[k] and (got := series.known(data, k, w, h)) for now, x in [got]]  # fmt: skip
        a = np.array(part, float)
        out[h] = {"key": a[:, 0].astype(int), "week": a[:, 1].astype(int), "now": a[:, 2], "x": a[:, 3:-1], "y": a[:, -1],
                  "year": np.array([series.day_of(int(w) + h).year for w in a[:, 1]]), "made": np.array([series.day_of(int(w)).year for w in a[:, 1]])}  # fmt: skip
    return keys, out


def fit(x, move, penalty, rounds=25):
    """Least absolute error by reweighting, so that a few wild weeks don't steer it."""
    a = np.column_stack([np.ones(len(x)), x])
    ridge = penalty * np.eye(a.shape[1])
    ridge[0, 0] = 0
    w, b = np.ones(len(x)), None
    for _ in range(rounds):
        b = np.linalg.solve(a.T @ (a * w[:, None]) + ridge, a.T @ (w * move))
        w = 1 / np.maximum(np.abs(move - a @ b), 0.01)
    return b


def walk(r, h, years, penalty):
    """Forecasts made in each year, from a fit on prices seen before that year began, and the 80% range of the errors before it."""
    out = np.full((len(r["y"]), 3), np.nan)
    for year in years:
        old, new = r["year"] < year, r["made"] == year  # split on when it was made, so autumn forecasts can't use the winter
        b = fit(r["x"][old], (r["y"] - r["now"])[old], penalty)
        mid = r["now"] + b[0] + r["x"] @ b[1:]
        recent = old & (r["year"] >= year - 5)
        low, high = np.quantile((r["y"] - mid)[recent], SPAN)
        out[new] = np.column_stack([mid, mid + low, mid + high])[new]
    return out


def simple(r):
    return {"last_price": r["now"], "last_year": r["now"] + r["x"][:, 1], "usual_change": r["now"] + r["x"][:, 2],
            "halfway": r["now"] + r["x"][:, 0] / 2}


def gain(a, b, week, seed=47):
    """95% interval of the drop in average miss. Whole half-years are resampled, as all markets move together for months."""
    _, inv = np.unique(week // 26, return_inverse=True)
    n, d = np.bincount(inv), np.bincount(inv, a - b)
    pick = np.random.default_rng(seed).integers(len(n), size=(ROUNDS, len(n)))
    return [float(v) for v in np.quantile(d[pick].sum(1) / n[pick].sum(1), [0.025, 0.975])]


def run(path, out):
    data = series.read(path)
    keys, every = rows(data)
    tried = {p: float(np.mean([np.abs(walk(r, h, TUNE, p)[(m := np.isin(r["made"], TUNE) & (r["year"] <= max(TUNE))), 0] - r["y"][m]).mean() for h, r in every.items()])) for p in PENALTIES}
    chosen = min(tried, key=tried.get)
    model, weeks, kinds = {"names": list(series.NAMES), "weeks": {}}, {}, {}
    for h, r in every.items():
        f, m = walk(r, h, TEST, chosen), np.isin(r["made"], TEST)
        miss = np.abs(f[:, 0] - r["y"])[m]
        others = {k: np.abs(v - r["y"])[m] for k, v in simple(r).items()}
        weeks[h] = {"rows": int(m.sum()), "ours": float(miss.mean()), "inside": float(((r["y"] >= f[:, 1]) & (r["y"] <= f[:, 2]))[m].mean()),
                    "width": float((f[:, 2] - f[:, 1])[m].mean())}  # fmt: skip
        for k, v in others.items():
            weeks[h][k] = float(v.mean())
            weeks[h][f"gain_{k}"] = gain(v, miss, r["week"][m])
        if h in (4, 8, 12):
            for i, k in enumerate(keys):
                j = r["key"][m] == i
                if j.sum() >= 50:
                    kinds.setdefault(" at ".join(k), {})[h] = [int(j.sum()), float(miss[j].mean()), *(float(others[o][j].mean()) for o in ("last_price", "last_year", "halfway"))]
        b = fit(r["x"], r["y"] - r["now"], chosen)
        left = r["y"] - r["now"] - b[0] - r["x"] @ b[1:]
        low, high = np.quantile(left[r["year"] >= max(TEST) - 4], SPAN)
        model["weeks"][str(h)] = {"start": round(float(b[0]), 5), "weights": [round(float(v), 4) for v in b[1:]], "low": round(float(low), 4), "high": round(float(high), 4)}
    results = {"markets": len(keys), "first": series.day_of(min(min(s) for s in data.values())).isoformat(), "last": series.day_of(max(max(s) for s in data.values())).isoformat(),
               "test": [min(TEST), max(TEST)], "tuning": {str(k): v for k, v in tried.items()}, "penalty": chosen, "weeks": weeks, "by_market": kinds}  # fmt: skip
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "model.json").write_text(json.dumps(model, indent=1) + "\n")
    (out / "results.json").write_text(json.dumps(results, indent=1) + "\n")
    return results
