# Size study: does the bonus/split run-up depend on company size? (Dec 2026)

*Research, not investment advice. Past returns don't promise future ones. All figures are backtest estimates.*

## The question

The "run-up long" (buy at the close 10 sessions before the ex-date, sell at the close the day before) looked like
it was dying: +6.5% in 2024, +2.4% in 2025, −1.4% in 2026 so far ([README](README.md), update of Dec-2026).
Maybe it only stopped working for small companies, and still works for big ones?

## Short answer

It is the other way round.

1. **Big companies never had much of a run-up.** For the top 250 companies (SEBI large + mid caps) the run-up was
   +0.7% above same-size stocks, which is not distinguishable from zero. That leaves about +1.1% before tax after
   costs. Their *bonuses* since Oct-2024 average ~0%.
2. **The run-up lives in smaller companies:** rank 251–2000, about ₹390 cr to ₹34,000 cr market cap today. The
   strongest group is rank 1001–2000 (about ₹390–2,840 cr): +6.1% above same-size stocks, 73% of events up.
3. **It did not die in 2025 for small companies.** Measured against other stocks of the same size, rank 251–2000
   still made +2.9% from Oct-2024 to Dec-2025. Much of the drop in the raw numbers was the 2025 small-cap market
   falling, not the effect fading.
4. **2026 is the real warning.** Rank 251–2000 lost 3.3% per trade after costs (median −1.3%, n=17, data to Jul-2026).
   That is a small sample hit by a few blow-ups (AQYLON −34%, SKMEGGPROD −20%), but it is negative.
5. **The fade after the ex-date (Strategy 1) works for every size,** big companies included. Since Oct-2024 the
   T+1 short on top-500 stocks made +1.4% per trade after costs, with 73% wins (n=37).

## Data and method

- **Events:** the 596 bonuses and splits in [results/bonus_split_events.csv](results/bonus_split_events.csv)
  (Sep-2017 to Jul-2026, two ETF unit splits removed). Returns are already adjusted for the split/bonus.
