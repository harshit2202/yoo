# Operator games in Indian small caps: what 9 years of NSE data say, and the edge to trade

*Research, not investment advice. All numbers are backtests on NSE daily data, Sep-2017 to Aug-2026, after
costs and with fills you could actually have got. Past patterns can stop working, and part of this one already
weakened after Oct-2024 (see §2.6).*

## TL;DR

1. **Chasing upper circuits (UC) is the operator's game, not yours.** A stock on a long UC streak usually locks
   again the next day (90%+ after 20 days), but you can't buy a locked UC. The days you do get filled are the
   days someone big is selling. After realistic fills, riding UC streaks earns about 0.5% per trade on EQ-series
   stocks, with a negative median (§2.8).
2. **The predictable part is the *scheduled* corporate action.** Bonus issues and stock splits have a record date
   published at least 7 working days ahead. Around it, the same pattern has repeated in 595 events since 2017:
   - a run-up into the record date (+4.0% mean from T−10 to T−1, 66% of events positive);
   - a pop at the ex-date open (+2.4%, 82% positive);
   - a fade afterwards. T+1 and T+2 each fall about 1.5% from open to close, in 75% of cases. Over 20 days the
     drop is −6.6% median, and 73% of events underperform the market.
3. **The strategy is the "Bonus/Split Lifecycle", in three steps:**
   - Buy 10 sessions before the ex-date (T−7 at the latest).
   - Sell everything at the close the day before the ex-date.
   - Short intraday (open to close) on T+1 and T+2, and never own the stock in the 20 sessions after.
   - Optional add-on: the SME→Mainboard migration run-up (+9% median from T−7 to listing day, 79% positive,
     n=29).
4. **Backtest results** (daily mark-to-market, all costs):

   | Sleeve | CAGR | Max drawdown |
   |---|---|---|
   | Long, 5 slots | +54% | −18% |
   | Intraday shorts | +36% | −11% |
   | 60/40 combined | +48% | −12% |

   Most of this was earned in the 2021–24 small-cap boom. In 2017–20 the combined book made +1% to +16% a year.
   In 2026 so far, the long leg is negative and the short leg is still positive. Expect high returns in manias
   and roughly flat years otherwise.
