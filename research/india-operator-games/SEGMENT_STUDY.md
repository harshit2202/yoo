# Which kinds of companies pay? Every trade in a table, December 2026

*Research, not investment advice. Backtests after costs and before tax, prices to 13-Nov-2026. Written 23-Dec-2026.*

**The tables:** [results/s8_company_tables.xlsx](results/s8_company_tables.xlsx) has one sheet per strategy and one row
per trade: company, date, profit, industry, market value, promoter holding, years listed, quarterly sales, profit margin,
sales growth, price, amount traded a day, recent rise, and the deal's own details.

## Short answer

1. **Small companies pay, big ones don't.** This shows up in Strategies 4, 5 and the SME part of 6. In Strategy 5,
   companies under ₹1,000 cr made money in all six years. Bigger ones have made nothing since 2025.
2. **Strategy 3 is now backtested, and it fails.** It matched the small-cap index, and the typical trade lost about 8%.
   No type of company fixed it.
3. **Strategy 2 is now backtested too, and part of it works.** Buybacks bigger than ₹150 cr made 5.6% in about three
   weeks and won 26 times out of 29.
4. **Company details that did not matter:** industry, profit margin, sales growth, and how long the company has been listed.

## How the search worked

- Groups were chosen on 2023–24 trades only, then checked on 2025–26 trades.
- Every single detail was tried, then every pair: up to 1,492 groups per strategy.
- **Luck check:** the profits were shuffled 300 times and the same search repeated. If shuffled profits often do as well,
  the "best" group is luck.

| Strategy | Trades since 2023 | Shuffled data does as well (one detail / pairs) | Verdict |
|---|---|---|---|
| 1, short after the split | 480 | 3% / 2% | Real differences |
| 3, preferential deals, main board | 438 | 53% / 62% | Luck |
| 5, buy before the split | 249 | under 1% / 2% | Real differences |
| 6, day after the board approves, main board | 596 | 80% / 42% | Luck |
| 6, SME stocks | 116 | 24% / 44% | Too few trades to prove |

Strategies 2 (65 offers) and 4 (28 moves) are too small for this search, so they are only cut by hand below.

## Strategy 5: buy before a split or bonus

Average profit per trade (number of trades). 2021–22 was never used in the search.

| Company worth | 2021–22 | 2023–24 | 2025–26 |
|---|---|---|---|
| **Under ₹1,000 cr** | **+6.0%** (39) | **+8.1%** (66) | **+5.7%** (26) |
| Over ₹1,000 cr | +2.9% (41) | +4.8% (92) | 0.0% (65) |
| Over ₹1,000 cr, 6x or bigger | +13.9% (5) | +5.7% (18) | +3.9% (13) |
| Over ₹1,000 cr, smaller than 6x | +1.4% (36) | +4.6% (74) | −0.9% (52) |

- Under ₹1,000 cr, by year: +4.5%, +6.8%, +8.9%, +7.3%, +5.2%, +6.7% (2021 to 2026).
- **Worst group:** companies worth ₹2,000–5,000 cr, −2.0% in 2025–26.
- **Caution:** the 2025–26 figure rests on 26 trades. The true average is probably between +1.2% and +10.2%, and without
  the best three trades it is +2.4%. These stocks often trade under ₹1 cr a day, so big orders move the price.

## Strategy 1: short after the split

| | 2017–20 | 2021–22 | 2023–24 | 2025–26 |
|---|---|---|---|---|
| Split, first day after the ex-date (T+1) | −0.9% (20) | −0.5% (38) | +1.7% (66) | +1.2% (64) |
| Split, second day (T+2) | −0.4% (20) | +0.4% (40) | +2.0% (65) | +1.0% (66) |
| Bonus, first day | −0.2% (31) | +0.4% (49) | +1.4% (56) | +0.2% (52) |
| **Bonus, second day** | +0.2% (31) | +1.1% (50) | **−0.4%** (59) | **−0.8%** (52) |
| Split in a stock that moves over 3% on a normal day | – | 0.0% (33) | +2.9% (65) | +1.7% (60) |
| Split in a calmer stock | – | −0.2% (35) | +0.9% (66) | +0.6% (70) |

- **Best:** splits in jumpy stocks. **Drop:** bonuses on the second day, which have lost money since 2023.
- **Caution:** the split short earned nothing before 2023. The edge is only four years old.

## Strategy 2: buybacks and IPOs (first backtest)

