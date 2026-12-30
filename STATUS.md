# Status: done

- **Tests:** `uv run pytest` in a clean copy: `15 passed, 1 skipped in 0.32s`. The skipped test repeats the backtest on the real USDA table. With `BASISCAST_DATA=data/raw/basis.csv` set: `16 passed in 39.27s`.
- **Demo:** `uv run basiscast demo` (offline, under a second, writes `demo/index.html`). Looked at in desktop and phone widths.

| Criterion | Evidence (`tests/test_basiscast.py`) |
|---|---|
| 1. Twelve weeks with a range | `test_forecast_command`, `test_ranges_hold_the_forecast_and_widen`, `test_clues_by_hand` |
| 2. No look-ahead | `test_the_future_is_never_read` |
| 3. Held-out test | `src/basiscast/data/results.json`, `test_backtest_fits_each_year_on_earlier_prices_only`, `test_published_results_repeat_on_the_real_table` |
| 4. Range measured | `test_page_claims_match_the_results` |
| 5. Bad source prices | `test_wrong_bids_and_the_repeated_market_are_left_out`, `test_one_mistyped_week_last_year_does_not_move_the_forecast` |
| 6. Bad files refused | `test_bad_files_are_explained`, `test_forecast_command` |
| 7. Demo | `test_demo_is_self_contained_and_labelled` |

## Known gaps

- From 7 weeks on, the lead over the simple halfway rule is not certain.
- No freight, river, export or harvest data.
- Tested on state averages and ports, not on a single elevator.
