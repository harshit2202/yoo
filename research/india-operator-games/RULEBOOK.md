# Rulebook: Strategy 1 (Ex-Date Fade), Strategy 3 (Preferential Calendar) and Strategy 5 (Big-Split Run-Up), Dec 2026

*Research, not investment advice. The numbers come from the backtests in [ROUND2.md](ROUND2.md) (Strategy 1) and
[S5_EDGE_STUDY.md](S5_EDGE_STUDY.md) (Strategy 5). The real cases are in [EXAMPLES.md](EXAMPLES.md).*

**Run it every evening with the [filings engine](engine/README.md).** It applies these rules to NSE's downloads and
tells you what to do. For Strategy 5 it lists each day's T−10 buys and T−1 sells, and tracks your positions if you
keep `private/s5_log.csv`.

---

## Strategy 1: Ex-Date Fade

### The idea in plain words

- When a company announces a bonus or a stock split, many people buy just before the **ex-date** to get the extra
  shares.
- After the ex-date they have no reason to hold, so they sell over the next couple of days, and the price tends to
  slide.
- **We short at the open on those days and buy back before the close the same day.** We catch the slide and never
  hold a position overnight.

### Words you need

- **Ex-date (T):** the first day the stock trades *without* the bonus or split. The price is divided by the ratio
  (a 1:5 split takes ₹990 to about ₹198). In India it is the same day as the record date.
- **T+1 and T+2:** the next two *trading* days, skipping weekends and holidays. **These are the only trade days.**

### Rule 1: find the events (each evening)
- Go to NSE → Corporate Filings → Corporate Actions, and filter for "Bonus" and "Split".
- Note each ex-date and mark its T+1 and T+2.

### Rule 2: what to trade
- **Splits, including bonus + split together:** full size.
- **Bonuses only:** half size. Since Oct-2024 they fade less: about +0.6–1.0% a trade, against about +2.1–2.4% for
  splits.
- **Never trade on the ex-date itself.** It is a coin flip that averages −1.0%.

### Rule 3: is the stock allowed? Every answer must be yes.
1. The series is **EQ** (not BE, BZ or SM).
2. The price band is **10% or 20%**, or it is an **F&O stock**. Never a 2% or 5% band.
3. It trades at least **₹2 crore a day** (median).
4. Your broker allows **intraday (MIS)** selling on it.
5. It carries **no ASM, ESM or GSM** tag.

### Rule 4: entry, 9:05–9:08 am
1. **No orders before 9:05.** A pre-open market order placed then can't be cancelled.
2. **At 9:05–9:07, read the indicative opening price** in market depth.
3. **Skip if it is within 5% of the upper circuit.** In practice:
   - 20% band: skip if it is indicated more than about 14% above the previous close;
   - 10% band: skip if it is indicated more than about 4.8% above.
4. **Place the order:** SELL, product Intraday/MIS, type LIMIT, price about 1% below the indicative price.
5. **Cancel it if the indicative price jumps toward the circuit** before about 9:08.
6. **If you missed the pre-open,** sell after 9:15 only at or above the opening price. Don't chase the price down.

### Rule 5: stop
- Right after your sell fills, place a **BUY stop-loss** with the trigger at **your sell price + 4%** and the limit
  about 0.5% above the trigger.

### Rule 6: exit
1. **Between 3:00 and 3:18 pm, buy everything back**, in up to three parts.
2. Do it **before your broker's auto square-off** (3:20–3:25 pm), or it charges about ₹50 + GST.
3. **Cancel any leftover stop order.**
4. **Never carry a short overnight.** An unclosed short goes to the exchange auction, which can buy the shares for
   you at up to 20% above the close, plus a penalty.

### Rule 7: size
- **At most 2 stocks a day.** If more qualify, take splits first, then the most liquid.
- **At most 50% of the account in one split stock, and 25% in one bonus stock.**
- **No borrowed money on non-F&O stocks.** Up to 2× only on F&O stocks, and only from Stage 3.

### Rule 8: stages (move up only on live results)

| Stage | When | Size |
|---|---|---|
| 0 | First 2 weeks | **1 share per trade.** Log six prices per trade (Rule 10). |
| 1 | Your fill-vs-open plus cover-vs-close gaps average ≤ 0.5% | 25% of the account |
| 2 | 20 live trades averaging ≥ +0.8% after costs | 100% of the account, within the 50% / 25% caps |
| 3 | 50 live trades averaging ≥ +1.0%, worst fall ≤ 15% | Up to 2×, F&O stocks only |

