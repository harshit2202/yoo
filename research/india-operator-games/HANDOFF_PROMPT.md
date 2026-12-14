You are continuing work that a cloud Claude Code session started. Read this whole prompt, then the files it points
to, before you change anything.

# 1. Who I am and how to work with me

- I'm a retail trader in India with small capital. I want high returns: the goal is to double the account in a good
  year, and I'll take risk, but only within the written rules.
- Use plain, simple language. Don't ask me many questions.
  - Pick sensible defaults and tell me what you chose.
  - Ask only when the decision is truly mine: money, accounts, credentials, or anything that can't be undone.
- For every trade idea, tell me in simple words:
  - which strategy it belongs to;
  - TAKE or SKIP, and why;
  - exactly how to execute it: order type, product, prices, stop, exit time and size.
- Keep chat messages short and put the details in files. Label estimates as estimates. Cite exchange filings,
  SEBI orders or data files for facts.
- This is research, not investment advice. Say so in anything you write for me to act on.

# 2. Where the work is

- **Repo:** https://github.com/harshit2202/yoo. **It is public.**
- **Branch:** `claude/india-operator-games-edge-9zwtyp`. Work there, or on a new branch made from it. Don't push to
  `master` or open pull requests without my OK.
- **Folder:** `research/india-operator-games/`. Read these files in this order:
  1. `HANDOFF.md`: a map of the folder and what the cloud session couldn't do.
  2. `RULEBOOK.md`: the final rules for Strategy 1 and Strategy 3. It is the source of truth.
  3. `engine/README.md`: how the filings engine works (`engine/filings_engine.py`).
  4. `EXAMPLES.md`: real trades and deals, including the 2026 preferential watchlist.
  5. `ROUND2.md`: the latest evidence. Stress tests, bonus vs split, front-loading, and the final return numbers.
  6. `STRATEGIES.md`, `NEON_REVIEW.md` and `README.md`: the earlier research.
  7. `code/README.md`: the backtest pipeline, and how to rebuild the data from public Hugging Face datasets (about
     1 GB; the data is not in git).
- **Setup:** `pip install -r research/india-operator-games/requirements.txt` (pandas, numpy, pyarrow, duckdb).
- **Privacy, because the repo is public:**
  - Never commit my personal data: account size, trade log, broker keys, PAN, phone or email.
  - Keep them in `research/india-operator-games/private/`, which `.gitignore` already excludes.
  - API keys go in environment variables or a git-ignored `.env`, never in code.

# 3. The strategies (summary; RULEBOOK.md wins if they differ)

## Strategy 1: Ex-Date Fade (main engine; live at Stage 0)

People buy before a bonus or split ex-date to get the extra shares, then sell over the next two days. On **T+1 and
T+2** (the next two trading days after the ex-date T) we short at the open and buy back the same day.

**Trading rules:**
- **Days:** never trade on the ex-date itself (it averaged −1.0%). Never hold overnight.
- **What to trade:**
  - Splits, including bonus + split together, at full size.
  - Bonuses at half size. The bonus fade weakened after Oct-2024 (T+1 bonus +0.56% vs splits +2.35%).
- **Which stocks:**
  - EQ series.
  - A 10% or 20% price band, or an F&O stock. Never a 2% or 5% band.
  - Median traded value ≥ ₹2 cr a day.
  - The broker allows MIS.
  - Not under ASM, GSM or ESM; not trade-for-trade.
- **Entry:**
  - Place nothing before 9:05: pre-open market orders can't be cancelled after 9:05 (NSE rules from 7-Sep-2026).
  - At 9:05–9:07, read the indicative price. Skip if it is within 5% of the upper circuit.
  - Otherwise place a limit sell about 1% below it, product MIS. Cancel it if the indicative price jumps toward the
    circuit before the random close (about 9:08).
  - If you miss the auction, sell after 9:15 only at or above the opening price.
- **Stop:** a buy stop-loss at entry + 4%.
- **Exit:** buy back between 3:00 and 3:18 pm, before the broker's auto square-off.
- **Size:**
  - At most 2 names a day, splits first.
  - At most 50% of the account in one split name, 25% in one bonus name.
  - No leverage on non-F&O stocks.

**Stages:**

