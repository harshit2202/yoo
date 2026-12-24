# Handoff for a local Claude Code session

**Paste [HANDOFF_PROMPT.md](HANDOFF_PROMPT.md) into the local session.** It is the full brief.

This folder holds research and tools for two Indian small-cap strategies. Start with [RULEBOOK.md](RULEBOOK.md),
then [engine/README.md](engine/README.md). It is research, not investment advice.

## What's here

| File | What it is |
|---|---|
| [RULEBOOK.md](RULEBOOK.md) | The final rules for Strategy 1 (Ex-Date Fade) and Strategy 3 (Preferential Calendar) |
| [engine/](engine/README.md) | `filings_engine.py`: NSE evening downloads in, a plain-language report out (strategy, verdict, execution); `deals.csv`: the Strategy 3 watchlist |
| [EXAMPLES.md](EXAMPLES.md) | Real trades and deals to check on charts, plus the 2026 preferential watchlist |
| [ROUND2.md](ROUND2.md), [STRATEGIES.md](STRATEGIES.md), [NEON_REVIEW.md](NEON_REVIEW.md), [README.md](README.md) | The research and backtests behind the rules |
| [STRATEGY_SEARCH.md](STRATEGY_SEARCH.md) | December 2026 search: Strategies 1 and 5 on one account, the Strategy 5 correction, and the ideas that failed |
| [SEGMENT_STUDY.md](SEGMENT_STUDY.md) | Every trade with company details (`results/s8_company_tables.xlsx`): which companies pay, plus the first backtests of Strategies 2 and 3 |
| [BIGGER_SHORTS_STUDY.md](BIGGER_SHORTS_STUDY.md) | Why 2026 made less (fewer events, idle money) and three ways to use the idle money. Not in the rulebook yet |
| [FILINGS_STUDY.md](FILINGS_STUDY.md) | What shares do after each kind of filing, the short after results and order wins, and the newest plan by account size. Code: `code/s11_filings.py`. Not in the rulebook |
| [DOUBLING_STUDY.md](DOUBLING_STUDY.md) | The search for 100% a year at a bigger size: what was tried in every market, the best mix, and why more borrowing does not help. Not in the rulebook |
| [BIG_ACCOUNT_STUDY.md](BIG_ACCOUNT_STUDY.md) | How returns shrink with account size, an overnight trade in heavily traded stocks, and sizing for a 10% one-day limit. Corrected 24-Dec-2026: the overnight trade is no longer recommended. Not in the rulebook |
| [ENTRY_STUDY.md](ENTRY_STUDY.md) | 95 other entries; only buying Strategy 2 buybacks 3 to 5 days earlier helps |
| [EXIT_STUDY.md](EXIT_STUDY.md) | 66 other exits for Strategies 1, 2 and 5; none beats the current rules |
| [code/](code/README.md) | Backtest pipeline. The data isn't in git; `code/README.md` shows how to rebuild it from public Hugging Face datasets (about 1 GB). |
| [results/](results/) | Event lists, backtest outputs, and all 371 Strategy 1 trades (`strategy1_v2_trades.csv`) |

Setup: `pip install -r requirements.txt`.

## What the cloud session couldn't do (good first jobs for a local session)

1. **Get NSE files.**
   - Direct requests to nseindia.com were refused from the cloud session. NSE also blocks scripted, non-browser
     traffic.
   - Locally, download the files in your normal browser (see engine/README.md), or let Claude use your browser.
   - Don't fake browser headers or cookies to scrape.
2. **Extend the backtest past March 2026.**
   - The public datasets stop in March 2026 (all series) and early August 2026 (EQ only).
   - Download the NSE bhavcopies from April to December 2026, add them to the panel, and re-run
     `code/short_leg_stress.py` on the newest months.
3. **Check what fills you actually get.**
   - Done on 23-Dec-2026 with public 1-minute bars for 520 of 526 shorts: entering at 9:16 instead of the open costs a
     quarter of the split profit ([STRATEGY_SEARCH.md](STRATEGY_SEARCH.md), section 3).
   - Still open: how many shares you can sell at the open. Only live fills show that.
4. **Use broker data.**
   - Price bands, the MIS-allowed list, surveillance tags and pre-open indicative prices are visible in a broker app
     or API.
   - Read-only access is enough. Keep placing orders by hand: API orders need a registered static IP, and NSE's
     November 2026 circular limits that to "tech-savvy" clients.
