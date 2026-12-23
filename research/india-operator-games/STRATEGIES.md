# Five strategies for a small account targeting 2× a year (Dec 2026)

*Research, not investment advice. "Our data" means the NSE panel in [README.md](README.md). Outside facts are
linked. Return figures marked **estimate** are my judgement, not backtests.*

These are run as **four experiments with separate capital buckets**: two grounded in data, two aspirational.
Each has its own pass/fail rule. Every quarter, capital moves toward whatever is working **live**.

> **Rulebook:** the day-to-day rules for Strategies 1 and 3 are on one page in [RULEBOOK.md](RULEBOOK.md).
>
> **Updated after round 2 (Dec 2026; evidence in [ROUND2.md](ROUND2.md)).**
> - Strategy 1 now trades splits first and bonuses at half size.
> - It enters with a pre-open limit order after checking the indicative price, skips 2% and 5% band stocks, and
>   uses a 4% stop.
> - It caps each name at 50% of the account, with no leverage on non-F&O stocks.
> - Strategy 4 is cut to 10%, because SEBI proposes a one-share trading lot for every SME stock.
>
> **Added 14-Dec-2026:** Strategy 5 (Big-Split Run-Up), live at 33% of the account per trade. Rules are in
> [RULEBOOK.md](RULEBOOK.md), evidence in [S5_EDGE_STUDY.md](S5_EDGE_STUDY.md).

| # | Strategy | Type | Risk | Evidence | Role |
|---|---|---|---|---|---|
| 1 | Ex-Date Fade | Grounded | Medium | Strong (our data, 2017–2026) | Main engine; the most realistic route to 2× |
| 2 | Small-Holder Edge Stack | Grounded | Low | Structural rules, published outcomes | Floor; uses idle cash and family PANs |
| 3 | Preferential Smart-Money Calendar | Aspirational | High | Partial (studies, cases, rule mechanics) | Upside sleeve |
| 4 | SME → Mainboard Migration Hunter | Aspirational | Very high | Our data, small n, look-ahead risk; regulation may remove it | Small moonshot sleeve (≤ 10%) |
| 5 | Big-Split Run-Up | Grounded | Medium-high | Our data, 2017–2026; ratio filter chosen partly on recent data | Uses idle cash before ex-dates (33% per trade, max 3 open) |

---

## Strategy 1: Ex-Date Fade (grounded, medium risk)

**Why it works.** After a bonus or split ex-date (T), the new shares arrive around T+2. People who bought
only for the record date sell into the open, and the stock fades from open to close for several days.

**Evidence.** Our data, EQ-series stocks, short at the open and cover at the close.

| Day | n | Mean | Median | Win | Since Oct-2024 |
|---|---|---|---|---|---|
| T+1 | 513 | +1.62% | +1.51% | 71% | +1.67%, 75% win |
| T+2 | 513 | +1.74% | +1.64% | 73% | +1.85%, 71% win |
| T+3 | 513 | +1.03% | +1.10% | 68% | +0.85%, 63% win |

- **Squeeze risk** (Oct-2022 to Mar-2026, `code/short_leg_sensitivity.py`): with the "skip if it opens at the
  upper circuit" rule, none of the 556 kept trades locked at the upper circuit. Average +1.83%, 72% win.
- **Liquidity:** the fade holds in stocks trading more than ₹10 cr a day (+1.29%, 70% win).
- **2026 so far:** T+1 is +2.1% with 81% wins (n=26).
- **Bonus vs split** ([ROUND2.md §3.2](ROUND2.md)):
  - Splits average +2.35% with 77% winners.
  - Bonuses average +0.95% with 68% winners.
  - Bonus T+1 has averaged only +0.56% since bonus shares began trading at T+2 (Oct-2024).
- **Squeeze risk with neon's −20% auction penalty** ([ROUND2.md §3.1](ROUND2.md)): with the filters below, no trade
  closed at the upper circuit from Oct-2022 to Mar-2026. The average was +1.58%, with 71% winners.

**Rules (version 2, Dec 2026).**
1. **Calendar.** Run `scan_calendar.py` on the NSE/BSE corporate-action file each evening and list the "SHORT"
   days.
