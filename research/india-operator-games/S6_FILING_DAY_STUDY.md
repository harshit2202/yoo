# Strategy 6 study: buy on the day a preferential issue is announced

*This is research, not investment advice.*

**The idea (21-Dec-2026):** buy a stock on the day its board approves a preferential issue, hold it for 1 to 10
days and sell. The claim to test: an entry on the filing day makes money, and an entry months later doesn't.

**Correction (21-Dec-2026, later the same day).** The first version of this study (commit 088c48e) used the
date column in NSE's PREF list, which is labelled "BOARD RESOLUTION DATE". It is not the board date. It is
NSE's in-principle approval date, a median 49 days after the board meeting. The real board date is in each
deal's XBRL file, and all 877 files were read for this version. Everything below uses the real board date.
The old results are kept in [results/s6_approval_output.txt](results/s6_approval_output.txt): they show what
buying about seven weeks late looks like.

## Verdict

- **Main board: don't trade it.** Bought at the next open after the board meeting, the median trade loses at
  every hold from 1 to 10 days. The 10-day average is +0.9%, but the best 10 trades of 596 made 75% of the
  profit. Stocks over ₹1,000 cr lose at every hold. Of the 15 splits we tried, only one weak one held up in
  both 2023–24 and 2025–26 with a positive median: the stock opens lower the next day.
- **SME: promising, but not a rule yet.** 116 SME deals, bought at the next open and held 10 days, made +5.9%
  on average and +4.0% in the median trade, and 61% won. With much higher costs (1.5% for the round trip) that
  is still +4.8% and +3.0%. It was positive in 2023, 2024 and 2025, in both the learning and the checking
  period, and stronger in thinly traded stocks, in deals priced below the market and in deals with more than
  15 buyers.
- **Why "not yet":** the deal list only holds deals that went on to win NSE's approval, so deals dropped after
  the board meeting are missing. A first check found 31 SME board approvals in NSE's announcements. 16 never
  reached the deal list (a few are too recent or too old for it), but those did not fall afterwards (10 days:
  +8.3% average, +2.5% median, 10 trades, vs +9.8% and +4.4% for the 13 that did). So dropped deals probably
  don't explain the SME gain, but the check is small. Trading it live also needs the board's outcome on the day it is filed. The PREF list
  arrives about seven weeks later, and NSE's announcement summaries for SME rarely name the deal.
- **Buying on the board-meeting notice instead: no.** Companies announce the meeting about 3 trading days
  ahead. For meetings that later became deals, buying on the notice looks great (+4.3% by the meeting day,
  median +3.1%). But nobody knows that at the notice. Across all 3,150 fund-raising notices on the main
  board, the same trade made +1.0% with a median of −0.1%. On SME it worked in 2023–24 and failed in 2025–26.
- **Early vs late: you were right.** The gain sits in the first 5–10 trading days after the board meeting. On
  the SME board, buying at the board-day close and holding 10 days beat the market by +7.6%; buying 5 days
  later, +3.7%; 40 days later, −0.3%. Buying at NSE's approval date, about 7–8 weeks after the meeting, made
  +0.2% (SME) and +1.3% with a −0.5% median (main board).

## The numbers: main board

596 preferential issues on NSE's main board with a board date from 23-Mar-2023 to 14-Oct-2026. Returns are after
costs (0.25% for the round trip, plus 0.25% when the stock trades under ₹1 cr a day). "Day 0" is the board
meeting date; "hold N days" means sell at the close N trading days after day 0.

**Buy at the open of the day after the board meeting (always possible):**

| Hold | Average | Median | Won | Average without best 5 | Market-adjusted average |
|---|---|---|---|---|---|
| 1 day | −0.7% | −0.8% | 32% | −0.8% | −0.4% |
| 2 days | −0.3% | −1.3% | 42% | −0.5% | 0.0% |
| 5 days | −0.1% | −1.0% | 44% | −0.3% | −0.1% |
| 7 days | +0.4% | −1.0% | 46% | 0.0% | 0.0% |
| 10 days | +0.9% | −0.7% | 46% | +0.5% | +0.3% |

**Buy at the close of the board-meeting day** (only possible when the outcome comes out during market hours;
most come out after 3:30 pm):

