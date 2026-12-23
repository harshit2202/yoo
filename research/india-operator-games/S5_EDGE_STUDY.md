# Strategy 5 edge search: what predicts the split/bonus run-up?

> **Correction, 23-Dec-2026:** the returns here assume every ex-date was known by T−10. NSE had published only about half
> of the ×6-or-bigger ones by then. [STRATEGY_SEARCH.md](STRATEGY_SEARCH.md), section 2, has the corrected results.

*This is research, not investment advice. The rules in force are in [RULEBOOK.md](RULEBOOK.md), Strategy 5.*

Date: 14-Dec-2026. Question: can volume, an indicator, price action or market mood tell us which
split/bonus run-ups (buy at the T−10 close, sell at the T−1 close; T = ex-date) are worth taking?

## Short answer

- **One filter held up: the size of the ratio.** Take only events where the share count rises **5× or more**
  (1:5 or 1:10 splits, 4:1 bonuses, and combinations). It worked in 2017–2024, it kept working after Oct-2024,
  and in 2026 it split the winners from the losers.
- **Volume, RSI, moving averages, momentum, 52-week highs, candle shape and market mood did not hold up.**
  None of them gave a clear signal in 2017–Sep-2024 that then repeated after it.
- **Buy at T−10 to T−15.** Buying at T−7 or later loses about half the gain.
- **Keep the −15% emergency exit.** In 2026 it would have turned two disasters (−54.6% and −33.7%) into about
  −22% and −19%.
- **Still a weak edge in 2026 alone.** 29 trades averaged +3.1%, but the 95% range runs from −3.7% to +9.3%,
  and the result leans on a few big winners. Paper-trade it first.

## Data and method

- **Events:** NSE's official corporate-action list (split and bonus, EQ series), Sep-2017 to 16-Nov-2026,
  with a share-count ratio R ≥ 1.2. 604 events had prices.
- **Prices:** daily OHLCV, adjusted for splits and bonuses, from a public Hugging Face mirror
  (`Radha7/indian-stock-market-minute-data-backup`) up to 13-Nov-2026. On 484 overlapping events it matched
  our earlier event file: 5 events differed by more than 2 points, the largest by 4.
- **Company size:** AMFI half-yearly market-cap lists, using the last list published before the event.
  Matched on the ISIN's issuer code, then the NSE symbol, then the BSE symbol.
- **Universe:** trades at least ₹10 lakh a day and is not a top-250 company. 474 events: 311 in the learning
  period and 163 in the checking period.
- **Return:** T−10 close to T−1 close, after 0.25% costs, plus another 0.25% when the stock trades under ₹1 cr
  a day.
- **Features:** 32, all known at the T−10 close:
  - size, liquidity and the event itself;
  - price action: 5/20/60/120-day returns, distance from the 52-week high, gaps to the 50- and 200-day
    averages, RSI(14), volatility, the biggest one-day jump, the 5-day range, where it closes in the day's
    range;
  - volume: 5-day and 20-day surge against the normal level, and up-day vs down-day volume;
  - market mood: an equal-weight small-cap index vs its 50- and 200-day averages, its 20- and 60-day return,
    the share of small caps above their 50-day average, and how many splits/bonuses happened in the last
    60 days.
- **Guard against luck:**
  - Learn on ex-dates before 1-Oct-2024 and check on 1-Oct-2024 to Nov-2026.
  - Cut-offs come from the learning period and stay frozen.
  - A feature counts only if it was clear early (|t| ≥ 2) and pointed the same way later.
  - With 32 features, one or two will look good early by chance. The later check is the real test.

Scripts:
- `code/s5_edge_features.py` builds the panel (`results/s5_edge_panel.csv`).
- `code/s5_edge_tests.py` runs the feature tests (`results/s5_edge_output.txt`).
- `code/s5_edge_rules.py` tests simple rules (`results/s5_edge_rules_output.txt`).
- `code/s5_edge_stress.py` runs the stress tests (`results/s5_edge_stress_output.txt`).

## 1. What did not work

