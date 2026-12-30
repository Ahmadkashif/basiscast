import copy
import csv
import datetime as dt
import json
import os
import re
from pathlib import Path

import pytest

from basiscast import demo, series
from basiscast.cli import main
from basiscast.forecast import DATA, forecast, load, step

KEY = ("Corn", "Cedar Bend (made up)")
HEAD = ["date", "market_name", "market_type", "commodity", "bid", "futures_price", "basis"]


def write(path, data, futures=4.5):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEAD)
        for (crop, market), s in data.items():
            w.writerows([series.day_of(k).isoformat(), market, "Elevator Bid", crop, round(futures + v, 4), futures, v] for k, v in s.items())
    return path


@pytest.fixture
def data():
    return demo.markets()


def test_weeks_and_days_agree():
    friday = dt.date(2026, 12, 18)
    assert series.day_of(series.week_of(friday)) == friday
    assert series.week_of(dt.date(2026, 12, 17)) == series.week_of(friday)
    assert series.day_of(series.week_of(friday) - 52) == dt.date(2025, 12, 19)


def test_clues_by_hand():
    s = {100 + i: 0.0 for i in range(-60, 1)}
    s |= {100: -0.5, 96: -0.3, 47: -0.7, 48: -0.7, 49: -0.7, 52: -0.7, 53: -0.7, 51: -0.7}
    now, x = series.known({("Oats", "Here"): s}, ("Oats", "Here"), 100, 1)
    assert now == -0.5
    assert x == pytest.approx([-0.2, -0.2, 0.0, -0.5, 0.0])


def test_the_future_is_never_read(data):
    """Wild prices after the forecast week change nothing."""
    week = max(data[KEY]) - 20
    before = forecast(load(), data, KEY, week)
    wild = {k: {w: 99.0 if w > week else v for w, v in s.items()} for k, s in data.items()}
    assert forecast(load(), wild, KEY, week) == before


def test_one_mistyped_week_last_year_does_not_move_the_forecast(data):
    week = max(data[KEY])
    before = forecast(load(), data, KEY, week)
    bad = copy.deepcopy(data)
    bad[KEY][week + 4 - 52] -= 1.0
    after = forecast(load(), bad, KEY, week)
    assert max(abs(a[1] - b[1]) for a, b in zip(before, after, strict=True)) < 0.02


def test_ranges_hold_the_forecast_and_widen(data):
    rows = forecast(load(), data, KEY)
    assert [r[0] for r in rows] == list(range(1, 13))
    assert all(low < mid < high for _, mid, low, high, _ in rows)
    assert rows[-1][3] - rows[-1][2] > rows[0][3] - rows[0][2]


def test_wrong_bids_and_the_repeated_market_are_left_out(tmp_path, data):
    p = write(tmp_path / "p.csv", {KEY: data[KEY], ("Corn", "Southeast"): data[KEY]})
    with open(p, "a") as f:
        f.write("2027-01-01,Cedar Bend (made up),Elevator Bid,Corn,1.66,11.908,-10.248\n")
    got = series.read(p)
    assert list(got) == [KEY]
    assert min(got[KEY].values()) > -2


@pytest.mark.parametrize("text, words", [("date,bid\n", "needs the columns"), (",".join(HEAD) + "\n", "no usable prices"),
                                         (",".join(HEAD) + "\n2026-01-02,A,B,Corn,x,4,1\n", "line 2")])  # fmt: skip
def test_bad_files_are_explained(tmp_path, capsys, text, words):
    (tmp_path / "p.csv").write_text(text)
    assert main(["forecast", str(tmp_path / "p.csv"), "--crop", "Corn", "--market", "A"]) == 2
    assert words in capsys.readouterr().err


def test_forecast_command(tmp_path, capsys, data):
    p = str(write(tmp_path / "p.csv", data))
    assert main(["forecast", p, "--crop", "Corn", "--market", KEY[1], "--date", "2026-10-02"]) == 0
    rows = list(csv.DictReader(capsys.readouterr().out.splitlines()))
    assert len(rows) == 12 and rows[0]["week_of"] == "2026-10-09"
    assert main(["forecast", p, "--crop", "Corn", "--market", "Nowhere"]) == 2
    assert "Cedar Bend" in capsys.readouterr().err
    assert main(["forecast", p, "--crop", "Corn", "--market", KEY[1], "--date", "2021-06-04"]) == 2
    assert "at least a year of history" in capsys.readouterr().err


def test_backtest_fits_each_year_on_earlier_prices_only():
    np = pytest.importorskip("numpy")
    from basiscast.train import walk

    rng = np.random.default_rng(1)
    made = np.repeat(np.arange(2015, 2023), 60)
    x = rng.normal(size=(len(made), 5))
    r = {"x": x, "now": np.zeros(len(made)), "y": 0.5 * x[:, 0], "made": made, "year": made + (np.arange(len(made)) % 60 > 50)}
    first = walk(r, 1, [2021], 1.0)
    assert first[made == 2021, 0] == pytest.approx(r["y"][made == 2021], abs=0.02)
    r["y"] = np.where(r["year"] >= 2021, 50.0, r["y"])  # includes targets in 2021 of forecasts made in 2020
    assert np.array_equal(walk(r, 1, [2021], 1.0), first, equal_nan=True)


def test_demo_is_self_contained_and_labelled(tmp_path, capsys):
    out = tmp_path / "index.html"
    assert main(["demo", "--out", str(out)]) == 0
    said, page = capsys.readouterr().out, out.read_text()
    assert "Recorded results" in said and "made up" in said
    assert "/*DATA*/null" not in page and "are invented" in page
    assert not re.findall(r'(?:src|href)\s*=|url\(|@import|fetch\(|https?://', page)


def test_page_claims_match_the_results():
    r = json.loads((DATA / "results.json").read_text())
    for w in r["weeks"].values():
        assert w["ours"] < min(w["last_price"], w["last_year"], w["usual_change"], w["halfway"])
        assert 0.75 < w["inside"] < 0.8
    assert all(r["weeks"][str(h)]["gain_halfway"][0] < 0 for h in range(7, 13))
    assert all(r["weeks"][str(h)]["gain_halfway"][0] > 0 for h in range(1, 7))
    assert r["test"][0] == 2021


def test_examples_on_the_page_match_the_model(data):
    model, week = load(), max(data[KEY])
    e = demo.example(model, data, KEY, week)
    for a in e["ahead"]:
        assert step(model, a["h"], e["now"], a["x"])[0] == pytest.approx(a["mid"], abs=2e-4)


def test_no_prices_are_shipped():
    assert {p.name for p in DATA.iterdir()} == {"model.json", "results.json", "page.html"}
    assert (DATA / "model.json").stat().st_size < 5000


@pytest.mark.skipif("BASISCAST_DATA" not in os.environ, reason="set BASISCAST_DATA to the USDA table to repeat the real run")
def test_published_results_repeat_on_the_real_table(tmp_path):
    from basiscast.train import run

    run(os.environ["BASISCAST_DATA"], tmp_path)
    new, old = (json.loads((Path(d) / "results.json").read_text()) for d in (tmp_path, DATA))
    for h, w in old["weeks"].items():
        assert new["weeks"][h]["ours"] == pytest.approx(w["ours"], abs=1e-4)