5. **Update, Dec-2026** ([NEON_REVIEW.md](NEON_REVIEW.md)):
   - The run-up long is decaying: +6.5% in 2024, +2.4% in 2025, −1.4% in 2026 so far (n=28).
   - The T+1 intraday short is still positive every year. In 2026: +2.1%, 81% wins.
   - Make the short the main engine, and run the long leg small until its live record turns positive.
   - The review also covers why the common "order-win scanner + preferential-allotment ride" playbook doesn't
     hold up, and which small-holder edges to add.
   - **Size study** ([SIZE_STUDY.md](SIZE_STUDY.md)): the run-up is a small-company effect. The top 250 companies
     show ~0% above same-size stocks; rank 251–2000 show +2.9% to +5.6% until 2025, then −3.5% in 2026 (n=17).
     The T+1 short works for every size.
   - **Strategy 5 edge search** ([S5_EDGE_STUDY.md](S5_EDGE_STUDY.md)): of 32 volume, indicator, price-action and
     market-mood features, only the split/bonus ratio held up out of sample. Events with 5× or more shares:
     +4.2% a trade since Oct-2024 (70% wins) vs +0.4% for smaller ratios; 2026 +3.1% vs −3.6%.
   - **Strategy 6 study** ([S6_FILING_DAY_STUDY.md](S6_FILING_DAY_STUDY.md), 21-Dec-2026): buy a stock the day
     after its board approves a preferential issue and hold 1–10 days. Uses the real board date from all 877
     NSE deal files (NSE's PREF list date is the approval date, a median 49 days later). Main board: no edge
     (596 deals, 10-day median −0.7%; over ₹1,000 cr loses at every hold). SME: promising (116 deals, 10 days
     +4.8% average and +3.0% median even with 1.5% costs, positive in 2023, 2024 and 2025); SME approvals that
     never reached NSE's list did not fall afterwards (small check), but there is no live SME signal yet.
     Buying on the board-meeting notice fails once all notices are counted, not only those that became deals.
   - **Strategy 5 added to [RULEBOOK.md](RULEBOOK.md)** (14-Dec-2026): ratio ×6 or more, buy at T−10 and sell at
     T−1, 33% per trade, at most 3 open, −15% exit. Corrected backtest (buys only after NSE published the ex-date):
     +65% in 2024, +30% in 2025, +16% in 2026 to mid-Nov, worst fall −11%.
     The evening engine lists Strategy 5 buys and sells, and the 2:55 pm reminder covers its orders and exit levels.
   - **Strategy search** ([STRATEGY_SEARCH.md](STRATEGY_SEARCH.md), 23-Dec-2026): Strategies 1 and 5 on one account are
     the best we have: +323% in 2024, +88% in 2025, +26% in 2026 to mid-Nov, if every short fills at the open. On
     1-minute prices the short holds at 9:15 and loses a quarter of its profit by 9:16. About 45 other ideas were
     tested; none beat it, and most lose after costs in 2025–26.
   - **Why 2026 made less** ([BIGGER_SHORTS_STUDY.md](BIGGER_SHORTS_STUDY.md), 23-Dec-2026): fewer events and half the money idle.
     Bigger split shorts, idle cash in a fund and shorts after big dividends lift the 2026 backtest from +84% to +108%, not proven.
   - **Bigger accounts** ([BIG_ACCOUNT_STUDY.md](BIG_ACCOUNT_STUDY.md), 23-Dec-2026): small companies are too thin, and a 10% one-day limit. Its overnight trade was corrected on 24-Dec-2026 and is no longer recommended.
   - **Doubling every year** ([DOUBLING_STUDY.md](DOUBLING_STUDY.md), 24-Dec-2026): about 13,000 versions in shares, options, commodities and crypto; none did it. The best mix made +37, +43, +17, +25%.
   - **Trading right after a filing** ([FILINGS_STUDY.md](FILINGS_STUDY.md), 24-Dec-2026): buying good news loses; shorting the morning after results and order wins made money in all five years. Plans for several account sizes, without index options.
   - **Entry study** ([ENTRY_STUDY.md](ENTRY_STUDY.md), 23-Dec-2026): 95 other days, times and order types tested. Strategies 1 and 5
     are already entered at the best time; buybacks do better bought 3 to 5 days before the last day.
   - **Exit study** ([EXIT_STUDY.md](EXIT_STUDY.md), 23-Dec-2026): 66 other stops, targets and exit times tested. None beats the
     current exits; taking profits early clearly hurts.
   - **Segment study** ([SEGMENT_STUDY.md](SEGMENT_STUDY.md), 23-Dec-2026): every trade in a table with company details.
     Strategy 5 pays in companies under ₹1,000 cr (+5.7% a trade in 2025–26, against 0.0% in bigger ones). First backtests
     of Strategy 2 (buybacks over ₹150 cr: +5.6%, 26 of 29 won) and Strategy 3 (no better than the index, typical trade −8%).
6. **Four-strategy plan** ([STRATEGIES.md](STRATEGIES.md)), run as separate experiments:
   - Ex-Date Fade (grounded, the main engine).
   - Small-Holder Edge Stack: buybacks, IPO lottery, rights entitlements and partly-paid shares (grounded, low risk).
   - Preferential Smart-Money Calendar (aspirational).
   - SME→Mainboard Migration Hunter (aspirational). In our data the abnormal run-up from T−60 to T was +32.5%
     (n=27), but the sample has look-ahead bias.
7. **Round 2, stress-tested** ([ROUND2.md](ROUND2.md)):
   - **The edge survives neon's stress test.** Every day that closes at the upper circuit is treated as a failed
     cover costing 20% plus fees. With the v2 filters (no 2%/5% bands, ≥ ₹2 cr/day), no trade closed there in
     3.5 years.
   - **Splits carry the edge:** +2.35% a trade. **Bonuses have weakened since Oct-2024:** T+1 averages +0.56%.
   - **Enter with a pre-open limit order after checking the indicative price.** Pre-open market orders can't be
     cancelled after 9:05. Waiting until 9:16 gives away edge, because the fade is front-loaded.
   - **Size per name, not per day:** at most 50% of the account in one name, and leverage only on F&O stocks.
     - Backtest of the exact v2 rules: about +44% a year at 1× and 0.8% costs (max drawdown −11%).
     - The return is lumpy: +119% in 2024, +13% in 2023, +38% in 2025.
   - **The SME migration sleeve is downgraded.** SEBI proposes a one-share trading lot for every SME stock.
8. **One-page rulebook** for Strategies 1 and 3: [RULEBOOK.md](RULEBOOK.md).
   **The filings engine** ([engine/](engine/README.md)) reads NSE's evening downloads and writes a plain-language report: which strategy, take or skip, and exactly how to execute.
9. **Worked examples to check yourself** ([EXAMPLES.md](EXAMPLES.md)):
   - Real Strategy 1 trades with dates and prices, plus all 371 backtest trades in
     `results/strategy1_v2_trades.csv`.
   - Real Strategy 3 cases: Jet Freight, Ind-Swift Labs, PC Jeweller, Sarveshwar, RRP Semiconductor, Bharat Global
     and Waaree.

No colocation or speed is needed. Every order is placed at the open or the close, from a list you build once a
day. The scanner in `code/scan_calendar.py` produces that list.

---

## 1. The playbook

T is the **ex-date**. Under T+1 settlement it is the same day as the **record date**.

### Leg 1: run-up long (front-run the record date)

| | Rule |
|---|---|
| Universe | NSE/BSE stocks with a bonus or stock split, ratio R ≥ 1.2 (a 1:5 bonus or larger, or any split). R = 1 + a/b for an a:b bonus, and old face value ÷ new face value for a split. |
| Liquidity | 20-day median traded value ≥ ₹10 lakh. Keep your order ≤ 5% of that. |
| Entry | Buy at the close of **T−10**, or the first close after the record date is announced, whichever is later. Full size up to T−7. Half size at T−6/T−5. Skip later than T−5. |
| Skip | The stock is locked at UC on your entry day (no fill is possible). |
| Exit | **Sell 100% at the close of T−1**, the last day the shares still carry the bonus entitlement. Don't hold for the bonus. |
| Why not hold for the bonus? | The bonus or extra split shares arrive only at T+2 (T+1 to T+2 for splits). They land in the fade, and holding through added little after Oct-2024 (§2.3). |

### Leg 2: post-ex-date fade (intraday short)

| | Rule |
|---|---|
| Days | T+1 and T+2 (two separate intraday trades) |
| Eligibility | EQ series only; T2T (BE/BZ) stocks can't be traded intraday. Not under ASM/GSM/ESM. Your broker must allow MIS on the stock. A 10% or 20% price band, or an F&O stock. 20-day median value ≥ ₹2 cr (v2; was ₹50 lakh). Splits at full size, bonuses at half size. |
| Entry | Sell short in the opening auction with a **limit** order placed 9:05–9:07, after checking that the indicative price is at least 5% below the upper circuit. Pre-open market orders can't be cancelled after 9:05. See [ROUND2.md](ROUND2.md). |
| Stop | Buy-stop 4% above entry. Trade only 10%/20%-band or F&O stocks, so the stop sits below the circuit. Never risk being short into a locked UC, where an uncovered short goes to auction. |
| Exit | Cover in three slices from 3:00 to 3:18 pm, before the broker's MIS square-off. |
| Size | At most 2 names a day and at most 50% of the account in one name. No leverage, except on F&O stocks once you have a live record. |
| Optional, F&O stocks only | Short the stock future from the T close to T+10. For names trading > ₹10 cr/day, T→T+10 is −4.6% median. |

### Leg 3 (optional): SME → Mainboard migration run-up

When NSE's circular approves an Emerge (SME) company's move to the main board, buy at the latest by T−3, and
earlier if you know sooner. T is the first mainboard trading day. **Sell at the close of T, or by T+5.** There is
no edge after migration. SME stocks trade in lots worth ₹1–2 lakh+, so this needs more capital per position.

### Hard rules (the avoid list)

- **Never buy a stock in the 20 sessions after its bonus/split ex-date.** Market-adjusted, it falls a median
  ~7–9% (§2.2).
- **Exit when a stock you hold is moved to trade-for-trade (EQ→BE).** Those stocks lose a median 10.4% vs the
  market over the next 20 sessions, and 80% of them fall (§2.9).
- **Don't chase UC streaks and don't buy "news + circuit" stocks** (§2.8). If you get filled at the UC, that is
  usually the operator selling.
- **If a stock you hold breaks a UC streak, sell at that close.** That means it touches the UC but closes below
  it, especially on ≥3× volume with a long upper wick. The next 5 sessions fall a median 3.2% (§2.10).
- **Don't join tip groups, paid Telegram/WhatsApp "calls" or circular trading.** That is manipulation under SEBI's
  PFUTP rules, and SEBI now prosecutes finfluencer networks (§3). Trading on published exchange announcements,
  which is all this strategy uses, is legal.

### Sizing and kill switch

- **Capital split:** 60% long sleeve in 5 equal slots, 40% short sleeve. Rebalance every January.
  - With under ₹3 lakh, use 3 slots and skip Leg 3.
  - 3 slots gave a higher CAGR in the backtest (+77% vs +54%) with a deeper drawdown (−22% vs −18%).
- **Kill switch:** if a leg's last 20 trades average below zero, pause it and paper-trade until the average turns
  positive.
  - Historically, long trades taken during such pauses averaged +1.8% (vs +4.3% otherwise).
  - Short trades taken during pauses averaged +0.1% (vs +1.6%).
- **Taxes:** long-leg gains are short-term capital gains (20%). Intraday profits are speculative business income,
  taxed at your slab rate. Backtest returns are pre-tax.

### Daily routine (about 15 minutes)

1. After market close, download the corporate-actions CSV from the NSE website (*Corporate Filings → Corporate
   Actions*, filter Bonus and Split). Do the same from BSE if you also trade BSE-only names.
2. Run `python code/scan_calendar.py <nse.csv> [bse.csv] --holidays nse_holidays.txt`. It prints each event with
   today's action: BUY / LATE / SELL at close / SHORT at open / do-not-buy, plus all the key dates.
3. For each candidate, check:
   - liquidity (20-day median value);
   - series (EQ or BE);
   - surveillance status (ASM/GSM/ESM lists on the NSE site);
   - that it isn't locked at UC.
4. Place orders:
   - **Closing orders** (buys at T−10 to T−7, sells at T−1) in the last 30 minutes. NSE's close is the
     volume-weighted average price of 3:00–3:30 pm, so spreading the order over that window tracks it.
   - **Shorts** as pre-open limit orders at 9:05–9:07, after checking the indicative price. Place the stop right
     after the open.
5. Weekly, scan NSE circulars for "migration to main board" (Leg 3).

---

## 2. Evidence

### 2.1 Data and method

| Window | Source | Coverage |
|---|---|---|
| A. Sep-2017 → Sep-2022 | NSE EQ bhavcopy (raw) plus a split/bonus-adjusted price set | Exact adjustment factor R; 210 events |
| B. Oct-2022 → Mar-2026 | Daily NSE CM bhavcopies, all equity series (EQ, BE, BZ, SM, ST); 2.16M rows, 3,693 ISINs | 374 events: 199 bonuses (same ISIN), 175 splits (ISIN change) |
| C. Apr → Aug-2026 | NSE EQ bhavcopy only, events detected by rule (an ex-date drop beyond any circuit band at a clean ratio) | Untouched holdout; 14 events |

Method notes:
- **Bonus/split detection in window B:**
  - Bonuses are detected from the price factor within an ISIN.
  - Splits are detected as an ISIN change at a clean price ratio.
  - Excluded: rights-entitlement instruments and ETFs.
  - Also excluded: seven demergers or rights issues that mimic bonus ratios (Tata Motors, Siemens, Raymond 2025,
    ABFRL, Kesoram, Edelweiss, PNB Housing).
- **Validation:** against an independent adjusted dataset, the rule-based detector had recall 0.84 and precision
  0.85. The misses and false hits were mostly F&O crashes, which the bonus filter removes.
- **Circuit flags** are computed from the real NSE price bands (2/5/10/20%) and tick-size regimes:
  - ₹0.05 before Jun-2024;
  - ₹0.01 below ₹250 from Jun-2024;
  - tiered ticks from Apr-2025.
- **Fills:**
  - no buy on a day locked at UC;
  - no sale on a day locked at LC (the exit rolls forward);
  - T2T stocks can't be sold the same day.
- **Costs:**
  - long: 0.25% per round trip (0.50% below ₹1 cr/day);
  - shorts: 0.15–0.30%, plus 0.30% extra slippage in the portfolio test.

### 2.2 The bonus/split lifecycle (595 events, 2017–2026)

| Phase | n | Mean | Median | % positive |
|---|---|---|---|---|
| Run-up: T−10 close → T−1 close (sellable) | 595 | +4.0% | +2.9% | 66% |
| Run-up: T−7 close → T−1 close | 595 | +2.6% | +1.6% | 61% |
| Ex-date gap: T−1 close → T open | 598 | +2.4% | +1.6% | 82% |
| Ex-date session: T open → T close | 598 | +1.1% | 0.0% | 50% |
| T+1 open → close | 598 | −1.5% | −1.4% | 25% |
| T+2 open → close | 598 | −1.6% | −1.5% | 26% |
| T close → T+10 close | 598 | −5.3% | −5.7% | 26% |
| T close → T+20 close | 589 | −6.0% | −6.6% | 30% |

Against an equal-weighted NSE EQ market index:
- The run-up (T−10→T−1) still beats the market in 63% of events: +3.8% mean before Oct-2024 and +2.1% after.
- T→T+20 is −7.7% (before Oct-2024) and −7.1% (after), and 73% of events underperform.
- The fade is deepest after the biggest run-ins. In the top quartile of T−10→T run-up, T→T+20 is −12.3% median.

Why the pattern exists:
- **Run-up:** retail wants to be "eligible for free shares".
- **Ex-date pop:** buyers anchor on the low new price, while the bonus shares are not yet tradable.
- **Fade:** eligibility demand vanishes, bonus shares land at T+2, and whoever ran the stock up sells into the
  liquidity. SEBI's T+2 credit rule (Oct-2024) brought that supply forward. Before it, T→T+2 was −1.8%; after it,
  −3.6%.

### 2.3 Why the exit is "sell at T−1"

Naive backtests sell everything at the ex-date close. You can't: only the original shares can be sold on the
ex-date, and the bonus or extra split shares arrive one to two sessions later
([SEBI T+2 bonus rule](https://www.business-standard.com/amp/markets/news/sebi-shortens-bonus-issue-time-trading-to-start-t-2-days-from-record-date-124091601177_1.html);
[Zerodha on split credit](https://support.zerodha.com/category/console/corporate-actions/stock-splits/articles/stock-split)).

Per trade, entry at T−10 (mean / median):

| Exit | Before Oct-2024 (n≈401) | After Oct-2024 (n≈194) |
|---|---|---|
| Unachievable "ideal": everything at the T close | +9.3% / +6.5% | +4.4% / +3.0% |
| Original shares at the T close, bonus/split shares at the credit-day close | +6.2% / +3.6% | +1.5% / +0.5% |
| Original shares at the T open, bonus/split shares at the credit-day open | +6.9% / +4.4% | +2.1% / +1.1% |
| **Everything at the T−1 close (chosen)** | **+5.0% / +3.8%** (70% win) | **+1.8% / +1.1%** (57% win) |

- After Oct-2024, holding through the ex-date adds almost nothing over the simple T−1 exit (+0.3 points mean, same
  median, lower win rate), and it adds risk.
- The only exception was small bonuses (1:2 to 1:5), where holding to the ex-date open used to add ~4 points.
  That advantage shrank to ~1 point after Oct-2024 (n=24).

### 2.4 The intraday fade (Leg 2)

EQ-series events, short at the open and cover at the close, after 0.15–0.30% costs:

| Trade | n | Mean | Median | Win rate |
|---|---|---|---|---|
| T+1, no stop | 515 | +1.44% | +1.32% | 70% |
| T+1, 5% stop (hit 10% of the time) | 515 | +1.38% | +1.29% | 68% |
| T+2, no stop | 515 | +1.51% | +1.42% | 71% |
| T+2, 5% stop (hit 9% of the time) | 515 | +1.36% | +1.37% | 70% |

- **Baseline:** NSE EQ small caps drift down intraday on any day. The day after a +2% to +5% day, the average EQ
  stock moves −0.36% from open to close, a +0.36% tailwind for any short. The event-specific edge is therefore
  about +1.0 to +1.1 points per trade.
- **By year:** the T+1 short was positive in every year from 2018 to 2026 (2017 was flat). The T+2 short lost
  only in 2020 (−0.5%). Both were stronger after Oct-2024: T+1 earned +1.6% with a 75% win rate.
- **Bigger ex-date pop, bigger fade:** when T closed more than 8% above T−1, the T+2 short averaged +2.0% with a
  73% win rate.

### 2.5 Portfolio simulation

All runs: daily mark-to-market NAV, every position sized at NAV ÷ slots, and new signals taken first-come.
Shuffling the order of same-day signals (25 runs) gave CAGRs of +54% to +56% with 5 slots and +78% to +84% with
3 slots, so the first-come results are not a lucky ordering.

| Book | CAGR | Max DD | Time invested |
|---|---|---|---|
| Long T−10→T−1, 5 slots | +53.6% | −18.3% | 78% |
| Long T−10→T−1, 3 slots | +76.5% | −21.9% | 76% |
| Long T−7→T−1, 5 slots (entry always feasible) | +33.6% | −21.1% | 67% |
| Short sleeve (908 trades, ≥ ₹50 lakh/day, 5% stop, +0.3% slippage) | +36.2% | −10.9% | — |
| **Combined 60/40, rebalanced yearly** | **+47.7%** | **−11.6%** | — |

The long sleeve uses 5 slots and T−10 entry. 2026 runs to Aug.

| Year | Long sleeve | Short sleeve | Combined |
|---|---|---|---|
| 2017 (Sep–Dec) | +5% | −4% | +1% |
| 2018 | +15% | +19% | +16% |
| 2019 | +10% | +8% | +9% |
| 2020 | +12% | −2% | +6% |
| 2021 | +86% | +32% | +64% |
| 2022 | +66% | +17% | +46% |
| 2023 | +143% | +49% | +105% |
| 2024 | +262% | +189% | +233% |
| 2025 | +36% | +81% | +54% |
| 2026 (to Aug) | −10% | +15% | 0% |

How to read this:
- The headline CAGR is driven by the 2021–24 small-cap boom, when bonus/split events were frequent and run-ups
  big. Plan around the 2017–20 and 2026 rows, not the average.
- **Assumptions behind the T−10 entry:** it presumes the record date is public 10 sessions ahead. That is common
  but not guaranteed. The T−7 row is the always-feasible floor.

Daily equity curves are in `results/lifecycle_equity_daily.csv`.

### 2.6 Robustness

**Different sources, same answer.** Window A (2017–22) uses a different data source from window B, so B works as
an out-of-sample check on A. Window C (2026) is a pure holdout.

| Window | Run-up T−10→T−1 | T+1 short (0.3% cost, no stop) | T+2 short (0.3% cost, no stop) |
|---|---|---|---|
| A (2017–22, n=210) | +4.0% mean / +2.5% median / 68% positive | +0.6% / +0.7% / 63% | +1.6% / +1.7% / 72% |
| B (2022–26, n=374) | +4.0% / +3.0% / 64% | +1.8% / +1.5% / 70% | +1.2% / +1.1% / 65% |
| C (2026 holdout, n=14) | +2.5% / +1.2% / 64% | +2.3% / +1.8% / 93% | +2.3% / +0.5% / 57% |

**Decay.** The long leg weakened after SEBI's Oct-2024 T+2 bonus rule and the small-cap correction. The run-up
fell from +5.0% to +1.8% mean (market-adjusted: +3.8% → +2.1%), and it is negative in 2026 so far (n=28). The
fade did not weaken; it became stronger and faster. That is why the plan puts 40% in the short leg and uses the
kill switch on each leg.

**Splits vs bonuses (window B, after Oct-2024).** Splits ran up more into T−1 (+2.4% vs +1.2% mean). They also
fell faster in the first two sessions after the ex-date (T→T+2: −4.9% vs −2.1%). By T+20 both were down 8–9%.

### 2.7 SME → Mainboard migration (NSE Emerge, Oct-2022 → Mar-2026)

T is the first mainboard session. Per-event data is in `results/sme_to_mainboard_migrations.csv`.

| Trade | n | Mean | Median | Win rate | Market-adjusted median |
|---|---|---|---|---|---|
| T−10 close → T close | 28 | +16.2% | +9.6% | 82% | +7.9% |
| T−7 close → T close | 29 | +12.8% | +8.9% | 79% | +9.0% |
| T−5 close → T close | 31 | +9.4% | +5.0% | 87% | +5.8% |
| T−3 close → T close | 37 | +8.1% | +6.5% | 89% | +6.8% |
| T close → T+5 close | 41 | +2.8% | +0.4% | 54% | +1.1% |

Caveats and context:
- The sample is small, and these stocks are illiquid; the median one trades ₹0.3 cr/day.
- It mostly still worked in 2025–26: Spectrum, Krishival, MWL and Krishna Defence each gained 18–28% from T−7 to
  T, and Kotyark gained 48%. JSLL, Beta Drugs and Eurobond were flat to −4%.
- NSE tightened its migration criteria in Apr-2025, so there are fewer events now
  ([Business Standard](https://www.business-standard.com/markets/news/nse-raises-eligibility-criteria-for-direct-sme-migration-to-mainboard-125042401224_1.html),
  [Business Today](https://www.businesstoday.in/markets/stocks/story/sme-mainboard-migration-norms-tightened-what-stock-market-analysts-say-473642-2025-04-25)).
- Approval news alone moves these stocks: Insolation +8% on board approval
  ([Business Standard](https://www.business-standard.com/amp/markets/news/insolation-energy-up-8-percent-on-board-nod-to-shift-from-sme-to-main-board-125102400265_1.html)),
  Beta Drugs +3% on exchange approval
  ([Business Standard](https://www.business-standard.com/markets/news/beta-drugs-up-3-percent-on-approval-to-migrate-shares-from-sme-to-mainboard-125112100426_1.html)).

### 2.8 What doesn't work: chasing circuits

NSE data, Oct-2022 → Mar-2026: 64,560 UC closes and 36,476 LC closes.

| UC streak (days) | P(next day also closes at UC) |
|---|---|
| 1 | 40% |
| 2 | 55% |
| 3 | 64% |
| 4–5 | 67% |
| 6–10 | 75% |
| 11–20 | 85% |
| 21–40 | 90% |
| 41+ | 94% |

Continuation looks great on paper, but the share of next days that are **locked** (no seller at all) rises from
14% at k=1 to 89% at k≥41. So the strongest signals are exactly the ones you can't buy.

- **Buy at the first UC touch, sell at the next open:** −1.0% per trade, 34% win.
- **Ride the streak with realistic fills** (no fill on locked days, exit at the first non-UC close, T2T and
  LC-lock rules), from the first UC:
  - EQ series: +0.5% mean, −0.8% median, 41% win, n≈9,000.
  - T2T and SME: +1.1% to +1.7% mean, but the median is still negative.
  - By year: compounded growth per trade was negative in 2022 and 2026 (to Mar).
- **Holding after a first UC** loses money: the median 20- and 60-day forward return is −1% to −10%, worst after
  10× volume spikes.
- If you could buy on locked days, the same rides would make +15% to +42%. **That gap is the operator's profit:**
  they own the stock before the circuits start.

Example: SABTNL went from ₹3.75 to ₹2,010 (Apr–Dec 2024) on consecutive 2%-band locks, with as few as 21 shares
traded on some days. There was no retail entry point.

### 2.9 Surveillance transitions (trade-for-trade)

| Move | Window | Abnormal mean | Abnormal median | % positive |
|---|---|---|---|---|
| EQ → BE (n=2,178) | 20 sessions before | +22.3% | — | — |
| | day 0 | −1.6% | — | — |
| | next 5 | −4.1% | −5.3% | 25% |
| | next 20 | −8.3% | −10.4% | 20% |
| | next 60 | −11.7% | −16% | — |
| BE → EQ (n=2,289) | day 0 | +1.9% | +0.8% | — |
| | next 20 | +4.3% | +0.5% | — |

- **EQ → BE:** stocks are moved to T2T *because* they ran up; then the intraday crowd is shut out and the stock
  bleeds. It was consistent in every year from 2022 to 2026, but it isn't shortable (T2T bars intraday trading),
  so it is an exit rule.
- **BE → EQ:** the effect is weak and fading in 2025–26. Not traded.


### 2.10 Other popular microcap rules, tested on the same data

These rules circulate in "operator playbook" write-ups. Each was checked with `code/other_rules_tests.py` and
`code/bonus_v3.py`.

| Rule | What the data says | Verdict |
|---|---|---|
| Sell bonus/split runs at T−2, "before operators dump into the record date" | T−2→T−1 still gained +0.9% mean (62% positive) before Oct-2024, and is ~0 since. The dump starts after the ex-date (§2.2). | Keep T−1. T−2 is fine but gives up a little. |
| Trade bonus/split only off a quiet base, never after +100% in 3 months | Run-up into T−1 is +4.0% to +5.0% mean in every bucket of prior 3-month return. Only 3% of events had run up >100%, though they faded hardest afterwards (−13% median). | No filter needed. |
| Exit when a UC streak unlocks on ≥3× volume and closes with an upper wick >35% of the day's range | Next 5 sessions: −3.2% median, 64% fall. Next 20: −5.4% median (n=403). It got stronger in 2025–26. Any failed UC close after a UC day: −2.0% (5 sessions). | **Adopt** as an exit rule. |
| Sell 70% into strength when a 5%-band stock is up ≥12% in 4 sessions or ≥26% in 20 ("ESM pre-emption") | Forward 5-session median −0.5%, the same as all 5%-band stocks. The chance of a move to T2T within 10 sessions is 13% vs 5%. | Risk control only, no return edge. |
| Buy stocks leaving T2T (BE→EQ) for a "20–40% liquidity-restoration rally" | Median +1.3% over 5 sessions and +1.5% over 20 (n=2,289). Only 10% gained ≥20% in 5 sessions. Negative in 2026. | Reject. |
| Pre-open limit order at the UC price, sent at 9:00:00, to win time priority on news | Since 7-Sep-2026 NSE matches market orders ahead of limit orders in the pre-open. You only get filled when supply appears, and buying at the UC lost 1% per trade (§2.8). | Reject. |

---

## 3. How the operator game works, and why the pattern above follows from it

SEBI orders describe the same recipe:
1. Accumulate a low-float stock cheaply.
2. Release a stream of announcements: orders, preferential allotments, **bonus and split**.
3. Use stock-tip channels to pull retail in.
4. Exit into the circuits.

Cases:
- **Bharat Global Developers (Dec-2024):** the stock went from about ₹16 to ₹1,703 on fake order announcements,
  a preferential allotment and corporate actions. SEBI suspended trading
  ([Business Standard](https://www.business-standard.com/markets/news/sebi-punctures-bharat-global-s-10-000-stock-rally-over-fake-disclosures-124122300699_1.html),
  [Moneylife](https://www.moneylife.in/article/sebi-halts-trading-in-bharat-global-developers-over-financial-misrepresentation-and-market-manipulation/75943.html),
  [Upstox](https://upstox.com/news/market-news/stocks/sebi-suspends-trading-in-bharat-global-developers-over-staggering-scale-of-apparent-fraud/article-136561/)).
- **Sadhna Broadcast / Sharpline (2023):** misleading YouTube videos pumped small caps while insiders sold
  ([Business Standard](https://www.business-standard.com/amp/article/markets/sebi-passes-interim-orders-against-entities-for-stock-manipulation-via-yt-123030200419_1.html)).
- **Finfluencer networks (May-2026):** SEBI froze accounts in a Telegram/WhatsApp pump-and-dump network
  ([ANI](https://aninews.in/news/business/sebi-cracks-down-on-finfluencer-pump-and-dump-network-warns-retail-investors-against-social-media-stock-tips20260523110908/)).

The strategy takes the only two seats an outsider can safely take in that cycle:
- **Before the scheduled date**, when retail demand is predictable and you can still buy, because the stock isn't
  locked.
- **After the event**, on the short side, when the same demand reverses.

It never takes the middle seat: buying a "news + circuit" stock, which is exactly where an operator needs you.

---

## 4. Caveats and risks

- **Regime dependence.** 2021–24 delivered most of the profit. In flat or falling small-cap markets, expect
  low-teens returns or less. 2026 so far: long −10%, short +15%.
- **Fills at the open and close.**
  - The backtest buys and sells at the official open and close. The NSE close is a 30-minute VWAP and the open is
    a call-auction price; both are achievable for small orders, not for size.
  - Small caps are also noisy at the open. That is why the short test adds 0.3% slippage and compares against a
    matched baseline.
- **Short-side tail risk.**
  - If a shorted stock locks at the upper circuit, you can't cover. Short-delivery auctions can cost far more than
    5%.
  - Use the stop, avoid 5%-band stocks that open near the UC, and never use MIS leverage above 2×.
  - Brokers often block MIS on ASM/GSM stocks, and post-bonus stocks are often under ASM.
- **Event-detection error.**
  - Window C and part of window B rely on a rule-based detector (precision ~0.85 against the adjusted data).
  - A handful of demergers or rights issues may remain in windows A and C.
- **Sample sizes.**
  - About 60 bonus/split events a year in the long leg.
  - About 30 SME migrations in total. Treat that leg as a small, high-variance add-on.
- **Capacity.** This is a small-capital strategy. Above roughly ₹25–50 lakh per position, your own orders start
  to move these stocks.

## 5. Reproduce

The scripts are in `code/`; see `code/README.md` for the data sources and run order. Outputs:
- `results/bonus_split_events.csv`: every event, with the run-up, the gap, the T+1/T+2 open→close and the
  post-ex returns.
- `results/lifecycle_equity_daily.csv`: daily NAV of both sleeves and the combined book.
- `results/sme_to_mainboard_migrations.csv`: per-event migration returns.

## Sources

Regulation and market mechanics:
- SEBI: bonus shares tradable on T+2 from the record date, for issues announced from 1-Oct-2024
  ([Business Standard](https://www.business-standard.com/amp/markets/news/sebi-shortens-bonus-issue-time-trading-to-start-t-2-days-from-record-date-124091601177_1.html),
  [NSE copy of the SEBI circular](https://nsearchives.nseindia.com/web/sites/default/files/inline-files/SEBI_Circular_16092024_0.pdf)).
- LODR Reg. 42: at least 7 working days' notice of a record date
  ([text](https://ca2013.com/lodr-regulation-42/),
  [NSE corporate-action FAQ](https://nsearchives.nseindia.com//web/circular/2026-07/FAQs_on_Corporate_Action_20260708204832.pdf)).
- Selling on the ex-date and split-share credit timing
  ([Zerodha: stock split](https://support.zerodha.com/category/console/corporate-actions/stock-splits/articles/stock-split),
  [Zerodha: selling on ex-date](https://support.zerodha.com/category/console/corporate-actions/ca-others/articles/sell-stock-on-ex-date)).
- Trade-for-trade: no intraday or BTST trading
  ([Zerodha](https://support.zerodha.com/category/trading-and-markets/kite-web-and-mobile/articles/what-are-trade-to-trade-stocks),
  [Kotak](https://kotaksecurities.com/support/my-sell-order-was-rejected-with-the-reason-intraday-or-btst-is-not-allowed-in-scrip-why),
  [Chittorgarh](https://chittorgarh.com/article/t-group-stocks-explained-trade-to-trade-segment/448)).

Manipulation cases:
- Bharat Global Developers
  ([Business Standard](https://www.business-standard.com/markets/news/sebi-punctures-bharat-global-s-10-000-stock-rally-over-fake-disclosures-124122300699_1.html),
  [Moneylife](https://www.moneylife.in/article/sebi-halts-trading-in-bharat-global-developers-over-financial-misrepresentation-and-market-manipulation/75943.html),
  [Upstox](https://upstox.com/news/market-news/stocks/sebi-suspends-trading-in-bharat-global-developers-over-staggering-scale-of-apparent-fraud/article-136561/)).
- YouTube pump-and-dump (2023)
  ([Business Standard](https://www.business-standard.com/amp/article/markets/sebi-passes-interim-orders-against-entities-for-stock-manipulation-via-yt-123030200419_1.html)).
- Finfluencer pump-and-dump network (2026)
  ([ANI](https://aninews.in/news/business/sebi-cracks-down-on-finfluencer-pump-and-dump-network-warns-retail-investors-against-social-media-stock-tips20260523110908/)).

SME migration:
- [Kotak Neo](https://www.kotakneo.com/news/market-news/sme-companies-main-board-migration-trend/)
- [Upstox: 65+ migrations](https://upstox.com/news/market-news/stocks/over-65-sme-stocks-transferred-to-the-mainboard-in-the-last-3-years-these-are-the-top-3-performers-leading-the-way/article-115108)
- [NSE migration page](https://www.nseindia.com/companies-listing/raising-capital-public-issues-emerge-selecting-a-migration-to-main-board)

Literature:
- Bonus issues in India:
  [Mishra, SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=733043);
  [Malhotra, Thenmozhi & ArunKumar, SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=962830).
- Price limits and the "magnet" effect:
  [Chen, Gao, He, Jiang & Xiong, Daily price limits and destructive market behavior](https://wxiong.mycpanel.princeton.edu/papers/PriceLimit.pdf);
  [Sifat & Mohamad, survey](https://irep.iium.edu.my/84726/1/Sifat%20Mohamad%202020%20IREF.pdf).

Data (Hugging Face mirrors of NSE bhavcopies):
- [Abhishek9045/nse-bhavcopy-data](https://huggingface.co/datasets/Abhishek9045/nse-bhavcopy-data)
- [Chiron-S/NSE_Stocks_Data](https://huggingface.co/datasets/Chiron-S/NSE_Stocks_Data)
- [Subham9126/bhavcopy](https://huggingface.co/datasets/Subham9126/bhavcopy)
