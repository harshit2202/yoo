# Trading right after a company filing. December 2026

*Research, not investment advice. Backtests after today's costs and before tax. Every NSE equity filing from 3-Jan-2022 to 30-Nov-2026
(828,668), matched to minute prices that end on 13-Nov-2026. Written 24-Dec-2026. Nothing here is in RULEBOOK.md.*

## Short answer

- **Buying right after good news lost money** after costs. Of 21 groups (12 kinds of news, some split by the size of the first jump), none made
  money in both halves of the data when sold after 15 minutes, one hour, at the close, or one or five days later. Held for 20 days, only
  monthly business updates did, and by very little. By the time a filing can be read, the price has moved.
- **The opposite works for two kinds of news: results and new orders.** When a share opens flat to 8% up the morning after, it tends to
  slide during the day. Short it at 9:16–9:20, buy it back at 15:10–15:19.
- **It held in years the rule had never seen.** The rule was fixed on 2022, 2023 and Jul–Nov 2026, then run once on Dec-2023 to Jun-2026.
- **It depends on a good sale in the first five minutes.** With twice the assumed slippage most of the profit is gone.

## What it made

Total for the year, share of the account, profits not reinvested. The sale is a limit order at the 9:16 price, counted only when a later
minute trades above it. From `code/s11_filings.py`, a second build written from the rule.

| Account | 2022 | 2023 | 2024 | 2025 | 2026 to 13-Nov | Worst day | Worst fall |
|---|---|---|---|---|---|---|---|
| ₹20 lakh | +34% | +34% | +42% | +31% | +22% | −5.9% | −26% |
| ₹30 lakh | +29% | +33% | +43% | +28% | +19% | −4.7% | −25% |
| ₹45 lakh | +24% | +31% | +43% | +26% | +16% | −4.3% | −25% |
| ₹70 lakh | +13% | +18% | +29% | +17% | +17% | −3.5% | −13% |
| ₹1.5 crore | +8% | +14% | +23% | +13% | +13% | −2.5% | −10% |

The step at ₹70 lakh comes from the cap on one share: 20% of the account below ₹60 lakh, 10% above.

## The rule

1. **Evening.** List shares whose filing after 15:20 (or before 9:10 next morning) is **financial results** or **an order win**. Keep those that
   normally trade ₹1–200 crore a day, cost more than ₹20 and do not have a 5% price band. Take the 15 busiest.
2. **9:08.** Keep only shares whose opening price is 0% to 8% above the last close. Drop any that is locked at its limit.
3. **9:17.** Sell short, intraday product (MIS), limit order at the 9:16 price. Cancel what is not filled by 9:20. Do not chase.
4. **Size.** At most 2% of the money traded in the share from 9:16 to 9:20, 20% of the account a share (10% above ₹60 lakh), and
   1.5 times the account for all shorts together.
5. **Stop.** A stop-loss buy order 5% above the sale, placed at once.
6. **15:10–15:19.** Buy everything back. Never carry a short overnight.

`python code/s11_filings.py list <filings.csv> <day.parquet> <evening> <next trading day>` prints step 1.

## What kind of news, and what size of company

- **Results:** positive in all five years. **Order wins:** positive in all five years, and more frequent since 2024.
- **Agreements, approvals, fund raising, volume queries:** some good years, some bad. Not used.
- **Bonus and split news, buybacks, acquisitions, plant openings, dividends, routine filings:** shorting them loses after costs, and so does buying.
- **Company size:** the results short works up to about ₹50,000 crore of market value. Above that it disappears. It works best where a normal
  day's trading is ₹3–30 crore, and loses above ₹200 crore a day.
- **Opening jump:** flat to 8% up works. A share that opens lower should not be shorted.
- **Filings while the market is open:** results that jump 2% or more in five minutes also fade. That lost money in 2022, was flat in 2023 and paid
  in 2024–26, so it is only worth watching.

*2022 has no earlier company-size list, so the size table uses the December 2022 list for that year. The rule itself does not use size.*

## Attempts to break it

₹20 lakh account, average 9:16–9:20 price, first build. Same order: 2022, 2023, 2024, 2025, 2026.

