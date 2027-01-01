---
name: nse-timemachine
description: >-
  Time Machine for NSE trades. Replays a planned trade 10,000 times from the stock's own last 60
  days of 5-minute bars, and re-runs the same rule on every one of those real sessions, then gives
  the odds of target first, stop first or neither, before and after Indian charges, with one honest
  verdict. Use when the user says run the time machine, replay this trade, what are the odds,
  simulate this trade, backtest this setup on NSE, how often does this work, or after nse-exit
  writes a plan and before nse-budget.
license: MIT
compatibility: Needs Python 3.8 or newer and a terminal. Downloads public data from Yahoo Finance or nseindia.com.
---

# nse-timemachine

**Tell the user this first, every time:** in our own test these odds did not help pick better trades. Trades with good odds did no better
than trades with bad odds. The tool is useful for one thing: seeing what charges do to a plan.

Asks one question before any money is at risk: if today behaves like this stock's last 60 days, does this plan pay after charges?

In the commands below, `SKILL_DIR` is the folder that holds this file. Put its full path there.

```bash
python3 "SKILL_DIR/timemachine.py" run --write            # nse/plan.json, 10,000 replays to the flat-by time, seed 19
python3 "SKILL_DIR/timemachine.py" run --until 14:30 --seed 7
python3 "SKILL_DIR/timemachine.py" chart                  # text fan chart of the saved run
python3 "SKILL_DIR/timemachine.py" backtest --limit 100   # the rule on 100 random stocks from nse/universe.txt
```

It keeps full sessions only (72 bars, 9:15 to 3:15), draws each bar from the same time of day in the past, and counts a bar that
touches both sides as the stop. Charges (brokerage, STT, exchange, SEBI, stamp duty, GST) for the position size your rules allow
are taken off every result. It refuses with under 20 full sessions.

The verdict compares the target's share of the replays that hit a side with the share needed after charges: under 5 points apart
is close to break-even, 5 to 15 leans, more is strong.

Run the tools from the user's project folder: every file lands in `nse/` there.
If a site cannot be reached, say so plainly and never fill in a price from memory.
When Yahoo cannot be reached and the market-lab MCP server is connected, call its `price_bars` tool for the stock, save the answer
unchanged as `nse/charts/SYMBOL.json`, and pass `--offline nse/charts`.

## Backtest: is the rule itself any good?

`run` asks about one trade. `backtest` asks whether the opening-range rule pays at all, over many stocks and about 60 days, after
charges and slippage. It prints the 95% range of the average result, both halves of the period, and what random entries on the same
days would have made. Repeat its verdict exactly as printed. Never tune stops or targets until the verdict looks good: each extra
setting tried makes a lucky answer more likely, so tell the user how many were tried.

## Steps

1. Run it on today's plan, right after `/nse-exit`.
2. Tell the user, in this order: that these odds did not help pick better trades in our test, the odds, the average result after charges, the history line, then the verdict exactly as printed,
   with the seed. If the history has under 30 trades, say it is a small sample.
3. If the verdict is break-even or toward the stop, say so plainly. That is the point of the tool. Do not re-run with other
   seeds, targets or stops until something looks good; that is fooling yourself, and say so if the user asks for it.
4. Say once that it is not a prediction. If the user still wants the trade, go to `/nse-budget`.

## Never

Never round a coin flip up into an edge, and never quote the before-charges number alone.

## Safety

- Education and tooling, not financial advice. SEBI's own study found that over 70% of individual intraday traders in the cash
  market lost money in FY23. Never promise a profit or a winning trade.
- Paper trading is the default (`"paper": true`). Going live is the user's decision, made by them in their own config.
- Only `/nse-broker` can lead to an order, and only after `/nse-risk` passed that exact order, the user typed an explicit yes
  for that one order, and the user approved it in the app's own permission prompt.
- NSE cash stocks, buys only. No F&O, no short selling, no broker leverage.
