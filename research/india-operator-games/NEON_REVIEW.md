# Review of the "Catalyst + Lock-In" playbook, and what to trade instead (Dec 2026)

*Research, not investment advice. Our own numbers come from the NSE panel used in [README.md](README.md). Facts
from outside sources are linked; where a source is secondary or I could not verify it, I say so.*

## 1. Verdict

The playbook has two good instincts. It wants a trigger you can see, not tips, and it wants a forced exit
before the operator sells. But both engines buy at the exact point where the
[SEBI pump-and-dump cases](#2-major-issues) show the operator selling. Neither engine has a measured edge:

- **Engine 1** (Reg 30 order-win scanner) is a speed race you lose by design.
- **Engine 2** (riding preferential allotments into the lock-in) is the exact template SEBI now freezes,
  often just before the lock-in ends.

Taking more risk on a strategy with no edge doesn't raise expected return. It only widens the spread of
outcomes, and in microcaps the bad tail is a stock you cannot sell.

The better route to "very high returns on small capital" is to put the risk into the one engine that has a
measured, persistent edge and recycles capital every day: the **post-ex-date intraday short** (§4). Then add
the small-holder edges that big money can't use: buyback reservation and the IPO retail quota (§5). Run
neon's engines on paper with pass/fail rules (§7) before any money goes in.

## 2. Major issues

### Engine 1: Reg 30 "materiality shock" scanner

1. **You are the slowest participant.**
   - Real-time filing alerts are a commodity. [Stox AI](https://cxotoday.com/sponsored/stox-ai-launches-indias-first-real-time-market-announcement-platform-through-a-key-tie-up-with-bse/)
     has a tie-up with BSE for real-time announcements, and
     [Tijori Alerts](https://tradingqna.com/t/tijori-alerts-ai-powered-whatsapp-notifications/184365) sends AI
     summaries within seconds.
   - Paid feeds cost about [₹3 lakh a year](https://tradingqna.com/t/corporate-announcement-data-api/178154).
   - Polling BSE every 3–5 s, then parsing a PDF with an LLM, puts you tens of seconds behind them.
2. **Adverse selection on the fill.**
   - If the news is real and the stock locks at the upper circuit (UC), there are no sellers and you get
     nothing.
   - You get filled only when someone is selling into the news. On our data, buying on the first UC touch loses
     about 1% per trade, and riding UC streaks has a negative median (README §2.8).
3. **The pre-open trick no longer works as written.**
   - Since 7-Sep-2026, NSE's pre-open matches **market orders before limit orders**
     ([Tribune](https://www.tribuneindia.com/news/business/nse-revises-pre-open-rules-from-today-market-orders-get-priority-over-limit-orders/),
     [Kotak Neo](https://www.kotakneo.com/news/trading/nse-pre-open-session-new-order-rules-7-september/)).
   - A limit order at the UC price at 9:00:00.1 now queues behind every market order.
   - Overnight news has also had all night to be priced into the auction.
4. **Automation has rules now.**
   - Since 1-Apr-2026, API orders must come from a static IP registered with the broker
     ([Zerodha](https://zerodha.com/z-connect/business-updates/explaining-the-latest-sebi-algo-trading-regulations),
     [Angel One](https://www.angelone.in/news/market-updates/what-s-changing-in-angel-one-s-smartapi-access-from-april-1-2026)).
   - Above 10 orders a second, the algo must be registered with the exchange.
   - At least one broker blocks after-market orders and converts market orders to price-protected orders for
     algos ([Fyers](https://support.fyers.in/portal/en/kb/articles/what-are-the-new-sebi-rules-for-retail-algo-trading-from-april-01-2026)).
5. **"Order ≥ 20% of market cap" is the manipulator's signature.**
   - Bharat Global Developers announced a rapid series of large orders and contracts
     ([Oquilia](https://www.oquilia.com/news/sebi-interim-order-bharat-global-developers-preferential-allotment),
     secondary source).
   - It also allotted shares at ₹10 to 41 preferential allottees. The stock went from ₹16 to ₹1,703 in a year
     ([ThePrint](https://theprint.in/economy/sebi-halts-trading-of-bharat-global-developers-as-share-surged-from-rs-16-to-rs-1702-in-1-year/2415939)).
   - SEBI froze ₹271 crore of allottee gains
     ([The Week](https://www.theweek.in/news/biz-tech/2024/12/23/sebi-freezes-rs-271-crore-illegal-profits-suspends-share-trading-bharat-global-developers-ltd-what-happened-bgcl-stock-details.html))
     and suspended trading from Dec-2024 to Mar-2025
     ([Business Standard](https://www.business-standard.com/amp/markets/news/sebi-allows-trading-in-bharat-global-developers-shares-with-conditions-125032600988_1.html)).
   - Similar 2026 cases:
     [Elitecon](https://tradebrains.in/sebi-bans-elitecon-international-promoters-from-buying-and-selling-shares-over-alleged-price-manipulation/)
     (misleading announcements) and
     [RRP Semiconductor](https://www.business-standard.com/markets/news/sebi-bars-30-entities-in-rrp-semiconductor-case-after-725x-surge-126041001285_1.html)
     (725× in 19 months).
   - A filter for "huge order relative to size" selects exactly these stocks.
6. **No evidence of a 15–90 minute retail lag.**
   - The only Indian order-announcement event study I found covers infrastructure companies, not microcaps
     ([RRIJM](https://rrjournals.com/index.php/rrijm/article/view/1823)).
7. **Parsing risk.**
   - Each of these misreads turns a "small" order into a "huge" one: lakh vs crore, an LOI vs a firm order,
     multi-year totals, a consortium share, or a related-party customer.
   - One such misread is a buy at UC on nothing.

### Engine 2: preferential allotment / warrant "incentive ride"

1. **It is the pump-and-dump template, and SEBI now intervenes around the lock-in.**
   - [Pacheli](https://www.business-standard.com/amp/markets/news/sebi-bars-pacheli-6-others-in-rs-850-crore-preferential-allotment-case-125011601364_1.html):
     99.28% of shares were locked in and only 0.72% traded.
   - [Dhenu Buildcon](https://www.kotakneo.com/news/regulations/sebi-dhenu-buildcon-5667-crore-fraud/):
     ₹5,667 crore of potential wrongful gains.
   - [Spice Islands](https://the420.in/sebi-issues-interim-order-against-44-entities-in-rs-8-7-crore-spice-islands-share-scam/),
     [Le Lavoir](https://www.moneylife.in/article/sebi-bars-le-lavoir-ashok-jain-and-13-others-over-suspected-stock-manipulation-and-fund-diversion/82293.html),
     [Darjeeling Industriies](https://ianslive.in/sebi-bars-darjeeling-industriies-promoters-alleges-circular-funding-and-stock-manipulation-scheme--20260630212307).
   - The interim orders cite the risk that allottees sell once the lock-in ends. That is the window neon plans
     to exit in.
   - When SEBI acts you may not be able to sell: trading is suspended, the stock moves to trade-for-trade with a
     2% band, or it locks at the lower circuit.
2. **The incentive is weaker than it sounds.**
   - Non-promoter lock-in has been 6 months since 2022. For promoters, 18 months applies only up to 20% of
     post-issue capital ([KPMG](https://www.in.kpmg.com/taxflashnews/KPMG-Flash-News-SEBI-ICDR-Amendment-Regulations-2022.pdf)).
   - Warrant holders pay 25% upfront and can walk away
     ([Vinod Kothari FAQ](https://vinodkothari.com/2022/10/faqs-on-preferential-issue-of-equity-shares-and-convertible-securities-under-sebi-icdr/)).
   - Allottees can also sell through other entities.
3. **Evidence.**
   - Preferential-allotment announcements earn positive returns at announcement
     ([Anshuman et al.](https://repository.iimb.ac.in/bitstream/2074/13960/1/Anshuman_NYU_WP_2019.pdf)), so the
     news is priced on the day.
   - Indian equity issuers underperform over the long run ([NSE WP15](https://nsearchives.nseindia.com/research/content/res_WorkingPaper15.pdf)).
   - I found no study of returns from holding into the lock-in expiry.
   - The stories that inspire this engine are survivors.

### Exit rules

| neon rule | Finding |
|---|---|
| Churn exit (UC breaks on 3× volume, upper wick > 35%) | **Keep.** Our data: n=403, next 5 sessions median −3.2%, 64% negative (README §2.10). |
| ESM Stage II pre-emption (+12% in 4 days / +26% in 20 days) | **Corrected in [ROUND2.md](ROUND2.md); I was wrong here.** These are early-warning levels set just under NSE's Stage II triggers. A stock already in Stage I moves to Stage II (2% band, periodic call auction) after a close-to-close rise of ≥ 15% in 5 days or ≥ 30% in a month, if its PE is ≤ 0 or above 2× the Nifty 500 PE ([NSE ESM FAQ, 25-Jul-2025](https://nsearchives.nseindia.com/web/sites/default/files/inline-files/FAQs%20-%20Enhanced%20Surveillance%20Measure%20%28ESM%29_25.7.2025.pdf); [Outlook Money](https://www.outlookmoney.com/news/sebi-relaxes-esm-norms-for-smallcap-stocks-under-rs-1000-crore-market-cap)). The 3/6/12-month figures I quoted are the Stage I entry tests. On our data the signal has no return edge (README §2.10), but its job is to avoid a liquidity trap. **Keep it for any holding already in ESM Stage I.** |
| Retail shareholder-count explosion | Shareholding patterns are quarterly and filed weeks later, so this signal is too late to time an exit. |
| Sell bonus/split at T−2 | T−1 is better on our data (README §2.10). |

### Sizing and return claims

- **6–10 microcap positions are one bet.** Small caps crash together: the Smallcap 250 fell about 24% from its
  peak by Feb-2025, including about 9.6% in one week
  ([Business Standard](https://www.business-standard.com/markets/news/can-smallcap-stocks-crash-trigger-a-capitulation-phase-what-analysts-say-125021700222_1.html),
  [Upstox](https://upstox.com/news/market-news/stocks/smallcap-shares-enter-bearish-phase-will-the-bloodbath-continue/article-146675)).
- **The 3–10× a year figure has no base rate behind it.** SEBI finds that about 88–91% of individual F&O traders lose
  money ([FY25](https://www.business-standard.com/markets/news/net-losses-of-traders-in-fo-widens-in-fy25-sebi-study-125070701221_1.html),
  [FY26](https://www.businesstoday.in/personal-finance/story/87-7-of-fo-traders-lost-money-in-fy26-despite-sebi-curbs-why-retail-investors-keep-losing-567419-2026-11-14)).
  Unmeasured high-return claims usually come from the same crowd.

## 3. What to keep from neon

- The churn exit.
- A hard cap per stock.
- Starting at 25% size for the first 20 trades.
- The habit of reading the actual filing.
- The idea of trading forced, dated events instead of tips. Apply it to events whose dates and mechanics are
  fixed: record dates, tender windows, lotteries.

## 4. The engine with the best evidence: the post-ex-date intraday short

**Setup.** A stock with a bonus or split (ratio ≥ 1.2). Short it intraday at the open on T+1 and T+2 after
the ex-date (T), and cover at the close.

**Filters.**
- EQ series only.
- Skip the stock if it opens at the upper circuit.
- Use a 5% buy-stop (modelled as a fill 0.5% worse).

Reproduce with `code/short_leg_sensitivity.py`, which runs on panel data from Oct-2022 to Mar-2026.

**How often the short got squeezed (all 578 trades):**
- 3.8% opened at UC. These are skipped.
- 1.7% locked at UC, all of them among the skipped trades. **None of the kept trades locked at UC.**
- The stop was hit in 7.6% of trades.

| Slice | n | Mean | Median | Win |
|---|---|---|---|---|
| All kept trades | 556 | +1.83% | +1.70% | 72% |
| 2023 | 127 | +1.62% | +1.31% | 67% |
| 2024 | 176 | +2.37% | +2.16% | 79% |
| 2025 | 199 | +1.63% | +1.67% | 73% |
| 2026 (Jan–Mar) | 24 | +0.95% | +1.21% | 54% |
| Stock trades ₹2–10 cr/day | 177 | +2.28% | +2.28% | 74% |
| Stock trades > ₹10 cr/day | 250 | +1.29% | +1.37% | 70% |

On the longer event file (2017–Jul-2026), the T+1 short alone was positive in every year. In 2026 it was +2.1%,
with 81% wins (n=26). T+2 was weaker in 2026, with a +0.8% median.

**Portfolio sensitivity.**
- The book trades stocks with ≥ ₹2 cr of median daily traded value: about 92 trade-days a year.
- The whole account is split across that day's names, and recycled each day.

| All-in cost per round trip | Edge captured | 1× CAGR / max DD | 2× CAGR / max DD |
|---|---|---|---|
| 0.5% | half of backtest | +40% / −13% | +91% / −25% |
| 0.3% | half of backtest | +68% / −10% | +176% / −20% |
| 0.5% | full backtest | +202% / −19% | +720% / −34% |
| 0.8% | half of backtest | +6% / −25% | +10% / −45% |

**Plan on the first row.**
- The full-edge rows assume you capture the open and close prices exactly, on every name, every time. Treat them
  as an upper bound, not a forecast.
- The last row shows what kills the strategy: slippage. Measure it live before scaling.
- Small capital is an advantage here. Your order doesn't move the open, and the strategy needs no overnight
  risk and no speed.

**Execution notes for 2026.**
- **Entry.** Enter in the pre-open (9:00–9:08). Market orders now get priority, so a pre-open market sell fills
  at the auction price.
- **Exit.**
  - Most microcaps are not F&O stocks. Their close is still the 3:00–3:30 pm VWAP; the closing auction applies
    only to stocks with derivatives
    ([Motilal Oswal](https://www.motilaloswal.com/learning-centre/2026/8/introduction-of-closing-auction-session-cas-from-03-august-2026),
    [Kotak Neo](https://www.kotakneo.com/news/regulations/nse-new-closing-auction-and-f-and-o-trading-rules-from-7-december/)).
  - Cover in two or three slices between about 3:00 pm and your broker's square-off time.
- **Broker limits.** Check your broker's MIS list and its margin on each stock. Many microcaps are excluded, or
  get little or no leverage.
- **Tax.** Intraday profit is speculative business income, taxed at your slab rate (ITR-3).

**Caveats.**
- The event count fell in 2026: 23 events in H1-2026, against 59 in H1-2025. Fewer events means fewer trade-days.
- The long leg (buying the run-up into the record date) is decaying: +6.5% in 2024, +2.4% in 2025, −1.4% in 2026
  (n=28). Run it only at small size, with 3 slots, until a live record turns positive again.

## 5. New ideas, ranked by evidence

| # | Idea | Why it could work | Evidence | Fit for small capital |
|---|---|---|---|---|
| 1 | **Post-ex-date intraday short** (§4) | Bonus and split shares are credited at T+2. Holders who bought for the record date sell into the open. | Strong: our data, positive every year | Excellent: capital is recycled every day |
| 2 | **Buyback tender with the small-shareholder reservation** | 15% of every buyback is reserved for holders with ≤ ₹2 lakh in the stock. From 1-Apr-2026 the proceeds are capital gains again, not deemed dividend ([Business Standard](https://www.business-standard.com/budget/news/budget-2026-buyback-proceeds-to-be-treated-as-capital-gains-126020101050_1.html), [Vinod Kothari](https://vinodkothari.com/2026/02/buyback-taxation-rationalised-with-limited-relief-to-promoter-shareholders/)). | Structural. Reported 2026 small-holder acceptance: Wipro 35, TCI 65, Aurobindo 72 per 100 shares tendered ([secondary](https://caakhilesh.in/blog/share-buyback-tax-capital-gains-acceptance-ratio-tender-offer-india/), check each company's final filing). Not backtested. | Excellent: built for small holders. Each family PAN qualifies separately. |
| 3 | **Mainboard IPO retail quota as a lottery** | Money is only blocked through ASBA. You need a positive expected listing gain. | CY-2026: average listing-day open gain 13.6%, 79% listed above issue ([Trendlyne](https://next.trendlyne.com/ipo/screener/year-2026/mainline/)). FY26 average 7% ([Business Today](https://businesstoday.in/markets/ipo-corner/story/rs1-77-lakh-crore-ipo-fundraising-but-listing-gains-fell-to-7-what-changed-in-fy26-548284-2026-08-10)). | Good but small: about ₹1–3k gain per allotment |
| 4 | **SME → mainboard migration run-up** | The stock moves into a market with lot size 1 and more buyers. | Our data: +12.8% mean, 79% win, n=29 (README §2.7) | Medium: SME lots cost ₹1–2 lakh+ |
| 5 | **Exit on ESM, ASM or T2T** (a rule, not a trade) | Intraday traders can't trade the stock, so liquidity disappears. | Our data: EQ→BE moves fall a median 10.4% over 20 sessions, 80% of them fall | Always on |
| 6 | Rights entitlement (RE) mispricing | People who don't want to subscribe must sell before RE trading ends ([NSE FAQ](https://www.nseindia.com/static/trade/members-faqs-rights-entitlement-trading)). | None measured. Paper-test it. | Good: illiquid and tiny |
| 7 | Delisting under the 2024 rules | The fixed-price route needs ≥ 15% over the floor price. The counter-offer threshold is now 75% ([Business Standard](https://www.business-standard.com/amp/markets/news/sebi-amends-rules-introduces-fixed-price-process-for-voluntary-delisting-124092600853_1.html)). | None measured. Lumpy, a few events a year. | Medium |
| 8 | Preferential lock-in expiry *fade* (the reverse of Engine 2) | SEBI's own orders cite dumping when the lock-in ends. | None measured. Needs allotment dates from BSE filings. | Avoid list, plus an intraday short only on EQ-series stocks |

**Skip these:**
- **Options.** About 88% of individual F&O traders lost money in FY26.
- **SME IPOs.** 37% closed below issue on debut in 2025
  ([Business Standard](https://www.business-standard.com/markets/news/sme-listing-euphoria-fades-in-2025-as-regulatory-oversight-sharpens-125092400606_1.html)),
  and about 57% of 2025 listings trade below issue ([NISM](https://www.nism.ac.in/blog/lacunae-in-the-sme-ipo-markets)).
- **Microcap index-inclusion trades.** The only Microcap 250 index fund paused inflows in Jan-2026
  ([Value Research](https://www.valueresearchonline.com/stories/227799/madcap-micro-caps-index-returns-look-strong-the-risks-arent/)).
- **Copying ace investors' bulk deals.** The bulk-deal event study links the price reaction to front-running
  ([IIM-C WP 863](https://studentlive.iimcal.ac.in/sites/all/files/pdfs/wp_863.pdf)), and the price moves
  before you see the disclosure.

## 6. How to take high risk without blowing up

Put the risk where the edge is measured: size and leverage on the intraday short. Do not add engines whose
edge is unmeasured. Each step below unlocks only on live numbers.

| Stage | Condition to enter | Short leg | Other legs |
|---|---|---|---|
| 0 | Start | Paper only, 2 weeks. Log open fill vs open price and exit vs close. | IPO applications; any open buyback |
| 1 | Slippage measured | 25% of account per trade-day, 1× | Buybacks ≤ ₹2 lakh per company per PAN |
| 2 | 20 live trades, net mean ≥ +0.8% | 100% per trade-day, 1× | Long leg: 3 slots, 10% each, only if its live record is positive |
| 3 | 50 live trades, net mean ≥ +1.0%, live max DD ≤ 15% | Up to 2× intraday | Same |

**Hard limits at every stage:**
- At most 2 names a day.
- Never short a stock that opens at UC or is under ASM/ESM.
- A 5% stop on every trade.
- A day down 6% ends the day.
- A month down 15% means one stage down.
- A 35% drawdown from peak means stop, paper-trade a month, and re-check the edge.
- Kill switch: if the last 20 short trades average below zero, pause the short leg (README §2.5).

## 7. How to try neon's engines (paper, 30 days, with pass/fail)

**Engine 1.**
- Log every order-win alert.
- Record the earliest price you could really have bought at, before deciding: the open if the alert came after
  hours, the next 1-minute bar if it came during the session.
- Track its return after 1, 5 and 20 days.
- **Pass:** after ≥ 30 alerts, the mean return from that realistic entry is ≥ +2% at 5 days, the median is
  positive, and none of the stocks was suspended or moved to ESM Stage II. Otherwise drop the engine.

**Engine 2.**
- List every preferential allotment or warrant issue in stocks under ₹1,000 cr.
- Record the issue price, the relevant date and the lock-in end.
- Track the return from announcement to 4 weeks before lock-in end, and from there to lock-in end.
- **Pass:** a positive median in both windows, with no SEBI action in the sample. This needs months, so start the
  log now.

## Sources

Linked inline. Also:
- [SEBI F&O study FY25 (Business Standard)](https://www.business-standard.com/markets/news/net-losses-of-traders-in-fo-widens-in-fy25-sebi-study-125070701221_1.html)
- [Mauria Udyog order, 226 entities (Outlook Money)](https://www.outlookmoney.com/invest/mauria-udyog-sebi-order-pump-and-dump-stocks-lessons-for-retail-investors)
- [Bharat Global rally and fake disclosures (Business Standard)](https://www.business-standard.com/markets/news/sebi-punctures-bharat-global-s-10-000-stock-rally-over-fake-disclosures-124122300699_1.html)
- [Indian momentum net of costs (freefincal)](https://freefincal.com/is-indian-momentum-investing-just-a-liquidity-illusion/)
- [Kotak Neo IPO 2025 review](https://www.kotakneo.com/news/market-news/ipos-2025-hits-misses-next/)
- [Buyback mechanics and small-shareholder category (Sahi)](https://www.sahi.com/blogs/buyback-of-shares-explained-process-record-date-and-acceptance-ratio)
- [Wipro 2026 buyback letter of offer](https://www.wipro.com/content/dam/nexus/en/investor/buy-back/buyback2026/wipro-letter-of-offer-for-buyback.pdf)
- [Delisting amendments (Taxmann)](https://www.taxmann.com/post/blog/analysis-sebi-delisting-regulations-key-amendments-updates-on-fixed-delisting-price-norms)
- [RE trading strategy (Chittorgarh)](https://www.chittorgarh.com/book-chapter/rights-entitlement-re-trading-and-strategy/62/)