### Rule 9: kill switches
- **Day down 5%:** stop for the day.
- **Last 20 trades average below zero:** pause and paper-trade.
- **Month down 15%:** drop one stage.
- **Account 35% below its peak:** stop, paper-trade for a month, and re-check everything.
- **Bonuses:** drop them if your first 20 live bonus trades average below zero.

### Rule 10: log every trade
Write down six prices:
1. the 9:07 indicative price;
2. your sell price;
3. the official open;
4. the price at 9:16;
5. your buy-back price;
6. the official close.

Then the result after costs.

### What to expect (backtest of exactly these rules, Oct-2022 to Mar-2026)
- **How often:** about 86 trading days a year.
- **Per trade:** about 7 in 10 trades win, about 1 in 8 hits the stop, and the average trade is about +1.6%
  before costs.
- **For the account, no leverage, after 0.8% costs:**
  - about **+44% a year**, with a worst fall of −11%;
  - +62% a year at 0.5% costs.
- **The return is lumpy:**
  - 2023: +13%
  - 2024: +119%
  - 2025: +38%
  - Jan–Mar 2026: −2%
- **Stage 3**, with 2× on big F&O stocks: about +62% a year.
- **Tax:** intraday profit is speculative business income, taxed at your slab rate.

### Daily routine
- **Evening:** list tomorrow's T+1 and T+2 stocks and run the Rule 3 checks.
- **9:05–9:08:** place the entries.
- **9:15–9:20:** confirm the fills and place the stops.
- **3:00–3:18:** buy back.
- **Evening:** log the trades.

---

## Strategy 3: Preferential Smart-Money Calendar

### What it is

- **A preferential allotment** is when a company sells new shares or warrants directly to chosen investors: funds,
  well-known investors, or its own promoters. The public can't take part.
- **Their price** is set by SEBI's formula, at least the stock's average price over the recent weeks and months.
- **Warrants** cost 25% now and 75% within 18 months to convert into shares. If the stock is below their price at
  the deadline, they walk away and lose the 25%.
- **Lock-in:** they can't sell for 6 months (promoters, 18 months).

**Why it matters to us.**
- Their price acts like an anchor, and a credible name attracts other buyers.
- They want the price high before they pay the 75% or can sell.
- When their lock-in ends, they may sell.
- Everything is public in the EGM notice and the exchange filings: who bought, at what price, and the dates. We use
  it as a map.

**What we don't do:**
- We can't get these shares.
- **Never pay for a "seat" offered on Telegram or WhatsApp.** That is how people end up in SEBI cases.

### The three setups

| Setup | When | What to do |
|---|---|---|
| **3A: buy near their price** | A credible investor is in, and the stock is within 15% of their price | Buy up to 10% above their price. Stop at their price −10%, **on a closing basis**. Take profit at +30–50%, or 3–4 weeks before the lock-in ends. |
| **3B: follow real money** | Promoters or credible holders pay the 75% to convert, **at a price at or above the market price** | Hold or add. If the warrants lapse or are forfeited, exit. |
| **3C: step aside** | The investors are 2× or more in profit and their lock-in ends within 4 weeks | Don't hold the stock. |

### Red flags: skip the stock if two or more apply
1. 20 or more allottees, mostly unknown "public" names.
2. The allotment is 25% or more of the company after the issue.
3. Tiny revenue, or a sudden pivot to AI, semiconductors, defence or EV.
4. A stream of order or MoU announcements.
5. The price is up more than 5× in 12 months.
6. Promoter holding is under 30%, or falling.
7. An auditor has resigned.
8. The stock is under ASM or ESM, or in trade-for-trade.

**Automatic skip:** SEBI is investigating the company, or has summoned the company, its promoters or its top managers.
Skip the stock even if there are no other red flags. If we already hold it, sell at the next open.
*(Added 15-Dec-2026, after the SEBI summons to Jet Freight. See [EXAMPLES.md](EXAMPLES.md).)*

### Examples (details and sources in [EXAMPLES.md](EXAMPLES.md), which also has a live watchlist of 2026 deals)

