---
name: nse-diary
description: >-
  Trade Diary for NSE trades. Writes down why you bought and what would prove you wrong before
  the trade, brings in finished paper trades, and reviews your own record after charges by
  setup, hour, weekday, exit or stock. Use when the user says trading journal, trade diary, why
  do I keep losing, review my trades, what time of day do I trade best, note down this trade,
  what did I learn, or after nse-broker closes a trade.
license: MIT
compatibility: Needs Python 3.8 or newer and a terminal.
---

# nse-diary

Two questions before every trade: why this one, and what would prove it wrong. Then the record answers what is really working.

In the commands below, `SKILL_DIR` is the folder that holds this file. Put its full path there.

```bash
python3 "SKILL_DIR/diary.py" write RELIANCE --why "..." --wrong-if "..." --stop 1220     # before buying
python3 "SKILL_DIR/diary.py" import                                 # finished paper trades, joined to the notes
python3 "SKILL_DIR/diary.py" close 4 --exit 1240.5 --lesson "..."    # a trade made elsewhere (write it with --entry and --qty)
python3 "SKILL_DIR/diary.py" review --by hour                        # all, setup, hour, weekday, exit, symbol, reason
```

Run the tools from the user's project folder: every file lands in `nse/` there.
If a site cannot be reached, say so plainly and never fill in a price from memory.
Results are after charges. A group marked `few` has under 30 trades: luck decides it.

## Steps

1. Before a trade, ask the user for both sentences in their own words and write them down as said. Do not invent a reason for them.
2. After trades close, run `import`, then ask for one lesson on the trades that broke a rule.
3. For a review, show the whole record first, then one or two groups. Say when a group is too small to mean anything.
4. If charges turned a profit into a loss, say so: fewer or larger trades, or a cheaper broker, matter more than a new setup.

## Never

Never tell the user to change a rule because of a small group, and never leave losing trades out of a review.

## Safety

- Education and tooling, not financial advice. SEBI's own study found that over 70% of individual intraday traders in the cash
  market lost money in FY23. Never promise a profit or a winning trade.
- Paper trading is the default (`"paper": true`). Going live is the user's decision, made by them in their own config.
- Only `/nse-broker` can lead to an order, and only after `/nse-risk` passed that exact order, the user typed an explicit yes
  for that one order, and the user approved it in the app's own permission prompt.
- NSE cash stocks, buys only. No F&O, no short selling, no broker leverage.
