# The filings engine (Strategies 1 and 3)

One script reads the filings you download from NSE each evening and writes a report in plain words. For every
relevant filing it tells you:
1. **which strategy** it belongs to:
   - **Strategy 1:** a bonus or split, so a same-day short on T+1 and T+2;
   - **Strategy 3:** a preferential issue or warrants, so the "buy near their price" calendar;
2. **what it means**, in simple words;
3. **the verdict:**

   | Verdict | Meaning |
   |---|---|
   | TAKE IT | Every check passed. |
   | CHECK FIRST | Fine so far, but check the listed items in your broker app first. |
   | SKIP IT | A rule failed. The reason is shown. |
   | PAPER-TRADE IT | A Strategy 3 setup in the buy zone, while Strategy 3 is still in paper mode. |
   | WAIT | A Strategy 3 setup that is a little too far above the investors' price. |
   | NO TRADE | A Strategy 3 setup that has fallen past the exit level. |
   | STEP ASIDE | The investors can sell soon and are well in profit. |
   | EXIT / AVOID | The investors let their warrants lapse. |
   | NEEDS INFO / NEEDS PRICE | Fill a blank in deals.csv, or add a bhavcopy with the stock. |

4. **exactly how to execute:**
   - order type, product, prices, stop, exit time and size;
   - computed from your settings and the latest close.

It uses the rules in [../RULEBOOK.md](../RULEBOOK.md). Python 3 with pandas and numpy is all it needs.

## Every evening (about 10 minutes)

Run it any time after about 7 pm. If you run it after midnight but before 9 am, it prepares for that same morning.


**One-time setup** (from `research/india-operator-games`):
```
pip install -r requirements.txt
mkdir -p private/inbox private/data private/reports
cp engine/config.example.json private/config.json      # then set your account size and NSE's holidays
```
`private/` is git-ignored: your config, downloads, reports and logs never reach the public repo.

**1. Download from nseindia.com in your normal browser.** Leave the files in Downloads (or drop them in
`private/inbox/`). The script recognises each file by its columns, so the file names don't matter.

| File | Where on NSE | Needed for |
|---|---|---|
| Corporate actions | Market Data → Corporate Filings → **Corporate Actions**, Equity. Range: about 7 days back to 30 days ahead. **Download (.csv)** | Strategy 1 |
| Announcements | Corporate Filings → **Announcements**, Equity. **1D** each evening (**1W** on the first night or after a break). **Download (.csv)** | Strategy 3 |
| Bhavcopy | Market Data → **All Reports** → Equities → the full bhavcopy for the last session (`sec_bhavdata_full_DDMMYYYY.csv`, or the UDiFF zip `BhavCopy_NSE_CM_…zip`) | prices and liquidity |
| Bands, band changes, surveillance | Same **All Reports** page: tick **CM - Price Band complete list** (`sec_list_DDMMYYYY.csv`), **Price Band changes from next trade date** (`eq_band_changes_DDMMYYYY.csv`) and **Surveillance Indicator New** (`REG1_INDDDMMYY.csv`) with the bhavcopy, then **Multiple file Download** (one zip) | Strategy 1 checks |
| Price bands (optional) | All Reports → Equities → **sec_list.csv** (security-wise price bands) | Strategy 1 band check |
| Surveillance lists (optional) | Surveillance → **ASM / GSM / ESM** → download each list (keep "ASM", "GSM" or "ESM" in the file name) | red-flag checks |

**2. Run one command:**
```
python engine/run_evening.py
```
It:
- moves the NSE files it recognises from `private/inbox/` and Downloads (files from the last 36 hours) into
  `private/data/YYYY-MM-DD/` (bhavcopies become `bhav_<trade date>.csv`; zips are kept in `originals/`);
- uses the newest corporate actions, bands and surveillance lists, the announcements since the last run, and the
  last 20 bhavcopies for the traded-value median;
- runs `filings_engine.py` with `--deals engine/deals.csv` and writes `private/reports/report_<session>.md`;
- prints "At a glance", the TAKE IT and CHECK FIRST cards, and a heads-up for anything missing or stale.

Options: `--full` prints the whole report, `--no-downloads` reads only the inbox, `--offline` skips the broker lists, `--today` and `--for` set the dates.

It also fetches Zerodha's public MIS list and Fyers' public F&O list once a day, so the "MIS allowed" and "F&O, no band" checks no longer need your broker app (see [BROKER_SETUP.md](BROKER_SETUP.md)).

Running the engine by hand still works:
```
python engine/filings_engine.py --actions CF-CA.csv --announcements CF-AN.csv --bhav bhav/*.csv \
    --bands sec_list.csv --surveillance asm.csv esm.csv --deals engine/deals.csv --config private/config.json
```

**Tests:** `python -m pytest tests -q` (bhavcopy layouts, corporate-action and announcement parsing, the sample report).

**3. Read `private/reports/report_<next trading day>.md`** when you want more than the printout.
- It starts with an **"At a glance"** list: one line per stock with its verdict.
- Below that come the detailed cards.

