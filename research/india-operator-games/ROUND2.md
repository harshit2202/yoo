# Round 2: neon's critique of the Ex-Date Fade, tested (Dec 2026)

*Research, not investment advice. "Our data" is the NSE panel in [README.md](README.md) (Oct-2022 to Mar-2026),
plus the master EQ file for Mar–Jul 2026. New tests: `code/short_leg_stress.py` (full output in
[results/short_leg_stress_output.txt](results/short_leg_stress_output.txt)), the cohort split in
`code/sme_migration_runup.py`, and a 1-minute check in `code/minute_execution_check.py`. Outside facts are
linked; most are broker or news write-ups, so check the exchange notice before relying on a detail.*

## 1. Verdict

- **Neon found real flaws in how I said to *execute and size* the short. It did not break the edge.**
  - Neon's own stress test treats every day that closes at the upper circuit (UC) as a short you can't cover,
    costing 20% plus fees.
  - Under that test, the filtered trade still averages **+1.58% before costs, with 71% winners**. The worst trade
    is the stop.
- **Neon's best idea was to separate bonuses from splits, and it changes the plan.**
  - **Splits carry the edge:** +2.35% a trade, 77% winners.
  - **Bonuses weakened after Oct-2024**, when bonus shares started trading at T+2. On T+1 the bonus fade fell
    from +2.19% to +0.56%.
- **Neon's "safer" entry (wait until 9:15:30–9:16) probably gives away much of the edge.**
  - The fade is front-loaded: in 17% of trades the stock never trades above the open, and those trades earn
    about half of all the profit.
  - Use neon's other option instead: a pre-open limit order placed after checking the indicative price.
- **Strategy 4 is weaker than either of us said.**
  - NSE's 2025 rules shrank the raw run-up.
  - SEBI's October paper proposes a **one-share trading lot for every SME stock**. That would remove the main
    reason the run-up happens.

## 2. Scorecard

