# basiscast: what it must do

**User:** the grain buyer at a country elevator who sets the posted bid, or a farmer deciding when to sell.

**Core idea:** forecast local basis (cash price minus futures) 1 to 12 weeks ahead from its own history, with a range, and set it beside the same week last year.

## Criteria

1. For one crop and market it gives a forecast, a low and a high for each of the next 12 weeks, and the same week last year.
2. A forecast reads only prices up to the week it is made in.
3. It is tested on forecasts made from 2021 on, fitted again each January on earlier prices only, against three simple rules: today's basis stays, the same week last year, and halfway between today and the five-year average.
4. The share of prices that fell inside the range is measured and shown.
5. Mistyped prices in the source, and a market that repeats another one, don't steer the forecast.
6. A file with missing columns, bad numbers or too little history is refused with a clear message.
7. The demo runs offline, writes one self-contained page, and labels what is recorded and what is made up.

## Out of scope

Futures prices, freight and barge rates, export sales, how many bushels a bid would win, and trading advice.