**4. Strategy 3: fill the blanks in `deals.csv`.**
- New preferential and warrant filings are added to `deals.csv` automatically.
- For each new row, open the filing link and fill in what the engine couldn't read:
  - `issue_price`
  - `allottee_type` (promoter / institution / non-promoter / mixed)
  - `marquee_names`
  - `n_allottees`
  - `pct_of_company` (the new shares as a % of the company after the issue)
  - `upfront_pct`
  - `allotment_date`
  - `lockin_end`
  - any extra `red_flags`, separated by semicolons
- The engine keeps re-checking every open deal against the latest price each evening.

## Every Saturday: the scoreboard

Log each live trade in `private/trade_log.csv` (columns as in [trade_log_template.csv](trade_log_template.csv):
the six prices from Rule 10, quantity, charges, and `result_pct` after costs if you have it). Then:
```
python engine/scoreboard.py
```
One page in `private/reports/scoreboard_<date>.md`: trades, net average, win rate, fill-vs-open and cover-vs-close
slippage, drawdown (real account, and at full size like the backtest), whether you qualify to move up or must move
down a stage, and the kill switches. It never changes your stage; you edit `s1_stage` yourself.

## Get it on Telegram (optional, one-time setup)

The evening summary (and the Saturday scoreboard) can arrive on your phone through a Telegram bot that only you use.
1. In Telegram, open **@BotFather**, send `/newbot`, give it a name and a username ending in `bot`.
   It replies with a token. Treat it like a password.
2. Save the token in the git-ignored `.env` without it showing on screen:
   ```
   cd research/india-operator-games && read -s "T?Bot token: " && echo "TELEGRAM_BOT_TOKEN=$T" >> .env && chmod 600 .env
   ```
3. Open your new bot in Telegram and send it any message ("hi").
4. `python engine/notify_telegram.py --setup` finds your chat, saves `TELEGRAM_CHAT_ID` in `.env` and sends a test message.

From then on `run_evening.py` sends two short messages: a TL;DR (trades, skips, what to check, missing files)
and an order ticket for each Strategy 1 trade. `scoreboard.py` sends the weekly page. `--no-telegram` skips it.
The full report stays in `private/reports/`.
Send any saved report with `python engine/notify_telegram.py --file private/reports/report_<date>.md`.
Messages go only to your own chat. Nothing is posted anywhere public.

## Automatic runs on your Mac (three times a trading day)

```
python engine/autorun.py install      # once; again after changing "schedule" in private/config.json
python engine/autorun.py status       # what is scheduled, last log lines
python engine/autorun.py uninstall
```
Monday to Friday, NSE holidays skipped, results sent to your Telegram bot:
- **08:50, morning check:** refreshes Zerodha's MIS list, re-checks today's trades, sends the TL;DR and order ticket.
- **14:55, buy-back reminder:** only on days with a Strategy 1 trade: buy back between 3:00 and 3:18 pm, cancel the stop.
- **Evening (every 15 minutes, 18:30–23:45):** once new NSE files are in Downloads and have stopped changing for
  10 minutes, it runs the routine for the next session and sends the TL;DR. At 19:30, if nothing has arrived,
  it sends the download steps.

The NSE downloads still need your clicks. The Mac must be on and awake; a run missed while it sleeps is skipped
(the morning check is never sent after 09:10). Logs: `private/logs/autorun.log`.

## Settings (`config.json`, copy from `config.example.json`)

| Setting | Meaning |
|---|---|
| `account_rupees` | Your trading capital |
| `s1_stage` | Strategy 1 stage. 0 = 1-share test, 1 = 25% of the account, 2 = full size, 3 = up to 2× on F&O stocks |
| `s3_mode` | `paper` until your paper log of about 30 setups passes, then `live` |
| `s3_sleeve_rupees` | Money for Strategy 3. Each stock gets at most a quarter of it. |
| `lookback_days` | Keep at 1 if you run it every evening |
| `holidays` | NSE trading holidays. Replace them with NSE's official list. |
| `holidays_official_through` | Last date covered by NSE's published list; the evening run warns past it |
| `downloads_dir`, `downloads_max_age_hours` | Where `run_evening.py` looks for new NSE files, and how recent they must be |
| `bhav_sessions` | Bhavcopies used for the traded-value median (20) |
| `marquee_investors` | Names that count as "credible investor" (add your own) |

## Try it on the sample (Monday 14 Dec 2026)

```
python filings_engine.py --actions sample_inputs/corporate_actions.csv --announcements sample_inputs/announcements.csv \
    --bhav sample_inputs/bhavcopy_11-Dec-2026.csv --bands sample_inputs/sec_list.csv \
    --deals my_deals.csv --config sample_inputs/config_demo.json --today 2026-12-13
```

The output is in [sample_inputs/sample_report_2026-12-14.md](sample_inputs/sample_report_2026-12-14.md).
- **Real facts:** the sample files are hand-made in NSE's format from public facts (dates, ratios, deal terms, the
  11-Dec-2026 closes).
- **Our estimates, not exchange data:**
  - the price bands of SPAL (20%) and Kapston (5%), inferred from their 2026 circuit hits;
  - the traded values, taken from mid-2026 data.

So **always confirm the band, the surveillance status and MIS in your broker app**.

## What the engine can't do

- **It can't see the pre-open.** The 9:05–9:07 indicative price, the final skip decision and your fills are yours.
- **It reads only the short summary of each announcement.** Deal details live in the PDF, which is why deals.csv has
  blanks for you to fill.
- **It doesn't place orders.**