| Stock | Setup | What happened | Lesson |
|---|---|---|---|
| Ind-Swift Labs | 3B, the real thing | Holders converted at ₹121 when the stock was about ₹106 (22-Jul-2025). It dipped to about ₹88 (Dec-2025), then reached ₹230 (Aug-2026). | Paying above the market is conviction. It still needed patience. |
| PC Jeweller | 3B, a fake signal | The promoter group converted at ₹5.62 when the stock was ₹12.52 (May-2025). It reached ₹15.65 in July, then fell to ₹7.57 (Mar-2026). | A conversion far below the market is a free profit, not a signal. |
| Jet Freight | 3A | Warrants at ₹18 went to 55 allottees, including Mukul Agrawal. The stock traded ₹16.2–19.5 in March 2026 and reached ₹24.50 on 5-Jun-2026, so a +30% target from about ₹18.50 was hit. | An exact intraday stop at ₹16.20 was hit by 2 paise, so use a closing basis. It has red flags to check: 55 allottees, and trade-for-trade until March. |
| Sarveshwar Foods | Walk-away | Warrants at ₹9.70 (2024). The stock reached ₹4.02 by Jan-2026, when 9.81 crore warrants lapsed and ₹23.77 cr was forfeited. | The stop at ₹8.73 cost about 10%. Holding cost about 60%. |
| RRP Semiconductor | Red flags | Shares placed at ₹12; the stock went from ₹15 to ₹10,887. SEBI barred 39 entities on 10-Apr-2026. | Hot story, price up hundreds of times, many allottees: skip. |
| Bharat Global Developers | Red flags | 41 allottees ended up owning 99.5% of the company; the stock went from ₹16 to ₹1,702. SEBI suspended trading on 23-Dec-2024. | Count the red flags before anything else. |
| Waaree Energies | 3C (an IPO lock-in) | It fell about 11% over two days as a lock-in ended (Apr-2025). | Step aside before an unlock. |
| Apollo Micro Systems | 3C, check it yourself | Its preferential shares were locked in until 19-Sep-2026. | Look at the September 2026 chart. |

### Status and how to start
- **Paper trading only,** until you have about 30 signals or 3 months have passed.
- **Go live only if** 3A's median 60-day return is above +5%, and none of the stocks hit a SEBI action.
- **Where to find setups:**
  - On NSE: Corporate Filings → Announcements; search "preferential" or "warrants".
  - On BSE: "allotment" announcements.
  - Then read the EGM notice.
- **Log each setup:** the price, the allottees, the dates (relevant date, allotment, conversion deadline, lock-in end),
  the red-flag count and the price path.

---

## Strategy 5: Big-Split Run-Up

*Added 14-Dec-2026. Evidence: [S5_EDGE_STUDY.md](S5_EDGE_STUDY.md). Backtest of exactly these rules:
[code/s5_rulebook_backtest.py](code/s5_rulebook_backtest.py), output in
[results/s5_rulebook_backtest_output.txt](results/s5_rulebook_backtest_output.txt).*

### The idea in plain words

- When a small company announces a **big** split or bonus, small buyers pile in over the two weeks before the
  ex-date, and the price tends to rise.
- **We buy 10 trading days before the ex-date and sell at the close on the last day before it.** We never hold
  through the ex-date. (After the ex-date the price tends to slide, which is Strategy 1's trade.)
- **Only big ratios work.** Since Oct-2024, events with 6× or more shares averaged about +7% a trade. Events with
  5× or fewer averaged about +0.5%, close to nothing after costs.

### Words you need

- **Ex-date (T):** as in Strategy 1.
- **T−10:** the 10th trading day before the ex-date. **T−1:** the last trading day before it. Skip weekends and
  NSE holidays when counting.
- **Ratio:** how many shares you hold after the event for each share before.
  - Split: old face value ÷ new face value.
  - Bonus "A:B" (A free shares for every B held): (A + B) ÷ B.
  - Split and bonus together: multiply the two.

| Event | Ratio | Trade it? |
|---|---|---|
| Split ₹10 → ₹1 | ×10 | Yes |
| Split ₹10 → ₹2 plus bonus 1:1 | ×10 | Yes |
| Bonus 5:1 | ×6 | Yes |
| Split ₹10 → ₹2 | ×5 | No |
| Bonus 4:1 | ×5 | No |
| Split ₹10 → ₹5, or bonus 1:1 | ×2 | No |

### Rule 1: find the events (each evening)
- **The evening engine does this** (report sections 5 and 6), as long as your corporate-actions download reaches
  about 45 days ahead. It needs AMFI's market-cap list for the top-250 check (see engine/README.md).
- By hand: go to NSE → Corporate Filings → Corporate Actions, and filter for "Bonus" and "Split". For each event
  with an ex-date (record date) already set, work out the ratio and count the trading days to the ex-date. Mark
  T−10 and T−1 on your calendar.

### Rule 2: what to trade
- **Ratio ×6 or more only.**
- Skip ×5 and smaller. If you like, note them on paper to see whether ×5 comes back.

### Rule 3: is the stock allowed? Every answer must be yes.
1. **Not a top-250 company.** On AMFI's latest list it is "Small Cap", or it is not on the list. ("Large Cap" or
   "Mid Cap" means skip.)
