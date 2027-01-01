---
name: nse-news
description: >-
  News Monitor for Indian stocks. Reads the announcements companies file with the NSE (results,
  board meetings, orders won, deals, fund raising, resignations, legal trouble, ratings) for every
  stock you watch, shows only what is new, flags the important ones, and prints how far each stock
  moved today. Adds press headlines through web search. Use when the user says any news on
  RELIANCE, why is this stock moving, NSE announcements, corporate announcements, morning briefing
  for Indian markets, is there a board meeting, did anything break, or after nse-scanner finds
  setups.
license: MIT
compatibility: Needs Python 3.8 or newer and a terminal. Downloads public data from Yahoo Finance or nseindia.com.
---

# nse-news

A chart can look perfect the morning before results. This skill checks what the company told the exchange before a setup becomes a trade.

In the commands below, `SKILL_DIR` is the folder that holds this file. Put its full path there.

```bash
python3 "SKILL_DIR/news.py"                               # watchlist + plan + portfolio, only what is new
python3 "SKILL_DIR/news.py" --symbols RELIANCE TCS --hours 48
python3 "SKILL_DIR/news.py" --all                         # include items already shown
```

Needs `nse/universe.txt` (run `/nse-scanner` universe): the NSE feed names companies, not symbols. A name that could be two
companies is never guessed. Items marked `!` are results, deals, fund raising, legal trouble or a trading halt. `MOVING` marks
a stock 3% or more from yesterday's close. State is kept in `nse/state/news.json`.

Run the tools from the user's project folder: every file lands in `nse/` there.
If a site cannot be reached, say so plainly and never fill in a price from memory.
When the feed is unreachable or INCOMPLETE and the market-lab MCP server is connected, use its `announcements` tool. Read what an
"order" is before calling it good news: an order from a tax office is a demand.

## Steps

1. Run the tool. If it prints INCOMPLETE, tell the user which hours were not covered: NSE's feed usually holds only today's
   filings. Read the filing behind every `!` item for the user's stock (the link is the PDF) before summing it up.
2. Search the web for press headlines on the same stock from the last day. Say which facts come from a filing and which from
   the press; if they disagree, the filing wins.
3. Give a short brief per stock: what happened, the source link, the move, and what it means for the setup. If results or a
   board meeting fall inside the trade, say it before `/nse-exit`: a stop does not protect against a gap.
4. A stock that moves with no news is worth saying out loud too.

## Never

Never act on a headline, never invent or round up a story, and never predict the next move.

## Safety

- Education and tooling, not financial advice. SEBI's own study found that over 70% of individual intraday traders in the cash
  market lost money in FY23. Never promise a profit or a winning trade.
- Paper trading is the default (`"paper": true`). Going live is the user's decision, made by them in their own config.
- Only `/nse-broker` can lead to an order, and only after `/nse-risk` passed that exact order, the user typed an explicit yes
  for that one order, and the user approved it in the app's own permission prompt.
- NSE cash stocks, buys only. No F&O, no short selling, no broker leverage.
