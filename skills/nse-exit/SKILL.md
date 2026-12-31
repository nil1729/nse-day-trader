---
name: nse-exit
description: >-
  Exit Planner for NSE trades. Sets your stop and target before you enter: stop at the
  opening-range midpoint by default (or the range low, a price, a percent, or an ATR multiple),
  target at 2R by default, both on NSE's tick size. Shows reward to risk before and after Indian
  charges and the win rate the plan needs to break even, and refuses stops that make no sense.
  Writes nse/plan.json. Use when the user says where is my stop, set my stop loss and target, plan
  the exit, what is my risk reward, or right after nse-entry triggers.
argument-hint: "[--stop or-mid|or-low|price:X|pct:X|atr:K] [--target 2R|price:X]"
---

# nse-exit

Decides how a trade ends before it starts. The stop is where the setup has failed; the target is what you came for.

```bash
python3 "${CLAUDE_SKILL_DIR}/exit.py" plan --write                  # from nse/entry.json: midpoint stop, 2R target
python3 "${CLAUDE_SKILL_DIR}/exit.py" plan --stop or-low --target 1.5R --write
python3 "${CLAUDE_SKILL_DIR}/exit.py" plan --symbol RELIANCE --entry 1223.50 --or-high 1223 --or-low 1215.70 --time "9:45 AM"
python3 "${CLAUDE_SKILL_DIR}/exit.py" show
```

A stop rounds down to the tick (NSE: 1 paisa under ₹250, 5 paise to ₹1,000, 10 paise to ₹5,000, then 50 paise, ₹1 and ₹5).
NSE fixes a stock's tick from an earlier closing price, so within 15% under a boundary the bigger tick is used: it is valid either way.
Flat by 15:05 IST by default and never later than 15:10: since August 2026 F&O stocks stop continuous trading at 3:15 PM and
brokers square off intraday positions around 3:10.

`${CLAUDE_SKILL_DIR}` is this skill's folder. Run the tools from the user's project folder: every file lands in `nse/` there.
If a site cannot be reached, say so plainly and never fill in a price from memory.
When Yahoo cannot be reached and the market-lab connector is available, call its `price_bars` tool for the stock, save the answer
unchanged as `nse/charts/SYMBOL.json`, and pass `--offline nse/charts`.

## Steps

1. Run `plan --write` right after the trigger. A `level` setup needs a stop from the user: ask for it.
2. Read back the entry, stop, target, risk a share, flat-by time, and the reward:risk **after charges**. Charges are the part
   Indian day traders miss: on a tight stop they can be a quarter or more of the risk.
3. If the tool refuses or warns, give the reason and the choices (wider stop, further target, skip it). Never loosen the plan yourself.
4. Next is `/nse-timemachine`, then `/nse-budget`.

## Example (RELIANCE, 31 Dec 2026)

Entry 1,223.50, stop 1,219.30, target 1,231.90. Reward:risk is 2.00 on paper and 1.33 after ₹73.60 of charges at 61 shares.
The plan has to win about 43% of the time to break even, not 33%.

## Never

Never widen a stop once the trade is on, and never call a stop a guarantee: gaps and lower circuits can fill far past it.

## Safety

- Education and tooling, not financial advice. SEBI's own study found that over 70% of individual intraday traders in the cash
  market lost money in FY23. Never promise a profit or a winning trade.
- Paper trading is the default (`"paper": true`). Going live is the user's decision, made by them in their own config.
- Only `/nse-broker` can lead to an order, and only after `/nse-risk` passed that exact order, the user typed an explicit yes
  for that one order, and the user approved the broker connector's own permission card.
- NSE cash stocks, buys only. No F&O, no short selling, no broker leverage.
