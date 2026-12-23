# What works when the account is bigger? December 2026

*Research, not investment advice. Backtests after costs and before tax. Prices to 23-Dec-2026 (minute prices to 13-Nov-2026).
Written 23-Dec-2026. Nothing here is in RULEBOOK.md yet.*

> **Corrected 24-Dec-2026. The first version of this study was too good for futures-list stocks.** It picked from today's futures
> list in every past year. About three quarters of the 2023–24 basket was not in futures at the time. With the list as it stood on
> each date, half the account in the basket made **+7, +30, +13, −3%** (2023–26), not +51, +69, +29, +7%. The same rules on the 150
> most traded shares, with no futures list, have no such mistake and made +54, +73, +32, +9%, but they need the broker to allow
> intraday shorts in shares outside futures. Charging 20% extra for each short that got stuck at the upper limit brings that to +19,
> +30, +20, −4%. **The trade is not recommended any more.** The tables below marked "old list" keep the
> first version's numbers. What replaced it is in [DOUBLING_STUDY.md](DOUBLING_STUDY.md).

## Short answer

- **Companies under ₹1,000 cr are too thinly traded for a big account.** From about ₹50 lakh, our own orders eat the profit.
- **One idea looked good in heavily traded stocks:** own the stocks that keep rising overnight, and sell them for the day. Most of its
  profit came from stocks that were not yet in futures (see the correction above).
- **It does not double the account every year**, and it is getting weaker: 2026 was the poorest year since 2013.
- **A 10% one-day loss limit caps the shares held overnight at 50% of the account.**

## How the older strategies shrink with size

The same trades and rules at every size. An order is at most 5% of a normal day's trading, and ₹2 lakh per buyback.

| Account | 2023 | 2024 | 2025 | 2026 | With an estimated extra cost for big orders |
|---|---|---|---|---|---|
| ₹1 lakh | +187% | +554% | +136% | +84% | +159 / +470 / +117 / +72% |
| ₹10 lakh | +124% | +490% | +101% | +76% | +79 / +322 / +64 / +44% |
| ₹25 lakh | +86% | +368% | +88% | +58% | +45 / +219 / +37 / +22% |
| ₹50 lakh | +63% | +292% | +78% | +36% | +23 / +164 / +24 / +2% |
| ₹1 crore | +49% | +207% | +67% | +22% | +15 / +109 / +14 / −7% |
| ₹1.5 crore | +39% | +169% | +57% | +17% | +12 / +83 / +9 / −9% |
| ₹3 crore | +25% | +115% | +36% | +13% | +7 / +54 / −1 / −9% |

