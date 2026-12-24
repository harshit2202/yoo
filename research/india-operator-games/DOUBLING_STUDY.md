# Can a bigger account double every year? December 2026

*Research, not investment advice. Backtests after today's costs and before tax, 2023 to 23-Dec-2026 (minute prices end 13-Nov-2026).
Written 24-Dec-2026. Nothing here is in RULEBOOK.md. All figures are for an account in the ₹1–3 crore range.*

## Short answer

> **Update, 24-Dec-2026:** the SENSEX expiry trade is dropped from the plan, and a new trade is added: shorting the morning after results and order wins.
> The newer plan, for several account sizes, is in [FILINGS_STUDY.md](FILINGS_STUDY.md). It still does not double every year.

- **No.** About 13,000 versions of strategies in shares, options, futures, commodities and crypto were tested. None, alone or mixed,
  made 100% in each of 2023, 2024, 2025 and 2026 while keeping one day's loss under 10%.
- **The best mix we would defend made +37, +43, +17, +25%.** Worst day −6.0%, worst fall −9%.
- **A fair guess for the next 12 months is +5% to +30%, centre about +15%** (estimate). It is lower than the past because most rules
  were chosen after seeing these years.
- **Borrowing does not get there.** At the 2025–26 pace, 100% needs positions 4.8 times bigger. The worst day would then have been
  −29%, and a 20% crash would cost about half the account.
- **We found no verified case of anyone doubling a few crore every year for 3–4 years**, in India or abroad.

## How each idea was tested

Orders at most 1% of a day's trading (2% of the minutes traded in), today's taxes and charges applied to every year, signals only from
data known before the order, a crash test for every position, and attempts to break each result (a day late, best days and names
removed, slippage doubled, random entries). The three biggest parts were rebuilt separately from their written rules, without
looking at the first code.

## What each market gave

Share of the whole account a year, at a size where the crash test costs at most 10%.

| Market | Versions | What survived | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Splits, bonuses, dividends, rights (S1, S5) | 520 | Four small trades | +25% | +71% | +24% | +10% |
| Preferential issues, buybacks, SME moves (S2, S3, S4, S6) with chart patterns | 2,700 | Breakout after a deal, 45% of the account | +19% | +11% | −4% | +13% |
| Swing trading and breakouts | 2,800 | 15 strongest shares, only in a healthy market | +44% | +24% | −16% | +26% |
| Rise overnight | 600 | Buy 15:05, sell 9:20, shares outside futures | +22% | +25% | +10% | +12% |
| Intraday shares | 550 | Nothing intraday. A second overnight version | +43% | +40% | +12% | +5% |
| Index options | 4,600 | Two small trades with limited loss | +3% | +5% | +13% | +9% |
| Gold, silver, crude, gas, copper | 340 | Trend following, barely | −2% | +3% | +17% | −3% |
| Crypto futures, 10% of the account at most | 500 | Weekly long/short and trend | +8% | +6% | +4% | +10% |
| Long/short, pairs, FII/DII flows, calendar | 530 | Limit orders in share ETFs before the open | +0.5% | +1% | +2% | +3% |

These are the first results. They cannot be added up, because most of them need the same money and the same crash allowance.

## What the second look changed

| Trade | First result | Rebuilt | Why |
|---|---|---|---|
| Buy before splits, bonuses, dividends | +18, +47, +9, −3% | **+17, +34, +9, −14%** | No buying on days a share closes at its upper limit; 2026 partly unexplained |
| Rise overnight | +22, +25, +10, +12% | **+19, +24, +8, +8%** | About zero since July 2026 |
| 15 strongest shares | +44, +24, −16, +26% | **+40, +18, −13, +22%** | Slightly stricter fills |
| Futures short after a split | +4, +9, +8, +5% | **+4, +12, +8, +5%** | Same, but one day late it is almost gone |
| Rights entitlements | +2, +8, +1, +5% | **+8, +5, +9, +4%** | Small either way; the first test sold some shares before they were listed |

## The mix we would defend

| Part | Share of the account | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| 1. 15 strongest shares, only in a healthy market | 30% at most | +21 | +2 | −6 | +11 |
| 2. Buy before splits, bonuses, big final dividends | 25% at most | +9 | +15 | +4 | −6 |
| 3. Short the future after a split or bonus | 2 trades of 20% | +4 | +9 | +8 | +5 |
| 4. S1, short for the day | small | +2 | +7 | +6 | +4 |
| 5. Rights entitlements | 30% at most | +2 | +8 | +1 | +4 |
| 6. SENSEX options on expiry day, loss limited | free margin only | – | +1 | +3 | +4 |
| 7. ETF limit orders before the open | tiny | +1 | +1 | +2 | +3 |
| **All together** | | **+37%** | **+43%** | **+17%** | **+25%** |

