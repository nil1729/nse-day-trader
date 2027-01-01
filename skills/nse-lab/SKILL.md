---
name: nse-lab
description: >-
  Strategy Tester for NSE stocks. Tests a buying rule on years of daily prices with next-day
  entry, stops, targets, your broker's charges and slippage, then says PASS or FAIL after six
  checks: enough trades, profit after charges, better than the average stock, not luck, both
  halves agree, and better than random days. Built-in rules or your own in plain words, like a
  close above the 200-day average with a low RSI. Use when the user says backtest this strategy,
  does this rule work, test my idea, does RSI work on Indian stocks, or before anyone trades a
  rule from a video or a tip.
license: MIT
compatibility: Needs Python 3.8 or newer and a terminal. Downloads public data from Yahoo Finance or nseindia.com.
---

# nse-lab

Most rules look good until charges, luck and the rising market are taken out. This skill takes them out.

In the commands below, `SKILL_DIR` is the folder that holds this file. Put its full path there.

```bash
python3 "SKILL_DIR/lab.py" rules                                   # built-in rules and every word a rule can use
python3 "SKILL_DIR/lab.py" get --limit 100                          # 5 years of daily prices into nse/lab-data
python3 "SKILL_DIR/lab.py" test --rule breakout
python3 "SKILL_DIR/lab.py" test --entry "rsi(2) < 10 and close > sma(200)" --stop 2atr --target 2r --hold 10
```

Run the tools from the user's project folder: every file lands in `nse/` there.
If a site cannot be reached, say so plainly and never fill in a price from memory.
Prices can also come from market-lab: save each daily `price_bars` answer as `nse/lab-data/SYMBOL.json`. Use 50 stocks or more. The rule is
read as a small list of allowed words, never run as code.

What it cannot see: companies that failed or were delisted are missing from today's list, so results look better than they were. It tests daily
prices only; for opening-range trades use `/nse-timemachine` backtest.

## Steps

1. Turn the user's idea into one rule and read it back to them before running it. Set the stop, target and holding days first, from the idea.
2. Run the test. Give the verdict first, then the average per trade after charges and the lead over the average stock.
3. On a FAIL say which check failed and why. Do not change numbers until it passes: every new try makes a lucky pass more likely, and the tool counts them.
4. On a PASS the next step is paper trading, not money.

## Never

Never call a rule proven, never hide the tries that failed, and never quote the result before charges on its own.

## Safety

- Education and tooling, not financial advice. SEBI's own study found that over 70% of individual intraday traders in the cash
  market lost money in FY23. Never promise a profit or a winning trade.
- Paper trading is the default (`"paper": true`). Going live is the user's decision, made by them in their own config.
- Only `/nse-broker` can lead to an order, and only after `/nse-risk` passed that exact order, the user typed an explicit yes
  for that one order, and the user approved it in the app's own permission prompt.
- NSE cash stocks, buys only. No F&O, no short selling, no broker leverage.