| Test | Result |
|---|---|
| Base: no 5%-band shares, trapped shorts pay the next day's worst price | +49, +51, +74, +46, +58% |
| Limit order at the 9:16 price instead of the average, 15 names, 1.5 times the account | +28, +38, +59, +29, +27% |
| Sell at 9:21–9:30 | +34, +37, +52, −4, +14% |
| Twice the slippage | +16, +11, +28, −9, −1% |
| Sell at each minute's low, buy back at each minute's high (a worst case) | +20, +13, +15, −34, −38% |
| Only shares on today's intraday list | +53, +47, +63, +42, +60% |
| Ten names a day at random | +40 to +54, +40 to +46, +41 to +55, +40 to +55, +59 to +76% |
| Five best days of each year removed | +22, +24, +36, +22, +31% |
| The average share's fall that day taken out | +6, +21, +18, +2, +41% |

- **Same opening jump, no filing:** shorting those lost money in almost every group. The news matters.
- **Most of the profit is the usual daytime drift.** Indian shares have tended to fall between 9:16 and 15:10. If that stops, this trade shrinks
  to the last line of the table. A strong up day hurts all the shorts at once.
- **The two builds differ most in 2024** (+59% and +42% with limit orders). The lower one is used in this file.

## A plan without index options

Same limits as [DOUBLING_STUDY.md](DOUBLING_STUDY.md): everything that could go wrong on one day adds up to at most 10% of the account. The index-expiry
trade is dropped. Yearly totals for 2023, 2024, 2025 and 2026 (minute prices to 13-Nov).

| Part | ₹20 lakh | ₹1.5 crore |
|---|---|---|
| 1. Short after results and orders (this file) | +34, +42, +31, +22 | +14, +23, +13, +13 |
| 2. S1: short on the two days after a split or bonus | +6, +16, +12, +11 | +2, +7, +6, +4 |
| 3. Short the future after a split or bonus | too big for the account | +4, +8, +6, +5 |
| 4. Rights entitlements | +2, +6, +6, +5 | +2, +8, +3, +5 |
| 5. Buy before splits, bonuses and big dividends (25% of the account at most) | +7, +13, +5, −4 | +8, +13, +3, −6 |
| 6. The 15 strongest shares, only in a healthy market (30% at most) | +14, +4, −5, +4 | +20, +2, −7, +7 |
| 7. ETF limit orders before the open | not tested | +1, +1, +2, +3 |
| **All together** | **+64, +81, +50, +38%** | **+50, +62, +26, +31%** |
| Worst day, worst fall | −5.7%, −23% | −6.0%, −9% |
| Profits left in, each year on its own | +89, +115, +55, +40% | +64, +82, +28, +34% |
| Twice the slippage on part 1 | +39, +64, +16, +20% | +42, +61, +15, +20% |

The whole plan by account size, same years:

| Account | 2023 | 2024 | 2025 | 2026 | Worst day | Worst fall |
|---|---|---|---|---|---|---|
| ₹20 lakh | +64% | +81% | +50% | +38% | −5.7% | −23% |
| ₹30 lakh | +62% | +80% | +43% | +34% | −5.8% | −22% |
| ₹45 lakh | +60% | +79% | +39% | +31% | −5.9% | −21% |
| ₹70 lakh | +51% | +66% | +24% | +31% | −5.9% | −11% |
| ₹1.5 crore | +50% | +62% | +26% | +31% | −6.0% | −9% |

- **It does not double every year.** Left in, the 2025 and 2026 profits together double the ₹20 lakh account (2.2 times) but not the ₹1.5 crore one (1.7 times).
- **A fair guess for the next 12 months:** +10% to +60% at ₹20 lakh, +5% to +40% at ₹1.5 crore (estimate, lowered for untested fills).
- Large buyback tenders (S2) can add about 5% a year at ₹20 lakh. The quota is ₹2 lakh per PAN.

## What could be wrong

- **No live fill has been tested.** Trade it at a tenth of the size first. The next results season starts around 10-Jan-2027.
- A shorted share can lock at its upper limit. 1.4% of the shorts were locked at 15:10. The test charges the next day's worst price, but one bad
  auction can cost 20% of that position.
- Brokers change the list of shares allowed for intraday shorts every day. 87–94% of the past trades are in shares allowed today.
- The limit-order version was built after the first test, so only the original rule had a clean test on unseen years.
- Intraday share profits are taxed as speculative business income.
- The filing text does not say whether results were good or bad. Reading the profit figure might help. Not tested.