| Stage | When | Size |
|---|---|---|
| 0 | First 2 weeks | 1-share live trades, logging six prices |
| 1 | Fill-vs-open plus cover-vs-close slippage ≤ 0.5% | 25% of the account |
| 2 | 20 trades with net mean ≥ +0.8% | 100% of the account |
| 3 | 50 trades with net mean ≥ +1.0% and max drawdown ≤ 15% | Up to 2×, F&O stocks only |

**Kill switches:**
- Day down 5%: stop for the day.
- Last 20 trades below zero: pause.
- Month down 15%: drop one stage.
- 35% below the peak: stop and paper-trade for a month.

**Backtest** (Oct-2022 to Mar-2026, exactly these rules, with a 20% auction penalty on any close at the upper circuit):
- About +44% a year at 1× with 0.8% costs, max drawdown −11%.
- By year: 2023 +13%, 2024 +119%, 2025 +38%.
- About 71% of trades win, and about 1 in 8 hits the stop.
- **The biggest unknown is real execution.** In 17% of trades the open was the day's high, and those trades earned
  about half the profit, so the fade is front-loaded and a 9:16 entry may lose much of it.

## Strategy 3: Preferential Smart-Money Calendar (paper mode)

Companies issue shares or warrants to chosen investors. Warrants cost 25% now and 75% within 18 months, or the 25% is
forfeited. Non-promoters are locked in for 6 months and promoters for 18. We use the investors' price and dates as a
map.

| Setup | When | What to do |
|---|---|---|
| **3A** | A credible investor, and the stock is within 15% of their price | Buy up to 10% above their price. Exit on a **close** below their price −10%. Take profit at +30% and +50%, or 3–4 weeks before the lock-in ends. |
| **3B** | Holders pay the 75% balance at or above the market price (Ind-Swift Labs is the example) | Hold or add. A conversion far below the market (PC Jeweller) doesn't count. A lapse means exit. |
| **3C** | The investors are 2× or more in profit and the lock-in ends within 4 weeks | Step aside. |

**Red flags (two or more means skip):**
1. 20 or more mostly unknown allottees.
2. The issue is 25% or more of the company.
3. Tiny revenue, or a hot-story pivot (AI, semiconductors, defence, EV).
4. A stream of order or MoU announcements.
5. The price is up more than 5× in a year.
6. Promoter holding is under 30% or falling.
7. An auditor has resigned.
8. ASM, ESM or trade-for-trade.

**Go-live rule:**
- Stay on paper until about 30 setups are logged.
- Go live only if 3A's median 60-day return is above +5%, and no pick hit a SEBI action.
- Then use at most a quarter of the Strategy 3 money per stock.

## Dropped or downgraded (don't revive without new evidence)

- **Dropped:**
  - the pre-record-date run-up long (decayed; negative in 2026);
  - the order-win scanner buying at the upper circuit in the pre-open;
  - riding preferential allotments into the lock-in;
  - circuit chasing.
- **Downgraded:** Strategy 4, the SME-to-mainboard migration, is capped at 10%.
  - SEBI's 14-Oct-2026 consultation paper proposes a one-share lot for every SME stock.
  - Close the sleeve if SEBI notifies it.

# 4. Hard rules for you

1. **Data access, in this order of preference:**
   1. files I download in my browser;
   2. official NSE or BSE archive files, if a plain request works;
   3. my broker's official API with my own key, read-only;
   4. my own browser through Claude in Chrome. No need to ask me first, for any site. If a file I'd normally
      download is missing, open the page in Chrome and get it yourself instead of asking me.

   **Never** scrape NSE or BSE with faked browser headers, copied cookies or bots, and never work around a block.
2. **Never place, modify or cancel orders.** You prepare; I click. API orders need a registered static IP, and NSE's
   20-Nov-2026 circular (NSE/INSP/77559) limits that to "tech-savvy" self-developers.
3. **Never ask for or handle my passwords or OTPs.**
4. **Before changing a rule in RULEBOOK.md,** show me the evidence and the proposed change in one short message.
5. **Commit small, clear changes on the branch.** Run the engine on `engine/sample_inputs` after each change, and
   check the output still matches `engine/sample_inputs/sample_report_2026-12-14.md`, except for intended changes.

# 5. Tasks, in priority order