- **Size:** AMFI's half-yearly "Average Market Capitalisation of listed companies" lists (Dec-2017 to Jun-2026),
  the same lists SEBI uses for large/mid/small cap ([AMFI](https://www.amfiindia.com/otherdata/categorisation-of-stocks)).
  Each event uses the last list that ended **before** its ex-date, so there is no look-ahead (newly listed stocks
  use their first list). 567 events matched; the 29 that didn't are all SME-platform stocks, kept as their own group.
- **Size groups by AMFI rank:** 1–250 large+mid, 251–500 small, 501–1000 micro, 1001–2000 nano, 2000+ tiny.
  On the Jun-2026 list, rank 250 ≈ ₹33,700 cr, rank 500 ≈ ₹12,200 cr, rank 1000 ≈ ₹2,840 cr, rank 2000 ≈ ₹390 cr.
- **"Above same-size stocks" (abnormal):** the event's return minus the average return of every other NSE EQ
  stock in the same size group over the same days (prices from the public NSE bhavcopy mirror in
  [code/README.md](code/README.md)). This removes the 2021–24 small-cap boom and the 2025 small-cap fall.
- **Costs:** 0.25% round trip, plus 0.25% when the stock trades under ₹1 cr a day (same as the main backtest).
- Code: [code/size_study.py](code/size_study.py). Full output: [results/size_study_output.txt](results/size_study_output.txt).
  Per-event file: [results/size_study_events.csv](results/size_study_events.csv).

## 1. Run-up (T−10 close → T−1 close) by size, all years

| Size (AMFI rank) | Events | Raw mean | Raw median | Above same-size stocks | t-stat | After costs | Up |
|---|---|---|---|---|---|---|---|
| Large+mid (1–250) | 108 | +1.4% | +1.7% | **+0.7%** | 1.3 | +1.1% | 60% |
| Small (251–500) | 82 | +3.7% | +1.8% | +3.7% | 3.8 | +3.5% | 66% |
| Micro (501–1000) | 158 | +2.2% | +2.0% | +2.4% | 4.2 | +1.9% | 64% |
| Nano (1001–2000) | 182 | +7.3% | +5.2% | **+6.1%** | 6.3 | +7.0% | 73% |
| Tiny (2000+) | 34 | +5.4% | +4.5% | +4.6% | 2.3 | +4.9% | 71% |
| SME platform | 29 | +2.0% | +3.4% | +2.1% | 1.0 | +1.6% | 52% |

A t-stat above about 2 means the result is unlikely to be luck. Only the large+mid group fails that test.

**Regression check** (abnormal run-up on size, era and type, 564 events, robust errors):
- Every 10× bigger market cap → **2.0 points less run-up** (t = −3.9). With a separate effect for each year,
  it is −1.8 points (t = −4.0). So the size effect is not just the boom years.
- A bigger ratio (1:10 split vs 1:2) → bigger run-up (t = +2.7).
- How actively the stock trades, relative to its size, adds nothing (t = −0.1).
- The size effect did not change after Oct-2024 (t = +0.5).

## 2. By era

After costs (what you would have earned), and above same-size stocks:

| Group | 2017–20 | 2021–Sep 2024 boom | Oct 2024–2025 | 2026 (to Jul) |
|---|---|---|---|---|
| Top 250: after costs | +0.3% (n=43) | +2.5% (n=39) | **0.0%** (n=21, 38% up) | +2.5% (n=5) |
| Top 250: above same-size | +0.2% | +1.1% | +0.4% | +2.4% |
| Rank 251–2000: after costs | +2.6% (n=59) | +6.6% (n=232) | +2.1% (n=116) | **−3.3%** (n=17, median −1.3%) |
| Rank 251–2000: above same-size | +3.8% | +5.6% | **+2.9%** | −3.5% |
| Rank 2000+: after costs | – | +4.9% (n=20) | +6.2% (n=13) | n=2 |

Top 250 made money only in the boom, when everything rose. Big companies' 2026 number (+2.5%) is on 5 events.
That is too few to act on.

**Split or bonus, since Oct-2024** (above same-size stocks):
- Top 500: bonuses **+0.1%** (n=21, 38% up), splits +2.1% (n=20, 65% up).
- Below 500: bonuses +2.7% (n=70), splits +3.1% (n=69).

The Oct-2024 rule (bonus shares tradable at T+2) seems to have killed the bonus run-up in bigger companies.

**The event mix shifted to small companies.** Nano, tiny and SME stocks were 0% of events in 2017, 13% in 2019,
36% in 2021 and about half from 2023 to 2026. The all-events average is now mostly a small-company number.

## 3. After the ex-date (Strategy 1, the fade) by size

Open-to-close on T+1 (negative is good for the short):

| Size | Events | T+1 mean | Falls | T+2 mean | Next 20 days vs same-size |
|---|---|---|---|---|---|
| Large+mid (1–250) | 108 | −1.0% | 75% | −0.9% | −2.2% |
| Small (251–500) | 82 | −1.4% | 70% | −1.6% | −8.0% |
| Micro (501–1000) | 158 | −1.2% | 75% | −1.9% | −5.9% |
| Nano (1001–2000) | 184 | −1.9% | 76% | −1.9% | −9.5% |
| Tiny (2000+) | 35 | −3.1% | 83% | −1.7% | −9.0% |
| SME platform | 29 | −1.4% | 76% | 0.0% | −6.0% |

T+1 short after 0.3% cost:
- Top 500: +1.4% per trade, 73% wins from Oct-2024 to 2025 (n=37); +1.3%, 90% wins in 2026 (n=10).
- Below 500: +1.0%, 61% wins from Oct-2024 to 2025 (n=130); +2.2%, 75% wins in 2026 (n=16).

The fade is bigger in small companies, but it is real in big ones too. Big companies usually pass the rulebook's
checks (EQ, 20% band or F&O, on the MIS list, no surveillance), so they are often the *easier* Strategy 1 trades.
One thing to watch: T+2 on top-500 stocks rose +1.0% in 2026 (n=10).

## 4. Outside studies

- Marisetty and Madasu (2021, *International Journal of Business and Management* 16(8)) studied 152 bonus and 181
  split announcements in BSE 500 firms, split into large, mid and small caps. They report a size effect for bonus
  announcements and say there is no strong evidence of a reaction in large caps. That paper covers the announcement
  date, not the record date, and excludes companies outside the BSE 500 (where we find the biggest effect).
- Thirunellai (2014, NSE/S.P. Jain student research paper) studied index-stock splits and found better liquidity
  after splits. It has no size breakdown of returns.
- Our own result agrees with the general pattern: the smaller and more retail-owned the company, the bigger the
  "get the free shares" buying before the record date, and the bigger the fall after it.

## What this means for you

1. **Don't buy big companies for a split or bonus run-up.** For the top 250 the edge is about zero after costs.
   Example: Bosch (record date 23-Dec) is a large cap, so skip the run-up buy. Its T+1 short on 24-Dec will be
   checked by the engine as a normal Strategy 1 trade.
2. **If the run-up leg is ever traded again, use rank 251–2000 only** (about ₹390 cr to ₹34,000 cr). Rank
   1001–2000 is the strongest, but those stocks trade only ~₹1.6 cr a day, so keep each order under 5% of that.
3. **Keep it on paper for now.** The 2026 numbers for that group are negative (n=17). Wait for live paper results
   before using real money.
4. **Strategy 1 (the short) needs no change.** It works across sizes, including big companies.

No rule in [RULEBOOK.md](RULEBOOK.md) was changed by this study.

## Limits

- The T−10 entry assumes the record date is public 10 sessions ahead. That is usual for splits; some bonuses are
  announced later (see the T−10 assumptions note in README).
- The data ends in Jul-2026. Aug–Dec 2026 events are not in it.
- AMFI ranks are six-month averages, so a stock that ran up fast may be ranked below its current size.
- Many cells in the era tables have fewer than 20 events. Trust the size pattern (t-stats 4–6), not single cells.

## Update: all of 2026 so far (Jan to mid-Nov), with the proposed Strategy 5 rules

The event file stops in Jul-2026. Jul–Nov 2026 events come from NSE's official corporate-action list, and their
prices from a public mirror (Hugging Face `Radha7/indian-stock-market-minute-data`, prices to 13-Nov-2026). On the
26 overlapping 2026 events the mirror matches our data within 0.5%. Code: [code/s5_2026_check.py](code/s5_2026_check.py).
Every trade: [results/s5_2026_trades.csv](results/s5_2026_trades.csv) (prices there are adjusted for later splits;
use the % columns). Rule tests: [code/s5_variants.py](code/s5_variants.py),
[results/s5_variants_output.txt](results/s5_variants_output.txt).

Proposed rules (rank 251–2000, ≥ ₹10 lakh a day, not up > 40% in the 20 days before, buy T−10 close, sell T−1
close), after costs:

| Period | Trades | Mean | Median | Wins |
|---|---|---|---|---|
| 2024 | 76 | +8.1% | +5.1% | 76% |
| 2025 | 80 | +1.8% | +1.9% | 59% |
| Jan–Jun 2026 | 14 | −4.6% | −3.0% | 29% |
| Jul–Nov 2026 | 20 | +0.1% | −0.6% | 45% |
| **2026 so far** | **34** | **−1.8%** | **−1.3%** | **38%** |

(2024 and 2025 rows: NSE EQ stocks with clean price paths, from `s5_variants_output.txt`.)

- Biggest 2026 winners: TDPOWERSYS +23.9%, RMDRIP +16.0%, BRIGADE +9.6%, TEMBO +8.9%, JLHL +7.9%.
- Biggest 2026 losers: AQYLON −33.9%, HARDWYN −20.1%, SKMEGGPROD −20.0%, ANGELONE −10.0%, GOLDIAM −9.8%.
- Top-250 companies in 2026: +2.5% (5 events, too few to read anything into).

**Reading:** 2026 is negative, and 2024 → 2025 → 2026 (+8.1% → +1.8% → −1.8%) looks like a real fade of the edge,
not one bad patch. The second half of 2026 is about flat. Strategy 5 has no live edge right now: paper only.

**Update, 14-Dec-2026:** Strategy 5 is now in [RULEBOOK.md](RULEBOOK.md), with only ×6-or-bigger ratios. That filter
turns 2026 positive (+6.6% a trade, 18 trades). The full study is in [S5_EDGE_STUDY.md](S5_EDGE_STUDY.md).
