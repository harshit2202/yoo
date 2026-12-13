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
   - Minute bars were available for only four sessions, so the cost of entering at the pre-open price vs 9:16 is
     still unmeasured.
   - A broker API with historical minute data (for example Kite Connect, Upstox or Fyers) can measure it for every
     2025–26 event.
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
  - Jet Freight needs the issue size from its notice.
  - Innomet and CP Capital need prices.
