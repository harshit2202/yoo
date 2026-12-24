# Code: how to reproduce

Python 3.11+ with `pandas`, `numpy`, `pyarrow` and `duckdb`. The data is public NSE bhavcopy data mirrored on
Hugging Face. None of the data is stored in this repo.

## Using the strategy

You only need one script for that:

```
python scan_calendar.py nse_corporate_actions.csv [bse_corporate_actions.csv] --holidays nse_holidays.txt
```

It prints today's action for every upcoming bonus or split (buy, late, sell at close, short at open, or
do-not-buy), plus the key dates. It also writes `trade_plan.csv`.

## Rebuilding the research

### 1. Download the data

Keep it in its own folder, e.g. `hfdata/`.

| File | Source |
|---|---|
| `master_eq.parquet` | `https://huggingface.co/datasets/Abhishek9045/nse-bhavcopy-data/resolve/main/Master_EQ_Bhavcopy_Till_July.parquet` (NSE EQ series, raw prices, 2017→2026) |
| `chiron_2016_2020.parquet`, `chiron_2021_2024.parquet` | `https://huggingface.co/datasets/Chiron-S/NSE_Stocks_Data/resolve/main/NSE_Stocks_2016_2020.parquet` and `…/NSE_Stocks_2021_2024.parquet` (split/bonus-adjusted closes, used as ground truth) |
| `subham/*.zip` | daily NSE CM bhavcopies, all series, from `https://huggingface.co/datasets/Subham9126/bhavcopy` (see its `manifest.json`; files are under `data/YYYY/MM-Mon/`) |

### 2. Run the pipeline

Run from a working folder with a `work/` sub-folder. Each script takes its inputs as arguments.