| Idea | Learning period (2017–Sep-24) | Checking period (Oct-24–Nov-26) |
|---|---|---|
| Volume surge before entry (5-day or 20-day) | no link | slightly *worse* when volume already surged (not significant) |
| Up-volume vs down-volume | no link | no link |
| RSI(14), gap to 50-day average | no link | no link |
| Gap to 200-day average, 120-day return | no link | slightly worse when far above (borderline) |
| 5/20/60-day return, return vs the market | no link | no link |
| Biggest one-day jump, volatility | no link | no link |
| Close near the day's high (buying pressure) | no link | no link |
| 5-day trading range | wide range looked good (t 3.0) | gone (t 0.0) |
| Market mood (small-cap trend, breadth) | no link | helped in 2026 (see section 5) |
| Combined model of all 32 features, retrained each year | top half beat bottom half in 2021–23 and 2025 | **failed in 2026**: top half −0.8% vs bottom half +0.5% |

Adding more indicators added noise. The combined model did worse in 2026 than the one simple filter below.

## 2. What worked: a big ratio

Here R is the share multiplier: a 1:10 split gives R = 10, and a 1:1 bonus gives R = 2.

| Period | R ≥ 5: trades, average, median, wins | R < 5: trades, average, median, wins |
|---|---|---|
| 2017 – Sep-2024 | 134, **+9.9%**, +6.1%, 84% | 177, +3.2%, +1.8%, 62% |
| Oct-2024 – Dec-2025 | 42, **+4.9%**, +3.9%, 76% | 65, +2.0%, +0.5%, 55% |
| 2026 (to mid-Nov) | 29, **+3.1%**, +1.4%, 62% | 27, **−3.6%**, −1.8%, 41% |
| Oct-2024 – Nov-2026 | 71, **+4.2%**, +3.6%, 70% | 92, +0.4%, +0.1%, 51% |

- In the checking period, the gap between big and small ratios is 3.7 points. The chance that a gap this size
  is pure luck is about 2% (bootstrap).
- R ≥ 5 was positive on average every year from 2017 to 2026 (2019 had only 1 trade).

By ratio band (average net, number of trades in brackets):

| Ratio | 2017–Sep-24 | Oct-24–Dec-25 | 2026 |
|---|---|---|---|
| under 2 | +0.3% (47) | +3.0% (6) | −0.5% (6) |
| 2 to under 3 (1:1 bonus, 1:2 split) | +4.1% (106) | +1.5% (48) | −2.7% (17) |
| 3 to under 5 | +4.6% (24) | +3.8% (11) | −12.1% (4) |
| 5 to under 10 (1:5 split) | +9.8% (80) | +2.5% (21) | −1.7% (12) |
| 10 or more (1:10 split) | +10.1% (54) | +7.3% (21) | +6.5% (17) |

- **1:10 splits held up best,** with 82% wins since Oct-2024. But this threshold was picked *after* seeing the
  checking data. In 2017–2024, 1:5 and 1:10 did equally well. So the rule uses R ≥ 5, and 1:10 deserves a
  closer watch.
- **A possible reason (a guess, not tested):** a 1:10 split takes a ₹1,000 share to ₹100. The bigger the price
  drop, the more the stock looks "cheap" to small buyers, and the more attention it gets before the date.

## 3. Other filters that held up, but overlap with the ratio

Each of these passed the early test and pointed the same way later. Each is strongly linked to big ratios.

| Filter (cut-off frozen from 2017–Sep-24) | Early | Since Oct-24 |
|---|---|---|
| Small company (AMFI market cap ≤ ₹639 cr) | +8.9% (104) | +5.5% (32) |
| Cheap after the split (post-split price ≤ ₹85) | +10.2% (104) | +4.1% (57) |
| At least 8% below the 52-week high | +7.3% (207) | +2.8% (131) |
| Big ratio + cheap after split | +13.1% (68) | +7.2% (35); 2026 +8.7% (13) |
| Big ratio + 8% below the 52-week high | +11.3% (96) | +4.8% (53) |

The combinations look better, but the samples are small and many combinations were tried. Treat them as
"nice to have", not as rules.

## 4. Timing and the emergency exit (R ≥ 5)

| Buy at | 2017–Sep-24 | Since Oct-24 | 2026 |
|---|---|---|---|
| T−20 | +14.0% | +5.4% | +1.1% |
| T−15 | +12.2% | +4.5% | +2.1% |
| **T−10** | +10.0% | +4.2% | +3.1% |
| T−7 | +5.6% | +2.2% | +0.9% |
| T−5 | +3.7% | +1.0% | +0.7% |