| Hold | Average | Median | Won | Market-adjusted average |
|---|---|---|---|---|
| 1 day | +0.8% | +0.2% | 52% | +1.1% |
| 2 days | +1.2% | 0.0% | 50% | +1.4% |
| 5 days | +1.4% | +0.1% | 50% | +1.4% |
| 7 days | +1.8% | 0.0% | 50% | +1.5% |
| 10 days | +2.4% | +0.4% | 53% | +1.8% |

The gap between the two tables is the next morning's opening jump: the stock opens +1.5% above the board-day
close on average (median +1.1%). Whoever buys at that open pays for the news.

**By company size, buying at the next open:**

| Size | Trades | 1 day | 2 days | 5 days | 7 days | 10 days | 10-day median |
|---|---|---|---|---|---|---|---|
| under ₹500 cr | 186 | −0.4% | +0.1% | +0.8% | +1.5% | +2.3% | +0.2% |
| ₹500–1,000 cr | 83 | −0.7% | +0.1% | +0.2% | +0.5% | +1.3% | −1.6% |
| ₹1,000–10,000 cr | 236 | −1.0% | −1.0% | −0.9% | −0.8% | −0.5% | −1.6% |
| over ₹10,000 cr | 65 | −0.2% | 0.0% | +0.2% | +0.4% | +0.5% | −0.2% |
| **over ₹1,000 cr (all)** | 301 | −0.9% | −0.8% | −0.7% | −0.5% | −0.3% | −1.0% |

Under ₹500 cr did best, but only in 2023–24 (+4.5% at 10 days, median +1.9%). In 2025–26 it made +0.1% with a
median of −0.9%.

**By year, buying at the next open and holding 10 days:**

| Year | Trades | Average | Median | Won | Microcap 250 index that year |
|---|---|---|---|---|---|
| 2023 (from March) | 114 | +3.1% | +0.8% | 53% | +60% |
| 2024 | 189 | +0.9% | −1.0% | 44% | +33% |
| 2025 | 162 | −0.5% | −1.8% | 41% | −11% |
| 2026 (to October) | 131 | +0.8% | +0.1% | 50% | +14% |

**Early vs late: buy at the close of day K and hold 10 trading days:**

| Buy on | Average | Median | Market-adjusted average |
|---|---|---|---|
| day 0 (board day) | +2.4% | +0.4% | +1.8% |
| day 5 | +1.1% | 0.0% | +0.2% |
| day 10 | +0.4% | −0.8% | +0.1% |
| day 20 | +0.9% | −1.0% | +0.3% |
| day 40 | +0.2% | −0.3% | +0.1% |
| day 60 | +0.1% | −0.5% | −0.7% |

**Average path around the board meeting (% vs the board-day close):**

| | day −20 | day −10 | day −5 | day −1 | day 0 | day 1 | day 2 | day 5 | day 10 | day 20 | day 60 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Average | −11.1 | −9.7 | −7.1 | −1.4 | 0 | +1.1 | +1.5 | +1.7 | +2.7 | +3.5 | +8.5 |
| Median | −11.4 | −9.3 | −6.5 | −1.0 | 0 | +0.5 | +0.3 | +0.4 | +0.7 | +0.6 | +1.2 |
| Market-adjusted average | −8.7 | −8.3 | −6.7 | −1.3 | 0 | +1.1 | +1.4 | +1.4 | +1.8 | +1.8 | +3.3 |

