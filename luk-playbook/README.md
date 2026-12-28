# Luk playbook backtest

Can Martin Luk's published swing-trading rules (TraderLion podcast summary) be turned into an algorithm that makes 200% every year?

**Answer: no.** No version did that on years it had not been tuned on, without leverage that wiped the account out in earlier years. The best honest version made +53%, +56% and +52% in 2024, 2025 and 2026, but only about 4% a year in 2005-2017. Research only, not financial advice.

![22 years](results/summary2.png)

## Round two: 25 years of data, new markets, bigger models

| Unleveraged, after costs | 2024 | 2025 | 2026 (to Dec 24) | 2005-2017 per year | 2018-2023 per year | Worst drop 2005-2026 |
|---|---|---|---|---|---|---|
| **Version 2**: tree model + playbook filters, 100% long / 50% short | +53% | +56% | +52% | +4% | +22% (chosen here) | -59% |
| **Version 3**: trees + neural net, chosen on 2005-2023 | +26% | +15% | +12% | +12% (chosen here) | +10% (chosen here) | -22% |
| **Version 4**: trees trained on stocks down to $5M a day, chosen on 2005-2023 | +44% | +23% | +7% | +12% (chosen here) | +12% (chosen here) | -27% |
| QQQ, buy and hold, no dividends | +25% | +20% | +11% | +11% | | |

- All three versions were committed before their 2024-2026 run. An earlier, simpler version of the model had already been looked at on 2024-2026 (about +37% a year), so those years are not perfectly unseen.
- **4x leverage on version 2 shows +244%, +235% and +222% in 2024-2026.** It is not a pass: the multiple was picked after seeing the result, it means 400% long and 200% short in volatile stocks, and the same setting turned $10,000 into $101 between 2005 and 2012.
- Leverage uses 6% interest on borrowed money. An earlier formula also charged interest on the shorts; `levgrid.py` has the corrected figures for all years.
- With perfect leverage, a 50% chance of three 200% years in a row needs a Sharpe ratio of 2.3. Version 2 has 0.73 over 2005-2026 and 1.95 in 2024-2026 (`ceiling.py`).

Checks on version 2 in 2024-2026 (`audit2.py`): features do not change when future data is removed; an independent recalculation of book 1's longs matches; acting 5 days late still makes 49% a year; without its 10 best names 32%; with a 30% short-borrow fee 35%; 40 runs with random scores and the same filters made 7% a year at the median, 11% at best. Retrained with four other random seeds (`seeds.py`) it made 46-52% a year, so about 50% is a fairer figure than the original run's 54%.

What failed:

- The round-one locked strategies on new data: US 1999-2008 -2% a year, US 2009-2017 -11%, India 2009-2026 -12%, crypto 2018-2026 -13%.
- Luk's setups with tight stops, even when the 25-year model picks them (`luk_ml.py`): the top 50 tuned on 2005-2017 made 11% a year there and 0% in 2018-2023.
- A deep network reading raw 128-day charts (`model_seq.py`): ranking skill 0.012 against 0.048 for the trees.
- Stocks trading $5-50M a day (`small.py`, `small_wf.py`, `small_port.py`): the model ranks them no better than large ones and they cost more to trade, so the selection went back to large stocks. Versions 3 and 4 were built separately and both level off at a Sharpe ratio of 0.8-0.9 over 2005-2023.
- Fund trend-following, a pullback book and a market-neutral crypto book: none improved the result.

Indian stocks, 2018-2026: version 2 (long only) made 24% a year with a 58% drop, version 3 made 8% with a 20% drop. India was part of version 2's training data, but only earlier years at each step.

About 220,000 strategy versions were generated over both rounds.

## Round one: his setups as rules, results on 2024-2026 (to Dec 24)

![Round one](results/summary.png)

Rules were tuned on 2018-2023 and committed (`results/frozen.json`) before these years were run.

