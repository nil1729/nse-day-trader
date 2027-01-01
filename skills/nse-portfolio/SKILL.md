---
name: nse-portfolio
description: >-
  Portfolio Check for NSE holdings kept longer than a day. Shows each holding after buying and
  selling charges, warns when one stock, one sector or the total risk to your stops is too big,
  and finds stocks that move together. Compares delivery charges at Zerodha, Dhan, Groww, Angel
  One and Upstox. Reads a broker's holdings CSV. Use when the user says check my portfolio, am I
  too concentrated, how risky are my holdings, import my holdings, NIFTYBEES and GOLDBEES,
  delivery charges, or what does it cost to buy and hold.
license: MIT
compatibility: Needs Python 3.8 or newer and a terminal. Downloads public data from Yahoo Finance or nseindia.com.
---

# nse-portfolio

For shares and funds the user keeps. Day trades belong to `/nse-broker` and `/nse-risk`.

In the commands below, `SKILL_DIR` is the folder that holds this file. Put its full path there.

```bash
python3 "SKILL_DIR/portfolio.py" import holdings.csv                       # the CSV from the user's broker
python3 "SKILL_DIR/portfolio.py" add HDFCBANK --qty 5 --price 980 --stop 930 --sector "Financial Services"
python3 "SKILL_DIR/portfolio.py" cash 2500
python3 "SKILL_DIR/portfolio.py" sectors                                    # sectors from NSE's Nifty 500 list
python3 "SKILL_DIR/portfolio.py" check
python3 "SKILL_DIR/portfolio.py" cost NIFTYBEES --qty 20 --price 270
```

Run the tools from the user's project folder: every file lands in `nse/` there.
If a site cannot be reached, say so plainly and never fill in a price from memory.
Limits live in `nse/config.json`: `max_one_stock_pct` 20, `max_one_sector_pct` 35, `max_total_risk_pct` 6. They are common rules of thumb,
not tested results: say so if asked. Index and gold funds skip the one-stock and one-sector limits because they are already spread out.
"Gain now" already has the charges of buying and selling taken off, but not income tax.

## Steps

1. Get the holdings: the broker's CSV, or what the user tells you. Never ask for a broker password or code.
2. Run `check`. If a price is missing and the market-lab MCP server is connected, pass its price with `--price SYMBOL=PRICE`.
3. Read out the `!` lines and what they mean in rupees. A holding with no stop is left out of the risk number: point that out.
4. Before the user buys a small amount, run `cost`: selling costs a fixed fee per stock, which hurts small holdings.

## Never

Never say what to buy or sell to fix a limit, and never present the limits as proof that a portfolio is safe.

## Safety

- Education and tooling, not financial advice. SEBI's own study found that over 70% of individual intraday traders in the cash
  market lost money in FY23. Never promise a profit or a winning trade.
- Paper trading is the default (`"paper": true`). Going live is the user's decision, made by them in their own config.
- Only `/nse-broker` can lead to an order, and only after `/nse-risk` passed that exact order, the user typed an explicit yes
  for that one order, and the user approved it in the app's own permission prompt.
- NSE cash stocks, buys only. No F&O, no short selling, no broker leverage.