5. **Run the engine every evening.**
   - Use [engine/config.example.json](engine/config.example.json) with NSE's official holiday list.
   - Log each live trade in [engine/trade_log_template.csv](engine/trade_log_template.csv). Strategy 1 starts at
     Stage 0 (1 share), and Strategy 3 stays in paper mode until about 30 setups have been logged.
6. **Check the sample assumptions.** In `engine/sample_inputs` (`sec_list.csv` and the bhavcopy), the price bands
   for SPAL (20%) and Kapston (5%) and the traded values are estimates. Replace them with real exchange files.

## Open items

- **Live Strategy 1 checks:** S.P. Apparels T+2 on 14-Dec-2026; Bosch T+1 on 24-Dec and T+2 on 28-Dec-2026 (F&O,
  so no circuit).
- **Strategy 3 watchlist** (`engine/deals.csv`):
  - Aequs and KIMS are in the buy zone (paper).
  - Piramal Finance is below its exit level.
  - Jet Freight: skip (55 allottees, 44.6% of the company, and a SEBI investigation).
  - Innomet: skip (two red flags). CP Capital: paper trade.

## Local session log

**13-Dec-2026**
- `engine/run_evening.py`: one command files the NSE downloads, runs the engine and prints the short version
  (see [engine/README.md](engine/README.md)). Tests: `python -m pytest tests -q`.
- Engine fixes found with real NSE bhavcopy rows (Hugging Face mirror):
  - the `NSE_CM_bhavcopy` layout made the engine read the *previous* close and no traded value;
  - UDiFF dates (`2026-01-02`) were read day-first, as 1-Feb;
  - two overlapping corporate-action downloads multiplied a ratio (Bosch 20× became 400×);
  - a lapse filing read on a second evening added a duplicate watchlist row.
- Plain requests to `nsearchives.nseindia.com` are refused from this machine too (HTTP/2 stream reset), so
  every NSE file comes from the browser.
- 2026 holidays filled in (`config.example.json`). NSE hadn't published its 2027 list yet; only the fixed-date
  2027 holidays are in, and the evening run warns about dates past 31-Dec-2026.
- Still to do for Task 1: check the parsers on the first real corporate-actions, announcements, `sec_list.csv`
  and surveillance downloads, and swap those real rows into `tests/fixtures/`.
- NSE's site now answers at **nseindia.in** (nseindia.com redirects there; the domain is registered to NSE since 2017,
  same Akamai name servers). All Reports lists `sec_bhavdata_full_DDMMYYYY.csv`, `sec_list_DDMMYYYY.csv` (full
  price-band list), `REG1_INDDDMMYY.csv` (surveillance indicators) and `eq_band_changes_DDMMYYYY.csv` for the last
  few sessions, with a "Multiple file Download" button. In the app's browser pane, NSE's "Download (.csv)" buttons
  open a new tab, which works only from your own click.
- NSE's forthcoming list on 13-Dec showed Bosch only as a 10 → 2 split (no separate bonus row). The trade rules
  don't change (a split is full size either way), but check the Bosch filing before 24-Dec.
- 14-Dec-2026: Telegram bot (@india_filings_engine_bot, token in git-ignored .env) gets one short message with the
  trades as a small table (one message since 15-Dec, because three were too long). engine/autorun.py runs Mon–Fri on the user's Mac via launchd (user asked for 3 runs a day): 08:50
  morning check, 14:55 buy-back reminder (moved from 14:00 on 14-Dec), evening watcher 18:30–23:45 with a 19:30 download reminder.
  Since 15-Dec it also sends the Strategy 1 scoreboard once a week (user approved). On 19-Dec the user asked for nothing
  on Saturdays or Sundays, so it moved from Saturday 10:00 to Monday 08:30, scoring the week to the Friday before.
  Since 16-Dec the 08:50 message covers Strategies 1, 3 and 5; it used to send only Strategy 1 and the user missed the rest.

**21-Dec-2026**
- The user missed the CHOICEIN T+1 short: the 08:50 message used Tue 15 Dec's close (₹778.10, before the 1:1 bonus)
  because the NSE files for 16–18 Dec were never downloaded, so every level was twice too high, and the corrected
  levels came after 9:12. Fixed: a close from before the ex-date is now divided by the ratio and flagged on the phone.
  The 16–18 Dec files were fetched through Chrome (All Reports → Archives, one date at a time).