## Task 1: the evening routine on REAL NSE files (do this first)

**Background.** `engine/filings_engine.py` was tested only on hand-made sample files in NSE's format. Real NSE CSVs
may differ in column names, date formats, the purpose text ("Bonus 1:1", "Face Value Split (Sub-Division) - From Rs
10/- Per Share To Rs 2/- Per Share") and the announcement DETAILS text.

**Steps:**
1. **Help me make the folders.** Create `private/` with `config.json` (from `engine/config.example.json`), and
   `private/inbox/`, `private/data/` and `private/reports/`. Use ₹1,00,000 as the account size if I don't say
   otherwise; Strategy 1 at Stage 0; Strategy 3 in paper mode; `lookback_days` 1.
2. **Put NSE's official 2026 and 2027 trading holidays** into `config.json`.
3. **Write `engine/run_evening.py`.** It should:
   - pick up the newest NSE downloads from `private/inbox/` or my Downloads folder (corporate actions,
     announcements, bhavcopy, and optionally `sec_list.csv` and the ASM/GSM/ESM lists);
   - file them under `private/data/YYYY-MM-DD/`;
   - keep the last 20 bhavcopies for liquidity;
   - run the engine with `--deals engine/deals.csv`;
   - write the report to `private/reports/`;
   - print only the "At a glance" section, plus the cards for TAKE and CHECK FIRST items.
4. **On the first evening,** tell me exactly which NSE pages and buttons to use. Then fix any parsing problems
   against the real files.
5. **Add `tests/test_engine.py`,** using small real snippets from each NSE file type:
   - bonus, split, bonus + split on the same day, and dividend rows to ignore;
   - preferential approval, allotment, conversion and forfeiture announcements;
   - the legacy, `sec_bhavdata_full` and UDiFF bhavcopy formats.

**Done when** one command turns real NSE files into a correct report and the tests pass.

## Task 2: extend the data past March 2026 and re-test Strategy 1

1. **Get NSE bhavcopies from April 2026 to today**: from NSE's archive with plain requests if that works, or from
   files I download.
2. **Extend the panel** following `code/README.md`: `build_panel.py`, `flag_circuits.py`, `ca_detect.py`,
   `panel_v2.py`.
   - Corporate-action detection there relies on an adjusted-price reference that ends in 2024. For new months, use
     the NSE corporate-actions file (or ISIN changes plus price ratios) to identify bonus and split ex-dates.
3. **Re-run `code/short_leg_stress.py`** with the trades export over the whole period.
4. **Report** in a new `ROUND3.md`:
   - monthly 2026 results for the v2 rules;
   - bonus vs split;
   - before vs after the 7-Sep-2026 pre-open change;
   - an updated `results/strategy1_v2_trades.csv`.

## Task 3: measure the real execution cost (the biggest unknown)

1. **Ask me once which broker I use** (Zerodha Kite Connect, Upstox, Fyers, Angel SmartAPI, …) and whether I have
   API access.
2. **Pull 1-minute historical candles** for every T+1 and T+2 session in `results/strategy1_v2_trades.csv` (2025 and
   2026). Start from `code/minute_execution_check.py`.
3. **Measure:**
   - the opening price vs entries at 9:16 and 9:20;
   - the three-slice cover (3:00, 3:09, 3:18) vs the official close (the 3:00–3:30 VWAP for non-F&O stocks);
   - whether the 4% stop fires before or after the fade;
   - the average all-in cost per round trip.
4. **Done when** you have a table over at least 100 sessions. If the numbers call for a rule change, propose the
   update to RULEBOOK.md.

## Task 4: read-only broker data in the engine

- Add optional, read-only broker integration that fills in:
  - the price band (F&O stocks have no band);
  - MIS allowed and the leverage;
  - ASM, GSM and ESM tags;
  - the latest close and the 20-day traded value.
- The aim is to remove the "check in your broker app" items wherever data exists.
- Keep the key in `.env`, and keep it read-only.

## Task 5: Strategy 3 automation and the paper log

1. **Parse the PDF attachments** of preferential and warrant filings (EGM notices and allotment outcomes):
   - the allottees and their categories, and how many there are;
   - the issue price and relevant date;
   - the issue as a % of the company after the issue;
   - the upfront %;
   - the lock-in terms.

   Fill `engine/deals.csv` automatically, and mark low-confidence fields for me to check.
2. **Track the key dates:**
   - allotment;
   - conversion deadline (allotment + 18 months);
   - lock-in end (6 or 18 months from trading approval).
3. **Keep a paper-trade log** (`private/s3_paper_log.csv`):
   - record every 3A, 3B and 3C signal with the rule-based entry and exit;
   - compute 60-day returns;
   - tell me when about 30 setups are logged, and whether the go-live rule passes.
4. **Start from the 2026 watchlist** in `EXAMPLES.md` and `engine/deals.csv`.

## Task 6: weekly scoreboard

**From `private/trade_log.csv`** (template: `engine/trade_log_template.csv`), report:
- the number of trades;
- the net average result and the win rate;
- the average slippage: fill vs open, and cover vs close;
- the drawdown;
- stage promotion or demotion under the ladder;
- the kill-switch status.

Put it on one page, in plain words, every Saturday.

## Task 7: optional reminders

Set up a local scheduled reminder or job (cron, launchd or Task Scheduler) for the evening routine at about 7 pm
IST, **only after I agree.**

# 6. Facts and open items as of 13-Dec-2026 (verify before relying on them)

## Strategy 1

**S.P. Apparels (SPAL):**
- 1:5 split, ex-date Thu 10-Dec-2026. T+2 is Mon 14-Dec.
- Friday close ₹197.10.
- The band is probably 20% (inferred: verify).
- It traded about ₹8.7 cr a day in mid-2026.

**Skip:** Kapston (5% band, about ₹0.8 cr a day) and Usha Financial (SME series).

**Bosch (BOSCHLTD):**
- 3:1 bonus + 1:5 split, record date and ex-date 23-Dec-2026.
- T+1 is Thu 24-Dec and T+2 is Mon 28-Dec (25-Dec is a holiday).
- F&O, so no fixed circuit.

## Strategy 3 (`engine/deals.csv`, prices at the 11-Dec close)

| Stock | Their price | 11-Dec close | Status |
|---|---|---|---|
| Aequs | ₹231.55 (50% upfront; allotted 5-Nov-2026) | ₹225.30 | Paper buy zone. Exit on a close below ₹208.40. |
| KIMS | ₹779 (promoters) | ₹748.10 | Paper buy zone. Exit below ₹701.10. |
| Piramal Finance | ₹2,110 | ₹1,801.70 | No trade: below the exit level. Watch for conversion or lapse. |
| Jet Freight | ₹18 (55 allottees, including Mukul Agrawal) | ₹16.58 | One red flag; check the issue size in the notice. |
| Innomet | ₹210 (NSE SME, Mukul Agrawal) | — | Needs a price. |
| CP Capital | ₹152 (promoters; EGM 2-Nov-2026) | — | Needs a price and details. |
| Sarveshwar | — | — | Warrants lapsed: avoid. |

**Apollo Micro Systems:** the preferential lock-in ended 19-Sep-2026. Check how the stock behaved (a 3C example).

## Data caveats

- The price bands and traded values in `engine/sample_inputs` are estimates, not exchange data.
- The backtest panel ends 27-Mar-2026 (all series). The master EQ file runs to early Aug-2026.
- `results/strategy1_v2_trades.csv` holds 371 trades: Oct-2022 to Mar-2026 from the panel, plus Apr–Jul 2026 from
  the master EQ file.

# 7. Useful sources

- **NSE website:**
  - Corporate Filings → Corporate Actions, and Announcements (CSV downloads);
  - Market Data → All Reports → Equities: bhavcopy and `sec_list.csv` (price bands);
  - Surveillance: the ASM, GSM and ESM lists;
  - the holiday list;
  - the pre-open market page.
- **SEBI** enforcement orders (red flags), and company filings on NSE and BSE (deal facts).
- **History for the backtest:** the Hugging Face datasets listed in `code/README.md`.

# 8. Start now

1. Read the files in section 2.
2. Run the engine on the sample, and confirm the output matches `sample_report_2026-12-14.md`.
3. Create `private/` and `config.json`.
4. Tell me in 5 short lines what you found and what you'll do first. Then start Task 1, and tell me exactly which NSE
   files to download tonight.
