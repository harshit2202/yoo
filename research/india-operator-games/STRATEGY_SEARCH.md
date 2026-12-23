# Can a small account double every year? The December 2026 strategy search

*Research, not investment advice. Backtests on NSE prices, 2017 to 13-Nov-2026, before tax. Written 23-Dec-2026.*

## Short answer

1. **The best thing we have is the two current rule sets run on one account:** Strategy 5 (buy big splits before the
   ex-date) and Strategy 1 (short them after it). They use the money at different times, so they add up.
2. **It doubled the account in one year out of six (2024).** It made +88% in 2025 and +34% in 2026 to mid-November.
   Over the last 3 years that is 123% a year on paper, or 66% to 93% a year with stricter assumptions about the shorts.
3. **Strategy 5's earlier numbers were too high.** They assumed every ex-date was known 10 trading days ahead. NSE had
   published only about half of them by then. Corrected, it made 37% a year over the last 3 years, not 56%.
4. **None of the roughly 45 other ideas beat it.** Most popular ones lose money after costs in 2025–26 (section 5).

## 1. Strategy 1: splits against bonuses

Short at the open and cover at the close, on each of the two days after the ex-date, 4% stop, before costs.
Last 3 years (14-Nov-2023 to 13-Nov-2026):

| | Trades | Average | Typical | Won | Stop hit |
|---|---|---|---|---|---|
| Splits | 196 | **+2.57%** | +2.38% | 76% | 11% |
| Bonuses | 156 | +0.76% | +1.19% | 62% | 17% |

Average per trade by year (number of trades):

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Splits | +0.60% (28) | +0.74% (48) | +1.25% (36) | +3.29% (79) | +2.34% (67) | +1.73% (49) |
| Bonuses | +2.45% (39) | +0.97% (60) | +0.97% (37) | +1.02% (64) | +0.66% (49) | +0.35% (37) |

Costs are about 0.8% a trade, so bonuses now make roughly nothing. Splits were *not* better in 2021–22; the gap
opened in 2023.

## 2. Strategy 5, corrected for when the ex-date became public

The rulebook buys at the close on T−10, or on the day after we learn the ex-date if that is later, and never after T−7.
The earlier backtest skipped that check and bought everything on T−10. This one uses the time NSE published each record
date, read from NSE's announcements page for 178 of 184 splits and bonuses of ×5 or more since 2021. The other 6 have no
notice we could find and are not traded.

- About half of the ex-dates (51% of the ×6-or-bigger events) could be bought on T−10, and 88% by T−7.
- Buying later matters because the price rises steadily into the ex-date.

| Strategy 5 alone | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 to 13-Nov | Last 3 years | Average trade |
|---|---|---|---|---|---|---|---|---|
| Before: every ex-date known by T−10 | +22% | +62% | +86% | +104% | +34% | +32% | ×3.8 (56% a year) | +7.5%, 80% won |
| **Corrected: bought after the notice** | +12% | +36% | +78% | +65% | +30% | +16% | **×2.6 (37% a year)** | +5.8%, 74% won |

BNAGROCHEM is left out of both rows because its last prices look unreliable. Corrected again later on 23-Dec-2026: Gujarat
Natural Resources (+18.4%) had been left out for lack of a notice date, which cost 2026 seven points. The dates are in
[results/s7_s5_record_date_notices.csv](results/s7_s5_record_date_notices.csv).

## 3. Both strategies on one account

