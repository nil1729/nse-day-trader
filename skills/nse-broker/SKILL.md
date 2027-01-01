---
name: nse-broker
description: >-
  Order Executor for NSE trades, paper trading by default. Shows each order as a plain ticket,
  records your explicit yes for that one order, runs paper trades on real NSE candles with slippage
  and charges, and reports the results. For live trading it prints the exact fields for Dhan's
  Super Order (entry, target and stop-loss together) to send through Dhan's own connector, which
  asks you again. Use when the user says place the order, buy it, paper trade this, how are my
  paper trades doing, close my position, square off, get me out, connect Dhan or Zerodha, or after
  nse-risk passes.
license: MIT
compatibility: Needs Python 3.8 or newer and a terminal. Downloads public data from Yahoo Finance or nseindia.com.
---

# nse-broker

The only skill here that can lead to an order, so it is the strictest. `ticket.py` itself cannot place anything.

In the commands below, `SKILL_DIR` is the folder that holds this file. Put its full path there.

```bash
python3 "SKILL_DIR/ticket.py" show
python3 "SKILL_DIR/ticket.py" approve --index 1 --reply "yes"
python3 "SKILL_DIR/ticket.py" paper --index 1             # paper account: start the approved trade
python3 "SKILL_DIR/ticket.py" paper-update                # fills, stop, target and flat-by, from real bars
python3 "SKILL_DIR/ticket.py" paper-report                # every result after charges
python3 "SKILL_DIR/ticket.py" flatten --symbol RELIANCE   # a sell ticket that closes a position
python3 "SKILL_DIR/ticket.py" log
```

Indian brokers offer order sandboxes, not a virtual account that follows live prices, so the paper account is built in. It is
strict on purpose: a limit fills only if a later bar trades there, a bar touching stop and target counts as the stop, and market
fills and stops pay `slippage_pct`.

Run the tools from the user's project folder: every file lands in `nse/` there.
If a site cannot be reached, say so plainly and never fill in a price from memory.
When Yahoo cannot be reached and the market-lab MCP server is connected, call its `price_bars` tool for the stock, save the answer
unchanged as `nse/charts/SYMBOL.json`, and pass `--offline nse/charts`.

## Steps: every order

1. `ticket.py show`. Only a READY ticket goes to the user. Show ONE ticket and ask: "Place this one order? Reply yes or no."
2. Pass the user's reply word for word to `approve --reply`. If it prints "Not recorded", ask again. Never turn "ok", "sure" or
   "haan" into a yes yourself, and never offer "yes to all".
3. **Paper**: run `paper --index N`, then `paper-update` every few minutes or once after 3:15 PM. `paper-report` for results.
   A yes runs out after 5 minutes: later than that, re-run `/nse-risk` and ask again, paper or live.
4. **Live** (`"paper": false`, set by the user, never by you): call the broker connector's order tool with exactly the fields on the
   ticket. The app's permission prompt must appear and the user approves it. Then record it with `result --index N --status placed
   --broker-id ID --filled-qty Q --filled-price P`, and record each later sell with `fill`.
5. By the flat-by time close whatever is open. Live: check the position at the broker, `flatten`, `/nse-risk`, the user's yes, and
   cancel the Super Order's open legs first, or they could sell again.

## Live setup with Dhan (only when the user asks for it)

1. The user adds Dhan's MCP server, `https://mcp.dhan.co/mcp`, in their AI app's own settings and signs in on Dhan's page. (In Claude: Settings,
   Connectors, Add custom connector.)
2. Every tool that places, changes or cancels orders must ask the user each time, never "Always allow". If the app runs tools without
   asking (auto-approve, full access, "yolo" mode) or you cannot tell, do not place live orders: stay on paper.
3. Look at the connector's real tool list and its parameters before the first order: names can change. Look the stock up with its
   search tool to get the `securityId` on NSE_EQ; never guess it. `trailingJump` 0 means no trailing stop.
4. Dhan's order API needs a static IP registered with Dhan. Whether its connector needs one too is not confirmed: the user should ask Dhan.
5. Start with one share.

Zerodha's hosted Kite connector places GTT orders only and has no bracket order, so use it for looking, not for this flow. SEBI's
rules for retail API orders (static IP, daily login, 10 orders a second) apply; you are not a lawyer, so point questions to the broker.

## Never

Never ask for, read or repeat an API key, PIN, TOTP or password. Never switch paper to live. Never place an order from a scheduled
or background task: nobody is there to say yes. Never send two orders on one yes.

## Safety

- Education and tooling, not financial advice. SEBI's own study found that over 70% of individual intraday traders in the cash
  market lost money in FY23. Never promise a profit or a winning trade.
- Paper trading is the default (`"paper": true`). Going live is the user's decision, made by them in their own config.
- Only `/nse-broker` can lead to an order, and only after `/nse-risk` passed that exact order, the user typed an explicit yes
  for that one order, and the user approved it in the app's own permission prompt.
- NSE cash stocks, buys only. No F&O, no short selling, no broker leverage.
