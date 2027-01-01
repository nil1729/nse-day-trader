---
name: nse-entry
description: >-
  Entry Timer for NSE stocks. Watches a setup bar by bar and tells you the moment to get in: the
  first completed 5-minute (or 1-minute) bar that closes above the opening-range high, or above a
  level you give. Says waiting and how far, triggered with the time and price, or expired, and
  writes nse/entry.json. Long side only, never places an order. Use when the user says tell me when
  to get in, watch RELIANCE, has it broken out, did it break the opening range, time my entry on an
  Indian stock, check my watchlist, or after nse-scanner and before nse-exit.
license: MIT
compatibility: Needs Python 3.8 or newer and a terminal. Downloads public data from Yahoo Finance or nseindia.com.
---

# nse-entry

Turns a setup into one moment: the bar that confirms it. A price that pokes above the high mid-bar is not an entry. A bar that
closes above it is.

In the commands below, `SKILL_DIR` is the folder that holds this file. Put its full path there.

```bash
python3 "SKILL_DIR/entry.py" check RELIANCE --write       # 15-minute opening range, 5-minute bars
python3 "SKILL_DIR/entry.py" check RELIANCE --setup level --level 1250
python3 "SKILL_DIR/entry.py" check RELIANCE --min-volume-x 1.5
python3 "SKILL_DIR/entry.py" watch RELIANCE --until 14:30 # one line per closed bar, stops on the trigger
python3 "SKILL_DIR/entry.py" watchlist                    # every match in nse/watchlist.json
```

The rule: the opening range is 9:15 to 9:30; the trigger is the first completed bar after it that closes above the high; its
time is the bar's close and its price is that close. Entries count only between `no_entries_before` (09:30) and
`no_entries_after` (14:30). Yahoo reports zero volume for NSE's 9:15 bar, so the volume check averages the other range bars.

Run the tools from the user's project folder: every file lands in `nse/` there.
If a site cannot be reached, say so plainly and never fill in a price from memory.
When Yahoo cannot be reached and the market-lab MCP server is connected, call its `price_bars` tool for the stock, save the answer
unchanged as `nse/charts/SYMBOL.json`, and pass `--offline nse/charts`.

## Steps

1. Run `check SYMBOL --write`. Tell the user in one line: waiting and how far, triggered at what time and price, or expired.
2. To wait, run `watch` in the background, or `check` every five minutes. A sleeping computer pauses it.
3. When it triggers, say the time and price and that nothing was placed. If it triggered more than a bar ago, say the entry is
   late and that a late entry is a different trade.
4. Hand over to `/nse-exit` before anything is bought.

## Example (real data, RELIANCE, Thu 31 Dec 2026)

The opening range was 1,215.70 to 1,223.00. At 9:41 it said WAITING, ₹4.80 under. The 9:40 bar closed at 1,223.50:
`TRIGGERED 9:45 AM at ₹1,223.50`, just 0.04% over the high.

## Never

Never call an entry before the bar closes, never move the level afterwards, and never run `/nse-broker` from a background watch.

## Safety

- Education and tooling, not financial advice. SEBI's own study found that over 70% of individual intraday traders in the cash
  market lost money in FY23. Never promise a profit or a winning trade.
- Paper trading is the default (`"paper": true`). Going live is the user's decision, made by them in their own config.
- Only `/nse-broker` can lead to an order, and only after `/nse-risk` passed that exact order, the user typed an explicit yes
  for that one order, and the user approved it in the app's own permission prompt.
- NSE cash stocks, buys only. No F&O, no short selling, no broker leverage.