Rules as in the rulebook, no borrowed money. Strategy 5 gets the cash first (33% a trade, at most 3 open). Strategy 1
uses what is free that morning (50% in a split, 25% in a bonus, at most 2 a day). Costs: 0.8% on each short, and 0.25%
or more on each buy.

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 to 13-Nov | Last 3 years | Worst fall |
|---|---|---|---|---|---|---|---|---|
| Strategy 5 alone | +12% | +36% | +78% | +65% | +30% | +16% | ×2.6 (37% a year) | −11% |
| Strategy 1 alone | +13% | 0% | +9% | +171% | +61% | +19% | ×5.3 (74% a year) | −11% |
| **Both, shorts filled at the open** | +27% | +35% | +85% | +323% | +88% | +34% | **×11.1 (123% a year)** | −14% |
| Both, only shorts on the broker's intraday list | +26% | +32% | +91% | +217% | +78% | +26% | ×7.2 (93% a year) | −19% |
| Both, shorts at the real 9:16 price | n/a | +20% | +87% | +217% | +58% | +31% | ×6.7 (88% a year) | −10% |
| Both, 9:16 price and broker's list | n/a | +21% | +90% | +145% | +51% | +23% | ×4.6 (66% a year) | −15% |
| Both, 1.5% costs on each short | +7% | +3% | +55% | +198% | +41% | +7% | ×4.6 (66% a year) | −20% |
| Both, without the 10 best shorts and 5 best buys | +27% | +35% | +85% | +225% | +50% | +3% | ×5.2 (74% a year) | −19% |

The broker's list is Zerodha's public margin list of 21-Dec-2026. It covers 307 of the last 3 years' 352 shorts. Past
lists are not available, so this is an approximation.

**2024 is most of the result.** Drawing one random year from 20-day blocks of the account's own history:

| Drawn from | Typical year | Bad year (1 in 10) | Chance of doubling |
|---|---|---|---|
| Last 3 years | +129% | +70% | 71% |
| 2025 and 2026 only | +68% | +31% | 20% |
| 2021 to 2023 only | +46% | +12% | 8% |

The middle row is the fair guess for now, and it still assumes every short is filled at the opening price.

### Two trade lists for Strategy 1

The table above and the older list in `results/strategy1_v2_trades.csv` don't hold the same trades. The results match
wherever they overlap, but each list misses some: this one lacks companies that were renamed or delisted, and the older
one lacks about 50 events. Merged, the picture is the same, with 2024 even larger:

| | 2023 | 2024 | 2025 | 2026 to 13-Nov | Last 3 years | Worst fall |
|---|---|---|---|---|---|---|
| Strategy 1 alone | +13% | +231% | +53% | +20% | ×6.1 (83% a year) | −11% |
| Both | +89% | +412% | +84% | +36% | ×13.2 (137% a year) | −12% |
| Both, only shorts on the broker's intraday list | +95% | +242% | +75% | +27% | ×7.7 (98% a year) | −18% |

### Could the shorts really have been filled?

Each short since January 2022 was priced again on 1-minute bars (520 of 526 have data), with the 4% stop checked minute
by minute and the cover at 3:15 pm. Average per trade, last 3 years, before costs:

| Short at | Splits | Bonuses |
|---|---|---|
| Official opening price, daily data | +2.62% | +0.76% |
| Start of the 9:15 bar | +2.55% | +0.83% |
| 9:16 | +1.92% | +0.82% |
| 9:20 | +1.07% | +0.44% |
| 9:30 | +0.65% | +0.20% |
| 10:00 | +0.42% | +0.08% |

The result is real at the open and fades fast. One minute late costs a quarter of the split profit before costs, and after 9:20 there
is little left once costs are paid. Minute bars don't show how many shares were on offer, so only live fills can settle
the last part.

### What this means for trading

- **Place the short in the pre-open window (9:05–9:08),** as Strategy 1's Rule 4 says. If you miss it by more than a few
  minutes, skip the trade.
- **Prefer splits.** With splits only, the account does as well (×11.2 against ×11.1) with fewer trades.
- **The stages still apply.** Strategy 1 starts at 1 share a trade. The table above needs Stage 2, which takes 20 live
  trades averaging +0.8% or more after costs.
- **Bigger Strategy 5 trades are not worth it.** 50% × 2 trades gave ×13.8 with a −19% fall, and 100% × 1 gave ×20.0 with
  a −26% fall. One stock that crashes or gets suspended would take half or all of the account with it.

## 4. What to change

- **Rules:** nothing. [RULEBOOK.md](RULEBOOK.md) already waits for the notice and already says how the two strategies
  share the cash.
- **Expected returns:** the "What to expect" figures for Strategy 5 in the rulebook are the old, too-high ones. They
  need the corrected row from section 2.

## 5. What was tried and rejected

Average / typical result per trade after costs. Full output: [results/s7_idea_scan_output.txt](results/s7_idea_scan_output.txt).