**Buybacks.** Buy on the last day before the record date, tender every share, sell what comes back. 65 finished offers,
Jan-2024 to Nov-2026. The acceptance figures come from [IPO Guru](https://www.ipoguru.in/past-buybacks), which reads each
company's post-offer notice. The profits were recalculated from NSE prices on 56 of them and matched.

| | Offers | Average | Typical | Won | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| Every offer | 65 | +2.7% | +2.5% | 68% | +0.8% | +9.8% | +3.0% |
| **Over ₹150 cr** | **29** | **+5.6%** | **+5.4%** | **90%** | +4.7% | +9.4% | +4.8% |
| ₹50–150 cr | 17 | +0.2% | +0.4% | 59% | −1.6% | – | +2.1% |
| Under ₹50 cr | 19 | +0.5% | −1.0% | 42% | −2.8% | +11.5% (1) | +1.5% |

- Money is tied up for about 21 days. The worst big offer lost 2%.
- Small buybacks fail because too few shares are accepted: when under 20% were accepted, the average trade lost 2.3%.
- **A higher buyback price is not better:** offers 20–35% above the market made +1.9% and won 44% of the time.
- **Limits:** the small-shareholder quota covers holdings up to ₹2 lakh. The ₹150 cr cut was chosen after seeing the
  results. Buybacks from Oct-2024 to Mar-2026 were taxed as dividends, which hurt; since Apr-2026 they are capital gains.

**IPO lottery, 2026 only.** One ₹15,000 application in each of 128 mainboard IPOs was worth about ₹67 each, or ₹8,600 in
all. IPOs where big funds asked for 20 times the shares on offer or more (49) were worth about ₹214 each. Those under
5 times (57) lost money. Older years sit behind a paid login at
[Chittorgarh](https://www.chittorgarh.com/report/ipo-subscription-listing-details/98/mainboard/all/?year=2026).
Rights entitlements and partly-paid shares still have no price history we can test.

## Strategy 3: preferential deals (first backtest)

It could always have been tested. The missing piece was the date NSE allowed the new shares to trade, which starts the
lock-in, and NSE's own list of preferential issues has it. 438 main-board trades, Apr-2023 to Oct-2026.

| Rulebook setup 3A | Trades | Average | Typical | Won | Against the index |
|---|---|---|---|---|---|
| From the board meeting | 322 | +2.9% | −8.3% | 33% | −0.2% |
| From NSE's approval | 258 | +2.7% | −6.2% | 32% | +0.1% |
| From the allotment notice | 159 | +3.7% | −4.3% | 36% | +0.5% |

- The rulebook's own test for going live needs a typical 60-day return above +5%. It is **+2.2%**, so it fails.
- A few winners at +40% pay for many stops at −12%. Other stops, targets and holding times (20 combinations) did no better
  than the index in both periods by a margin that can't be luck.
- Well-known investors, funds and promoters as buyers made no reliable difference.
- **3B, warrants converted at or above the market price** (the rulebook calls this bullish): −8.4% after 60 days and
  −15.9% after 120 days (128 cases). The opposite of what we assumed.
- **3C, lock-in ending:** the stocks drift a little lower, but the same happens whether buyers are in profit or loss.

## Strategy 4: SME stocks moving to the main board

| Company worth | Trades | Average | Typical | Won |
|---|---|---|---|---|
| **Under ₹1,000 cr** | 17 | **+8.9%** | +7.6% | 94% |
| Over ₹1,000 cr | 10 | +1.6% | +0.9% | 60% |

Only 28 moves in five years, and the sample only holds companies whose move went through.

## Strategy 6: buy the day after the board approves a preferential issue, hold 10 days

- **Main board:** no company type works. Skip it.
- **SME stocks:** companies under ₹250 cr made +7.9% on average (58 trades, 67% won). Over ₹500 cr they lost 3.1%
  (24 trades). Stocks trading over ₹1 cr a day lost money too.
- Three years of data and few trades, so treat it as a lead to paper-trade.

## What it does to one account

No borrowing, a third of the account in each held stock, after costs and before tax. 2026 runs to 13-Nov.

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Worst fall |
|---|---|---|---|---|---|---|---|
| Strategies 5 + 1 as they are | +27% | +39% | +89% | +412% | +84% | +36% | −12% |
| + small companies in 5, no second-day bonus shorts in 1 | +30% | +99% | +191% | +549% | +114% | +50% | −12% |
| + buybacks over ₹150 cr | +30% | +99% | +191% | +542% | +137% | +57% | −12% |
| The same with 1.5% costs on shorts and 1% more on buys | +9% | +51% | +126% | +329% | +68% | +21% | −21% |
| The same with no shorts | +29% | +98% | +171% | +180% | +73% | +30% | −13% |

- **It doubles in 2023, 2024 and 2025 on paper, but not in 2026.** 2024 was unusually good and should not be expected again.
- 2023–24 chose the groups, so those two years flatter the result. 2021, 2022, 2025 and 2026 are the fairer test for
  Strategies 1 and 5.
- Real fills will be worse. No live trade has confirmed any of this yet.

### Strategies 1, 2 and 5 together, in rupees

₹1,00,000 at the start of each year, better groups. No order is bigger than 5% of a normal day's trading in that stock, and
no buyback holding is above ₹2 lakh. Stocks carried over from December are included. Buyback data starts in Jan-2024.

| | 2023 | 2024 | 2025 | 2026 to 13-Nov |
|---|---|---|---|---|
| **Profit** | **₹1,86,846** | **₹5,42,049** | **₹1,37,280** | **₹56,654** |
| from Strategy 1 (trades) | ₹6,911 (62) | ₹2,70,603 (125) | ₹53,567 (109) | ₹19,194 (73) |
| from Strategy 2 | – | ₹26,958 (8) | ₹24,038 (5) | ₹18,071 (9) |
| from Strategy 5 | ₹1,79,935 (37) | ₹2,44,488 (38) | ₹59,675 (23) | ₹19,389 (15) |
| Worst fall inside the year | −9% | −6% | −8% | −11% |
| Profit with higher costs (1.5% on shorts, 1% more on buys) | ₹1,24,669 | ₹3,29,082 | ₹68,009 | ₹21,207 |
| Profit with the rules as written, plus buybacks | ₹88,728 | ₹3,61,504 | ₹1,02,324 | ₹43,650 |

- Left to grow from 1-Jan-2023 without adding or taking money, ₹1 lakh becomes ₹48 lakh by Nov-2026, or ₹16 lakh with
  higher costs. Growth slows as the account gets bigger, because these stocks trade too little for large orders.
- In 2026 the better groups made +57%, against +44% for the rules as written.
- Buybacks helped in 2025 and 2026. In 2024 they tied up cash the shorts could have used.

### Why 2026 made less

**A correction first.** The first version of this study showed +37% for 2026. Two Strategy 5 trades were missing because our
file had no notice date for them, and the test skipped them without saying so: Taal Tech (+28.5%, date public by
[3-Sep-2026](https://equitybulls.com/category.php?id=374685), 5x split of a ₹934 cr company) and Gujarat Natural Resources
(+18.4%, date public on
[6-Oct-2026](https://www.sahi.com/news/gujarat-natural-resources-sets-november-5-record-date-for-10-to-1-share-split), 10x
split). With them 2026 is **+57%**. The report now names every event it leaves out. Every figure in this file uses the
corrected list.

Same months in each year, 1 January to 13 November, each strategy on its own account:

| | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|
| Together | +169% | +415% | +123% | **+57%** |
| Strategy 5 alone | +155% | +102% | +56% | **+20%** |
| Strategy 1 alone | +16% | +209% | +56% | **+28%** |
| Strategy 2 alone | – | +19% | +10% | **+19%** |
| Splits and bonuses, all companies | 69 | 101 | 84 | **60** |
| of them in companies under ₹1,000 cr | 32 | 36 | 21 | **14** |

1. **Strategy 5 fell the most, and January to March did the damage.** Its 6 trades sold in those months averaged −6.0%. The 11
   since April averaged +8.7%, as good as 2021–25 (+7.2%). The small-company index fell 16% in January to March, and two trades
   lost about 19% each: SKM Egg Products and Aqylon Nexus. We found no news that explains either fall. A weak market is only
   part of it, because the index barely moved while those two were held.
2. **Fewer companies split.** 60 events against 84 in the same months of 2025. Another count of NSE filings also shows a drop,
   [74 against 107](https://tapetide.com/insight/reports/bonus-shares-stock-splits/2026) to 25 October. Strategies 1 and 5 both
   feed on these events.
3. **Strategy 1 earned less per short than in 2024, about the same as in 2025:** +2.0%, +1.0% and +0.8% after costs. More of
   the fall now comes before the market opens, when nobody can short: 0.0% in 2024, 0.4% in 2025, 1.3% in 2026. The 4% stop was
   hit in 17% of shorts, against 7% in 2024 and 9% in 2025.
4. **Strategy 2 did not fail.** Nine buybacks made +19% on their own.

**How sure is this?** Seventeen ordinary Strategy 5 trades would do as badly as 2026 about 9% of the time, and ordinary 2025
shorts would match 2026 about a third of the time. So 2026 may be partly bad luck. The move of the fall to before the open is
the one change too large to be luck, and it is the one to watch. Skipping stocks that were already falling would not have
helped: before 2026 those trades did well.

## What limits each strategy

| Strategy | What holds the test or the trade back |
|---|---|
| 1 | We can't see how many shares are on offer at the open. Price bands are guessed. Delisted companies are missing. |
| 2 | Buybacks: 65 offers since 2024. IPOs: only 2026 is free. Rights and partly-paid shares: no price history. |
| 3 | No automatic check of each buyer's quality or of auditor problems. Promoters' 18-month lock-in isn't separated. |
| 4 | 28 moves only, and no public list of upcoming ones. SEBI's one-share lot proposal would remove the edge. |
| 5 | Few trades (8 small companies in 2026). Half of the ex-dates are published late. |
| 6 | NSE's list comes about 7 weeks late; the same-day news is only inside PDF files. SME prices end in Mar-2026. |

Strategies 4 and 6 (SME) also need enough money for one lot, usually ₹1–2 lakh or more per trade.
Industry comes from NSE's index list for 296 companies; the other 776 were classified by Claude from what each company does, so expect a few mistakes.

## Files

- `code/s8_pref_calendar.py` (Strategy 3), `s8_buybacks.py` (Strategy 2), `s8_company_tables.py`, `s8_segments.py`
  (the search), `s8_follow_up.py` (finer cuts), `s8_one_account.py`, `s8_why_2026.py`. Commands in [code/README.md](code/README.md).
- Outputs: `results/s8_*_output.txt`. Inputs collected in Chrome: `results/s8_*.csv`.
