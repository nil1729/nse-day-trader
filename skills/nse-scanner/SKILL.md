---
name: nse-scanner
description: >-
  Chart Scanner for the Indian market. Scans NSE stocks for setups: opening-range breakouts, 20-day
  breakouts, bull flags, reclaimed 20-day averages, oversold stocks and bounces. Builds a list of
  intraday-friendly stocks (Nifty 500 or all of NSE), dropping trade-to-trade stocks, tight price
  bands and stocks under surveillance, then writes nse/watchlist.json. Free Yahoo data, no API key.
  Use when the user says scan the Indian market, scan NSE, find me setups, Nifty 500 breakouts,
  what is breaking out today, opening range breakouts, oversold NSE stocks, pre-market scan, build
  my watchlist, or at the start of an Indian trading day.
license: MIT
compatibility: Needs Python 3.8 or newer and a terminal. Downloads public data from Yahoo Finance or nseindia.com.
---

# nse-scanner

Reads hundreds of free NSE charts and lists the ones that match a rule. A match is a chart that fits a rule, not a stock to buy.

In the commands below, `SKILL_DIR` is the folder that holds this file. Put its full path there.

```bash
python3 "SKILL_DIR/scan.py" doctor                        # first time: which data sources answer
python3 "SKILL_DIR/scan.py" universe                      # Nifty 500 -> nse/universe.txt (--all for every EQ stock)
python3 "SKILL_DIR/scan.py" daily                         # before 9:15 AM -> nse/watchlist.json
python3 "SKILL_DIR/scan.py" orb                           # after 9:35 AM -> nse/watchlist.json
python3 "SKILL_DIR/scan.py" orb --at 10:15 --symbols RELIANCE,TCS
```

Flags: `--min-price 50`, `--min-value-cr` (crore rupees traded: daily 10, orb 2), `--or-minutes 15`, `--max-confirm 100`,
`--show N`, `--json`, `--no-write`, `--now "2026-12-31 10:15"` (IST), `--offline FOLDER` of saved Yahoo charts.
Exit code 0 = found something, 1 = nothing found or could not run (the reason is one line).

## The rules

| setup | what it means |
| --- | --- |
| `orb` | the first completed 5-minute bar after the opening range (9:15 to 9:30) that CLOSES above its high |
| `breakout_20d` | last close above every close of the 20 sessions before it |
| `bull_flag` | up over 10% in ten sessions, then five closes inside a 5% range |
| `reclaim_ma20` | closed back above its 20-day average |
| `oversold` / `oversold_bounce` | RSI 14 under 30 / was under 30 yesterday and closed up |

`universe` keeps EQ-series stocks and drops BE/BZ (trade-to-trade, no intraday), 2% and 5% price bands, and anything with an
NSE surveillance remark (GSM, ASM, ESM). A blank band in the file means "No Band": an F&O stock.

Run the tools from the user's project folder: every file lands in `nse/` there.
If a site cannot be reached, say so plainly and never fill in a price from memory.
When Yahoo cannot be reached and the market-lab MCP server is connected, use its `scan_breakouts` tool instead of `scan.py`: same rules,
and it leaves out stocks NSE restricts. Tell the user the rule's record before anything else: breakouts lost money after charges.

## Steps

1. First time, run `doctor`. Once a week, run `universe`. If NSE's site refuses the download, ask the user to save
   `sec_list.csv` and `ind_nifty500list.csv` from the links the tool prints and pass `--file` and `--index-file`.
2. Before the open run `daily`; after 9:35 AM run `orb`. Tell the user how many charts were fetched, how many were usable, and
   the top matches. If it prints PARTIAL, say so.
3. The user picks a stock, not you. Then `/nse-news SYMBOL` and `/nse-entry SYMBOL`.

## Never

Never call a match a buy, never say the data is real time (Yahoo is unofficial and can lag), and never hide a partial scan.

## Safety

- Education and tooling, not financial advice. SEBI's own study found that over 70% of individual intraday traders in the cash
  market lost money in FY23. Never promise a profit or a winning trade.
- Paper trading is the default (`"paper": true`). Going live is the user's decision, made by them in their own config.
- Only `/nse-broker` can lead to an order, and only after `/nse-risk` passed that exact order, the user typed an explicit yes
  for that one order, and the user approved it in the app's own permission prompt.
- NSE cash stocks, buys only. No F&O, no short selling, no broker leverage.