Simple sums, profits not reinvested. 2026 is short of data: part 4 and 7 end in mid-November and part 6 in July.
Without the five best days of each year: +27, +32, +6, +16%. 79% of months were positive. The rise-overnight trade is left out: it added
at most two points a year here and needs a program at 15:00.

### Rules

1. **Strongest shares.** Price ₹20+, ₹10 cr+ a day, above the 50-day average, 50-day above 200-day. Rank by 6-month and 12-month return,
   each divided by jumpiness. Buy the top 15 at 15:20–15:30, 2% of the account each, **only if more than half of all shares are above
   their 50-day average**. Sell at the next open when a share closes below its 50-day average, or when that market reading falls to half or less.
   *On 23-Dec-2026 it was 43%, so this part holds cash.*
2. **Before the event.** Splits, bonuses and final dividends of 3%+ of the price. Buy from the day after the record-date notice until four
   days before the ex-date, at most 1% of each day's trading and 7.5% of the account a name. Sell over the last three days before the
   ex-date. Never hold into it, and never buy a share locked at its limit.
3. **Futures short.** For a split or bonus in a share with futures and ₹25 cr+ a day: sell the future at the close of the ex-date, buy it
   back two days later (split) or three (bonus). 20% of the account a name, at most two.
4. **S1.** On the two days after a split or bonus: sell 9:16–9:20, at most 2% of each minute's trading, 5% stop, buy back before 15:20.
5. **Rights.** In the last three trading days of a rights entitlement, buy it when entitlement + issue price is 3%+ below the share price.
   Pay the issue price, and sell the new shares when they arrive. Fully paid issues only, at most 15% of the account a name.
6. **SENSEX expiry day, 15:05.** Sell one at-the-money call and put, buy the call and put 0.5% further out, hold to settlement. No more than
   the free margin allows. Only 91 expiries of history, and the time was chosen after seeing them.
7. **ETFs.** Before 9:15, in 11 share ETFs, a sell limit 1% above fair value and a buy limit 1% below. Cancel at 9:16, close by 9:35.

### The 10% one-day limit

- Every part has a crash cost: 20% on event shares, 15% on the strongest shares, the full possible loss on options, and a large jump
  against shorts. **The sum is never allowed above 10% of the account.** When a new trade would break it, it is made smaller.
- If the account is down 6% in the day, close everything that can be closed.
- A crash worse than these would still break the limit. Shares can be locked: one 2026 trade (LEMERITE) lost 72% of the money in it.

## What does not work, for the record

- **Selling index options in the day:** about zero on expiry days, −5 to −10% a year two or more days before. Backtests that sell at the
  9:15 opening price look superb; one minute later the profit is gone.
- **Buying options, opening breakouts, VWAP, gap trades, flags and tight bases, dip buying, pairs, FII/DII signals:** costs win.
- **Today's futures list in old years** flatters any test in Indian shares. It turned one rule from +19, +14, +2, −10% into +97, +135, +6, +12%.
  It also flattered our own [BIG_ACCOUNT_STUDY.md](BIG_ACCOUNT_STUDY.md), now corrected.
- **Crypto** made 32–105% a year on the money placed there, but the Enforcement Directorate searched CoinDCX and Delta Exchange India on
  4–5-Nov-2026 ([CoinDesk](https://www.coindesk.com/policy/2026/11/12/india-s-financial-crimes-watchdog-raids-crypto-exchanges-coindcx-and-delta-over-alleged-illegal-cross-border-trades);
  both deny wrongdoing), and the tax treatment is unsettled. Not before that clears, and never above 10% of the account.

## Do people double crores every year?

- SEBI, August 2026: 1,136 of 78.6 lakh people trading futures and options made over ₹1 crore in FY26, whatever their capital
  ([study](https://www.sebi.gov.in/sebi_data/attachdocs/aug-2026/1787233506209.pdf)). Of those active in all five years FY22–26, 0.5% were
  profitable every year, with about ₹13 lakh a year on average ([study](https://www.sebi.gov.in/sebi_data/attachdocs/aug-2026/1787233601328.pdf)).
- The best of 352 portfolio managers made 26.9% a year over three years
  ([PMS AIF World](https://pmsaifworld.com/wp-content/uploads/PMS-AIF-WORLD-Dec-2026-PMS-Performance-Newsletter.pdf)).
- US Investing Championship, accounts over $1 million: winners made 91–354% a year in 2023–26, with one repeat winner
  ([list](https://completetradersedge.com/us-investing-championship/)). Single doubling years are real. A row of them is not something we could find.

## What could be wrong

- Most rules were picked after seeing 2023–26. At half the profit, the mix makes about +18, +22, +8, +12%.
- The price files miss some companies that no longer exist. That flatters buying a little.
- No live fill has been tested. Shorting small shares intraday and the SENSEX margin on expiry day need a check with the broker.

## Files

The corrected overnight test is `code/s10_big_account.py` with `code/futures_lists_by_date.csv`. The scripts of this search are one-off
research code and are not in this repo.