T−10 to T−15 is the sweet spot. Later than T−7, most of the gain is gone.

**Emergency exit** (sell when a close is 15% or more below the buy price): since Oct-2024 the average goes from
+4.2% to +4.8%, and in 2026 from +3.1% to +4.7%.
- It fired twice: LEMERITE (−54.6% held, about −22.5% with the exit) and AQYLON (−33.7% held, about −18.5%).
  LEMERITE hit lower circuits, so the next-day exit was worse (−37.7%).
- In 2017–2024 it fired once and cost a little (JINDWORLD: −4.6% held vs −17.4% with the exit).

## 5. Market mood: promising, not proven

The idea: trade only when the small-cap market is above its 200-day average at T−10.

| R ≥ 5 | Market up | Market down |
|---|---|---|
| 2017–Sep-24 | +9.9% (114) | +10.3% (20) |
| Oct-24–Dec-25 | +5.4% (31) | +3.4% (11) |
| 2026 | +7.9% (15) | −5.7% (13) |

- In 2026 this split the results sharply. Before Oct-2024 it made no difference.
- With the official Nifty Smallcap 250 index, the 2026 gap shrinks: +3.1% vs −0.8%.
- So it may be a new pattern or it may be luck. Use it only to cut size (half size when the market is down),
  not as an entry rule, until paper trades confirm it.

## 6. Doubts and limits

- **2026 alone is not proof.** R ≥ 5 in 2026: +3.1% average, 95% range −3.7% to +9.3%.
  - Without BNAGROCHEM: +1.6%. It rose +44.8% in 5% upper-circuit steps on tiny volume, in the last days of
    the data.
  - Inside the proposed rank 251–2000 universe, R ≥ 5 in 2026 was +1.1% (25 trades), vs −3.8% for R < 5.
- **Leans on a few big winners.** Since Oct-2024: +4.2% average; +2.7% without the best 3; +2.0% without the
  best 5. The median trade still made +3.6%, and 70% won.
- **Tail risk is real.** Two of 29 trades in 2026 lost 34–55% when held to T−1. Keep positions small and keep
  the −15% exit.
- **Data:** this is a public mirror, not NSE's archive. The NSE archive could not be fetched with a plain
  request, and the rules forbid working around a block. 24 of 760 ledger events had no prices (mostly
  delisted or renamed stocks), which may flatter results slightly. Costs are estimates.

## 7. Proposed change to Strategy 5 (applied 14-Dec-2026, with changes)

**Applied in [RULEBOOK.md](RULEBOOK.md), with these changes:**
- the ratio filter is ×6 or more, not ×5 (your choice);
- the size is 33% of the account per trade, with at most 3 open (your choice);
- it goes live at that size with no paper stage; Rule 8's kill switch takes the place of one.

Plain ×5 averaged +0.8% since Oct-2024 (31 trades) and −2.7% in 2026, while ×10 averaged +6.7%. Before 2024 the
two were equal, so this cut-off uses the recent data. The account-level backtest of the final rules is in
[code/s5_rulebook_backtest.py](code/s5_rulebook_backtest.py).

The original proposal follows.


Add one filter to the Strategy 5 proposal:

1. **Ratio filter:** only events where the share count rises 5× or more (1:5 or 1:10 splits, 4:1 or larger
   bonuses, or a split plus bonus that multiplies to ≥ 5).
2. **Entry:** T−10 (T−15 is fine if known by then). Skip if first known after T−7.
3. **Keep:** the −15% emergency exit, the liquidity check, max 5 positions, and paper first.
4. **Optional, unproven:** half size when the Nifty Smallcap 250 is below its 200-day average at entry.

Expect about 30 such trades a year (71 in the 26 months since Oct-2024).

## 8. The 2026 trades with R ≥ 5 (to 16-Nov)

Universe: liquid, not top 250. Buy at the T−10 close, sell at the T−1 close. Net is after costs, with no
emergency exit.