| | 2024 | 2025 | 2026 | Per year | Worst drop |
|---|---|---|---|---|---|
| **Locked blend of six strategies** (main result) | +41% | +176% | -12% | +51% | -54% |
| Same, 1.5x leverage | +42% | +268% | -32% | +53% | -71% |
| Same, max 1% risk per trade and 25% positions | +5% | +44% | +12% | +19% | -20% |
| His rules literally, plus "recent big gap" | -2% | -53% | -7% | -25% | -68% |
| Hourly undercut-and-reclaim entries | -56% | -34% | -66% | -54% | -92% |
| Re-tuned every January (2024 = locked blend) | +41% | +119% | -36% | | -74% in 2026 |
| Second look: 40-strategy blend with volatility and small-cap brake | +59% | +231% | +1% | +76% | -66% |
| QQQ, buy and hold | +25% | +20% | +11% | +19% | -23% |

The 1%-risk row was run after the main result was known. The "second look" was chosen on 2018-2023, but after the test years had been opened, so it is weaker evidence.

## Why a 200%-a-year backtest should not be trusted

- About 160,000 strategy versions were generated. Tuned directly on 2024-2026, one made 700%+ in every year. In 2018-2023 the same rules had a 98.7% drawdown and lost money in four of six years.
- Re-tuned on 2020-2025, the strategy showed 217% a year, then lost 36% in 2026.
- Probability of backtest overfitting for the first search: 0.51.
- The locked blend's 51% a year falls to 5% without its 10 best trades out of 823, and to 19% if entries wait for the next morning.
- Simulating 3-year paths from the 2024-2026 returns gives about a 2% chance of 200% in all three years at the best leverage.

## What helped and what did not (2018-2023)

- Helped: strong, fast, liquid stocks (strength rank above 80, daily range above 5%, over $200M a day), Nasdaq above its 21 EMA, long only.
- Did not help: his short setups, tighter entry filters, and bigger models (LightGBM with 127 leaves and a convolutional network on 2.26 million stock-days; best +1.9% a year).

## Limits

- Yahoo has no delisted companies (checked: Lehman, Silicon Valley Bank, Twitter and 38 others return nothing). This flatters every result, older years most. An equal-weight basket of the surviving stocks tracked real mid- and small-cap ETFs closely, but fast movers that later failed are still missing.
- Main results buy at the close using that day's close. In practice that means deciding a few minutes earlier.
- No earnings dates, news, 1-minute bars, halts, borrow availability or taxes. His discretion is not modelled.

## Run it

```
python -m venv .venv && .venv/bin/pip install -r requirements.txt && cd src
../.venv/bin/python download.py && ../.venv/bin/python panel.py && ../.venv/bin/python setups.py
../.venv/bin/python hourly.py && ../.venv/bin/python intraday.py          # hourly entries
../.venv/bin/python model_events.py && ../.venv/bin/python model_events2.py
../.venv/bin/python search.py 1000 41000 search1.pkl && ../.venv/bin/python overfit.py search1.pkl
../.venv/bin/python evolve.py && ../.venv/bin/python robust.py && ../.venv/bin/python checks.py
../.venv/bin/python final_test.py && ../.venv/bin/python audit_test.py && ../.venv/bin/python walkfwd.py
../.venv/bin/python scan.py                                               # today's setups from the locked rules
# round two
../.venv/bin/python download_long.py us && ../.venv/bin/python download_long.py india && ../.venv/bin/python download_long.py coin
../.venv/bin/python markets.py us_a us_b india coin && ../.venv/bin/python new_markets.py us_a us_b india coin
../.venv/bin/python model_long.py && ../.venv/bin/python model_exp.py && ../.venv/bin/python model_wf.py && ../.venv/bin/python port_dev.py
../.venv/bin/python final2.py test && ../.venv/bin/python audit2.py && ../.venv/bin/python model_old.py
../.venv/bin/python model_nn.py && ../.venv/bin/python dev19.py && ../.venv/bin/python final3.py test && ../.venv/bin/python levgrid.py
../.venv/bin/python small.py build bias && ../.venv/bin/python small_wf.py && ../.venv/bin/python small_port.py dev && ../.venv/bin/python small_port.py test
../.venv/bin/python scan2.py                                              # today's watchlist from version 2
```
