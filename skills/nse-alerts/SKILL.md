---
name: nse-alerts
description: >-
  Price Alerts for NSE stocks. Rings when a price, a stop, a target, a percent move, the opening
  bell or your flat-by time hits, once each. Turns a trade plan into three alerts in one go,
  fetches free quotes, and knows NSE hours, the 2026 and 2027 holidays and the 3:30 PM closing
  auction. Use when the user says alert me when, tell me if RELIANCE hits 1250, watch my stop,
  remind me to square off, is the Indian market open, when is the next NSE holiday, or get me a
  price for an NSE stock.
license: MIT
compatibility: Needs Python 3.8 or newer and a terminal. Downloads public data from Yahoo Finance or nseindia.com.
---

# nse-alerts

Watches the numbers so the user does not have to. An alert is information, never an order.

In the commands below, `SKILL_DIR` is the folder that holds this file. Put its full path there.

```bash
python3 "SKILL_DIR/alerts.py" clock                       # NSE open or closed, next open
python3 "SKILL_DIR/alerts.py" quote RELIANCE --write      # -> nse/prices.json, used by nse-budget and nse-risk
python3 "SKILL_DIR/alerts.py" add --from-plan             # stop, target and flat-by, for the plan's day only
python3 "SKILL_DIR/alerts.py" add --symbol RELIANCE --above 1250     # or --below, --stop, --target, --pct 3
python3 "SKILL_DIR/alerts.py" add --at 15:05 --label "square off"    # or --opening-bell
python3 "SKILL_DIR/alerts.py" check                       # exit 0 = something rang
python3 "SKILL_DIR/alerts.py" list                        # reset ID, remove ID
```

NSE hours since 7 December 2026: 9:15 AM to 3:30 PM, then a closing auction to 3:40 PM for F&O stocks. The Muhurat session is not
in the calendar. For a sudden holiday, add it to `extra_holidays` in `nse/config.json`.

Run the tools from the user's project folder: every file lands in `nse/` there.
If a site cannot be reached, say so plainly and never fill in a price from memory.
When Yahoo cannot be reached and the market-lab MCP server is connected, call its `price_bars` tool for the stock, save the answer
unchanged as `nse/charts/SYMBOL.json`, and pass `--offline nse/charts`.

## Steps

1. After `/nse-exit`, run `add --from-plan` and read the three alerts back to the user.
2. While the trade is on, run `check` every few minutes. A price can cross a level between two checks: say so.
3. Report what rang in one line each. A stop or target alert means: update the trade in `/nse-broker`. Flat-by means: close it now.

## Never

Never call a quote live. Never sell because an alert rang: that is the user's yes to give.

## Safety

- Education and tooling, not financial advice. SEBI's own study found that over 70% of individual intraday traders in the cash
  market lost money in FY23. Never promise a profit or a winning trade.
- Paper trading is the default (`"paper": true`). Going live is the user's decision, made by them in their own config.
- Only `/nse-broker` can lead to an order, and only after `/nse-risk` passed that exact order, the user typed an explicit yes
  for that one order, and the user approved it in the app's own permission prompt.
- NSE cash stocks, buys only. No F&O, no short selling, no broker leverage.
