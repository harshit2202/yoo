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

**1. Download from nseindia.com** into one folder. Each page has a "Download (.csv)" button.

| File | Where on NSE | Needed for |
|---|---|---|
| Corporate actions | Companies Listing → Corporate Filings → **Corporate Actions**, next 30 days | Strategy 1 |
| Announcements | Corporate Filings → **Announcements**, today | Strategy 3 |
| Bhavcopy | Market Data → **All Reports** → Equities → full bhavcopy, today's. Keep the last 20 days if you can. | prices and liquidity |
| Price bands (optional) | All Reports → Equities → **sec_list.csv** (security-wise price bands) | Strategy 1 band check |
| Surveillance lists (optional) | Surveillance → **ASM / GSM / ESM** → download | red-flag checks |

**2. Run:**
```
python filings_engine.py --actions CF-CA.csv --announcements CF-AN.csv --bhav bhav/*.csv \
    --bands sec_list.csv --surveillance asm.csv esm.csv --deals deals.csv --config config.json
```

**3. Read `report_<next trading day>.md`.**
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

## Settings (`config.json`, copy from `config.example.json`)

| Setting | Meaning |
|---|---|
| `account_rupees` | Your trading capital |
| `s1_stage` | Strategy 1 stage. 0 = 1-share test, 1 = 25% of the account, 2 = full size, 3 = up to 2× on F&O stocks |
| `s3_mode` | `paper` until your paper log of about 30 setups passes, then `live` |
| `s3_sleeve_rupees` | Money for Strategy 3. Each stock gets at most a quarter of it. |
| `lookback_days` | Keep at 1 if you run it every evening |
| `holidays` | NSE trading holidays. Replace them with NSE's official list. |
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
