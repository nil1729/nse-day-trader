# /nse-exit: Exit Planner

[Home](../../README.md) · [All guides](../README.md)

**Sets the price where you admit you were wrong and the price where you take the profit, before you buy.**

![The chart shows the entry at 1,223.50, then a red zone down to the stop and a green zone up to the target. Two bars show the reward to risk falling from 2.00 to 1.33 after charges.](../img/nse-exit.gif)

*Real prices of RELIANCE on 31 December 2026, at 61 shares.*

## What it is

Every plan needs two exits. The **stop** is the price that says the idea has failed. The **target** is the price you came for. The skill works
out both, rounds them to a price the NSE accepts, and shows what is left **after charges**.

By default the stop is the middle of the opening range and the target is **2R**: twice as far up as the stop is down.

## When to use it

- Right after [`/nse-entry`](nse-entry.md) says `TRIGGERED`, and always before you buy.
- Any time you want to know if a trade is worth its charges.

Never use it to move a stop further away once you are in the trade.

## How to use it

| Ask your AI app | What happens |
| --- | --- |
| `/nse-exit` | Plans the exits for the entry you just got |
| "Put my stop at the low of the range" | Uses a wider stop |
| "Target 1.5R" | Uses a nearer target |
| "Where is my stop?" | Shows the saved plan |

Or run the tool yourself, from the repo folder:

```bash
python3 skills/nse-exit/exit.py plan --write
python3 skills/nse-exit/exit.py plan --stop or-low --target 1.5R --write
python3 skills/nse-exit/exit.py show
```

## How to read the answer

```text
  Stop          ₹1,219.30  opening-range midpoint
  Target        ₹1,231.90  2R
  Reward:risk   2.00 before charges, 1.33 after (at 61 shares)
  Charges       about ₹73.60 a round trip, 29% of what the stop risks
  Break-even    this plan has to win about 43% of the trades that hit the stop or target
```

| Line | Meaning |
| --- | --- |
| `Reward:risk 2.00 … 1.33 after` | You hoped to win ₹2 for each ₹1 risked. After charges it is ₹1.33 |
| `29% of what the stop risks` | The stop is close, so charges are a big part of the trade |
| `Break-even … 43%` | Win less often than this and the plan loses money over time |

Ways to set the stop: `or-mid`, `or-low`, `price:1215`, `pct:1` or `atr:1.5`.

## How it helps

- You decide with a clear head. Once money is in the trade, that gets much harder.
- It shows the cost that beginners miss: charges on a tight stop.
- It refuses stops that make no sense.

## Good to know

- **A stop is a plan, not a promise.** If the price jumps past it, you are sold at the next price, which can be much worse.
- Plans are for the same day. The default is to be out by 3:05 PM, before brokers close intraday trades themselves.

---

Next: [`/nse-timemachine`](nse-timemachine.md), to see what charges do to the odds.

*For learning and research only. Invest at your own risk. [Disclaimer](../../README.md#disclaimer)*