- The user asked for a legitimacy check on every Strategy 3 company, with failures named on Telegram: `engine/legit.csv`
  (see engine/README.md, step 5). First pass on 21-Dec: AGASTYAEN (chemicals maker renamed to energy and
  infrastructure, Sep-2026) and TFL (₹12 cr revenue) fail. NSE's announcement search only allows a 12-month range per
  company, and only the auditor history of AEQUS, JETFREIGHT, INNOMET and SWARAJ was checked so far.
- The RULEBOOK.md wording for the legitimacy check still needs the user's OK (Rule 4 of the handoff).
- The user asked for "Strategy 6": buy on the preferential-issue filing day, hold 1/2/5/7/10 days, split by size.
  Result in S6_FILING_DAY_STUDY.md. Not in RULEBOOK.md.
  - Deals came from NSE's PREF in-principle list, downloaded in Chrome (Corporate Filings → Preferential Issue,
    custom range 01-01-2023 to 21-12-2026; the date pickers accept clicks only, not typing).
  - The PREF list's "BOARD RESOLUTION DATE" column is really NSE's in-principle approval date (median 49 days
    after the board meeting). The first S6 run (commit 088c48e) used it by mistake. With the user's go-ahead, all
    877 per-deal XBRL files were read in Chrome with code/s6_xbrl_reader.js (one file every ~0.35 s), saved via
    a browser download to ~/Downloads/s6_xbrl_rows.txt, and turned into results/s6_deal_details.csv.
  - With real board dates: main board has no edge; SME looks strong (10-day median +3.0% with 1.5% costs).
  - Board-meeting notices (all of NSE's, Jan-2023 to Dec-2026, main board and SME) were read in Chrome through the
    page's own API (/api/corporate-board-meetings?index=equities|sme&from_date&to_date, one year per request) and
    saved via a browser download. SME announcements (/api/corporate-announcements?index=sme, one month per
    request) were read the same way; a second download from the same site was blocked by Chrome's
    multiple-download prompt, so the filtered rows were read from the page instead. SME notices carry an NSE id,
    not the ISIN, in the ISIN field.
  - Notice-day entry fails once every notice is counted (main board +1.0%/−0.1% to the meeting; SME fails in
    2025–26). Only 31 SME approvals could be found in announcement summaries; the 10 that never reached the PREF
    list and have prices did not fall afterwards.
  - A live SME S6 needs each SME "Outcome of Board Meeting" PDF read daily; the announcement summaries rarely
    name the deal.

**23-Dec-2026**
- Strategy search written up in [STRATEGY_SEARCH.md](STRATEGY_SEARCH.md), with `code/s7_*.py` and `results/s7_*`.
- Found that the Strategy 5 backtest used ex-dates before they were public. Corrected with NSE's announcement times
  (`results/s7_s5_record_date_notices.csv`): 37% a year over the last 3 years, not 56%.
- The "What to expect" figures for Strategy 5 in RULEBOOK.md still show the old numbers, waiting for an OK to change them.
- Segment study in [SEGMENT_STUDY.md](SEGMENT_STUDY.md), with `code/s8_*.py` and `results/s8_*`. The user's broker allows the
  Strategy 1 shorts and the user can sell at the open.
  - Strategy 3 fails its own go-live test (typical 60-day return +2.2%, needs +5%), and setup 3B is contradicted.
  - Three rule ideas came out of it: Strategy 5 for any split or bonus under ₹1,000 cr, no Strategy 1 shorts on the second
    day of a bonus, and Strategy 2 buybacks over ₹150 cr. RULEBOOK.md is unchanged until the user says yes.
  - NSE's quote page refuses automated reads (403), so Claude classified the industry of 776 companies.
- Asked why 2026 made less. Two Strategy 5 trades (Taal Tech, Gujarat Natural Resources) had been dropped silently because the
  notice file had no date for them. NSE's announcement feed returns nothing for either symbol, so the dates come from news pages.
  Fixed; `s8_one_account.py` now names every event it leaves out. The full answer is in SEGMENT_STUDY.md, "Why 2026 made less".
