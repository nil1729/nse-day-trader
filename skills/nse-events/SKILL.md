---
name: nse-events
description: >-
  Event Warning for NSE stocks. Before a trade it says what is due while you would hold the
  stock: company results and board meetings, RBI policy days, the US Fed, the Union Budget and
  market holidays, and whether the stock fell hard on its last results. Warns, never blocks. Use
  when the user says when are TCS results, is anything due this week, is it safe to hold over
  the weekend, RBI policy date, event calendar, results calendar, or before holding any NSE
  stock overnight.
license: MIT
compatibility: Needs Python 3.8 or newer and a terminal. Downloads public data from Yahoo Finance or nseindia.com.
---

# nse-events

A stop does not help when a stock opens far below it the morning after bad results. This skill looks ahead first.

In the commands below, `SKILL_DIR` is the folder that holds this file. Put its full path there.

```bash
python3 "SKILL_DIR/events.py" update                          # NSE's board-meeting feed -> nse/events.json
python3 "SKILL_DIR/events.py" update --file FILE               # NSE's CSV, its XML, or market-lab's announcements answer as .json
python3 "SKILL_DIR/events.py" add TCS 2027-01-12 --what "Q3 results" --time 16:00
python3 "SKILL_DIR/events.py" check TCS --days 5               # 1 = out the same day
python3 "SKILL_DIR/events.py" market --days 30
```

Run the tools from the user's project folder: every file lands in `nse/` there.
If a site cannot be reached, say so plainly and never fill in a price from memory.
The feed needs `nse/universe.txt` (`/nse-scanner` universe). When it is unreachable and the market-lab MCP server is connected, call its
`announcements` tool for the stock, save the whole answer to a .json file and pass it with `--file`.

What our test on 495 stocks and 6,619 results days showed (January 2027): same-day trades on results days did no worse than others. Holding
through results did: a fall of 10% or more in 16% of ten-day holds, against 11% without results. Stocks that fell hard on their results
did about 1.3% worse than usual over the next 20 sessions.

## Steps

1. Run `update`, then `check` with the number of days the user would hold. Read every `!` line to them before `/nse-exit`.
2. "No results date on file" means unknown, never safe. Look for the date in the company's own notice on nseindia.com or by web search,
   and record what you find with `add`. Say where it came from.
3. RBI and Fed dates are the official ones up to the date the tool prints. The Budget date is the usual day until the government names
   it. After a change, tell the user and use `add`.
4. `/nse-risk` repeats today's events as warnings.

## Never

Never say a stock is safe because nothing was found, and never guess which way an event will move a price.

## Safety

- Education and tooling, not financial advice. SEBI's own study found that over 70% of individual intraday traders in the cash
  market lost money in FY23. Never promise a profit or a winning trade.
- Paper trading is the default (`"paper": true`). Going live is the user's decision, made by them in their own config.
- Only `/nse-broker` can lead to an order, and only after `/nse-risk` passed that exact order, the user typed an explicit yes
  for that one order, and the user approved it in the app's own permission prompt.
- NSE cash stocks, buys only. No F&O, no short selling, no broker leverage.
