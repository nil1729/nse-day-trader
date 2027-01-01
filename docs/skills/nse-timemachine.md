# /nse-timemachine: Time Machine

[Home](../../README.md) · [All guides](../README.md)

**Replays your plan 10,000 times with pieces of the stock's own past days, then takes off the charges.**

![Many price paths spread out from the entry. Most hit the red stop line, fewer reach the green target line. Counters show 26.0 percent target first and 71.2 percent stop first.](../img/nse-timemachine.gif)

*The entry is real. The 45 past sessions are made-up test data, so never read these odds as real.*

## What it is

It asks one question: if today behaves like this stock's last 60 days, what usually comes first, the target or the stop?

To answer, it builds 10,000 possible versions of the day out of the stock's real 5-minute bars, taken from the same time of day. It counts the
results, then takes off your charges. `backtest` does the same job for the rule itself, on many stocks.

> **Read this first.** In our own test these odds did **not** help pick better trades. Use the tool to see what charges do to a plan, never as
> a reason to buy.

## When to use it

- After [`/nse-exit`](nse-exit.md), to see if the plan can pay for its charges.
- Run `backtest` before you trust any opening-range rule.

Do not run it again with new stops and targets until the answer looks nice. That only finds luck.

## How to use it

| Ask your AI app | What happens |
| --- | --- |
| `/nse-timemachine` | Replays your saved plan |
| "What are the odds on this trade?" | The same |
| "Backtest the opening-range rule on 100 stocks" | Tests the rule, not one trade |

Or run the tool yourself, from the repo folder:

```bash
python3 skills/nse-timemachine/timemachine.py run --write
python3 skills/nse-timemachine/timemachine.py chart
python3 skills/nse-timemachine/timemachine.py backtest --limit 100
```

## How to read the answer

```text
  target first       26.0%
  stop first         71.2%
  neither             2.8%   still open at 15:05, median price ₹1,225.03
  Average result: -0.181R before charges, -0.468R after.
Strongly toward the stop, after charges: the target has to come first in 43% of the replays that
    hit a side; it did in 27%.
```

| Line | Meaning |
| --- | --- |
| `target first 26.0%` | In 26 of 100 replays the price reached the target before the stop |
| `-0.468R after` | The average replay lost about half of the amount risked |
| `43% … it did in 27%` | It needed to win 43% of the time and won 27%. That is the verdict |

`Close to break-even` means the two numbers are under 5 points apart.

## How it helps

- Puts a number on "this plan is too expensive".
- Shows the spread of what can happen, not one hopeful line.
- `backtest` is how we found that the opening-range rule loses money. You can repeat it.

## Good to know

- It is not a forecast. Results, news and price limits can do things the last 60 days never did.
- The same plan and seed give the same numbers. It refuses to run with fewer than 20 full sessions.

---

Next: [`/nse-budget`](nse-budget.md), to work out how many shares.

*For learning and research only. Invest at your own risk. [Disclaimer](../../README.md#disclaimer)*
