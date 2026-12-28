# Backtest: 8/21 EMA Break & Retest

Source: [post by @RealJGBanks, 27 Dec 2026](https://x.com/realjgbanks/status/2137254855089517032).
Period: 28 Dec 2022 – 24 Dec 2026. Symbols: SPY, QQQ, NVDA, TSLA, AAPL, AMZN, META, MSFT, GOOGL, AMD.

## Result

No edge. Before costs the rules break even; after costs they lose.

| | Trades | Win rate | Avg win / loss | Before costs | After costs (95% range) |
|---|---|---|---|---|---|
| SPY + QQQ | 4,276 | 44.6% | +1.17R / −0.95R | −0.007R | −0.068R (−0.112 to −0.023) |
| 8 stocks | 15,246 | 45.0% | +1.12R / −0.95R | −0.016R | −0.101R (−0.126 to −0.077) |

1R = amount risked on the trade. Assumed round-trip cost: 1 bp for SPY/QQQ, 3 bp for stocks.

- **Account:** $100k on SPY at 1% risk per trade (4x leverage cap) ends at $46k; with zero costs, $103k. Buy and hold: $197k, price only.
- **Rule changes:** of 29 versions, 1 is positive after costs on SPY+QQQ (daily S/R only, range includes zero) and 0 on the stocks.
- **Key levels:** moving the levels to random nearby prices did as well or better in 98% of 200 runs on SPY+QQQ and 87.5% on the stocks.
- **Tuning:** 600 combinations were tuned on the first two years. One corner (daily S/R only, before 11:00, 0.05 ADR retest zone and stop buffer, hold to close) made +0.14R on the next two years. It then made +0.03R on the untuned stocks and +0.03R (−0.14 to +0.21; −3.3 bp) on SPY+QQQ in 2019–2022, so it is not established.
- **Prior period:** the posted rules on SPY+QQQ in 2019–2022 made −0.044R after costs.
- **Options:** modelled SPY 0DTE at-the-money options lose about 6–9% of premium per trade at IV = 0.65 x VIX, more at higher IV. This is a Black-Scholes estimate, not real option quotes.

![equity](results/equity.png)
![variants](results/variants.png)

## Rules tested

The post leaves details open. The baseline choices are at the top of `engine.py` and were fixed before the first run; alternatives are the variants in `study.py`.

## Checks

`audit.py`: an independent rewrite reproduces all 2,151 SPY trades; scrambling future data never changes past entries (40 trials); random-walk data gives about 0R; a second data feed gives the same conclusion.

## Limits

- Discretionary judgement (news, choosing the "best" setups, scaling out) is not modelled.
- SPY is missing 6 of 1,002 sessions. From Oct 2026 fills use 5-minute instead of 1-minute bars.
- Apr–Sep 2026 bars come from a thinner feed; its premarket highs/lows come from a separate, exact source.

## Reproduce

Raw data is not included. Sources: [1-minute bars to Mar 2026](https://huggingface.co/datasets/DissidentAI/OHLCV-1m-PARQUET_1992_2026_MARKET_DATA) (credited to Finnhub; check their terms), [Mar 2025–Sep 2026](https://huggingface.co/datasets/sujalgawas/trade-1min-stock-5-yrs) saved as `ext/s0.parquet` and `ext/s1.parquet`, Yahoo Finance for daily bars and Oct–Dec 2026, and Equibles 190-minute bars for Apr–Sep 2026 premarket levels.

```
python fetch/hf_get.py $BT_DATA; python fetch/yahoo_get.py $BT_DATA; python fetch/y1h.py $BT_DATA; python fetch/build.py $BT_DATA
export BT_DATA=... BT_PM=...   # BT_PM: folder with the Equibles JSON responses
python audit.py; python study.py; python extra.py; python survivor.py; python chart.py
```

Not financial advice.
