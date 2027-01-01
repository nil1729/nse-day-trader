---
name: nse-analyst
description: >-
  Earnings Analyst for Indian companies. Shows quarterly results in crore rupees (revenue,
  operating profit, profit before tax, net profit, EPS where available) against the same quarter a
  year earlier and the quarter before, with margins and warnings about one-offs and missing
  quarters, then checks them against the company's filed results. Use when the user says how were
  TCS results, analyse Q2 results, is profit growing, compare margins, sum up the concall, when are
  results due, or before trading an Indian stock around its results.
license: MIT
compatibility: Needs Python 3.8 or newer and a terminal. Downloads public data from Yahoo Finance or nseindia.com.
---

# nse-analyst

Lines the quarters up and says plainly what changed.

In the commands below, `SKILL_DIR` is the folder that holds this file. Put its full path there.

```bash
python3 "SKILL_DIR/facts.py" TCS
python3 "SKILL_DIR/facts.py" RELIANCE TCS SBIN --metrics  # also saves nse/metrics.json
```

The table is Yahoo's copy of the filed numbers: free, unofficial, about five quarters, and it sometimes misses one. The tool names
the missing quarter and prints n/a instead of guessing. Indian fiscal years: Q2 FY27 is July to September 2026.

Run the tools from the user's project folder: every file lands in `nse/` there.
If a site cannot be reached, say so plainly and never fill in a price from memory.

## Steps

1. Run it for the stock. If it prints OUT OF DATE, names a missing quarter, or says the company reports in dollars, do not
   present its last column as the latest results. When the market-lab MCP server is connected, use its `company_research` tool:
   its quarters come from NSE filings, in crore rupees. Its income includes other income, so never mix the two in one row.
2. For the latest quarter, open the company's own results (the filing linked by `/nse-news`, or its investor-relations page found by
   web search) and check revenue and net profit. If a year-ago quarter is missing, take it from that PDF, which always shows it.
   Say which numbers came from where, and whether they are consolidated or standalone.
3. Write three lines: the quarter against a year ago, the margins, and anything unusual (a one-off, other income, a loss).
4. Find the next results date (board-meeting notice in `/nse-news`, or web search) and say if it falls inside a planned trade.
5. If the user pastes a concall transcript, sum up what management said changed and what they avoided.

## Never

Never call a stock cheap, expensive, a buy or a sell, and never fill in a number the source does not have.

## Safety

- Education and tooling, not financial advice. SEBI's own study found that over 70% of individual intraday traders in the cash
  market lost money in FY23. Never promise a profit or a winning trade.
- Paper trading is the default (`"paper": true`). Going live is the user's decision, made by them in their own config.
- Only `/nse-broker` can lead to an order, and only after `/nse-risk` passed that exact order, the user typed an explicit yes
  for that one order, and the user approved it in the app's own permission prompt.
- NSE cash stocks, buys only. No F&O, no short selling, no broker leverage.
