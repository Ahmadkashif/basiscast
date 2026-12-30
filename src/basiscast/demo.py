"""The demo: recorded backtest results, and a live forecast for made-up elevators. No real prices are in here."""

import json
import math
from pathlib import Path

from .forecast import DATA, forecast, load
from .series import NAMES, day_of, known, week_of

YEAR_LEVELS = [-0.38, -0.30, -0.42, -0.22, -0.10, -0.30]


def invented(harvest, drift, seed):
    """Six years of weekly basis: a yearly level, a dip at harvest in October, and small wobbles."""
    import datetime as dt

    last, s = week_of(dt.date(2026, 12, 18)), {}
    for w in range(last - 52 * 6 + 1, last + 1):
        day = day_of(w)
        t = day.timetuple().tm_yday / 365.25
        dip = harvest * math.exp(-(((t - 0.79) / 0.07) ** 2))
        s[w] = round(YEAR_LEVELS[day.year - 2021 if day.year > 2020 else 0] + drift + dip + 0.02 * math.sin(w * seed) + 0.015 * math.sin(w * 0.37), 3)
    return s


def markets():
    corn = invented(-0.22, 0.0, 1.7)
    beans = invented(-0.40, -0.15, 2.3)
    return {("Corn", "Cedar Bend (made up)"): corn, ("Soybeans", "Cedar Bend (made up)"): beans,
            ("Corn", "Gulf - Louisiana"): {w: v + 0.95 for w, v in corn.items()},
            ("Soybeans", "Gulf - Louisiana"): {w: v + 1.2 for w, v in beans.items()}}  # fmt: skip


def example(model, data, key, week):
    s = data[key]
    ahead = []
    for h, mid, low, high, last in forecast(model, data, key, week):
        now, x = known(data, key, week, h)
        ahead.append({"h": h, "x": [round(v, 4) for v in x], "mid": round(mid, 4), "low": round(low, 4), "high": round(high, 4), "last": round(last, 4)})
    return {"name": f"{key[0]} at {key[1]}", "from": day_of(week).isoformat(), "now": s[week], "ahead": ahead,
            "past": [s[w] for w in range(week - 12, week + 1)]}  # fmt: skip


def run(out):
    model, r, data = load(), json.loads((DATA / "results.json").read_text()), markets()
    last = max(max(s) for s in data.values())
    picks = [example(model, data, k, w) for k in list(data)[:2] for w in (last - 11, last)]
    page = (DATA / "page.html").read_text()
    blob = json.dumps({"results": r, "model": model, "names": NAMES, "examples": picks}, separators=(",", ":")).replace("<", "\\u003c")
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page.replace("/*DATA*/null", blob))
    lines = ["Recorded results of the held-out test (not recomputed here).",
             f"{r['markets']} real crop and market pairs, forecasts made {r['test'][0]} to {r['test'][1]}. Average miss in dollars a bushel.", "",
             f"{'weeks ahead':<14}{'basiscast':>10}{'today':>10}{'last year':>11}{'halfway':>10}"]  # fmt: skip
    for h in ("1", "4", "8", "12"):
        w = r["weeks"][h]
        lines.append(f"{h:<14}{w['ours']:>10.3f}{w['last_price']:>10.3f}{w['last_year']:>11.3f}{w['halfway']:>10.3f}")
    e = picks[0]
    lines += ["", f"Forecast now: {e['name']}, from {e['from']}, basis {e['now']:+.2f}."]
    lines += [f"  {a['h']:>2} weeks: {a['mid']:+.2f} ({a['low']:+.2f} to {a['high']:+.2f}), same week last year {a['last']:+.2f}" for a in e["ahead"] if a["h"] in (1, 4, 8, 12)]
    return "\n".join(lines)