**Most of the move comes before the board meeting.** The median stock rose 5.3% from the close of day −5 to the
close of day −1, and 73% rose. Two reasons are possible: the company must announce the board meeting and its
purpose at least two working days ahead, so the market may be reacting to that notice; or companies call these
meetings when their share price is already rising. Telling them apart needs the notice dates (see "Not tested
yet").

**Taking every signal** (buy at the next open, equal slots, skip a signal when all slots are full):

| Hold | Slots | Total, Mar-2023 to Oct-2026 | Worst drawdown | 2025 |
|---|---|---|---|---|
| 10 days | 3 | +63% | −49% | −31% |
| 10 days | 5 | +135% | −26% | −13% |
| 10 days | 10 | +58% | −23% | −14% |
| 5 days | 5 | −19% | −44% | −7% |
| NIFTY Microcap 250, held | | +121% | | −11% |

The total swings from +58% to +135% with the number of slots alone, which means it depends on luck in which
trades got taken. None beat simply holding the index by enough to be worth the risk.

**Stop-losses and targets** (on closing prices) made it worse. A −5% stop cut the 10-day average from +0.9% to
+0.6% and the median from −0.7% to −4.0%.

**Which deals work?** Bought at the next open, held 10 days; average / median (trades). "Holds up" means
positive in both periods, median included.

| Split | 2023–24 | 2025–26 | Holds up? |
|---|---|---|---|
| Opens lower the next morning | +1.7% / +0.6% (38) | +2.2% / +0.9% (68) | weakly; market-adjusted median −1.5% |
| Deal over 30% of market cap | +7.7% / +11.0% (36) | +2.3% / −0.9% (43) | no, median fails |
| More than 15 buyers | +2.8% / −0.3% (99) | +1.3% / −0.1% (57) | no |
| A well-known investor among buyers | +1.6% / −0.8% (35) | +2.2% / −1.3% (35) | no |
| Warrants | +1.6% / −0.5% (118) | +1.0% / −0.8% (112) | no |
| Promoter buyers only | +1.4% / −0.1% (46) | +0.3% / +0.1% (87) | no |
| Issue price more than 10% below the market | −0.2% / −2.1% (70) | +2.8% / −0.4% (57) | no |
| Issue price more than 10% above the market | +4.8% / +3.2% (34) | −1.9% / −2.7% (56) | no |
| Under ₹500 cr | +4.5% / +1.9% (94) | +0.1% / −0.9% (92) | no |
| Fell more than 5% in the 20 days before | +8.0% / +5.0% (36) | −3.0% / −4.0% (56) | no, flips |
| Share swap (paid in shares, not cash) | −1.1% / −0.3% (33) | −1.9% / −2.6% (52) | worse in both: avoid |

The one split that held up in the first version (a fall of more than 5% before the filing) flips sign when the
real board date is used. That shows how easily a split can look good by chance.

## The numbers: SME

117 SME deals (NSE Emerge, series SM and ST) with a board date from 10-May-2023 to 21-Mar-2026; the SME price
source ends on 27-Mar-2026. AMFI's lists don't cover SME stocks, so there is no size split. SME stocks are
thinly traded (median ₹0.5 cr a day) with wide spreads, so the 1.5% round-trip cost below is the one to trust.

**Buy at the next open after the board meeting:**

| Hold | Average | Median | Won | Average, 1.5% costs | Median, 1.5% costs | Market-adjusted average |
|---|---|---|---|---|---|---|
| 1 day | −0.3% | −0.5% | 35% | −1.3% | −1.5% | +0.3% |
| 2 days | +1.1% | +0.9% | 54% | 0.0% | −0.1% | +1.5% |
| 5 days | +3.2% | +1.6% | 56% | +2.1% | +0.4% | +3.6% |
| 7 days | +5.0% | +2.2% | 58% | +3.9% | +1.2% | +5.1% |
| 10 days | +5.9% | +4.0% | 61% | +4.8% | +3.0% | +5.9% |

- **Board-day close, 10 days:** +7.6% average, +5.7% median, 65% won.
- **By period, with 1.5% costs, 10 days:** 2023–24, 38 trades, +8.5% average, +7.4% median; 2025–26, 78 trades,
  +3.0% average, +1.4% median (market-adjusted +4.9% and +2.6%). By year at normal costs: 2023 +14.9% (11
  trades), 2024 +7.5% (27), 2025 +4.2% (75), 2026 +2.7% (3).
- **Not a few lucky trades:** the average without the best 5 is +4.1%. 14% of trades lost more than 10%; the
  worst lost 20% (with 1.5% costs). Leaving out the 32 trades where the stock was locked at its upper price band
  or opened at its high on day 1 still gives +5.5% average and +4.0% median.
- **Taking every signal, 1.5% costs, 10-day hold:** 3 slots +265% (worst drawdown −13%); 5 slots +175% (−12%).
  The Microcap 250 index made +70% over the same dates.
- **Early vs late (market-adjusted, hold 10 days):** buy at the board-day close +7.6%, day 5 +3.7%, day 10
  +2.0%, day 20 +1.4%, day 40 −0.3%. Bought at NSE's approval date (a median 56 days after the meeting for SME),
  the 10-day result was +0.2% average, 0.0% median.

**SME splits, with 1.5% costs, 10 days; average / median (trades):**

| Split | 2023–24 | 2025–26 |
|---|---|---|
| All deals | +8.5% / +7.4% (38) | +3.0% / +1.4% (78) |
| Trades under ₹2 cr a day | +10.8% / +9.7% (32) | +4.1% / +3.0% (65) |
| Trades over ₹2 cr a day | −3.7% / −4.4% (6) | −2.5% / −7.0% (13) |
| Issue price below the close before the board day | +9.3% / +10.0% (30) | +3.9% / +4.2% (43) |
| Issue price at or above it | +5.5% / +0.2% (8) | +2.0% / −2.8% (31) |
| More than 15 buyers | +13.3% / +11.0% (23) | +5.8% / +5.9% (27) |
| 15 buyers or fewer | +1.2% / +0.1% (15) | +1.6% / +0.8% (51) |
| Under ₹2 cr a day and issue price below the market | +12.6% / +11.3% (24) | +5.8% / +6.2% (33) |
| Warrants in the deal | +14.5% / +10.4% (21) | +2.3% / +0.8% (61) |
| Shares only | +1.1% / −0.9% (17) | +4.7% / +4.1% (16) |

These samples are small, and we tried many splits, so some of these will hold up by chance. Treat them as
leads, not filters, until the survivorship check below is done.

## Board-meeting notices and failed deals

Companies must announce a board meeting and its purpose at least two working days before it. NSE's list of
these notices (Corporate Filings → Board Meetings, main board and SME, Jan-2023 to Dec-2026) was read in
Chrome on 21-Dec-2026, keeping the 7,896 notices whose purpose or agenda mentions fund raising, a preferential
issue or warrants. Full tables: [results/s6_notice_output.txt](results/s6_notice_output.txt).

**Buy at the open after the notice, sell at the close of the board-meeting day.** The notice comes a median 3
trading days before the meeting.

| Which notices | Main board | SME |
|---|---|---|
| Only meetings that later became a deal (hindsight) | +4.3% / +3.1% (451) | +4.0% / +2.5% (100) |
| Every fund-raising notice: 2023–24 | +1.2% / +0.1% (1,511) | +2.9% / +2.4% (187) |
| Every fund-raising notice: 2025–26 | +0.8% / −0.2% (1,644) | +1.4% / +0.2% (242) |
| Every notice naming a preferential issue or warrants | +1.1% / +0.1% (277) | +3.3% / +2.7% (43) |
| Notices that never became a deal | +0.4% / −0.4% (2,505)* | +0.6% / −0.1% (256)* |

Average / median after costs (trades). *Agenda "fund raising, method not named".

The pre-meeting run-up in the price path above belongs to the meetings that became deals. Across all notices
it mostly disappears. Only 13% of the main board's fund-raising notices and 34% of SME's became a deal in the
PREF list. Holding on to 10 days after the meeting doesn't rescue it: on SME, every notice made +10.3% (median
+6.2%) in 2023–24 but +1.8% (median −0.1%) in 2025–26, and less after real SME costs.