| # | Neon's point | What I found | Verdict |
|---|---|---|---|
| 1 | Pre-open market orders are only accepted until 9:05 and can't be cancelled after that. Limit orders run to the random close (9:08–9:10). So "market order in the pre-open, skip if it opens at the UC" contradicts itself. | Broker and news write-ups agree ([5paisa](https://www.5paisa.com/blog/nse-pre-open-session-rules), [INDmoney](https://www.indmoney.com/blog/stocks/nse-pre-open-session-rules-changes), [Outlook Money](https://www.outlookmoney.com/invest/stock-market-pre-open-rules-nse-bse-market-orders-limit-orders)). | **Right.** Fixed: a limit order after checking the indicative price (§5). |
| 2 | A 5% stop is useless in a 5% band. A short you can't cover goes to auction at up to +20%. At 2× leverage, one lock costs about 40%. | The close-out price is the higher of the highest price up to the auction day, or 20% above the auction-day close ([Zerodha](https://support.zerodha.com/category/trading-and-markets/trading-faqs/general/articles/short-delivery-without-fresh-sellers-auction-market), [Kotak](https://kotaksecurities.com/support/what-happens-when-theres-a-short-delivery-of-shares-and-the-exchange-finds-no-fresh-sellers-in-the-auction-markets)). In our data, 5 of 556 kept trades closed at the UC, and 4 of those were 5%-band stocks (§3.1). | **Right on the mechanism and on leverage; overstated on how often.** Fixed: no 2% or 5% bands, a 4% stop, at most 50% of the account per name, and leverage only on F&O stocks. |
| 3 | Daily OHLC backtests miss days that open below the circuit and close at it. | Our panel flags exactly that case (close = high = UC), and §3.1 stress-tests it. | **Wrong for this backtest.** |
| 4 | MIS is blocked on T2T, ESM and ASM stocks. Zerodha squares off at 3:25 pm. | Zerodha moved equity square-off to 3:25 pm, ₹50 + GST per order ([Z-Connect](https://zerodha.com/z-connect/updates/changes-to-the-auto-square-off-timings-for-equity-and-fo)). | **Right.** Cover between 3:00 and 3:18 pm. |
| 5 | Covering before 3:18 gives up part of the closing VWAP. | On the minute bars, three slices from 3:00 to 3:18 pm were within 0.2% of the official close (§3.4). | **Minor.** |
| 6 | The edge had thinned to +0.95% with 54% winners in early 2026. | That was Jan–Mar 2026, about 24 trades. From late March to July 2026, T+1 won 12 of 12, averaging +3.05% (§3.2). | **Partly wrong:** one weak quarter, not a trend. |
| 7 | The sample mixes two settlement regimes and pools bonuses with splits. | On T+1, bonuses fell from +2.19% to +0.56%. Splits made +1.9% to +3.0% in both regimes (§3.2). | **Right, and the most useful point.** Trade splits first; bonuses at half size. |
| 8 | ESM Stage II is triggered by +15% in 5 days or +30% in a month, plus a PE test. | NSE's [ESM FAQ (25-Jul-2025)](https://nsearchives.nseindia.com/web/sites/default/files/inline-files/FAQs%20-%20Enhanced%20Surveillance%20Measure%20%28ESM%29_25.7.2025.pdf) states the monthly +30% with PE ≤ 0 or above 2× the Nifty 500 PE. The 5-day 15% comes from [Outlook Money](https://www.outlookmoney.com/news/sebi-relaxes-esm-norms-for-smallcap-stocks-under-rs-1000-crore-market-cap). | **Right; my review was wrong.** Corrected in [NEON_REVIEW.md](NEON_REVIEW.md). |
| 9 | Static-IP API access is now limited to "tech-savvy" retail clients (NSE/INSP/77559, 20-Nov-2026). | Reported by [Angel One](https://www.angelone.in/news/market-updates/nse-limits-static-ip-access-in-retail-algo-trading-sets-penalties-for-brokers) and [PSU Connect](https://www.psuconnect.in/articles/algo-trading-sebi-rules-static-ip-vps/69089). | **Right, but irrelevant** if you place orders by hand. Nothing here needs an API. |
| 10 | BSE SME migration now needs ₹75 cr net worth, ₹100 cr revenue, a 3-month average market cap and 500 holders, from 2-Dec-2026. | [Taxguru (7-Dec-2026)](https://taxguru.in/sebi/bse-sme-main-board-migration-revised-eligibility-criteria-checklist.html) confirms this and cites BSE notice 20261202-11. | **Right for BSE.** Our sample is NSE, which tightened in May 2025; see §3.5. |
| 11 | From 1-Apr-2026, promoters pay an effective 22% (corporate) or 30% (others) on buybacks. | [Outlook Business](https://www.outlookbusiness.com/budget/union-budget-2026-buyback-payouts-to-be-treated-as-capital-gains-promoters-face-2230-tax), [Angel One](https://www.angelone.in/news/taxation/union-budget-2026-buybacks-now-taxed-as-capital-gains-30-for-non-corporate-promoters). | **Right.** A small help for Strategy 2. |
| 12 | Waiting until 9:15:30–9:16 to enter is safer. | The fade is front-loaded (§3.4). | **Safer, but it likely costs much of the edge.** Use the pre-open limit order. |

## 3. What the new tests show

### 3.1 Squeeze risk with neon's penalty

Each filter adds to the one above. Short at the open, 4% buy-stop, gross of costs.
- **"Penalty":** if the day closes at the UC, the trade loses (UC / entry − 1) + 20% auction + 1.2% fees,
  even when a stop would normally have fired.
- **The band:** your terminal shows it before the open, so the band filter uses the real band, not
  hindsight.

| Filter | Trades | Closed at UC | Mean, no penalty | Mean, neon's penalty | Win | Worst trade |
|---|---|---|---|---|---|---|
| Skip if it opens at the UC | 556 | 5 | +1.73% | +1.52% | 72% | −38.9% |
| + no 2% or 5% band | 506 | 1 | +1.71% | +1.64% | 72% | −38.9% |
| + opens at least 5% below the UC | 505 | 1 | +1.71% | +1.64% | 72% | −38.9% |
| + median traded value ≥ ₹2 cr a day | 392 | 0 | +1.58% | +1.58% | 71% | −4.5% (the stop) |

- 4 of the 5 days that closed at the UC were in 5%-band stocks: Medico, Jay Bharat Maruti, Mittal, Salasar.
- The fifth was NRL (T+2, Mar-2024), a 20%-band stock trading ₹1.3 cr a day. It opened 2% up and closed 20% up.
  The liquidity filter removes it.
- Among liquid stocks with a 10% or 20% band, 1 of 394 opened at the UC, and 0.5% opened within 5% of it.

### 3.2 Bonus vs split, before and after bonus shares became tradeable at T+2

Last filter but one in §3.1 (505 trades). 4% stop, neon's penalty. "New" means ex-dates from Nov-2024 onward.
Each cell shows the mean, the win rate and the number of trades.

| | T+1 old | T+1 new | T+2 old | T+2 new |
|---|---|---|---|---|
| Bonus | +2.19%, 74%, n=72 | **+0.56%, 66%, n=56** | +0.19%, 64%, n=74 | +0.74%, 68%, n=53 |
| Split (incl. bonus + split) | +3.02%, 81%, n=62 | **+2.35%, 79%, n=63** | +1.89%, 78%, n=63 | +2.12%, 69%, n=62 |

- **The bonus fade moved and thinned.** Before Oct-2024 the selling hit T+1. Now the new shares arrive on T+2,
  and the selling is spread over both days.
- **After the panel ends (late March to July 2026), the results were stronger.** These events were mostly bonuses,
  including LIC, Trent, City Union Bank and Brigade.
  - T+1 won 12 of 12, averaging +3.05%.
  - T+2 averaged +2.54%, but the median was +0.33% and it won 58%.
- So bonuses look noisy rather than dead. Trade them at half size and let your live record decide.

### 3.3 The account, with per-name caps and no leverage

Liquid filter (392 trades, Oct-2022 to Mar-2026). At most 2 names a day, 1×, 4% stop, neon's penalty.

| Cost per round trip | Cap per name | CAGR | Max drawdown | Worst day |
|---|---|---|---|---|
| 0.5% | 50% | +72% | −13% | −3.7% |
| 0.8% | 50% | +47% | −15% | −4.0% |
| 1.0% | 50% | +32% | −17% | −4.2% |
| 0.5% | 100% | +139% | −20% | −5.0% |

- **By trade type** (50% cap):
  - Splits only: +62% a year at 0.5% costs, +48% at 0.8%. Max drawdown −7% and −8%.
  - Bonuses only: +11% and +3%.
  - At 0.8% costs, splits alone beat the full book (+48% vs +47%) with half the drawdown.
- **By calendar year** (0.8% costs, 50% cap):
  - 2023: +16%
  - 2024: +142%
  - 2025: +31%
  - Jan–Mar 2026: −1%
- **Most of the return came in one hot year.** Expect +15% to +45% in a quiet year. A bad year is mostly few
  events, not big losses.

### 3.4 Is the fade front-loaded?

**Daily data** (liquid filter):
- In 17% of trades the open was the day's high. Those trades averaged **+4.66%, with 97% winners**.
- The other 83% averaged +1.03%, with 66% winners.
- So about half of all the profit comes from stocks that only fall after the first print. A 9:16 entry can't
  capture that first drop.

**1-minute bars.** These come from a paid data API (Equibles) and cover the NSE events between 27-Oct and
20-Nov 2026: a Concord Biotech bonus, a Knowledge Marine split and a Pashupati bonus.
- Pashupati sat at its 5% lower circuit, so I left it out. It is the kind of stock the new rules skip.
- Short-entry returns across the other four sessions:
  - at the pre-open price: **+1.31%** on average;
  - at 9:16: **−0.15%**;
  - at 9:20: +0.20%.
- On Knowledge Marine's T+2 the pre-open print was ₹675. Within a minute the stock traded near ₹638.
- Four sessions prove nothing by themselves, but they point the same way as the daily data.
- Covering in three slices from 3:00 to 3:18 pm was within 0.2% of the official close in every session.

### 3.5 SME migration after NSE's 2025 rule change

NSE raised its migration bar for applications from 1-May-2025.

| Migrations | n | Raw T−60 → T | Abnormal vs SME median | Beat SME median | Median T → T+20 |
|---|---|---|---|---|---|
| Before Jun-2025 | 13 | +44% | +46% | 85% | +4.3% |
| From Jun-2025 | 14 | +14% | +20% | 86% | −1.5% |
| From Sep-2025 | 9 | +18% | +27% | 89% | −5.6% |

- The edge over other SME stocks survived, but the raw gain shrank by about two-thirds.
- The drift after migration turned negative, so sell on or before migration day.
- The look-ahead caveat from STRATEGIES.md still applies: the sample contains only moves that happened.

**Trades you can time from public notices.** The exchange's approval usually comes a few days before T, but for
Beta Drugs it came at T−1. Raw returns, before about 1.5% of SME costs:

| Window | Before Jun-2025 | From Jun-2025 |
|---|---|---|
| T−7 → T | +15.4% mean, 82% win (n=17) | +10.3% mean, median +4.1%, 79% win (n=14) |
| T−3 → T | +9.3% mean, 94% win | +6.2% mean, median +4.0%, 86% win |
| T−1 → T | +1.8% mean, 59% win | +1.9% mean, 50% win |

- **A sleeve that puts half its money into each event, from the T−3 close to the T close (1.5% costs):**
  - 2023: +31% (8 events)
  - 2024: +8% (3 events)
  - 2025: +27% (14 events)
- **If you only hear the day before (T−1), nothing is left after costs.**

## 4. What neon missed: SEBI's SME paper

[SEBI's consultation paper of 14-Oct-2026](https://www.sebi.gov.in/sebi_data/attachdocs/oct-2026/1791972839578.pdf)
proposes three changes that matter here.

- **A one-share trading lot for every SME stock** (§5.5.3).
  - It would apply to stocks already listed, through a separate circular after notification. Compulsory market
    making would end at the same time (§5.9.2.6).
  - The jump from a ₹1–2 lakh lot to one share is the main reason for the migration run-up. This would remove it.
- **New migration bands for SMEs listed after notification** (§5.7):
  - optional migration at a market cap of ₹1,000–4,000 cr, with board approval only;
  - mandatory migration above ₹4,000 cr.
- **No change for existing SMEs' migration rules.** Companies listed on or before notification keep today's
  migration framework (§5.9.2.8).

Comments closed on 4-Nov-2026. I found no approval or notification yet
([Moneylife](https://www.moneylife.in/article/sebi-proposes-sweeping-overhaul-of-sme-ipo-framework/81956.html),
[The Policy Edge](https://www.policyedge.in/p/sebi-proposes-new-size-test-for-sme-ipos-and-one-share-trading)).

## 5. Strategy 1, version 2

**Returns of exactly these rules** (`code/short_leg_stress.py`, "FINAL v2 book").
- Setup: liquid filter; at most 2 names a day, splits first; 50% of the account per split and 25% per bonus;
  4% stop; neon's auction penalty; Oct-2022 to Mar-2026.

| Version | Cost per trade | CAGR | Max drawdown | 2023 | 2024 | 2025 | Jan–Mar 2026 |
|---|---|---|---|---|---|---|---|
| 1×, no leverage | 0.5% | +62% | −9% | +22% | +152% | +60% | +1% |
| 1×, no leverage | 0.8% | **+44%** | −11% | +13% | +119% | +38% | −2% |
| 1×, no leverage | 1.0% | +33% | −13% | +7% | +100% | +26% | −3% |
| Stage 3 (2× on names trading ≥ ₹50 cr a day) | 0.8% | +62% | −15% | +17% | +169% | +65% | −3% |

- Stage 3 uses names trading ≥ ₹50 cr a day as a stand-in for F&O stocks, because we have no F&O flag. They
  are 30% of the trades.
- **Out-of-sample** (late-March to July 2026, after the panel ends): 16 liquid trades.
  - Average trade +1.87%, with 81% winners.
  - The account made +9.8% in about 4 months at 0.8% costs.

1. **What to trade.**
   - Splits, including bonus + split combinations: T+1 and T+2 at full size.
   - Bonuses: T+1 and T+2 at half size. Drop them if your first 20 live bonus trades average below zero after
     costs.
2. **Which stocks.**
   - EQ series.
   - A 10% or 20% price band, or an F&O stock (F&O stocks have no fixed band). **Never a 2% or 5% band.**
   - Median traded value ≥ ₹2 cr a day.
   - MIS allowed at your broker.
   - Not under ASM, ESM or trade-for-trade.
3. **Entry: a pre-open limit order.**
   - At 9:05–9:07, read the indicative equilibrium price (IEP) in your terminal or on NSE's pre-open page.
   - Skip the stock if the IEP is within 5% of the upper circuit.
   - Otherwise, place a limit sell about 1% below the IEP, so it fills at the auction price.
   - Cancel the order if the IEP jumps toward the circuit before the random close, which can come from 9:08.
   - Never use a pre-open market order: it can't be cancelled after 9:05.
   - If you miss the auction, sell after 9:15 only at or above the opening price. Don't chase.
4. **Stop.** Buy-stop 4% above your entry. With at least 5% headroom, it always sits below the circuit.
5. **Exit.** Cover in three slices from 3:00 to 3:18 pm, before your broker's auto square-off.
6. **Size.**
   - At most 2 names a day.
   - At most 50% of the account in one name.
   - **No leverage on non-F&O stocks.** Up to 2× on F&O stocks only, and only from Stage 3.
7. **Kill switch.**
   - If your last 20 trades average below zero, pause.
   - If the account is down 5% in a day, stop for the day.

| Stage | Condition to enter | Size |
|---|---|---|
| 0 | First 2 weeks | **1-share live trades** (neon's idea; better than paper because the fills are real). Log the 9:07 IEP, your fill, the official open, the 9:16 price, your cover, and the official close. |
| 1 | Your fill-vs-open plus cover-vs-close costs average ≤ 0.5% | 25% of the account, 1× |
| 2 | 20 live trades, net mean ≥ +0.8% | 100% of the account, 1×, at most 50% per name |
| 3 | 50 live trades, net mean ≥ +1.0%, max drawdown ≤ 15% | Up to 2×, F&O stocks only |

**Planning number:** about +44% a year at 1× (0.8% costs), with a max drawdown near 11%. A hot year like 2024
doubles the account. Other years gave +13% to +38%.

## 6. The other three strategies

- **Strategy 2, Small-Holder Stack: unchanged.** The promoter buyback tax gives promoters less reason to tender.
  That frees up room in buybacks, a small help for small holders.
- **Strategy 3, Preferential Calendar: unchanged, still paper only.** One rule added: if a holding is already in
  ESM Stage I, sell at +12% in 4 days or +26% in 20 days. This gets you out before the official Stage II
  triggers move it to a 2% band with call auctions.
- **Strategy 4, Migration Hunter: downgraded.**
  - Cut it to at most 10% of capital.
  - Stop the sleeve if SEBI notifies the one-share SME lot.
  - On BSE, fewer and larger companies will qualify under the 2-Dec-2026 bar.

| Sleeve | Weight | Bad year | Base | Good year | Where the numbers come from |
|---|---|---|---|---|---|
| 1 Ex-Date Fade (v2) | 60% | −5% | +40% | +120% | Backtest: +44% CAGR at 0.8% costs; 2024 +119%, 2023 +13% |
| 2 Small-Holder Stack | 15% (plus family PANs) | +5% | +15% | +25% | Estimate |
| 3 Preferential Calendar | 15% (paper first) | −40% | +15% | +150% | Estimate, no backtest possible |
| 4 Migration Hunter | 10% | −20% | +10% | +30% | Backtest of the T−3 trade: +8% to +31% a year |
| **Portfolio** | 100% | **about −10%** | **about +30%** | **about +100%** | |

- Strategy 1's bad year is a quiet year with costs. Its base is its backtest CAGR, rounded down.
- At Stage 3, with leverage on F&O stocks, Strategy 1 backtests at +62% a year (+169% in 2024). The portfolio's
  base then rises to about +40% and its good year to about +130%.
- **Doubling remains a good-year outcome.**

## 7. Next 14 days

1. **Done:** the backtest re-run neon asked for (this document).
2. **Start 1-share live trades on every qualifying T+1 and T+2.** Check the series, band and MIS status first.
   Coming up:
   - **S.P. Apparels and Kapston:** splits with ex-date 10-Dec. Their T+2 is Monday 14-Dec
     ([gale.in](https://gale.in/bonus-issue-stock-split-record-dates/), [IPOGuru](https://www.ipoguru.in/stock-split)).
   - **Bosch:** a 3:1 bonus plus a 1:5 split, record date 23-Dec
     ([Zeebiz](https://www.zeebiz.com/markets/stocks/news-31-bonus-51-stock-split-100-shares-to-become-2000-do-you-own-this-auto-stock-406932)).
     T+1 is 24-Dec and T+2 is 28-Dec, because 25-Dec is a holiday. It is an F&O stock, so it has no circuit.
3. **Put idle cash into Strategy 2 now:** buyback tenders and mainboard IPOs.
