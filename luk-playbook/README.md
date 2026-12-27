# Luk playbook backtest

Can Martin Luk's published swing-trading rules (TraderLion podcast summary) be turned into an algorithm that makes 200% every year?

**Answer: no version tested did that on years it had not been tuned on.** Research only, not financial advice.

![Summary](results/summary.png)

## Results on 2024, 2025 and 2026 (to Dec 24)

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

- Yahoo has no delisted companies. An equal-weight basket of the surviving stocks tracked real mid- and small-cap ETFs closely, but fast movers that later failed are still missing.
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
```
