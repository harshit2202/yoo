# Rulebook: Strategy 1 (Ex-Date Fade) and Strategy 3 (Preferential Calendar), Dec 2026

*Research, not investment advice. The numbers come from the backtests in [ROUND2.md](ROUND2.md). The real cases
are in [EXAMPLES.md](EXAMPLES.md).*

**Run it every evening with the [filings engine](engine/README.md).** It applies these rules to NSE's downloads and
tells you what to do.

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