The extra cost each way is an estimate: 3.5% × the square root of (order ÷ normal day's trading). The stocks of strategy 5 usually
trade ₹0.8 to 2.2 crore a day. In strategy 1 the whole first minute is usually ₹27 to 71 lakh.

## The new idea: rise overnight, fall in the day

Heavily traded Indian stocks have gained from the close to the next open and lost from the open to the close, in all four periods
tested (2012–17, 2018–22, 2023–24, 2025–26). The effect is strongest in the jumpy stocks that small traders like.

**The rules**

1. **Pick (every evening):** futures-list stocks among the 150 most traded, ₹50 cr or more a day. Rank them by past overnight gains
   (60 and 250 nights), jumpiness and that day's move. Hold about 17. A stock leaves when it drops out of the top 24.
2. **Hold** them as delivery shares, together at most 50% of the account.
3. **9:08:** a stock that opened more than 1% down is not sold. It is only held that day.
4. **9:16 to 9:21:** sell twice the holding of every other stock, intraday product, in three parts, limit orders near the bid.
5. **15:10 to 15:20:** buy it all back, in two parts. Make the basket changes at the same time.
6. **Pause** when the trade lost money over the last 40 days, and restart when that total is positive again. This changed little in the past.

**Results with half the account in the basket, old list**, at real minute prices. Costs are for one intraday round trip:

| Cost | 2023 | 2024 | 2025 | 2026 to 13-Nov | Worst fall | Worst day |
|---|---|---|---|---|---|---|
| 0.07% | +62% | +82% | +38% | +13% | −7% | −2.9% |
| **0.10% (used here)** | **+51%** | **+69%** | **+29%** | **+7%** | **−8%** | **−2.9%** |
| 0.15% | +34% | +51% | +15% | −3% | −9% | −2.9% |
| 0.10%, without rule 3 | +42% | +53% | +17% | +2% | −10% | −4.6% |

- 14-Nov to 23-Dec-2026, official opening and closing prices: +1%.
- 2012 to 2022, official prices (a rougher test): +6, +8, +17, +53, +45, +33, +47, +40, +64, +62, +42%. Worst day −6.9% (23-Mar-2020).
- Fixed charges are about 0.04%. The rest is an allowance for poor prices. At 0.10% the costs are about 25% of the account a year, so
  **the fills decide everything.**

**With the older strategies added, old list** (orders at most 1% of a day's trading, 15% of the money, big-order cost included, 2026 to 23-Dec):

| Account | 2023 | 2024 | 2025 | 2026 | Worst fall | Worst day |
|---|---|---|---|---|---|---|
| ₹1 crore | +63% | +111% | +36% | +11% | −9% | −3.1% |
| ₹1.5 crore | +61% | +106% | +34% | +10% | −9% | −3.0% |
| ₹3 crore | +57% | +95% | +32% | +8% | −8% | −2.9% |

This last table is a one-off calculation. Its script is not in this repo.

## The 10% one-day limit

No stop works overnight, so size has to do the job. If everything held falls 20% at once, half the account loses 10%.

- **Shares held overnight: at most 50% of the account, all strategies together.** `overnight_room` in `code/s10_big_account.py` does the sum.
- **During the day:** if the account is down 6%, buy back every intraday short and stop until tomorrow.
- **A split short of 50% uses the whole limit alone.** A locked stock can cost 20%. The 75% idea in
  [BIGGER_SHORTS_STUDY.md](BIGGER_SHORTS_STUDY.md) breaks this limit.
- A crash worse than 20% overnight would still break it. That did not happen to this basket in 2012–2026.

## Attempts to break it

| Test (old list, full account in the basket, cost 0.10%, an earlier run) | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|
| As above | +120% | +184% | +67% | +12% |
| Picks one day old | +121% | +201% | +69% | +12% |
| Picks five days old | +108% | +189% | +68% | +9% |
| The five best stocks removed | +54% | +93% | +45% | +10% |
| All futures stocks, no picking | +10% | +36% | +4% | −17% |
| 17 random futures stocks, two draws | −1%, +39% | +20%, +66% | −12%, +6% | −11%, −15% |

- **Companies that no longer exist** do not explain it. BSE's daily files hold every stock that traded; with and without the 28 that
  disappeared, the results for 2022 to 2026 differ by 9 points at most.
- **Without the ten best days** (cost 0.07%, full account), 2026 becomes −10%. The other years stay above +35%.
- **The opening auction is too small.** On 23-Dec-2026 it traded ₹22 lakh in RVNL and ₹52 lakh in MAZDOCK. The table uses 9:16 to
  9:21 instead, where a sell order is about 0.3% of the first three minutes' trading at ₹1 crore and 1% at ₹3 crore.

## What could be wrong

- The gap rule was learned on 2012–2022 and worked in all four later years. The pick rules were chosen after seeing every year.
- The futures list used was today's list plus past ban-list names, not the true list of each date. This turned out to matter a lot:
  see the correction at the top. `results/s10_big_account_output.txt` now shows all three versions.
- The minute prices are trades, not quotes. Real fills have not been tested.
- Zerodha's help pages say an intraday sell in a stock already held opens a separate short. Not confirmed: how much margin each stock
  needs (the test assumes 20% to 35%), and which shares outside futures can be shorted on a given day.
- The closing auction moved twice in 2026 (August and December), and may change the last minutes of the day.

## Tried and rejected at this size

| Idea | Result |
|---|---|
| Owning the 10 to 20 strongest stocks (112 versions) | A typical version: +65, +21, −17, +38% for 2023–26, falls of 31 to 47%, days of −7 to −10% |
| Moving between share, gold, silver and US funds | +28, +45, +32, +20% for 2023–26, and about 12% a year in 2012–22. The calm choice, but one day was −9.9% |
| Buying after result jumps, big falls or new highs | Lost money after costs, above all in 2025–26 |
| Hedging the basket with Nifty futures | Lower return in most years, little gain in safety |
| Selling 3 or 4 times the holding | More in 2023–25, less in 2026, and falls of 25 to 38% |
| Extra selling only after a good spell | No better than always selling twice |

## Before real money

1. Try the intraday short on one share of a stock already held.
2. Run it on paper for 20 trading days and write down each price got against the 9:16–9:21 and 15:10–15:20 prices.
3. Start at a tenth of the size. Go on only if the real cost stays under 0.10% a round trip.

## Files

`code/s10_big_account.py`, `code/s10_minutes.py`, `code/futures_list_2026-12-23.txt` (NSE's page on 23-Dec-2026),
`code/futures_lists_by_date.csv` (47 archived lists, 2011–2026, from the Wayback Machine: NSE's lot file and Zerodha's margin page),
`results/s10_big_account_output.txt`, `tests/test_s10_big_account.py`. Minute bars: the data set named in `code/s8_minutes.py`. Ban
history: https://huggingface.co/datasets/tietiy/nse-fno-ban-history.
