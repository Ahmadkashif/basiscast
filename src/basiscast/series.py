"""Weekly basis by market, and what a forecast may know on the day it is made."""

import csv
import datetime as dt
from collections import defaultdict
from statistics import fmean, median

COLUMNS = {"date", "market_name", "market_type", "commodity", "bid", "futures_price", "basis"}
WEEKS = range(1, 13)
YEARS = 5
REPEATS = {"Southeast"}  # in the 2026-12 file this is North Dakota line for line, for both crops
NAMES = ("usual_level", "last_year", "usual_change", "recent_change", "port_change")


def week_of(day):
    """A running week number. Prices are dated Friday, or a day either side of it at holidays."""
    return day.toordinal() // 7


def day_of(week):
    return dt.date.fromordinal(week * 7 + 5)


def read(path):
    """{(crop, market): {week: basis in dollars a bushel}}. A bid under half or over double the futures price is taken as a typing error and left out."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        lost = COLUMNS - set(r.fieldnames or [])
        if lost:
            raise ValueError(f"{path} needs the columns {', '.join(sorted(lost))}")
        out = defaultdict(dict)
        for n, row in enumerate(r, 2):
            try:
                day, bid, futures = dt.date.fromisoformat(row["date"][:10]), float(row["bid"]), float(row["futures_price"])
                basis = float(row["basis"])
            except ValueError as e:
                raise ValueError(f"{path} line {n}: {e}") from None
            if futures / 2 <= bid <= futures * 2 and row["market_name"] not in REPEATS:
                out[row["commodity"], row["market_name"]][week_of(day)] = basis
    if not out:
        raise ValueError(f"{path} has no usable prices")
    return dict(out)


def near(s, week):
    """The middle value of that week and the weeks either side, so that one mistyped week can't steer a clue."""
    v = [s[w] for w in (week - 1, week, week + 1) if w in s]
    return median(v) if v else None


def port(crop):
    """The export market each crop is compared with."""
    return crop, "Portland" if crop == "Hard Red Spring Wheat" else "Gulf - Texas" if crop == "Hard Red Winter Wheat" else "Gulf - Louisiana"


def known(data, key, week, ahead):
    """The basis now, and each clue as a difference from it in dollars. None when there is no history.

    Only weeks up to `week` are read. Same-season weeks of earlier years are 52, 104... weeks before the target.
    """
    s = {w: v for w, v in data[key].items() if week - 52 * YEARS - 2 <= w <= week}
    if week not in s:
        return None
    now, target = s[week], week + ahead
    then = [near(s, target - 52 * y) for y in range(1, YEARS + 1)]
    start = [near(s, week - 52 * y) for y in range(1, YEARS + 1)]
    levels = [v for v in then if v is not None]
    moves = [b - a for a, b in zip(start, then, strict=True) if a is not None and b is not None]
    if then[0] is None or not moves:
        return None
    old = near(s, week - 4)
    p = data.get(port(key[0]), {})
    p = {w: v for w, v in p.items() if w <= week}
    a, b = near(p, week - 4), near(p, week)
    return now, [fmean(levels) - now, then[0] - now, fmean(moves), 0.0 if old is None else now - old, 0.0 if a is None or b is None else b - a]
