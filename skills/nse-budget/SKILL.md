---
name: nse-budget
description: >-
  Budget Manager for NSE trades. Turns a plan into a number of shares: the most that fits your max
  loss per trade with charges included, your position cap, your max order and your cash. Writes one
  proposed order with entry, stop and target to nse/orders.json. Also sets up your rules file in
  rupees and can split a budget across a list of stocks. Places nothing. Use when the user says how
  many shares, size this trade, I have 1 lakh, I only want to risk 500 rupees a trade, set my
  trading rules, or after nse-exit writes a plan.
license: MIT
compatibility: Needs Python 3.8 or newer and a terminal.
---

# nse-budget

The stop decides the size: the further away it is, the fewer shares.

In the commands below, `SKILL_DIR` is the folder that holds this file. Put its full path there.

```bash
python3 "SKILL_DIR/size.py" --write                       # nse/plan.json -> nse/orders.json (a limit order at the entry)
python3 "SKILL_DIR/size.py" --limit 1224 --write
python3 "SKILL_DIR/size.py" --market --write
python3 "SKILL_DIR/size.py" --weights RELIANCE=40,TCS=35,SBIN=25   # split a holding budget, writes no order
python3 "SKILL_DIR/size.py" --brokers                     # the same trade at each broker
```

## Setting the rules (once)

If `nse/config.json` does not exist, copy `config.example.json` from this folder to `nse/config.json` and ask the user in plain words:

- `budget` (₹1,00,000): only money they can afford to lose. `cash_buffer_pct` (10) always stays in cash.
- `max_loss_per_trade_inr` (1,000) and `max_daily_loss_inr` (3,000), charges included.
- `max_position_pct` (75), `max_order_inr` (80,000), `max_trades_per_day` (3), `min_reward_risk` (1.0, measured after charges).
- `no_entries_before` / `no_entries_after` (09:30 / 14:30) and `flat_by` (15:05, never later than 15:10), IST.
- `blocked`: symbols never to trade, for example an employer's stock. `extra_holidays`: `{"2027-02-10": "reason"}` for a sudden NSE holiday.
- `broker`: ask which one they use: `zerodha`, `dhan`, `groww`, `angelone` or `upstox`. It sets the real charges. `charges` is only for rates that
  differ from the published ones, for example `{"brokerage_max": 0}`.
- `pause_after_losses` (3), `max_weekly_loss_pct` (5), `max_monthly_loss_pct` (10): when to stop after losses. `daily_goal_inr` (1,000) is only
  counted in reports. Never raise the size or the number of trades to reach it.
- `paper`: leave it true.

Run the tools from the user's project folder: every file lands in `nse/` there.
If a site cannot be reached, say so plainly and never fill in a price from memory.

## Steps

1. Run `size.py --write`. Show the four limits, which one decided, the rupees, and the loss at the stop with charges.
2. If it prints SMALL TRADE, read that line to the user before anything else: charges are eating the trade.
3. If it refuses, say why in one line. Never raise a limit or tighten a stop to get more shares.
4. Hand over to `/nse-risk`.

## Never

Never count the broker's intraday leverage as the user's money, and never say what a trade will make.

## Safety

- Education and tooling, not financial advice. SEBI's own study found that over 70% of individual intraday traders in the cash
  market lost money in FY23. Never promise a profit or a winning trade.
- Paper trading is the default (`"paper": true`). Going live is the user's decision, made by them in their own config.
- Only `/nse-broker` can lead to an order, and only after `/nse-risk` passed that exact order, the user typed an explicit yes
  for that one order, and the user approved it in the app's own permission prompt.
- NSE cash stocks, buys only. No F&O, no short selling, no broker leverage.