| Idea | 2017–22 | 2023–24 | 2025–26 | Verdict |
|---|---|---|---|---|
| Short a stock that opens 3%+ higher, cover at the close | +0.53 / +0.33% | +0.48 / +0.41% | −0.31 / −0.35% | Stopped working |
| Short after a 25%+ run in 5 days | +0.17 / −0.38% | 0.00 / −0.23% | −0.31 / −0.31% | Loses |
| Buy a stock that opens 4–6% lower, sell at the close | +0.31 / −0.28% | +0.30 / +0.44% | −0.06 / −0.23% | A trap, see below |
| Buy strong closers, sell at the next open | −0.02 / +0.06% | +0.09 / +0.05% | −0.12 / −0.18% | Loses |
| 52-week high on 5× volume, hold 10 days | −0.19 / −1.58% | −0.10 / −1.01% | +0.12 / −0.60% | Typical trade loses |
| Breakout from a tight range, hold 20 days | +0.28 / −0.55% | +2.31 / +0.91% | −0.97 / −1.79% | Bull market only |
| Buy a 10%+ fall in an uptrend, hold 5 days | +0.47 / −0.29% | +4.51 / +4.14% | −1.04 / −1.89% | Bull market only |
| Buy after an upper circuit, hold 5 days | −0.61 / −2.02% | −0.20 / −1.17% | −0.35 / −1.59% | Loses |

Other tests:

- **First 5, 15 or 30-minute breakout,** the most popular intraday method. 88,020 trades in the day's busiest stocks, 2022–26.
  Traded in both directions, every version lost in every year: −0.10% to −0.14% a trade after costs. Output:
  [results/s7_opening_breakout_output.txt](results/s7_opening_breakout_output.txt).
- **Always own the 5 strongest stocks,** re-picked every 20 days. The best version made ×4.3 in 3 years, but fell 52% at
  worst and lost 42% in 2022. Slower than Strategies 1 and 5 together, with nearly four times the fall.
- **Buy on the notice of a bonus or split board meeting** (418 notices, 2023–26): +1.1% average but +0.3% typical, and
  the typical trade lost in 2024 and 2025. Output: [results/s7_bonus_notice_output.txt](results/s7_bonus_notice_output.txt).
- **IPO breakouts and shorting at lock-in expiry:** the typical breakout trade loses; the lock-in short made nothing in
  2026. (Quick checks, not saved as scripts.)
- **Strategy 6 on SME stocks** would have fitted well beside Strategies 1 and 5, but it has only 116 deals, needs SME lot
  sizes, and has no live signal yet. See [S6_FILING_DAY_STUDY.md](S6_FILING_DAY_STUDY.md).

**The trap in "buy the gap down".** Counted naively it wins every period. Much of that comes from stocks that open
frozen at their lower circuit: they can't fall further that day, and the order often can't be sold either. Leaving those
out and counting each day once, so that one market crash with 300 signals is one result, little or nothing is left.

## 6. "People easily make 100% a year"

SEBI has the account data for futures and options, the part of the market where most such claims come from.

- **87.7% of individual traders lost money in FY26,**
  [SEBI study, August 2026, p. 14](https://www.sebi.gov.in/sebi_data/attachdocs/aug-2026/1787233601328.pdf).
- **Among those who traded every year from FY22 to FY26, 0.5% made money in all five years and 65.6% lost in all five**
  (same study, p. 35).

These numbers are for futures and options, not cash trading, so they don't measure our strategies. They do show that
steady 100% years are rare, not easy.

## 7. What could be wrong

- **The prices cover only companies that are still listed.** Stocks that failed and were delisted are missing.
- **The Strategy 5 cut-off (×6) was chosen after seeing the data.** Over the last 3 years ×8 or more made 32% a year and
  ×5 or more made 73%, but ×5 owes most of that to 2024.
- **Shorting depends on the broker.** A stock can be off the intraday list on the day.
- **No tax.** Intraday profit is taxed at your slab rate.
- **Size.** These are small stocks. The result will not hold for a large account.

How to rebuild every number: the `s7_*` lines in [code/README.md](code/README.md).
