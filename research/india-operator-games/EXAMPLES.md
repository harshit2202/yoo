# Worked examples you can check yourself: Strategies 1 and 3 (Dec 2026)

*Research, not investment advice. Prices are NSE daily prices as traded, from the data behind
[README.md](README.md). Outside facts are linked.*

**How to check a price.**
- Open a daily chart of the stock (TradingView, your broker, or NSE's historical data) and go to the date.
- Read the open, the high and the close.
- **If a chart shows a different price level,** it has been adjusted for a later split or bonus. The percentage
  moves will still match.
- **To confirm the corporate action** (type, ratio and ex-date), use NSE's Corporate Actions page or the company's
  exchange filing.

---

## Strategy 1: Ex-Date Fade

**The rules:**
- Short at the open on T+1 and T+2 (the two trading days after the ex-date).
- Buy back at the close.
- If the price rises 4% above your entry, the stop takes you out: count it as −4.5%, which includes slippage.
- Splits trade at full size, bonuses at half size.
- Results below are **before costs** (about 0.5–0.8% a round trip).
- **Short result = (open − close) ÷ open.**

| Stock | Corporate action, ex-date | Day | Date | Open | High | Close | Short result |
|---|---|---|---|---|---|---|---|
| Adani Power | 1:5 split, 22-Sep-2025 | T+1 | 23-Sep-2025 | 179.90 | 182.70 | 162.35 | **+9.8%** |
| | | T+2 | 24-Sep-2025 | 163.25 | 163.70 | 144.50 | **+11.5%** |
| Tata Investment Corp | 1:10 split, 14-Oct-2025 | T+1 | 15-Oct-2025 | 1,010.00 | 1,012.00 | 941.00 | **+6.8%** |
| | | T+2 | 16-Oct-2025 | 945.00 | 955.00 | 906.00 | **+4.1%** |
| BEML | 1:2 split, 3-Nov-2025 | T+1 | 4-Nov-2025 | 2,190.00 | 2,191.00 | 2,150.40 | +1.8% |
| | | T+2 | 6-Nov-2025 | 2,130.40 | 2,148.70 | 1,986.80 | **+6.7%** |
| Godfrey Phillips | 2:1 bonus, 16-Sep-2025 | T+1 | 17-Sep-2025 | 3,674.00 | 3,679.00 | 3,571.00 | +2.8% |
| | | T+2 | 18-Sep-2025 | 3,579.00 | 3,600.00 | 3,491.00 | +2.5% |
| LIC ([bonus details](https://www.businesstoday.in/markets/stocks/story/lic-11-bonus-issue-last-chance-to-buy-shares-today-to-qualify-check-record-date-533470-2026-05-27)) | 1:1 bonus, 29-May-2026 | T+1 | 1-Jun-2026 | 413.40 | 414.35 | 404.85 | +2.1% |
| | | T+2 | 2-Jun-2026 | 401.00 | 403.25 | 400.70 | +0.1% |
| Bajaj Finance | 4:1 bonus + 1:2 split, 16-Jun-2025 | T+1 | 17-Jun-2025 | 941.50 | 943.50 | 923.00 | +2.0% |
| | | T+2 | 18-Jun-2025 | 927.00 | 932.50 | 919.00 | +0.9% |
| HDFC Bank | 1:1 bonus, 26-Aug-2025 | T+1 | 28-Aug-2025 | 967.00 | 972.20 | 957.80 | +1.0% |
| | | T+2 | 29-Aug-2025 | 954.00 | 963.30 | 951.60 | +0.3% |
| Info Edge (Naukri) | 1:5 split, 7-May-2025 | T+1 | 8-May-2025 | 1,384.50 | 1,400.00 | 1,355.50 | +2.1% |
| | | T+2 | 9-May-2025 | 1,319.00 | 1,400.00 | 1,375.00 | **−4.5% (stop)** |
| Kotak Mahindra Bank | 1:5 split, 14-Jan-2026 | T+1 | 16-Jan-2026 | 424.00 | 427.60 | 418.20 | +1.4% |
| | | T+2 | 19-Jan-2026 | 419.00 | 430.40 | 426.90 | **−1.9%** |
| Dr Lal PathLabs | 1:1 bonus, 19-Dec-2025 | T+1 | 22-Dec-2025 | 1,387.60 | 1,421.40 | 1,415.30 | **−2.0%** |
| | | T+2 | 23-Dec-2025 | 1,398.10 | 1,417.50 | 1,411.10 | **−0.9%** |
| Senco Gold | 1:2 split, 31-Jan-2025 | T+1 | 1-Feb-2025 (Budget-day Saturday session) | 474.95 | 510.90 | 495.40 | **−4.5% (stop)** |

**What these show.**
- **The big wins come from splits in mid-sized stocks:** Adani Power, Tata Investment and BEML.
- **Giant stocks fade only a little:** HDFC Bank and LIC on T+2 fell about 0–1%, which is about zero after costs.
  That is why the backtest's best band was ₹2–10 cr a day.
- **Losses are real and frequent:**
  - About 3 trades in 10 lose.
  - About 1 in 8 hits the 4% stop. Info Edge's T+2 and Senco's T+1 both ran up 6–8% from the open.
  - The stop keeps each loss small; the wins pay for them.
- **Every one of the 371 trades in the backtest** (dates, open, high, low, close, result) is in
  [results/strategy1_v2_trades.csv](results/strategy1_v2_trades.csv). Pick any row and check it on a chart.

**Coming up, to watch live.** Check the series, price band and MIS status first.
- **S.P. Apparels and Kapston:** splits with ex-date 10-Dec-2026. Their T+2 is Monday 14-Dec
  ([gale.in](https://gale.in/bonus-issue-stock-split-record-dates/)).
- **Bosch:** a 3:1 bonus plus a 1:5 split, record date 23-Dec-2026. T+1 is 24-Dec and T+2 is 28-Dec
  ([Zeebiz](https://www.zeebiz.com/markets/stocks/news-31-bonus-51-stock-split-100-shares-to-become-2000-do-you-own-this-auto-stock-406932)).
  It's an F&O stock, so it has no circuit.

---

## Strategy 3: Preferential Smart-Money Calendar

**Reminder of the setups:**
- **3A:** buy within 10% above a credible investor's price. Stop at their price −10%, on a closing basis. Take
  profit at +30–50%.
- **3B:** promoters or other holders pay the 75% balance at or above the market price, which is real
  conviction. Add or hold.
- **3C:** step aside before a lock-in ends.
- **Red flags:** skip the stock if two or more apply.

### 3A: Jet Freight Logistics (JETFREIGHT). A credible name, mixed flags.

**What happened**
([Trade Brains, 5-Jun-2026](https://tradebrains.in/stock-jumps-11-after-mukul-agrawal-receives-warrant-allotment/);
[EGM notice](https://nsearchives.nseindia.com/corporate/JETFREIGHT_27012026191500_SEintimationNoticeof_EGM_20FEB2026.pdf)):
- 3,74,27,694 warrants at ₹18 to 55 allottees, including Mukul Agrawal (1,56,250 warrants).
- 25% paid upfront (₹4.50 a warrant). The remaining ₹13.50 is due when they convert, within 18 months.
- The EGM was on 20-Feb-2026.

**The price, from our data:**
- Trade-for-trade segment (BE) from 22-Dec-2025 to 6-Mar-2026; back in the normal segment from 9-Mar-2026.
- March 2026: traded ₹16.2–19.5, around the ₹18 issue price. The entry zone was up to ₹19.80. The low was ₹16.18
  on 27-Mar-2026.
- 5-Jun-2026: news of Mukul Agrawal's allotment; high ₹24.50.
- 16-Jul-2026: high ₹25.95. On 5-Aug-2026 it was ₹22.60.

**The trade:** buy at about ₹18.50 in March, target +30% (₹24). The target was hit on 5-Jun-2026.

**Lessons:**
- **An exact intraday stop at ₹16.20 would have been hit by 2 paise on 27-Mar-2026.** Use a closing-basis stop.
- **Run the red-flag check yourself.**
  - It had 55 allottees.
  - It was in the trade-for-trade segment until March.
  - Check the EGM notice for the size of the issue compared with existing shares. If it is 25% or more, that is a
    third flag.
  - Two or more flags means skip. Practising that judgment is the point of paper trading.

### 3B, the real signal: Ind-Swift Laboratories (INDSWFTLAB)

**What happened**
([HDFC Sky, 22-Jul-2025](https://hdfcsky.com/news/ind-swift-laboratories-converts-warrants-worth-rs-47-06-crore-into-equity)):
- Warrants were allotted on 30-Aug-2024 at ₹121.
- On 22-Jul-2025, 51,85,124 shares were issued on conversion: 7,00,000 to the promoter, Essix Biosciences, and
  44,85,124 to HCP Investments.
- **The stock was about ₹106 that day.** They paid ₹121 for shares they could have bought for ₹106.

**The price, from our data:**
- December 2025: about ₹88 (a 17% dip).
- February 2026: ₹145.
- June 2026: ₹204.
- 5-Aug-2026: ₹230, more than double the conversion-day price.
- 11-Dec-2026: ₹327, about 3× the conversion-day price.

**Lesson:** paying above the market is a real conviction signal. It still needed patience through a 17% dip.

### 3B that doesn't count: PC Jeweller (PCJEWELLER)

**What happened**
([HDFC Sky, 31-May-2025](https://hdfcsky.com/news/pc-jeweller-promoter-group-entity-converts-warrants-worth-30-8-million-equity-shares)):
- A promoter-group company converted 30,84,240 warrants, paying the 75% balance (₹13 cr).
- The conversion price was ₹5.62 a share after the 1:10 split. **The stock was ₹12.52.**

**The price:** ₹15.65 in July 2025, then down to ₹7.57 by March 2026. It recovered to ₹14.02 by 11-Dec-2026. That
path was a 50% fall and back, which the conversion did nothing to predict.

**Lesson:** converting at half the market price is just taking a free profit. It is not a signal.

### Walk-away warning: Sarveshwar Foods (SARVESHWAR)

**What happened:**
- 10.20 crore warrants were allotted to non-promoter investors at ₹9.70
  ([GoodReturns](https://www.goodreturns.in/news/sarveshwar-foods-allots-10-20-00-000-fully-convertible-warrants-to-non-promoters-1360049.html)).
- **The price, from our data:** ₹9.76 in September 2024, ₹8.06 in January 2025, ₹4.50 in December 2025 and ₹4.02 in
  January 2026.
- On 25-Jan-2026, about 9.81 crore warrants lapsed, and ₹23.77 cr of upfront money was forfeited
  ([NSE filing](https://nsearchives.nseindia.com/corporate/SARVESHWAR_25012026090512_Intimation_under_Reg_30_Forfeiture_signed.pdf),
  [ScanX](https://scanx.trade/stock-market-news/corporate-actions/sarveshwar-foods-limited-forfeits-23-77-crore-as-9-81-crore-warrants-lapse/30858801)).
- The stock reached ₹2.51 by March 2026. It was ₹3.29 on 11-Dec-2026.

**Lessons:**
- If the price sits far below the warrant price as the deadline nears, the "smart money" will walk away.
- The 3A stop (₹8.73, on a closing basis) would have taken you out at about −10% around January 2025. Holding cost
  about −60%.

### Red flags: two famous traps

- **RRP Semiconductor**
  ([Moneylife](https://www.moneylife.in/article/from-15-to-10887-in-18-months-sebi-bars-39-including-3-promoters-in-rrp-semiconductor-stock-price-manipulation-case/80190.html),
  [SEBI order](https://www.sebi.gov.in/enforcement/orders/apr-2026/interim-order-in-the-matter-of-rrp-semiconductor-limited_100894.html)):
  - About 1.35 crore shares were placed at ₹12. The stock went from ₹15 to ₹10,887 in about 18 months.
  - On 10-Apr-2026, SEBI barred 39 entities, including 3 promoters, and ordered demat freezes.
  - Flags: a hot "semiconductor" story, a price up hundreds of times, and many allottees.
- **Bharat Global Developers**
  ([SEBI order](https://www.sebi.gov.in/enforcement/orders/dec-2024/interim-order-in-the-matter-of-bharat-global-developers-limited_90114.html),
  [ThePrint](https://theprint.in/economy/sebi-halts-trading-of-bharat-global-developers-as-share-surged-from-rs-16-to-rs-1702-in-1-year/2415939)):
  - 41 preferential allottees ended up holding 99.5% of the company, through allotments at ₹10 and then ₹210.
  - The stock went from ₹16 to ₹1,702 in a year.
  - On 23-Dec-2024, SEBI suspended trading and froze ₹271.6 cr.
- **Lesson:** a credible-looking story is not enough. Count the red flags before anything else.

### 3C: lock-in endings

- **Waaree Energies** (an IPO lock-in, the same mechanism):
  - It closed at ₹3,007.70 on 23-Apr-2025, after jumping 15% that day.
  - When the lock-in ended, it fell to ₹2,839.90 on 24-Apr and opened at ₹2,625 on 25-Apr. It closed at ₹2,676.50,
    about 11% below the 23-Apr close.
  - Source: [Business Standard](https://www.business-standard.com/markets/capital-market-news/waaree-energies-drops-as-lock-in-period-ends-125042500471_1.html).
- **Check this one yourself: Apollo Micro Systems.**
  - Its preferential shares from a warrant conversion were locked in until 19-Sep-2026
    ([Angel One](https://www.angelone.in/news/stocks/apollo-micro-systems-share-price-falls-over-4-today-company-says-yes-to-preferential-share-allotment)).
  - Look at the chart from early to late September 2026. Did it weaken into or after the unlock?
  - I have not checked the outcome. Treat it as your first 3C paper trade.

### Preferential issues in 2026: a live watchlist (status on 11-Dec-2026)

Latest prices are the 11-Dec-2026 close. Facts come from the linked articles; check the exchange filings before
acting.

| Company (symbol) | When | Who and what | Their price | Stock then | 11-Dec-2026 | vs their price |
|---|---|---|---|---|---|---|
| Jet Freight (JETFREIGHT) | Warrants allotted 5-Jun-2026 ([filing](https://nsearchives.nseindia.com/corporate/JETFREIGHT_05062026135521_SEIntimation_Outcome_BM_Allotment_of_Warrants_JFLL_Signed.pdf)) | 3.74 cr warrants to 55 allottees, including Mukul Agrawal (1,56,250) | ₹18 | ₹24.50 high on 5-Jun | ₹16.58 | −8% |
| KIMS (KIMS) | Board 13-Jun-2026, relevant date 9-Jun ([Multibagg](https://www.multibagg.ai/market-pulse/articles/kims-600-crore-warrants-promoters-cmqd5rlikirnes60jwcphdmbb)) | 77.02 lakh warrants to the promoters (Dr Abhinay Bollineni, Adwik Bollineni, Bharas Ventures), ₹600 cr | ₹779 | ₹781.60 on 9-Jun | ₹748.10 | −4% |
| Piramal Finance (PIRAMALFIN) | Board 24-Aug-2026, EGM 19-Sep ([Multibagg](https://www.multibagg.ai/market-pulse/articles/piramal-finance-promoter-warrants-issue-cmt6ufw3jv6ep0zqlaryyclwy)) | Up to 82.94 lakh warrants to promoter-group Nithyam Realty, ₹1,750 cr | ₹2,110 (floor ₹2,085) | ₹2,050–2,140 in early Aug | ₹1,801.70 | **−15%** |
| Aequs (AEQUS) | Board 25-Sep-2026, allotted 5-Nov-2026 ([Arthneeti](https://www.arthneeti.com/announcements/aequs-ltd-announcement-under-regulation-30-lodr-preferential-issue-25-sep-2026), [Multibagg](https://www.multibagg.ai/market-pulse/articles/aequs-warrant-allotment-upfront-funds-announcement-cmw3n6rv600gljk2rk2vvkdhs)) | 2.81 cr warrants to the promoter family's trustee, ₹650 cr. **₹325 cr (50%) paid upfront**, double the usual 25%. | ₹231.55 (the floor) | ₹230–240 in Aug | ₹225.30 | −3% |
| Innomet Advanced Materials (INNOMET, NSE SME) | Allotted about 23-Oct-2026 ([Tijori](https://www.tijorialerts.com/company-updates/innomet-allots-1192-lakh-warrants-at-rs-210-to-mukul-agrawal-185992/)) | 11.92 lakh warrants to Mukul Agrawal, ₹25 cr (₹6.26 cr upfront) | ₹210 | about ₹256 on 24-Oct (reported) | ₹305–380 in Nov (sources differ) | +45–80% |
| D. P. Abhushan (DPABHUSHAN) | Board 5-Oct-2026 ([filing](https://www.bseindia.com/xml-data/corpfiling/AttachLive/30f27935-cd62-4b91-9462-23b71b9d69b6.pdf)) | Shares (about ₹124 cr) plus warrants (about ₹434 cr) | Read the notice | ₹1,495 on 5-Aug | ₹2,070 | — |
| CP Capital (CPCAP) | Board 9-Oct-2026, EGM 2-Nov | Up to 16.45 lakh warrants to the promoters, about ₹25 cr | ₹152 | — | — | — |

**How the rules read them today** (paper trading only; not recommendations):
- **Aequs:**
  - The promoter trust paid 50% upfront. That is more commitment than the usual 25%.
  - 3A zone: up to ₹254.70. Stop: a close below ₹208.40.
  - For 3B, watch whether they convert.
- **KIMS:**
  - The promoters paid the market price.
  - 3A zone: up to ₹856.90. Stop: a close below ₹701.10.
  - Converting while the stock is below ₹779 would be a strong 3B signal.
- **Piramal Finance:**
  - It is 15% below the promoters' price, which is past the 3A stop (₹1,899). So: no trade.
  - The thing to watch: do they still pay ₹2,110 to convert (a strong 3B signal, like Ind-Swift), or let the
    warrants lapse (exit signal)?
- **Jet Freight:**
  - Skip: two red flags. It has 55 allottees, and the warrants are 44.6% of the company after the issue (3.74 crore on
    4.64 crore existing shares).
  - SEBI is also investigating it, which is an automatic skip on its own: summons to the company ([2-Nov-2026](https://nsearchives.nseindia.in/corporate/JETFREIGHT_06112026125821_Revised_Reg_30_Intimation_SEBI_Summon_Signed.pdf))
    and to its MD and CFO ([26-Nov-2026](https://nsearchives.nseindia.in/corporate/JETFREIGHT_26112026181456_Reg_30_Intimation_SEBI_Summon_Signed.pdf)).
    The company says no violation has been alleged so far.
- **Innomet:**
  - It is already far above ₹210, so there is no 3A entry.
  - It is an SME stock with big trading lots.
  - If it doubles, it becomes a 3C (step-aside) case when the converted shares unlock.
- **D. P. Abhushan and CP Capital:** homework. Read the EGM notices for the allottees, the price and the red flags.

**What 2026 shows:**
- Four of the five priced deals (Jet Freight, KIMS, Piramal Finance, Aequs) trade below the price their investors
  paid.
- Their price is a reference, not a floor. That is why 3A has a stop, and why holders paying the 75% balance
  (3B) is the stronger signal.

**Your calendar from these deals.** Conversion deadlines are 18 months after allotment; dates are approximate, so
confirm the allotment date in each filing.

| Company | Conversion deadline |
|---|---|
| Jet Freight | about Dec-2027 |
| KIMS | 19-Feb-2028 (allotted 19-Aug-2026) |
| Piramal Finance | 5-Apr-2028 (allotted 5-Oct-2026) |
| Aequs | about May-2028 |
| Innomet | about Apr-2028 |

**Lock-ins:**
- Shares from conversion are locked in for 18 months for promoters, and 6 months for others.
- **Apollo Micro Systems** is the 2026 3C case to check: its lock-in ended 19-Sep-2026, and it closed at ₹433.50 on
  11-Dec-2026.

**2026 red-flag cases:**
- **RRP Semiconductor** (10-Apr-2026; above).
- **Dhenu Buildcon Infra** (19-Aug-2026)
  ([SEBI order](https://www.sebi.gov.in/enforcement/orders/aug-2026/interim-order-in-the-matter-of-dhenu-buildcon-infra-limited_103777.html),
  [Moneylife](https://www.moneylife.in/article/25-crore-became-1000-crore-sebi-unravels-alleged-roundtripping-in-dhenu-buildcon/81415.html)):
  - Six preferential allottees ended up with about 99.7% of the company.
  - SEBI alleges ₹1,000 cr of round-tripped "loans", about ₹840 cr of which was converted into preferential
    shares.
  - The allottees are barred from selling.

**How to find new Strategy 3 setups:**
- **Where to look:**
  - On NSE, Corporate Filings → Announcements; search "preferential" or "warrants".
  - On BSE, look for "allotment" announcements.
- **What the EGM notice tells you:**
  - every allottee and their category;
  - the price and the relevant date;
  - the lock-in rules.
- **Log each setup** with the issue price, the deadlines, the red-flag count and the price path. That log is your
  paper trade.
