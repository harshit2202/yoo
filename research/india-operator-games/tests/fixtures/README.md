# Test fixtures

| File | Layout | Where the rows come from |
|---|---|---|
| `NSE_CM_bhavcopy_29DEC2022.csv` | NSE CM bhavcopy (CLOSING PRICE, TRADED VALUE, TRADE DATE) | Real rows from NSE's file for 29-Dec-2022 (Hugging Face mirror `Subham9126/bhavcopy`) |
| `BhavCopy_NSE_CM_0_0_0_20260102_F_0000.csv` | UDiFF (ClsPric, TtlTrfVal, TradDt in ISO form) | Real rows from NSE's file for 02-Jan-2026 (same mirror) |
| `cm29DEC2022bhav.csv` | Classic `cmDDMMMYYYYbhav.csv` (CLOSE, TOTTRDVAL, TIMESTAMP) | The real 29-Dec-2022 rows above, laid out in the classic columns |
| `sec_bhavdata_full_02012026.csv` | `sec_bhavdata_full` (CLOSE_PRICE, TURNOVER_LACS, DATE1; space after each comma) | The real 02-Jan-2026 rows above, laid out in this file's columns; delivery columns left as `-` |
| `CF-CA-equities-28-11-2026-to-13-12-2026.csv` | NSE Corporate Actions download | Real: downloaded from NSE on 13-Dec-2026, unchanged |
| `CF-CA-equities.csv` | NSE Corporate Actions download | SPAL, Bosch and Usha Financial rows follow public facts; the other symbols are made up to cover the cases (one-row bonus + split, "Re 1", tiny bonus, dividends, no ex-date) |
| `CF-AN-equities.csv` | NSE Announcements download | CP Capital and Aequs follow the deal terms in `engine/deals.csv`; CONVTEST, LAPSETEST and NOISECO are made up |
| `sec_list.csv` | NSE price-band file | Bands for SPAL and Kapston are estimates (see engine/README.md) |

To do: replace the made-up and re-laid-out rows with rows copied from real downloads (corporate actions,
announcements, `sec_bhavdata_full`, `sec_list.csv`), keeping the test expectations.