2. It trades at least **₹10 lakh a day** (median of the last 20 days).
3. Your order is at most **5% of that daily traded value.** If 33% of your account is more, buy less.
4. It is a main-board stock you can buy for delivery (EQ or BE series). **Not SME.**
5. You know the ex-date by **T−7** at the latest.

### Rule 4: entry, at the close on T−10
1. **Day:** T−10. If you learn of the event later, buy at the close on the next day, up to T−7. After T−7, skip.
2. **Time:** 3:20–3:29 pm.
3. **Order:** BUY, product **Delivery/CNC**, type **LIMIT**, price at the last traded price (at most 0.5% above).
   If it doesn't fill by 3:29, don't chase it. Try once more at the next day's close, if that is still T−7 or
   earlier.
4. **Skip the buy if the stock is locked at its upper circuit.**

### Rule 5: emergency exit
- **Every day at 3:15 pm, check each open position.** If the price is **15% or more below your buy price**, sell it
  that day between 3:20 and 3:29 (LIMIT at the last traded price, CNC).
- Use the closing price as the test, not an intraday stop order. Intraday stops get hit by noise.
- If the stock is locked at its lower circuit, you can't sell. Sell at the first chance after.

### Rule 6: exit, at the close on T−1
1. **On T−1, sell everything** between 3:20 and 3:29 pm (LIMIT at the last traded price, CNC).
2. **Never hold into the ex-date.** If something is still unsold, sell it at the open on T. Don't wait.

### Rule 7: size
- **33% of the account per trade,** based on the account value that morning.
- **At most 3 open at once.** If a 4th qualifies, skip it. If two qualify on the same day, take the bigger ratio
  first, then the more liquid stock.
- **No borrowed money:** no leverage and no margin trading facility (MTF). Delivery only.
- **Sharing with Strategy 1:** open Strategy 5 positions come first. Strategy 1 trades with the cash that is left
  that day.

### Rule 8: kill switches
- **Last 10 trades average below zero after costs:** drop to 11% per trade (one third of normal size) until the
  next 10 trades average above zero.
- **Account 35% below its peak:** stop, as for Strategy 1.

### Rule 9: log every trade
Keep Strategy 5 trades in their own file, `private/s5_log.csv` (copy `engine/s5_log_template.csv`), so they don't
mix into the Strategy 1 scoreboard. The engine reads it to show your sell days, exit levels and open positions.
Write down:
1. the stock, the ratio, the ex-date;
2. your buy date, buy price, quantity and the official close that day;
3. your sell date, sell price and the official close that day;
4. whether the −15% exit was used.

### What to expect (backtest of exactly these rules, 2021 to mid-Nov 2026)
- **How often:** about 15–20 trades a year (22 in 2024, 14 in 2025, 18 in 2026 to mid-Nov). That's one or two a
  month, and some months have none. Money is in use on about half the trading days.
- **Per trade:** since Oct-2024, about 8 in 10 trades win, and the average is about +7% after costs (median
  +4.5%, 40 trades).
- **For the account, at 33% per trade:**
  - 2021: +22%
  - 2022: +62%
  - 2023: +86%
  - 2024: +104%
  - 2025: +34%
  - 2026 to mid-Nov: +52%, or +32% without BNAGROCHEM (+44.8%, doubtful data)
  - The worst fall from a peak was −12%. Without the −15% exit it was −17%.
- **Plan on the recent years, not the boom.** 2022–2024 were a small-cap boom. Expect something like 2025–26,
  about +30–35% a year, and a loss in a bad year for small caps.
- **Why the numbers may be too high:**
  - The ×6 cut-off was picked after seeing the post-2024 results. Before 2024, ×5 did as well as ×10.
  - The backtest buys and sells at the official close. Real fills in thin stocks can be worse.
  - The −15% exit was hit only once in the backtest (AQYLON, 2026: −33.7% held, −18.5% with the exit).
- **The biggest single risk:** a stock that falls through its lower circuit. LEMERITE (a ×5 event, so outside
  this rule) fell 55% in 2026. At 33% per trade, a loss like that costs about 7–18% of the account (7% with the exit, 18% without).
- **Tax:** these are delivery trades held under 12 months, so short-term capital gains tax of 20%.

### Daily routine
- **Evening:** run the engine. It lists the buys (T−10 to T−7) and sells (T−1) for the next session, with the
  Rule 3 checks.
- **3:15 pm:** check open positions for the −15% exit.
- **3:20–3:29 pm:** buy on T−10, sell on T−1 or on an exit.
- **Evening:** log the trades.