2. **What to trade.**
   - Splits, including bonus + split combinations: T+1 and T+2 at full size.
   - Bonuses: T+1 and T+2 at half size. Drop them if your first 20 live bonus trades average below zero after
     costs.
3. **Eligible stocks.**
   - EQ series.
   - A 10% or 20% price band, or an F&O stock. **Never a 2% or 5% band.**
   - Median traded value ≥ ₹2 cr a day.
   - MIS allowed by your broker.
   - Not under ASM, ESM or trade-for-trade.
4. **Entry: a pre-open limit order.**
   - At 9:05–9:07, read the indicative equilibrium price (IEP). Skip the stock if the IEP is within 5% of the
     upper circuit.
   - Otherwise, place a limit sell about 1% below the IEP. Cancel it if the IEP jumps toward the circuit before the
     random close, which can come from 9:08.
   - Never use a pre-open market order: since 7-Sep-2026, market orders are only accepted until 9:05 and can't be
     cancelled after that ([5paisa](https://www.5paisa.com/blog/nse-pre-open-session-rules)).
   - If you miss the auction, sell after 9:15 only at or above the opening price. The fade is front-loaded, so
     waiting gives away edge ([ROUND2.md §3.4](ROUND2.md)).
5. **Stop.** Buy-stop 4% above entry. With at least 5% headroom, it always sits below the circuit.
6. **Exit.** Cover in three slices from 3:00 to 3:18 pm, before your broker's auto square-off (3:25 pm at
   Zerodha).
7. **Size.**
   - At most 2 names a day, and at most 50% of the account in one name.
   - No leverage on non-F&O stocks.
8. **Kill switch.**
   - If your last 20 trades average below zero, pause.
   - If the account is down 5% in a day, stop for the day.

**Sizing ladder.** Move up a stage only on live numbers.

| Stage | Condition | Size per trading day |
|---|---|---|
| 0 | 2 weeks | 1-share live trades. Log the 9:07 IEP, your fill, the official open, the 9:16 price, your cover and the official close. |
| 1 | Fill-vs-open plus cover-vs-close costs average ≤ 0.5% | 25% of the account, 1× |
| 2 | 20 live trades, net mean ≥ +0.8% | 100% of the account, 1×, at most 50% per name |
| 3 | 50 live trades, net mean ≥ +1.0%, live max drawdown ≤ 15% | Up to 2×, F&O stocks only (they have no fixed circuit) |

**What to expect** (backtest of exactly these rules: splits at 50% of the account, bonuses at 25%, 4% stop, neon's
penalty, Oct-2022 to Mar-2026; [ROUND2.md §5](ROUND2.md)).
- About 86 trading days a year.
- **No leverage:**
  - about **+44% a year** at 0.8% all-in costs (max drawdown −11%);
  - +62% at 0.5% costs (−9%);
  - +33% at 1.0% costs (−13%).
- **The return is lumpy** (0.8% costs):
  - 2023: +13%
  - 2024: +119%
  - 2025: +38%
  - Jan–Mar 2026: −2%
- **Stage 3** (2× on F&O-size names): about +62% a year (max drawdown −15%), and +169% in 2024.
- **Out-of-sample**, late-March to July 2026: 16 liquid trades averaged +1.87% with 81% winners. The account made
  +9.8% in about 4 months.
- **Your fills decide where you land.**

**Risks.**
- Events dry up in a weak market: there were 23 events in H1-2026 against 59 in H1-2025.
- Brokers may exclude many microcaps from MIS.
- Missing the opening auction costs edge, because about half the profit comes from stocks that fall straight from
  the first print.
- A stock can still jump to a locked upper circuit on news. The 50% cap per name keeps one such day to roughly −12%
  to −20% of the account.
- Intraday profit is taxed as speculative business income at your slab rate.

---

## Strategy 2: Small-Holder Edge Stack (grounded, low risk)

These are edges that only small holders get, so big money can't crowd them out. Each family member with their
own PAN and demat account counts separately.

**2a. Buyback tenders through the small-shareholder quota.**
- 15% of every tender buyback is reserved for holders whose stake is worth ₹2 lakh or less on the record date.
- From 1-Apr-2026, buyback proceeds are taxed as capital gains again, not as deemed dividend
  ([Business Standard](https://www.business-standard.com/budget/news/budget-2026-buyback-proceeds-to-be-treated-as-capital-gains-126020101050_1.html)).
- Reported 2026 small-holder acceptance: Wipro 35, TCI 65 and Aurobindo 72 shares accepted per 100 tendered
  ([secondary source](https://caakhilesh.in/blog/share-buyback-tax-capital-gains-acceptance-ratio-tender-offer-india/);
  check each company's final filing).
- **Rule.** Buy before the record date only if
  (buyback price − your cost) × expected acceptance − expected drop on the unaccepted shares ≥ 3%.
  Tender everything. Sell what comes back.
- **Typical outcome:** 2–6% per event over 4–8 weeks (**estimate**).
- **Backtest, 23-Dec-2026** ([SEGMENT_STUDY.md](SEGMENT_STUDY.md)): 65 offers since Jan-2024 made +2.7% on average in about
  3 weeks. Offers over ₹150 cr made +5.6% and won 26 of 29. Smaller ones made about nothing.

**2b. Mainboard IPO lottery.**
- Apply for 1 lot at the cut-off price from each family PAN, in issues with strong institutional demand. ASBA
  only blocks the money; it isn't debited until allotment.
- Calendar-2026 listing days: average open gain 13.6%, 79% opened above issue price
  ([Trendlyne](https://next.trendlyne.com/ipo/screener/year-2026/mainline/)). FY26 average: 7%
  ([Business Today](https://businesstoday.in/markets/ipo-corner/story/rs1-77-lakh-crore-ipo-fundraising-but-listing-gains-fell-to-7-what-changed-in-fy26-548284-2026-08-10)).
- **Expect:** roughly ₹50–150 of value per application, or about ₹20–30k a year for a family of four applying
  widely (**estimate**).
- **Skip SME IPOs.** 37% closed below issue price on listing day in 2025
  ([Business Standard](https://www.business-standard.com/markets/news/sme-listing-euphoria-fades-in-2025-as-regulatory-oversight-sharpens-125092400606_1.html)).

**2c. Rights entitlements and partly-paid shares.** These are the retail version of warrant-style leverage.
Rights issues hit a 28-year high in 2025
([Business Standard](https://www.business-standard.com/markets/news/rights-issues-hit-28-year-high-as-qips-shrink-amid-market-correction-125122800355_1.html)).
- **Rights entitlement (RE).** Fair value is stock price − rights price.
  - If you hold the stock and the RE trades above fair value, sell the RE and buy the stock.
  - If the RE trades well below fair value in its final days, buy it and apply. Do this only for companies you'd
    be happy to own.
- **Partly-paid shares.** They trade separately (for example AIRTELPPCM) until the call money is paid
  ([Chittorgarh](https://www.chittorgarh.com/book-chapter/rights-issue-call-money/64/)).
  - Fair value is fully-paid price − unpaid call.
  - If the partly-paid share trades below that by more than 3–5%, buy it and pay the call.
  - Small-cap examples: [Suraj Industries](https://scanx.trade/stock-market-news/corporate-actions/suraj-industries-receives-rs-20-91-crore-in-first-call-on-partly-paid-up-shares-issues-forfeiture-notice-for-balance/33052132),
    [Krishival Foods](https://choiceindia.com/news/krishival-foods-first-and-final-call-reminder-notice-rs-195-per-share).
  - If you don't pay the call, the shares are forfeited.

**What to expect.** 10–30% a year on the capital used, with small, rare losses (**estimate**). This won't double
your account, but it adds a few points a year with almost no chance of ruin.

---

## Strategy 3: Preferential Smart-Money Calendar (aspirational, high risk)

**Backtested on 23-Dec-2026, and it fails** ([SEGMENT_STUDY.md](SEGMENT_STUDY.md)): 322 rulebook trades since Apr-2023 averaged
+2.9% but the typical one lost 8.3%, no better than the small-cap index. Warrants converted at or above the market price were
followed by falls, not rises. Keep it on paper.

### How the people who do preferential deals actually make money

1. **The issue price lags a rising stock.**
   - The floor price is the higher of the 90-trading-day and 10-trading-day VWAP before the "relevant date"
     ([TaxGuru](https://taxguru.in/sebi/pricing-calculation-frequently-traded-shares-sebi-icdr-regulations-2018.html)).
     The relevant date is 30 days before the shareholder meeting.
   - If the stock rallies after that date, allottees are already in profit when the shares are allotted.
   - Traders already track this formula; there is a TradingView script that computes it
     ([TradingView](https://de.tradingview.com/scripts/icdr/)).
2. **Warrants are 4× leverage plus an option.**
   - Holders pay 25% upfront and the other 75% within 18 months, or walk away and forfeit the 25%
     ([Vinod Kothari FAQ](https://vinodkothari.com/2022/10/faqs-on-preferential-issue-of-equity-shares-and-convertible-securities-under-sebi-icdr/)).
   - The maths: the stock doubles → +400% on cash paid. The stock falls below the exercise price → they lose
     only the 25%.
   - Walking away is real and common:
     [Sarveshwar Foods forfeited ₹23.77 cr](https://scanx.trade/stock-market-news/corporate-actions/sarveshwar-foods-limited-forfeits-23-77-crore-as-9-81-crore-warrants-lapse/30858801)
     (Jan-2026),
     [Veranda Learning](https://www.sahi.com/news/veranda-learning-announces-lapse-of-6-23-054-warrants-and-forfeiture-of-5-crore-5139-PE1_COR),
     [Rudra Ecovation](https://scanx.trade/stock-market-news/corporate-actions/rudra-ecovation-forfeits-6-47-crores-from-unconverted-warrants-after-18-month-deadline/29838270).
     At [Naapbooks](https://www.whalesbook.com/corporate-news/English/sebiexchange/Naapbooks-Ltd-1484-Lakh-Warrants-Lapse-indian-rupee226-Cr-Forfeited/6a293323d7b7b190c0729b34),
     the promoters themselves didn't convert.
3. **The name moves the price.**
   - When a marquee investor appears in the allottee list, retail buys.
   - Example: Jet Freight rose 11% after its warrant allotment to Mukul Agrawal, one of 55 allottees, at ₹18 with
     25% paid ([Trade Brains](https://tradebrains.in/stock-jumps-11-after-mukul-agrawal-receives-warrant-allotment/)).
   - Eight stocks in the Kacholia/Agrawal portfolios more than doubled in FY25
     ([Business Standard](https://www.business-standard.com/markets/news/8-stocks-from-ashish-kacholia-mukul-agrawal-s-portfolio-double-in-fy25-125032800351_1.html)).
     That list is survivors only.
4. **Lock-ins set the exit window.**
   - Non-promoters: 6 months from trading approval. Promoters: 18 months, for up to 20% of post-issue capital
     ([KPMG](https://www.in.kpmg.com/taxflashnews/KPMG-Flash-News-SEBI-ICDR-Amendment-Regulations-2022.pdf)).
   - Shares from warrant conversion appear to carry their own 6 months from the trading approval of the
     converted shares, because the lock-in reduction clause excludes warrants. Verify this per deal.
   - When locks end, supply arrives. For IPO anchors, Sanathan Textiles fell 9% at expiry
     ([Business Standard](https://www.business-standard.com/markets/news/sanathan-textiles-shares-tumble-9-as-anchor-lock-in-period-expires-125032400276_1.html)).
5. **The dark version.**
   - Dozens of front-entity allottees, announcements, a pump, then a dump after the lock-in.
   - Bharat Global: 41 allottees held over 99% of shares; SEBI froze ₹271 cr and suspended trading
     ([The Week](https://www.theweek.in/news/biz-tech/2024/12/23/sebi-freezes-rs-271-crore-illegal-profits-suspends-share-trading-bharat-global-developers-ltd-what-happened-bgcl-stock-details.html)).
   - Allegations of money round-tripped back to allottees:
     [Dhenu Buildcon](https://www.moneylife.in/article/25-crore-became-1000-crore-sebi-unravels-alleged-roundtripping-in-dhenu-buildcon/81415.html).

### What you can and can't do

- **You can't get warrants unless you're invited.** Allottees are named in the shareholder resolution.
- **Don't join Telegram or broker "preferential syndicates."**
  - SEBI freezes allottees' gains and bars them.
  - Your money sits in a lock-in.
  - You exit last.
- **The legal ways to get warrant-like leverage are:**
  - rights entitlements and partly-paid shares (Strategy 2c);
  - the margin trading facility, on approved stocks only.
- **What you *can* use is the public paper trail.** Board outcome → EGM notice (allottees, price, objects) →
  shareholder vote → in-principle approval → allotment → trading approval → lock-in end → warrant conversion or
  lapse.

### The three setups

| Setup | Trigger | Action | Exit |
|---|---|---|---|
| 3A Smart-money anchor | A credible allottee (institution, marquee investor, or promoters paying cash) and the price is within 15% of the issue price | Buy on a pullback to ≤ 10% above the issue (or warrant exercise) price | Stop at issue price −10%, **on a closing basis**: an intraday stop at the exact level gets hit by noise. Take profit at +30–50%, or 3–4 weeks before the lock-in ends. |
| 3B Promoter commitment | Promoters (or credible holders) pay the 75% balance to convert, **at a conversion price at or above the market price**. A conversion far below the market is a free profit, not a signal. | Add or hold | Any lapse or forfeiture means exit or avoid |
| 3C Unlock fade | Allottees are ≥ 2× in profit and the lock-in ends within 4 weeks | Sell or don't buy. Intraday short on unlock days if the stock is EQ series. | — |

**ESM exit (added in round 2).** If a holding is already in ESM Stage I, sell when it rises 12% in 4 days or 26% in
20 days. The official Stage II triggers are +15% in 5 days or +30% in a month, plus a PE test. Stage II means a
2% band and call auctions, so selling early avoids getting stuck
([NSE ESM FAQ](https://nsearchives.nseindia.com/web/sites/default/files/inline-files/FAQs%20-%20Enhanced%20Surveillance%20Measure%20%28ESM%29_25.7.2025.pdf)).

Worked examples you can check on a chart are in [EXAMPLES.md](EXAMPLES.md).

### Red flags: skip the stock if two or more apply

1. 20 or more allottees, mostly unknown people or entities classified as "public".
2. The allotment is 25% or more of post-issue capital.
3. Revenue is negligible, or there is a sudden pivot to AI, semiconductors, defence or EV.
4. A stream of order or MoU announcements.
5. The price is up more than 5× in 12 months.
6. Promoter holding is under 30%, or falling.
7. An auditor has resigned.
8. The stock is under ASM or ESM.

### Evidence, and how to test it

- **What exists:**
  - Announcement returns are positive, and higher when owner-managers are the allottees
    ([Anshuman et al.](https://repository.iimb.ac.in/bitstream/2074/13960/1/Anshuman_NYU_WP_2019.pdf)).
  - Equity issuers underperform over the long run.
- **What doesn't:** there is no systematic test of the setups above. A public dataset of preferential filings
  wasn't available here.
- **How to test it:**
  - Build a tracker of every preferential or warrant issue under ₹2,000 cr market cap. Use an LLM to read the EGM
    notices for allottees, price, dates and red flags. Reading slowly overnight is fine; this isn't a speed race.
  - Paper-trade 3A, 3B and 3C for 3 months, or until you have about 30 signals.
  - Go live only if 3A's median 60-day return is above +5% and none of the picks hit a SEBI action.
- **What to expect** (**estimate**): a good year +100–150% on this sleeve, a bad year −40%.

---

## Strategy 4: SME → Mainboard Migration Hunter (aspirational, very high risk)

**Why it could work.**
- Moving to the main board means much smaller trading lots, more liquidity, and eligibility for more buyers.
- The NSE criteria (since 1-May-2025: paid-up capital ≥ ₹10 cr, average market cap > ₹100 cr) also give insiders a
  reason to keep the price above the bar until approval
  ([Business Standard](https://www.business-standard.com/markets/news/nse-revises-criteria-for-sme-stocks-to-shift-to-mainboard-check-new-rules-125042400648_1.html)).

**Evidence.** Our data: 31 NSE Emerge → main board moves, Oct-2022 to Mar-2026. T is the first main-board day.

| Window | Mean | Median | Win | Abnormal vs SME median over the same dates |
|---|---|---|---|---|
| T−60 → T | +28.5% | +18.8% | 78% | +32.5% mean, 85% beat (n=27) |
| T−40 → T | +31.5% | +23.0% | 82% | +34.1% mean, 89% beat (n=28) |
| T−7 → T | +13.1% | +9.1% | 81% | |
| T → T+5 | +0.8% | +0.7% | 55% | |

The run-up starts about 3 months before the move. After migration there is no edge.

**The big caveat: look-ahead.**
- The sample contains only migrations that happened. A rising price is partly *why* these companies qualified.
- The wait is long and varies. Kotyark's postal ballot notice was in Dec-2024
  ([NSE filing](https://nsearchives.nseindia.com/corporate/KOTYARK_24122024180955_Postal_ballot_notice.pdf)), but
  it only migrated in Mar-2026
  ([scanx](https://scanx.trade/stock-market-news/corporate-actions/kotyark-industries-receives-nse-approval-to-migrate-from-sme-platform-to-main-board/34693303)).
- A live strategy will earn less than this table.

**Round 2 update: downgraded** ([ROUND2.md §3.5 and §4](ROUND2.md)).
- **NSE's 2025 rule change shrank the run-up.**
  - Migrations from Jun-2025 rose +14% raw from T−60 to T (n=14), against +44% before.
  - They still beat the SME median by about +20%.
  - The drift after migration turned negative.
- **SEBI's 14-Oct-2026 consultation paper proposes a one-share trading lot for every SME stock**
  ([PDF](https://www.sebi.gov.in/sebi_data/attachdocs/oct-2026/1791972839578.pdf), §5.5.3). The lot-size jump at
  migration is the main reason for the run-up, so this would remove it.
  - SMEs listed after the rules are notified could migrate only at a market cap of ₹1,000 cr or more (§5.7).
  - It is not yet approved.
- **BSE raised its migration bar from 2-Dec-2026:** ₹75 cr net worth and ₹100 cr revenue
  ([Taxguru](https://taxguru.in/sebi/bse-sme-main-board-migration-revised-eligibility-criteria-checklist.html)).
- **Keep this sleeve at 10% or less, and close it if SEBI notifies the one-share lot.**

**Rules (experimental).**
1. **Pipeline.** Emerge companies that have passed the migration special resolution (non-promoter votes for must be
   at least 2× votes against;
   [example](https://www.multibagg.ai/market-pulse/articles/sheetal-universal-nse-mainboard-migration-announcement-cmw3imlbt000h2bo2d982paxf)),
   have been listed 3 or more years, and meet or nearly meet the capital and market-cap tests.
2. **Entry.** A basket of 2–4 names once a company passes the vote and clears the thresholds. At most 25% of
   capital per name: SME lots are ₹1–2 lakh or more.
3. **Exit.** On migration day or by T+5.
   - Hard stop at −20%.
   - Exit if the application is withdrawn or the stock enters ESM.
4. **Watch for rule changes.**
   - SEBI's working group has reviewed the migration criteria
     ([SEBI WG report](https://www.sebi.gov.in/sebi_data/commondocs/oct-2026/WG%20Report%20for%20Review%20of%20SME%20Provisions_p.pdf)).
   - SEBI's 14-Oct-2026 consultation paper follows it. If SEBI notifies the one-share SME lot, close the sleeve.

**What to expect** (revised in round 2; [ROUND2.md §3.5](ROUND2.md)).
- **If you buy at least 3 trading days before the first main-board day:**
  - since mid-2025, +6.2% per event on average (median +4.0%, 86% winners) before about 1.5% of costs;
  - a sleeve putting half its money into each event made +8% to +31% a year (2023–2025).
- **If you only hear the day before, nothing is left after costs.**
- The longer pipeline hold (from about 60 days out) made +14% per event since mid-2025, but that number has
  look-ahead bias.
- Estimate a bad year at −20%. The risks:
- Illiquid exits.
- Operator stocks.
- Capital tied up for months.

---

## Strategy 5: Big-Split Run-Up (grounded, medium-high risk)

**Rules:** [RULEBOOK.md](RULEBOOK.md), Strategy 5. **Evidence:** [S5_EDGE_STUDY.md](S5_EDGE_STUDY.md) and
[results/s5_rulebook_backtest_output.txt](results/s5_rulebook_backtest_output.txt).

- **The trade:** buy at the T−10 close and sell at the T−1 close, only when the split or bonus gives 6× or more
  shares, in liquid stocks outside the top 250.
- **Why the ratio:** of 32 volume, indicator, price-action and market-mood features, only the ratio held up out of
  sample. Since Oct-2024, ×6 and above averaged about +7% a trade with 80% wins. ×5 and below averaged about
  +0.5%.
- **Size:** 33% of the account per trade, at most 3 open, with a −15% emergency exit on closing prices.
- **Backtest at that size:**
  - 2025: +34%
  - 2026 to mid-Nov: +52% (+32% without one doubtful row)
  - **Corrected 23-Dec-2026:** these years assume every ex-date was known by T−10. Buying only after NSE published it
    gives +65% in 2024, +30% in 2025 and +16% in 2026 ([STRATEGY_SEARCH.md](STRATEGY_SEARCH.md), section 2)
  - 2021–2024: +22% to +104% a year, during a small-cap boom
  - Worst fall: −12%
- **Not a separate bucket.** It uses cash before ex-dates; Strategy 1 trades with whatever is left that day.
- **Company size, 23-Dec-2026** ([SEGMENT_STUDY.md](SEGMENT_STUDY.md)): companies under ₹1,000 cr made money in all six years at
  any ratio (+5.7% a trade in 2025–26, 26 trades). Bigger companies with less than 6× made −0.9%.
- **Risks:**
  - The ×6 cut-off was chosen after seeing the recent data.
  - Fills in thin stocks may be worse than the close.
  - A lower-circuit crash can't be exited in time.

---

## Putting them together: what it takes to double

These scenario returns are **estimates**, not backtests.

| Sleeve | Weight | Bad year | Base | Good year |
|---|---|---|---|---|
| 1 Ex-Date Fade (v2) | 60% | −5% | +40% | +120% |
| 2 Small-Holder Stack | 15% (plus family PANs) | +5% | +15% | +25% |
| 3 Preferential Calendar | 15% (paper first) | −40% | +15% | +150% |
| 4 Migration Hunter | 10% | −20% | +10% | +30% |
| **Portfolio** | 100% | **about −10%** | **about +30%** | **about +100%** |

*Round 2 weights.*
- Strategy 1's figures come from its v2 backtest: +44% CAGR at 0.8% costs, with 2024 +119% and 2023 +13%.
- Strategy 4's come from the T−3 trade: +8% to +31% a year.
- Strategies 2 and 3 are estimates.
- At Stage 3, Strategy 1 backtests at +62% a year. The portfolio's base then rises to about +40% and its good year
  to about +130% ([ROUND2.md §5–6](ROUND2.md)).

- **2× a year is a good-year outcome.** The plan tries to make a good year more likely and keep a bad year
  survivable.
- **The lever that matters most is Strategy 1's live edge and the number of events.**
  - A hot year like 2024 doubles the account at 1×; a quiet year does not.
  - Leverage is allowed only on F&O stocks, from Stage 3.
  - After each quarter, move capital from the sleeves that failed their tests into whatever passed.
- **Rules for the whole account:**
  - A month down 15% means drop one stage on Strategy 1 and halve Strategies 3 and 4.
  - A 35% fall from the peak means stop, paper-trade for a month, and re-check every edge.
  - Remember tax:
    - intraday profit is taxed at your slab rate;
    - delivery trades held under 12 months pay 20% short-term capital gains.

**Daily and weekly routine.**
- **Every trading day:**
  - 8:30 run the scanner.
  - 9:05–9:07 check each stock's indicative price and place the pre-open limit sells.
  - 3:00–3:18 cover the shorts in three slices.
  - Evening: read the day's filings, update the preferential and migration trackers, and log every trade.
- **Weekly:** buyback record dates, the IPO calendar, rights-entitlement windows, partly-paid calls.
