# Can better exits add profit? December 2026

*Research, not investment advice. Backtests after costs and before tax, prices to 13-Nov-2026. Written 23-Dec-2026.*

## Short answer

**No. The exits we use are already close to the best ones.** We tried 66 other ways out: tighter and wider stops, trailing
stops, profit targets, earlier and later exit times, and holding overnight. None beat the current rule by enough to trust.
Taking profits early is the one thing that clearly hurts.

Each exit was judged on the same trades as the current rule. The years to 2024 show which exit looked best, and 2025–26
shows whether it held up. "Likely range" is where the true change probably lies. If it includes zero, the change may be luck.

## Strategy 5: buy before the split

Now: sell at the close on the day before the ex-date (T−1), or earlier if a close is 15% below the buy price.
127 trades to 2024 and 40 in 2025–26 (6x or bigger, or a company under ₹1,000 cr).

| Exit | Average to 2024 | Average 2025–26 | Change in 2025–26 (likely range) | Worst trade 2025–26 |
|---|---|---|---|---|
| **Now** | **+7.4%** | **+5.0%** | | −19% |
| No stop | +7.4% | +4.6% | −0.4 (−1.2 to 0.0) | −34% |
| Stop at −10% | +7.1% | +5.3% | +0.2 (0.0 to +0.6) | −15% |
| Stop at −5% | +7.0% | +5.4% | +0.4 (−0.5 to +1.4) | −10% |
| Trailing stop, 10% below the best close | +7.0% | +5.5% | +0.5 (0.0 to +1.1) | −15% |
| Sell a day earlier (T−2) | +6.1% | +5.5% | +0.5 (−0.6 to +1.5) | −19% |
| Sell three days earlier (T−4) | +3.9% | +4.1% | −0.9 (−2.7 to +0.8) | −18% |
| Take profit at +20% | +6.4% | +4.8% | −0.2 (−1.5 to +1.0) | −19% |
| Take profit at +10% | +5.4% | +3.9% | −1.1 (−3.5 to +1.2) | −19% |
| Take profit at +5% | +3.1% | +2.0% | **−3.0 (−5.9 to −0.3)** | −19% |

- **Tighter stops** did worse to 2024 and slightly better in 2025–26. For the −10% stop, that gain comes from just two trades,
  Aqylon Nexus and SKM Egg Products. On the whole account it gives +61% instead of +57% in 2026, but +84% instead of +99% in 2022 and +505%
  instead of +542% in 2024.
- **A few big winners make the profit,** so any target that cuts them off costs money.
- **Holding through the split does not work any more:** +2.0% in 2025–26, before costs. On the ex-date only the old number of
  shares can be sold. The new ones are
  [credited up to two working days later](https://support.zerodha.com/category/console/corporate-actions/stock-splits/articles/stock-split),
  after the price has started to fall.

## Strategy 1: short after the split

Now: sell at the open, 4% stop, buy back at 3:15 pm. Checked minute by minute on 422 shorts since Jan-2022, without
second-day bonuses.

| Exit | Average to 2024 | Average 2025–26 | Change in 2025–26 (likely range) | Worst trade 2025–26 |
|---|---|---|---|---|
| **Now** | **+1.08%** | **+0.99%** | | −5% |
| 2% stop | +0.89% | +0.83% | −0.16 (−0.40 to +0.06) | −3% |
| 3% stop | +0.98% | +1.00% | +0.01 (−0.10 to +0.11) | −4% |
| 6% stop | +1.04% | +1.03% | +0.04 (−0.09 to +0.18) | −7% |
| No stop | +1.02% | +1.02% | +0.03 (−0.19 to +0.23) | −17% |
| Stop at twice the stock's normal daily move | +0.99% | +1.02% | +0.03 (−0.12 to +0.19) | −11% |
| Trailing stop, 3% above the low | +0.60% | +0.41% | **−0.58 (−0.96 to −0.22)** | −4% |
| Take profit at 5% | +0.86% | +0.68% | **−0.31 (−0.58 to −0.07)** | −5% |
| Take profit at 3% | +0.64% | +0.37% | **−0.63 (−1.00 to −0.28)** | −5% |
| Buy back at 11:00 | +1.00% | +0.64% | **−0.36 (−0.69 to −0.03)** | −5% |
| Buy back at 3:25 pm | +1.16% | +1.05% | +0.06 (−0.06 to +0.16) | −5% |

- **The stop level hardly changes the average.** It only decides how bad the worst day is. That makes 4% a fair choice: the
  average is the same as with no stop, and the worst day is −5% instead of −17%.
- **The price keeps falling through the day,** so covering early gives up profit.
- **3:25 pm** looks a little better but runs into the broker's automatic square-off, so it is not worth it.
- **Holding overnight,** from the first day to the second, needs futures, which only bigger companies have. In the 200 largest
  companies it made 2.1% against 1.9% for two day trades in 2025–26 (18 cases, before costs), and less in 2021–24.

## Strategy 2: buybacks over ₹150 cr

Now: sell the shares that come back on the day they come back. Selling them 1, 3, 5 or 10 days later gave no gain that held in
both periods. Waiting 15 days gave +2.7 points in 2026 (likely range −0.6 to +6.5) on only 10 offers, and ties up the money
about twice as long.

## What this means

- **Keep the exits in [RULEBOOK.md](RULEBOOK.md).**
- **The entry matters more.** For Strategy 1, selling one minute after the open already costs a quarter of the split profit
  ([STRATEGY_SEARCH.md](STRATEGY_SEARCH.md), section 3).

## Limits

- Stops are assumed to fill 0.3% worse than the trigger. A stock that jumps to its upper circuit can do much worse.
- Strategy 5 stops are checked at the close. We have no minute prices for the days those stocks were held.
- 34 of the 590 shorts have no usable minute prices.

Code: `code/s8_exits.py`, `code/s8_minutes.py`. Every exit tried: [results/s8_exits_output.txt](results/s8_exits_output.txt).
