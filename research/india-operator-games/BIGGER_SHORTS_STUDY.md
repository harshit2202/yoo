# Why 2026 made less, and how to use the idle money. December 2026

*Research, not investment advice. Backtests after costs and before tax, from ₹1 lakh each year. Prices to 23-Dec-2026.
Written 23-Dec-2026. Nothing here is in RULEBOOK.md yet.*

## Short answer

**2026 made less because there were fewer splits and bonuses, and half the money sat idle.** No strategy, exit or entry broke.
Using the money harder lifts all four years above 100% in the backtest:

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 to 23-Dec |
|---|---|---|---|---|---|---|
| Better groups and earlier buybacks (the starting point) | +30% | +99% | +187% | +554% | +136% | **+84%** |
| Idle cash in a liquid fund at 6% a year | +37% | +107% | +196% | +573% | +146% | +91% |
| And shorts the day after a 3%+ dividend | +48% | +116% | +223% | +597% | +151% | +97% |
| **And up to 75% of the account in one split short, not 50%** | **+46%** | **+114%** | **+227%** | **+694%** | **+161%** | **+108%** |
| Worst fall inside the year, last row | −14% | −10% | −9% | −7% | −8% | −14% |

**Treat 100% for 2026 as possible, not proven.** The three changes were picked after seeing every year, 2026 included.

- If 15% of the trades are missed at random, 2026 lands between +68% and +118% in 8 of 10 cases, with a middle of +95%.
  It passes 100% in 4 of 10. The years 2023 and 2024 pass every time, and 2025 passes in 9 of 10.
- If every short costs 0.7% more (a late or poor fill), the last row becomes +162%, +479%, +84% and +60% for 2023 to 2026.

## Why 2026 made less

| | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|
| All splits and bonuses, 1-Jan to 13-Nov | 69 | 101 | 84 | **60** |
| Of these, companies under ₹1,000 cr | 32 | 36 | 21 | **14** |
| Money idle on an average day | 51% | 32% | 51% | 50% |
| Days with nothing invested | 17% | 8% | 19% | 21% |

- **Strategy 5 (buy before the split)** made most of its money in small companies, and 2026 had less than half as many as 2023.
  It also lost in January to March, when the small-company index fell 16%. From April it did as well as before.
- **Strategy 1 (short after the split)** earned less per short than in 2024, because more of the fall came before the open.
- **Strategy 2 (buybacks)** worked: all nine trades won.
- **Company size:** companies under ₹1,000 cr made money every year. Bigger companies with a split smaller than 6x lost money in
  2025–26, and the better groups already leave them out.
- **Entries and exits** are not the cause. See [ENTRY_STUDY.md](ENTRY_STUDY.md) and [EXIT_STUDY.md](EXIT_STUDY.md).

## The three changes

1. **Idle cash in a liquid or overnight fund.** The 6% a year is an assumption. The money must be back at the broker on the
   evening before a trade, so the real gain will be smaller.
2. **Short the day after a big dividend.** The dividend is 3% or more of the share price, the stock trades ₹1 cr or more a day,
   and the short runs from the open to the close of the day after the ex-date, at 25% of the account. About 28 to 65 trades a
   year. Weakest of the three: at 0.8% cost it lost money in 2025, and it made nothing in 2017–20. The table assumes 0.4%.
3. **Up to 75% of the account in one split short.** Splits did better than bonuses in every study so far. RULEBOOK.md caps this
   at 50%, so it needs a rule change.

**The danger in number 3:** the test assumes that the 4.5% stop always fills. In 5 of 574 shorts the stock closed at its high,
3.5% or more above the open, so a late exit could have been impossible. If a short can't be bought back, the exchange buys the
shares in an auction. A 20% loss there would cost 15% of the account in one day (10% at today's cap).

## Tried and rejected

| Idea | Result |
|---|---|
| Splits and bonuses listed only on BSE (335 since 2021, 179 with ₹10 lakh or more traded a day) | With safe buying dates 2026 falls to +63%. They take money from better trades |
| Buy before a big dividend | Prices do rise, but mostly before the news is public. With real filing dates for July to November, 2026 made +83%, no gain |
| Skip Strategy 5 when the small-company index is below its average | 2026 rises to about +100%, but 2022 drops from +99% to between +15% and +39%, and 2023 loses 44 to 84 points |
| Skip Strategy 5 after a sharp index fall | 2026 gets no better (+59% to +84%) |
| 50% in the first stock, or two stocks of 50%, or four of 25% | 2026: +69%, +78%, +68% |
| Only one short a day | 2026: +76% |
| Shorts on broker margin | No help in 2026, and it is borrowed money |

## What is missing

- **Filing dates for BSE-only companies.** The test used the legal minimum notice instead (5 trading days before the ex-date
  until December 2024, 3 after). With earlier buying the BSE-only trades look better in some years, but we can't show that the
  news was public.
- **SME stocks.** One lot costs more than a small account can put in one trade.
- **Real fills in the opening auction.** Every result for Strategy 1 assumes them. Only live trades can show this.

## How to run it

`code/s9_bigger_shorts.py`; the output in `results/s9_bigger_shorts_output.txt` uses the trade lists in this repo, which stop on
13-Nov-2026 (2026 is +75% there at the starting point and +99% in the last row). The table above adds the trades to 23-Dec.
The rejected ideas were one-off tests and their code is not in the repo.
