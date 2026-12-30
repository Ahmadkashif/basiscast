# basiscast

A country grain elevator posts a cash bid every day, and the part it controls is the basis: the cash price minus the futures price. basiscast forecasts local basis 1 to 12 weeks ahead, with a range, and shows it beside the same week last year.

![The demo page](demo/screenshot.png)

## Quick start

```sh
uv run basiscast demo      # offline, writes demo/index.html
uv run pytest
```

With real prices, first download the USDA table (about 5 MB):

```sh
curl -G https://agtransport.usda.gov/resource/v85y-3hep.csv --data-urlencode '$limit=100000' -o basis.csv
uv run basiscast forecast basis.csv --crop Corn --market Iowa
```

Your own bids work too, as a CSV with the same columns and at least a year of history.

## How it works

One small formula for each distance, 1 to 12 weeks, the same for every crop and market. It starts from today's basis and adds a share of five clues:

- how far today is from the five-year average for the target week
- how far it is from the same week last year
- how much basis usually moves between now and then
- how much it moved in the past four weeks
- how much the crop's main export market moved in the past four weeks

The shares were fitted to keep the average miss small, so a few wild weeks count less. The range held the middle 80% of misses in the latest years. Running it needs only the Python standard library. No language model is used.

## Measured results

41 crop and market pairs, 11,154 to 11,595 forecasts for each distance, made from 2021 to 2026. Each January the formula was fitted again on earlier prices only. Average miss in dollars a bushel:

| Weeks ahead | basiscast | Today's basis stays | Same week last year | Halfway to the five-year average | Prices inside the 80% range |
|---|---|---|---|---|---|
| 1 | **0.115** | 0.117 | 0.296 | 0.187 | 76% |
| 4 | **0.182** | 0.194 | 0.297 | 0.215 | 77% |
| 8 | **0.236** | 0.266 | 0.297 | 0.250 | 78% |
| 12 | **0.261** | 0.312 | 0.300 | 0.274 | 78% |

What that means, with 95% intervals from resampling whole half-years:

- **Against the same week last year** it is closer by 11.5 cents at 4 weeks (8.5 to 14.9). At 12 weeks the lead of 3.9 cents is not certain (-0.6 to 7.3).
- **Against today's basis** it is closer at every distance: 1.2 cents at 4 weeks (0.5 to 1.8) and 5.1 cents at 12 (2.9 to 7.6). At 1 week the gain is a fifth of a cent, too small to matter.
- **Against the halfway rule** the lead is clear up to 6 weeks only. At 8 weeks it is 1.4 cents (-0.6 to 3.1), and halfway did better or as well in 20 of 40 markets. If you want a rule for your head at two or three months, use halfway.
- **The range is a little too narrow.** It was meant to hold 80% of prices.

## Limits

- The misses are large next to an elevator's margin. A range at 12 weeks is about 80 cents wide.
- It knows nothing of freight, river levels, export sales or the harvest itself, which cause the big moves.
- The markets are state averages and ports. A single elevator will be noisier, and that was not tested.
- Prices were harder to forecast in 2020 to 2022 than after, for the simple rules too, so the averages above hide calmer and wilder years.

## Problems found in the source data

- In the file of December 2026 the market "Southeast" is the same as "North Dakota" in all 367 weeks, for corn and for soybeans. basiscast leaves Southeast out.
- One soybean bid (Atlantic Coast, 2026-07-10) is $1.66 against futures of $11.91. Bids under half or over double the futures price are left out.
- On 2026-01-16 the corn futures price for Iowa is 5.246, between 4.458 and 4.304 in the weeks around it. Clues from earlier years use the middle value of three weeks, so one bad week can't steer a forecast.

## Data

US Department of Agriculture, Agricultural Marketing Service: [Grain Basis](https://agtransport.usda.gov/d/v85y-3hep). No prices are in this repo. See [DATA_LICENSES.md](DATA_LICENSES.md). The code is under the [MIT licence](LICENSE). A forecast is not trading advice.