```
python build_panel.py hfdata/subham work/nse_allseries.parquet            # unify legacy + UDiFF formats
python flag_circuits.py work/nse_allseries.parquet work/panel.parquet     # first pass (input to CA detection)
python ca_detect.py work/panel.parquet hfdata/chiron_2021_2024.parquet work/ca_factors.parquet
python panel_v2.py work/nse_allseries.parquet hfdata/master_eq.parquet work/ca_factors.parquet work/panel_v2.parquet
python streak_table.py work/panel_v2.parquet                              # UC/LC streak continuation table
python circuit_ride_by_segment.py work/panel_v2.parquet                   # circuit-chasing backtest (ride2.py, strategies.py)
python events_v2.py work/panel_v2.parquet                                 # EQ<->BE transitions (WORK=work)
python event_trades.py work/panel_v2.parquet                              # SME->mainboard migration trades
python bonus_v3.py hfdata/master_eq.parquet hfdata/chiron_2016_2020.parquet hfdata/chiron_2021_2024.parquet work/panel_v2.parquet work
python bonus_exits.py work/bonus_trades_v3.csv                            # exit variants, post-ex path
python bonus_short.py work/bonus_trades_v3.csv work/panel_v2.parquet       # intraday-short leg
python bonus_abn.py work/bonus_trades_v3.csv hfdata/master_eq.parquet work/panel_v2.parquet   # market-adjusted
python lifecycle_portfolio.py work/bonus_trades_v3.csv work/bonus_paths_v3.pkl work          # portfolio NAV
python other_rules_tests.py work/panel_v2.parquet                         # churn exit, 'ESM pre-emption' (report §2.10)
python short_leg_sensitivity.py ../results/bonus_split_events.csv work/panel_v2.parquet   # short leg: squeeze risk, costs, leverage (NEON_REVIEW §4)
python sme_migration_runup.py ../results/sme_to_mainboard_migrations.csv work/panel_v2.parquet   # 40-60 day pre-migration run-up (STRATEGIES.md, Strategy 4; cohorts in ROUND2 §3.5)
python short_leg_stress.py ../results/bonus_split_events.csv work/panel_v2.parquet hfdata/master_eq.parquet ../results/strategy1_v2_trades.csv   # neon's stress tests, final v2 book, and the per-trade list (ROUND2.md, EXAMPLES.md)
python size_study.py ../results/bonus_split_events.csv amfi/ hfdata/master_eq.parquet ../results   # run-up and fade by company size, AMFI lists as YYYY-MM.xlsx (SIZE_STUDY.md)
python s5_edge_features.py <day.parquet> <nse_corporate_actions.csv> amfi/ ../results/s5_edge_panel.csv   # one row per split/bonus, features at T-10 (S5_EDGE_STUDY.md)
python s5_edge_tests.py ../results/s5_edge_panel.csv ../results/s5_edge_output.txt              # each feature: learn to Sep-2024, check after; walk-forward model
python s5_edge_rules.py ../results/s5_edge_panel.csv ../results/s5_edge_rules_output.txt        # simple rules with frozen cut-offs
python s5_edge_stress.py ../results/s5_edge_panel.csv <day.parquet> ../results/s5_edge_stress_output.txt   # ratio bands, entry day, -15% exit, bootstrap
python s5_rulebook_backtest.py ../results/s5_edge_panel.csv <day.parquet> ../results/s5_rulebook_backtest_output.txt   # Strategy 5 as in RULEBOOK.md: x6+, 33% per trade, max 3 open
python s6_sme_prices.py CF-PREFIP.csv hfdata/subham symbols.csv work                           # SME prices for the S6 study (S6_FILING_DAY_STUDY.md)
python s6_deal_details.py s6_xbrl_rows.txt ../results/s6_deal_details.csv                         # deal details from the XBRL lines that s6_xbrl_reader.js reads in Chrome
python s6_filing_day.py CF-PREFIP.csv day.parquet symbols.csv amfi/ ../results work/sme_day.parquet work/sme_symbols.csv --details ../results/s6_deal_details.csv   # one row per preferential issue, day 0 = real board date, price path day -20..+80
python s6_tables.py ../results/s6_events.csv day.parquet ../results/s6_output.txt main            # every S6 table; pass sme for SME
python s6_notice_day.py ../results/s6_events.csv ../results/s6_deal_details.csv ../results/s6_board_meeting_notices.txt day.parquet symbols.csv work/sme_all/sme_day.parquet work/sme_all/sme_symbols.csv ../results/s6_notice_output.txt   # buy on the board-meeting notice
python s7_one_account.py ../results/s5_edge_panel.csv day.parquet ../results/s7_one_account_output.txt --mis zerodha_mis.json --minute ../results/s7_s1_minute_trades.csv --notices ../results/s7_s5_record_date_notices.csv --also ../results/strategy1_v2_trades.csv   # Strategies 1 and 5 on one account (STRATEGY_SEARCH.md)
python s7_s1_minute_check.py ../results/s5_edge_panel.csv day.parquet minute/ ../results/s7_s1_minute_trades.csv ../results/s7_s1_minute_output.txt   # Strategy 1 re-priced on 1-minute bars
python s7_idea_scan.py day.parquet symbols.csv ../results/s7_idea_scan_output.txt                # the other ideas tested, on daily prices
python s7_opening_breakout.py day.parquet minute/ ../results/s7_opening_breakout_output.txt      # first-5-minute breakout day trade
python s7_bonus_notice.py ../results/s7_bonus_split_notices.txt day.parquet ../results/s7_bonus_notice_output.txt   # buy on the bonus/split board-meeting notice
python s8_pref_calendar.py ../results/s6_events.csv ../results/s8_pref_allotments.csv ../results/s5_edge_panel.csv day.parquet work/sme_all/sme_day.parquet ../results/s8_s3_trades.csv ../results/s8_s3_output.txt   # Strategy 3 backtest (SEGMENT_STUDY.md)
python s8_buybacks.py ../results/s8_buybacks.csv ../results/s8_ipo_2026.csv day.parquet ../results/s8_table_S2.csv ../results/s8_s2_output.txt   # Strategy 2 backtest
python s8_company_tables.py day.parquet work/sme_all/sme_day.parquet ../results/s8_company_tables.xlsx   # one row per trade with company details
python s8_segments.py ../results/s8_table_S1.csv ../results/s8_table_S3.csv ../results/s8_table_S5.csv ../results/s8_table_S6.csv --out ../results/s8_segments_output.txt   # the segment search
python s8_follow_up.py day.parquet work/sme_all/sme_day.parquet ../results/s8_follow_up_output.txt   # finer cuts of the winners
python s8_one_account.py day.parquet ../results/s8_one_account_output.txt   # the narrowed rules on one account
python s8_why_2026.py day.parquet ../results/s8_why_2026_output.txt   # why 2026 made less, strategy by strategy
python s8_minutes.py day.parquet work/s1_minutes.parquet   # 1-minute bars for every Strategy 1 day, fetched in parts
python s8_entries.py day.parquet work/s1_minutes.parquet ../results/s8_entries_output.txt   # other days, times and order types for getting in (ENTRY_STUDY.md)
python s8_exits.py day.parquet work/s1_minutes.parquet ../results/s8_exits_output.txt   # other stops, targets and exit times (EXIT_STUDY.md)
python s9_bigger_shorts.py day.parquet nse_corporate_actions.csv ../results/s9_bigger_shorts_output.txt   # better use of idle money (BIGGER_SHORTS_STUDY.md)
python s10_minutes.py day.parquet fno_ban_daily.csv minutes.parquet   # minute bars for the next line, about 20 minutes
python s10_big_account.py day.parquet minutes.parquet fno_ban_daily.csv ../results/s10_big_account_output.txt   # bigger accounts (BIG_ACCOUNT_STUDY.md)
python s11_filings.py backtest filings_folder day.parquet minute_folder ../results/s11_filings_output.txt   # short after results and orders (FILINGS_STUDY.md)
python minute_execution_check.py <folder of 1-minute bar files>          # entry/exit timing on minute bars (ROUND2 §3.4; bars from a paid API, not included)
```

Notes:
- `ca_detect.py` reads the first-pass panel from `flag_circuits.py`. That pass takes the bhavcopy previous close
  at face value. The final panel (`panel_v2.py`) re-flags circuits after removing the detected bonus/split
  factors.
- `split_scan.py` and `ca_audit.py` are diagnostics: ISIN-change splits, and a check for false corporate-action
  hits.

## Modelling choices

These matter for the results:

- **Previous close.** NSE bhavcopy `PREV_CLOSE` is *not* adjusted for bonuses or splits. Ex-dates are detected and
  neutralised (`ca_detect.py`) before computing any returns.
- **Circuit price** = floor(prev × (1 + band) / tick) × tick, with the tick regimes:
  - ₹0.05 before 10-Jun-2024;
  - ₹0.01 below ₹250 after that;
  - NSE's tiered ticks from 15-Apr-2025.
- **Locked days.** Locked = high == low at the circuit. No buys on UC-locked days; exits roll past LC-locked days.
- **T2T series** (BE, BZ, ST) can't be sold the same day.
- **Bonus credit.** Bonus shares are sellable at T+2 for ex-dates from Oct-2024 and at T+10 before that
  (conservative). Extra split shares are sellable at T+2. Original shares are sellable on the ex-date.