**Failed deals on SME.** NSE's SME announcements (all 48 months, read in Chrome) were searched for board-meeting
outcomes that mention a preferential issue or warrants. Only 31 distinct approvals could be found, because most
announcement summaries don't name the deal. 16 of the 31 never reached the PREF list; 10 of those had prices to
test (SME prices end in March 2026, and some of the 16 may still be waiting for approval). Bought at the next
open and held 10 days:

| | Approvals | Average | Median |
|---|---|---|---|
| Reached the PREF list | 13 | +9.8% | +4.4% |
| Never reached it | 10 | +8.3% | +2.5% |
| Never reached it, leaving out two before the list's dates | 8 | +11.5% | +13.0% |

The dropped deals did not crash, so they probably don't explain the SME result. But ten trades is a small check.
The list is in [results/s6_sme_approvals_check.csv](results/s6_sme_approvals_check.csv).

## Not tested yet

- **A full list of SME board approvals.** The check above found only 31. Reading each SME "Outcome of Board
  Meeting" PDF would give the full list, and is also what a live S6 would need each day.
- **The exact filing time**, so that the board-day close entry is tested only where the outcome came out
  before 3:30 pm.
- **Issue price timing.** The issue price used here is the one in NSE's application. It is usually stated in
  the board outcome, but a company can revise it later.