| Ex-date | Symbol | Type | Shares × | Mcap ₹ cr | Buy (T−10) | Sell (T−1) | Net |
|---|---|---|---|---|---|---|---|
| 2026-01-14 | AJMERA | split | ×5 | 3,803 | 2025-12-31 | 2026-01-13 | −5.5% |
| 2026-01-16 | BESTAGRO | bonus+split | ×15 | 895 | 2026-01-01 | 2026-01-14 | +13.3% |
| 2026-02-13 | DELPHIFX | bonus+split | ×15 | 300 | 2026-02-01 | 2026-02-12 | +4.2% |
| 2026-02-26 | ANGELONE | split | ×10 | 22,909 | 2026-02-12 | 2026-02-25 | −9.8% |
| 2026-03-05 | AQYLON | split | ×10 | 2,820 | 2026-02-18 | 2026-03-04 | −33.7% |
| 2026-03-06 | SILVERTUC | bonus+split | ×10 | 961 | 2026-02-19 | 2026-03-05 | +0.2% |
| 2026-03-09 | CUPID | bonus | ×5 | 6,516 | 2026-02-20 | 2026-03-06 | −5.7% |
| 2026-03-25 | V2RETAIL | split | ×10 | 7,235 | 2026-03-11 | 2026-03-24 | −2.3% |
| 2026-04-17 | PASHUPATI | split | ×10 | 1,180 | 2026-04-01 | 2026-04-16 | +1.4% |
| 2026-04-24 | AHCL | bonus+split | ×10 | 716 | 2026-04-09 | 2026-04-23 | +18.0% |
| 2026-05-05 | AVROIND | split | ×10 | 188 | 2026-04-20 | 2026-05-04 | +1.0% |
| 2026-05-29 | LEMERITE | split | ×5 | 1,242 | 2026-05-14 | 2026-05-27 | −54.6% |
| 2026-06-05 | E2E | split | ×10 | 5,240 | 2026-05-21 | 2026-06-04 | +26.3% |
| 2026-06-19 | DBEIL | split | ×10 | 658 | 2026-06-05 | 2026-06-18 | +10.2% |
| 2026-06-24 | KOTYARK | bonus | ×11 | n/a | 2026-06-10 | 2026-06-23 | +11.0% |
| 2026-06-24 | ZFCVINDIA | bonus | ×6 | 25,710 | 2026-06-10 | 2026-06-23 | +9.1% |
| 2026-07-03 | KRISHANA | split | ×5 | 3,514 | 2026-06-18 | 2026-07-02 | +3.6% |
| 2026-07-03 | MBAPL | split | ×5 | 4,309 | 2026-06-18 | 2026-07-02 | +6.5% |
| 2026-07-10 | MWL | split | ×10 | 1,011 | 2026-06-25 | 2026-07-09 | −0.5% |
| 2026-07-24 | JLHL | split | ×5 | 8,479 | 2026-07-10 | 2026-07-23 | +7.9% |
| 2026-08-05 | TEMBO | split | ×10 | 900 | 2026-07-22 | 2026-08-04 | +8.9% |
| 2026-09-04 | TCC | split | ×5 | 1,821 | 2026-08-21 | 2026-09-03 | −7.9% |
| 2026-09-22 | TAALTECH | split | ×5 | 934 | 2026-09-07 | 2026-09-21 | +28.5% |
| 2026-10-08 | BUILDPRO | split | ×5 | 2,392 | 2026-09-23 | 2026-10-07 | +0.5% |
| 2026-10-16 | BANSALWIRE | split | ×5 | 4,485 | 2026-10-01 | 2026-10-15 | −2.6% |
| 2026-10-22 | JSWDULUX | split | ×10 | 13,664 | 2026-10-07 | 2026-10-21 | −1.3% |
| 2026-11-05 | GNRL | split | ×10 | 1,268 | 2026-10-22 | 2026-11-04 | +18.4% |
| 2026-11-06 | KMEW | split | ×5 | 4,419 | 2026-10-23 | 2026-11-05 | −0.4% |
| 2026-11-16 | BNAGROCHEM | split | ×10 | 2,754 | 2026-11-02 | 2026-11-13 | +44.8% (doubtful) |

Average +3.1% (+1.6% without BNAGROCHEM); 62% wins. With the −15% exit: +4.7%.

See SIZE_STUDY.md for the size findings this builds on.
