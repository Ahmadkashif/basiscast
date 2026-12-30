"""Forecast local grain basis one to twelve weeks ahead."""

import argparse
import csv
import datetime as dt
import sys
import time
from pathlib import Path

from . import __version__


def main(argv=None):
    parser = argparse.ArgumentParser(prog="basiscast", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("demo", help="show the recorded test results and forecast a made-up elevator, offline")
    p.add_argument("--out", default="demo/index.html")
    p = sub.add_parser("forecast", help="forecast one market from a price file, as CSV")
    p.add_argument("prices", help="the USDA basis table, or your own bids with the same columns")
    p.add_argument("--crop", required=True)
    p.add_argument("--market", required=True)
    p.add_argument("--date", type=dt.date.fromisoformat, help="forecast from this week instead of the latest")
    p = sub.add_parser("train", help="fit and test again, needs numpy")
    p.add_argument("prices")
    p.add_argument("--out", default="data/model", help="where to write model.json and results.json")
    args = parser.parse_args(argv)
    try:
        if args.command == "demo":
            from . import demo

            start = time.time()
            print(demo.run(args.out))
            print(f"wrote {args.out} in {time.time() - start:.1f}s")
        elif args.command == "forecast":
            show(args)
        else:
            from .train import run

            for h, w in run(args.prices, args.out)["weeks"].items():
                print(f"{h:>2} weeks: off by {w['ours']:.3f}, today's basis {w['last_price']:.3f}, last year {w['last_year']:.3f}, halfway {w['halfway']:.3f}")
            print(f"wrote {Path(args.out)}")
    except ImportError as e:
        print(f"basiscast: training needs numpy ({e}). Run it with uv, which installs it", file=sys.stderr)
        return 2
    except (ValueError, OSError) as e:
        print(f"basiscast: {e}", file=sys.stderr)
        return 2
    return 0


def show(args):
    from .forecast import forecast, load
    from .series import day_of, read, week_of

    data, key = read(args.prices), (args.crop, args.market)
    if key not in data:
        raise ValueError(f"no such market. The file has: {'; '.join(sorted(' at '.join(k) for k in data))}")
    week = week_of(args.date) if args.date else max(data[key])
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["week_of", "weeks_ahead", "basis", "low", "high", "same_week_last_year"])
    for h, *values in forecast(load(), data, key, week):
        out.writerow([day_of(week + h), h, *(f"{v:.2f}" for v in values)])