## Data and method

- **Deals:** NSE's "Preferential Issue (PREF) – In-Principle" list
  ([nseindia.com](https://www.nseindia.com/companies-listing/corporate-filings-PREF)), downloaded
  21-Dec-2026: 877 applications.
- **Deal details:** each application's XBRL file on nsearchives.nseindia.in, read one at a time in Chrome on
  21-Dec-2026 with [code/s6_xbrl_reader.js](code/s6_xbrl_reader.js). 869 of 877 files had data. From each:
  - the board resolution date;
  - NSE's buyer category (promoter, non-promoter or both);
  - shares or warrants;
  - the lowest issue price;
  - the deal size (number × price);
  - the number of buyers;
  - whether a fund or trust, or a well-known investor, is among them;
  - whether it is paid in cash.

  Saved as [results/s6_deal_details.csv](results/s6_deal_details.csv).
- **One deal, one row:** shares and warrants approved at one board meeting are often two applications, and they
  count as one deal. One board date that fell after the approval date (a typo) was dropped. That leaves 841
  deals.
- **Bias:** see "Failed deals on SME" above.
- **Board-meeting notices:** NSE's board-meeting list, read in Chrome on 21-Dec-2026 (main board and SME,
  meeting dates 1-Jan-2023 to 21-Dec-2026), kept to fund-raising, preferential or warrant notices:
  [results/s6_board_meeting_notices.txt](results/s6_board_meeting_notices.txt). SME notices carry an NSE id
  instead of the ISIN, so they match on the trading symbol. A notice matches a deal when the same company's
  meeting is within 7 days of the board date. SME prices for every SME stock (not only those with deals) come
  from the same bhavcopy mirror.
- **SME announcements:** NSE's corporate announcements for SME, Jan-2023 to Dec-2026, read in Chrome on
  21-Dec-2026 and kept to those mentioning a preferential issue or warrants (716).
- **Prices:**
  - Main board: daily OHLCV adjusted for splits and bonuses, from a public Hugging Face mirror of Upstox
    candles (`Radha7/indian-stock-market-minute-data-backup`), up to 13-Nov-2026.
  - SME and stocks the mirror lacks: raw NSE daily bhavcopies from the `Subham9126/bhavcopy` mirror, up to
    27-Mar-2026. 28-May to 7-Jun-2024 is missing there.
  - Dropped events: no price around the board date; a one-day fall of more than 40% inside the window (a bonus,
    split or demerger); or a gap of more than 10 days with no trades (a halt or missing data).
- **Company size:** AMFI's half-yearly average market-cap lists (Dec-2022 to Jun-2026; Jun-2024 has no Excel
  file). We used the last list published before the board date, scaled by the price change since that list's
  period. 26 main-board deals had no size. AMFI's lists don't cover SME stocks.
- **Issue price vs the market:** the issue price divided by the last close before the board date (adjusted
  prices). Gaps of more than ±60% are dropped as a later split or bonus.
- **Market adjustment:** minus the NIFTY Microcap 250 index's move over the same days.
- **Learn and check periods:** board dates in 2023–24 vs 2025–26. A split counts only if it works in both.
- **Code:**
  - [code/s6_xbrl_reader.js](code/s6_xbrl_reader.js) reads the XBRL files in your browser.
  - [code/s6_deal_details.py](code/s6_deal_details.py) turns its output into the details table.
  - [code/s6_sme_prices.py](code/s6_sme_prices.py) builds the SME prices (`all-sme` for every SME stock).
  - [code/s6_notice_day.py](code/s6_notice_day.py) runs the notice-day tests.
  - [code/s6_filing_day.py](code/s6_filing_day.py) builds [results/s6_events.csv](results/s6_events.csv). It
    takes `--details` for the board dates and `--day0 approval` for the old approval-date version.
  - [code/s6_tables.py](code/s6_tables.py) writes every table to [results/s6_output.txt](results/s6_output.txt)
    (main board) and [results/s6_sme_output.txt](results/s6_sme_output.txt) (SME).
  - The SME figures with 1.5% costs and the combined SME split come from the same events file with the cost
    set to 1.5%.
